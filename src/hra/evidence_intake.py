"""Collect bounded public-source metadata for human review, not efficacy scoring."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, model_validator

from hra.clients.clinical_trials import ClinicalTrialsClient, ClinicalTrialsError
from hra.clients.europe_pmc import EuropePMCClient, EuropePMCError
from hra.clients.pubmed import PubMedClient, PubMedError

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Provider = Literal["europe_pmc", "pubmed", "clinical_trials"]
SOURCE_ERRORS = (EuropePMCError, PubMedError, ClinicalTrialsError)


class Query(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)
    provider: Provider
    text: Text
    limit: int = Field(default=10, ge=1, le=25)

    @property
    def key(self) -> str:
        return hashlib.sha256(self.model_dump_json().encode()).hexdigest()


class Watchlist(BaseModel):
    model_config = ConfigDict(extra="forbid")
    queries: list[Query] = Field(min_length=1, max_length=12)

    @model_validator(mode="after")
    def distinct(self) -> Watchlist:
        if len({query.key for query in self.queries}) != len(self.queries):
            raise ValueError("duplicate watchlist query")
        return self


class Record(BaseModel):
    id: Text
    title: Text
    url: HttpUrl
    identifiers: dict[str, str]
    publication_types: list[str] = Field(default_factory=list)
    retracted: bool | None = None
    correction: bool | None = None
    registry_status: str | None = None
    record_date: str | None = None


class Batch(BaseModel):
    last_success: datetime
    available_count: int | None = None
    records: dict[str, Record]


class Checkpoint(BaseModel):
    version: Literal[1] = 1
    batches: dict[str, Batch] = Field(default_factory=dict)


def fetch(query: Query) -> tuple[list[Record], int | None]:
    if query.provider == "clinical_trials":
        result = ClinicalTrialsClient(timeout=10).search(
            other_terms=query.text, page_size=query.limit
        )
        return [
            Record(id=study.nct_id, title=study.brief_title or study.nct_id,
                   url=study.source_url, identifiers={"nct": study.nct_id},
                   registry_status=study.overall_status, record_date=study.last_update)
            for study in result.studies
        ], result.total_results
    client = EuropePMCClient(timeout=10) if query.provider == "europe_pmc" else PubMedClient(timeout=10)
    result = client.search(query.text, page_size=query.limit)
    return [
        Record(
            id=paper.id, title=paper.title, url=paper.source_url,
            identifiers={key: value.strip().lower() for key, value in
                         (("pmid", paper.pmid), ("doi", paper.doi)) if value and value.strip()},
            publication_types=sorted(set(paper.publication_types)),
            retracted=paper.is_retracted, correction=paper.has_correction,
            record_date=paper.first_publication_date.isoformat() if paper.first_publication_date else None,
        )
        for paper in result.papers if paper.source_url is not None
    ], result.total_results


def collect(watchlist: Watchlist, baseline: Checkpoint, *, now: datetime) -> tuple[Checkpoint, list[dict]]:
    updated = baseline.model_copy(deep=True)
    results = []
    for query in watchlist.queries:
        prior = baseline.batches.get(query.key)
        try:
            candidates, total = fetch(query)
        except SOURCE_ERRORS:
            results.append({
                "query": query.model_dump(), "status": "unavailable",
                "last_success": prior.last_success if prior else None,
                "changes": None, "review_queue": [],
            })
            continue
        records: dict[str, Record] = {}
        for row in candidates:
            records.setdefault(row.id, row)
        old = prior.records if prior else {}
        fresh = records.keys() - old.keys()
        revised = {key for key in records.keys() & old.keys() if records[key] != old[key]}
        updated.batches[query.key] = Batch(last_success=now, records=records, available_count=total)
        results.append({
            "query": query.model_dump(), "status": "ok", "last_success": now,
            "reported_total": total, "returned_with_source": len(records),
            "changes": {
                "new_in_window": sorted(fresh),
                "metadata_changed": sorted(revised),
                "outside_current_window": sorted(old.keys() - records.keys()),
            },
            "review_queue": [records[key].model_dump(mode="json") for key in sorted(fresh | revised)],
        })
    return updated, results


def _replace_checkpoint(path: Path, checkpoint: Checkpoint) -> None:
    temporary: str | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=path.parent, delete=False
        ) as file:
            temporary = file.name
            file.write(checkpoint.model_dump_json(indent=2) + "\n")
            file.flush()
            os.fsync(file.fileno())
        os.replace(temporary, path)
    finally:
        if temporary is not None and os.path.exists(temporary):
            os.unlink(temporary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("watchlist", type=Path)
    parser.add_argument("--checkpoint", type=Path, required=True)
    args = parser.parse_args(argv)
    try:
        if args.watchlist.resolve() == args.checkpoint.resolve():
            raise ValueError("watchlist and checkpoint must be different files")
        watchlist = Watchlist.model_validate_json(args.watchlist.read_text(encoding="utf-8"))
        try:
            checkpoint = Checkpoint.model_validate_json(args.checkpoint.read_text(encoding="utf-8"))
        except FileNotFoundError:
            checkpoint = Checkpoint()
        now = datetime.now(timezone.utc)
        updated, results = collect(watchlist, checkpoint, now=now)
        if updated != checkpoint:
            _replace_checkpoint(args.checkpoint, updated)
        print(json.dumps({
            "checked_at": now, "sources": results,
            "limits": (
                "A bounded search window, not a comprehensive review. Missing from this page does not "
                "imply retraction, a negative result, or clinical effect. Registry records are not results."
            ),
        }, default=lambda value: value.isoformat(), indent=2))
    except (OSError, ValueError) as error:
        print(f"Watchlist report not generated: {error}", file=sys.stderr)
        return 2
    return 1 if any(row["status"] == "unavailable" for row in results) else 0


if __name__ == "__main__":
    raise SystemExit(main())
