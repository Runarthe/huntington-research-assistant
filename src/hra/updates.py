"""Selection and conservative labels for the public research overview."""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta

from hra.models import ClinicalTrial, Paper

PUBLICATION_WINDOW_DAYS = 60
OVERVIEW_CARD_LIMIT = 5


def recent_publication_query(today: date) -> str:
    start = today - timedelta(days=PUBLICATION_WINDOW_DAYS - 1)
    return (
        '(TITLE_ABS:"Huntington disease" OR TITLE_ABS:"Huntington\'s disease") '
        f"AND FIRST_PDATE:[{start.isoformat()} TO {today.isoformat()}] sort_date:y"
    )


def recent_pubmed_query(today: date) -> str:
    start = today - timedelta(days=PUBLICATION_WINDOW_DAYS - 1)
    date_min = start.strftime("%Y/%m/%d")
    date_end = today.strftime("%Y/%m/%d")
    return (
        '("Huntington disease"[tiab] OR "Huntington\'s disease"[tiab]) '
        f'AND ("{date_min}"[dp] : "{date_end}"[dp])'
    )


def publication_kind(paper: Paper) -> str:
    """Describe the provider's publication type, not the strength of the evidence."""
    kinds = {item.strip().casefold() for item in paper.publication_types}
    tests = (
        ("preprint", {"preprint"}),
        ("protocol", {"clinical trial protocol", "study protocol"}),
        ("review", {"review", "systematic review", "meta-analysis"}),
        ("clinical", {"clinical trial", "randomized controlled trial", "controlled clinical trial"}),
        ("observational", {"observational study"}),
    )
    for label, values in tests:
        if kinds.intersection(values) or (
            label == "clinical" and any(kind.startswith("clinical trial, phase") for kind in kinds)
        ):
            return label
    return "unknown"


def recent_publications(papers: Iterable[Paper], today: date) -> list[Paper]:
    """Keep only dated, source-linked results in the published window."""
    start = today - timedelta(days=PUBLICATION_WINDOW_DAYS - 1)
    candidates = [
        paper
        for paper in papers
        if paper.first_publication_date is not None
        and start <= paper.first_publication_date <= today
        and paper.source_url
        and not paper.is_retracted
        and not any(
            kind.casefold() == "retraction of publication" for kind in paper.publication_types
        )
    ]
    # Keep original provider order for equal dates.
    candidates.sort(key=lambda paper: paper.first_publication_date or date.min, reverse=True)
    seen: set[str] = set()
    unique = []
    for paper in candidates:
        key = (paper.doi or paper.pmid or str(paper.source_url)).strip().casefold()
        if key not in seen:
            unique.append(paper)
            seen.add(key)
    return unique[:OVERVIEW_CARD_LIMIT]


def recruiting_studies(
    studies: Iterable[ClinicalTrial], *, country: str | None = None
) -> list[ClinicalTrial]:
    """Filter by recorded study-level status and presence of a listed location."""
    selected = [
        study
        for study in studies
        if study.overall_status == "RECRUITING"
        and (country is None or country in study.countries)
    ]
    # In a country view, a documented open local site is more useful than
    # a newer overall record that does not confirm local recruitment.
    def ordering(study: ClinicalTrial) -> tuple[bool, str, str]:
        recruiting_locally = country is not None and any(
            site.country == country and site.status == "RECRUITING"
            for site in study.locations
        )
        return recruiting_locally, study.last_update or "", study.nct_id

    selected.sort(key=ordering, reverse=True)
    unique: dict[str, ClinicalTrial] = {}
    for study in selected:
        unique.setdefault(study.nct_id, study)
    return list(unique.values())[:OVERVIEW_CARD_LIMIT]
