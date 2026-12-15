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
    catalog = json.loads(capsys.readouterr().out)
    assert len(catalog["records"]) == 2
    assert catalog["publication_groups"][0]["records"] == [
        {"query_key": manifest.decisions[0].query_key, "record_id": "fixture"}
    ]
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



def add_source(watchlist, checkpoint, *, provider="europe_pmc", source_id="alias", **fields):
    query = Query(provider=provider, text=f"Huntington {source_id}")
    original = next(iter(next(iter(checkpoint.batches.values())).records.values()))
    alias = Record.model_validate({**original.model_dump(), "id": source_id, **fields})
    watchlist.queries.append(query)
    checkpoint.batches[query.key] = Batch(
        last_success=datetime(2026, 12, 15, tzinfo=timezone.utc), records={source_id: alias}
    )
    return alias


def groups(watchlist, checkpoint):
    from hra.evidence_review import publication_groups, review_catalog
    return publication_groups(review_catalog(watchlist, checkpoint))


def test_matches_exact_doi_preserves_both_urls_and_blocks_flagged_alias():
    watchlist, checkpoint, manifest = setup_review()
    decision = manifest.decisions[0]
    record = checkpoint.batches[decision.query_key].records[decision.record_id]
    record.identifiers["doi"] = "10.1234/AbC"
    decision.metadata_sha256 = metadata_digest(record)
    add_source(watchlist, checkpoint, identifiers={"doi": " https://doi.org/10.1234/abc "},
               url="https://example.org/alternate", retracted=True)
    [group] = groups(watchlist, checkpoint)
    assert group["status"] == "matched"
    assert [r["record"]["url"] for r in group["records"]] == [
        "https://example.org/fixture", "https://example.org/alternate"
    ]
    with pytest.raises(ValueError, match="matching publication.*correction or retraction"):
        reviewed_snapshot(watchlist, checkpoint, manifest)


def test_conflicting_identifier_chain_needs_manual_resolution():
    watchlist, checkpoint, manifest = setup_review()
    add_source(watchlist, checkpoint, identifiers={"pmid": "1", "doi": "10.1234/abc"})
    add_source(watchlist, checkpoint, source_id="third",
               identifiers={"pmid": "29", "doi": "10.1234/abc"})
    [group] = groups(watchlist, checkpoint)
    assert group["status"] == "conflict"
    assert group["identifiers"]["pmid"] == ["1", "29"]
    with pytest.raises(ValueError, match="conflicting publication identifiers"):
        reviewed_snapshot(watchlist, checkpoint, manifest)


def test_does_not_match_by_title_registry_id_or_malformed_identifier():
    watchlist, checkpoint, _ = setup_review()
    add_source(watchlist, checkpoint, source_id="preprint",
               identifiers={"doi": "not a DOI", "nct": "NCT12345678"})
    add_source(watchlist, checkpoint, source_id="second",
               identifiers={"doi": "not a DOI", "nct": "NCT12345678"})
    add_source(watchlist, checkpoint, source_id="study", provider="clinical_trials",
               identifiers={"pmid": "1", "nct": "NCT12345678"})
    assert [g["status"] for g in groups(watchlist, checkpoint)] == ["single"] * 4


def test_generation_hd1_draft_runs_through_review_and_ledger(capsys):
    from hra.evidence_ledger import Snapshot, report

    example = Path(__file__).parents[1] / "docs" / "examples" / "generation_hd1"
    assert main([str(example / "watchlist.json"), str(example / "checkpoint.json")]) == 0
    catalog = json.loads(capsys.readouterr().out)
    assert {row["provider"] for row in catalog["records"]} == {"pubmed", "clinical_trials"}
    assert {g["status"] for g in catalog["publication_groups"]} == {"single"}
    assert len(catalog["publication_groups"]) == 2
    assert main([
        str(example / "watchlist.json"), str(example / "checkpoint.json"),
        "--manifest", str(example / "review.json"),
    ]) == 0
    snapshot = Snapshot.model_validate_json(capsys.readouterr().out)
    assert not snapshot.synthetic
    assert {item.study_key for item in snapshot.entries} == {"NCT03761849"}
    assert all(item.intake and item.intake.provider == "pubmed" for item in snapshot.entries)
    assert {(item.outcome, item.direction) for item in snapshot.entries} == {
        ("biomarker", "supports"), ("progression", "contradicts"),
        ("progression", "inconclusive"), ("safety", "supports"),
    }
    assert len(report(snapshot)["hypotheses"]) == 3
