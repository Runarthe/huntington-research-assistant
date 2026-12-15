import json
from datetime import datetime, timezone
from pathlib import Path

import pytest

from hra.evidence_intake import Batch, Checkpoint, Query, Record, Watchlist
from hra.evidence_review import Decision, ReviewManifest, main, metadata_digest, reviewed_snapshot


def setup_review(provider="pubmed"):
    query = Query(provider=provider, text="Huntington")
    watchlist = Watchlist(queries=[query])
    record = Record(id="fixture", title="Synthetic publication",
                    url="https://example.org/fixture", identifiers={"pmid": "1"})
    checkpoint = Checkpoint(batches={query.key: Batch(
        last_success=datetime(2026, 12, 15, tzinfo=timezone.utc), records={record.id: record}
    )})
    decision = Decision(
        query_key=query.key, record_id=record.id, metadata_sha256=metadata_digest(record),
        entry={
            "id": "example-1", "hypothesis_id": "h1", "study_key": "one-study",
            "title": "Synthetic finding", "source_url": str(record.url), "locator": "Table 1",
            "stage": "human", "outcome": "biomarker", "direction": "contradicts",
            "observation": "Synthetic observation", "limitation": "Synthetic limitation",
            "review": "reviewed",
        },
    )
    manifest = ReviewManifest(label="fixture", synthetic=True,
                              hypotheses=[{"id": "h1", "question": "What changed?"}],
                              decisions=[decision])
    return watchlist, checkpoint, manifest


def test_review_cli_exports_only_explicit_decisions(tmp_path: Path, capsys):
    watchlist, checkpoint, manifest = setup_review()
    checkpoint.batches[manifest.decisions[0].query_key].records["ignored"] = Record(
        id="ignored", title="Unread", url="https://example.org/unread", identifiers={}
    )
    paths = []
    for name, model in (("watchlist", watchlist), ("checkpoint", checkpoint), ("manifest", manifest)):
        path = tmp_path / f"{name}.json"
        path.write_text(model.model_dump_json(), encoding="utf-8")
        paths.append(str(path))
    assert main(paths[:2]) == 0
    assert len(json.loads(capsys.readouterr().out)["records"]) == 2
    assert main(paths[:2] + ["--manifest", paths[2]]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["synthetic"]
    [entry] = payload["entries"]
    assert entry["intake"]["metadata_sha256"] == manifest.decisions[0].metadata_sha256
    assert entry["intake"]["provider"] == "pubmed"
    assert entry["direction"] == "contradicts"
    assert entry["locator"] == "Table 1"


@pytest.mark.parametrize("issue", ["missing", "changed", "url", "approval", "retracted", "correction"])
def test_review_rejects_unverified_source_or_decision(issue):
    watchlist, checkpoint, manifest = setup_review()
    decision = manifest.decisions[0]
    batch = checkpoint.batches[decision.query_key]
    record = batch.records[decision.record_id]
    if issue == "missing":
        batch.records.clear()
    elif issue == "changed":
        record.title = "Updated"
    elif issue == "url":
        decision.entry = decision.entry.model_copy(update={"source_url": "https://example.org/other"})
    elif issue == "approval":
        decision.entry.review = "unreviewed"
    else:
        other = Query(provider="europe_pmc", text="Huntington")
        watchlist.queries.append(other)
        flagged = record.model_copy(update={issue: True})
        checkpoint.batches[other.key] = batch.model_copy(update={"records": {flagged.id: flagged}})
    with pytest.raises(ValueError, match={
        "missing": "not in a saved window", "changed": "metadata changed",
        "url": "URL differs", "approval": "explicitly mark",
        "retracted": "correction or retraction", "correction": "correction or retraction",
    }[issue]):
        reviewed_snapshot(watchlist, checkpoint, manifest)


def test_registry_metadata_cannot_export_directional_claim():
    watchlist, checkpoint, manifest = setup_review("clinical_trials")
    with pytest.raises(ValueError, match="registry metadata is not a result"):
        reviewed_snapshot(watchlist, checkpoint, manifest)
    manifest.decisions[0].entry.direction = "not_assessed"
    assert reviewed_snapshot(watchlist, checkpoint, manifest).entries[0].direction == "not_assessed"
