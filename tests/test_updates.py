from datetime import date, timedelta

import pytest

from hra.models import ClinicalTrial, CorrectionNotice, Paper, TrialLocation
from hra.updates import publication_kind, recent_publication_query, recent_publications, recruiting_studies

TODAY = date(2026, 12, 14)


def _paper(identifier, offset=0, **values):
    return Paper(
        id=identifier,
        title=f"Paper {identifier}",
        first_publication_date=TODAY + timedelta(days=offset),
        source_url=f"https://europepmc.org/article/MED/{identifier}",
        **values,
    )


def _trial(identifier, *, status="RECRUITING", country=None, updated=None, site_status=None):
    return ClinicalTrial(
        nct_id=identifier,
        brief_title=f"Study {identifier}",
        overall_status=status,
        last_update=updated,
        source_url=f"https://clinicaltrials.gov/study/{identifier}",
        locations=[TrialLocation(country=country, status=site_status)] if country else [],
    )


def test_recent_publication_query_is_inclusive_and_uses_provider_date_sort():
    query = recent_publication_query(TODAY)
    assert "FIRST_PDATE:[2026-10-16 TO 2026-12-14]" in query
    assert query.endswith("sort_date:y")


def test_recent_publications_are_dated_linked_deduplicated_and_not_retracted():
    candidates = [
        _paper("older", -59),
        _paper("future", 1),
        _paper("outside", -60),
        _paper("duplicate", -2, doi="10.1111/example"),
        _paper("newest", 0, doi="10.1111/EXAMPLE"),
        _paper("retracted", correction_notices=[CorrectionNotice(notice_type="Retraction in")]),
        _paper("retraction_notice", publication_types=["Retraction of Publication"]),
        Paper(id="no-link", first_publication_date=TODAY),
        Paper(id="no-date", source_url="https://example.org/paper"),
    ]
    assert [paper.id for paper in recent_publications(candidates, TODAY)] == ["newest", "older"]


@pytest.mark.parametrize(
    ("types", "expected_kind"),
    [
        (["preprint", "Clinical Trial"], "preprint"),
        (["Study Protocol", "Clinical Trial"], "protocol"),
        (["Clinical Trial, Phase II"], "clinical"),
        (["Systematic Review"], "review"),
        (["Observational Study"], "observational"),
        (["Journal Article"], "unknown"),
    ],
)
def test_publication_labels_only_use_provider_metadata(types, expected_kind):
    paper = _paper("label", publication_types=types, abstract="This abstract mentions a clinical trial.")
    assert publication_kind(paper) == expected_kind


def test_recruiting_studies_use_study_status_and_listed_countries_not_local_eligibility():
    studies = [
        _trial("NCT10000001", country="Norway", updated="2026-12-01"),
        _trial("NCT10000002", country="Norway", status="NOT_YET_RECRUITING"),
        _trial("NCT10000003", country="Sweden", updated="2026-12-11"),
        _trial("NCT10000004", country="Norway", updated="2026-12-10"),
        _trial("NCT10000004", country="Norway", updated="2026-12-09"),
    ]
    assert [s.nct_id for s in recruiting_studies(studies, country="Norway")] == [
        "NCT10000004", "NCT10000001"
    ]
    assert [s.nct_id for s in recruiting_studies(studies)] == [
        "NCT10000003", "NCT10000004", "NCT10000001"
    ]



def test_norway_view_prioritizes_explicit_local_recruitment_before_display_limit():
    newer_without_confirmation = [
        _trial(f"NCT1000000{i}", country="Norway", updated=f"2026-12-1{i}")
        for i in range(1, 7)
    ]
    older_with_open_site = _trial(
        "NCT10000007", country="Norway", updated="2026-12-01", site_status="RECRUITING"
    )
    studies = newer_without_confirmation + [older_with_open_site]
    norway = recruiting_studies(studies, country="Norway")
    assert len(norway) == 5
    assert norway[0].nct_id == "NCT10000007"
    assert norway[1].nct_id == "NCT10000006"
    assert older_with_open_site not in recruiting_studies(studies)
