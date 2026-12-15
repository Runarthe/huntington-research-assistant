import json
from datetime import datetime, timedelta, timezone

from hra import evidence_intake as intake
from hra.clients.europe_pmc import EuropePMCError
from hra.models import ClinicalTrial, ClinicalTrialResponse, Paper, SearchResponse


NOW = datetime(2026, 12, 15, tzinfo=timezone.utc)


def test_all_adapters_keep_raw_metadata_only(monkeypatch):
    paper = Paper(id="1", pmid="1", doi="10.0000/ABC", title="Source",
                  source_url="https://example.org/paper", publication_types=["Retracted Publication"])
    trial = ClinicalTrial(nct_id="NCT00000001", brief_title="Registry",
                          overall_status="COMPLETED", source_url="https://example.org/trial")
    for provider, cls in [("europe_pmc", intake.EuropePMCClient), ("pubmed", intake.PubMedClient)]:
        monkeypatch.setattr(cls, "search", lambda *a, **kw: SearchResponse(
            query="fixture", page=1, page_size=1, total_results=20, papers=[paper]
        ))
        records, total = intake.fetch(intake.Query(provider=provider, text="fixture", limit=1))
        assert total == 20
        assert records[0].identifiers == {"pmid": "1", "doi": "10.0000/abc"}
        assert records[0].retracted is True
    monkeypatch.setattr(intake.ClinicalTrialsClient, "search", lambda *args, **kwargs:
                        ClinicalTrialResponse(studies=[trial]))
    records, _ = intake.fetch(intake.Query(provider="clinical_trials", text="fixture"))
    assert records[0].registry_status == "COMPLETED"
    assert records[0].retracted is None


def test_partial_outage_retains_success_and_retry_has_no_duplicates(monkeypatch):
    first = intake.Query(provider="europe_pmc", text="fixture")
    second = intake.Query(provider="pubmed", text="fixture")
    watchlist = intake.Watchlist(queries=[first, second])
    record = intake.Record(id="1", title="Source", url="https://example.org", identifiers={})
    monkeypatch.setattr(intake, "fetch", lambda _: ([record, record], 5))
    baseline, entries = intake.collect(watchlist, intake.Checkpoint(), now=NOW)
    assert entries[0]["changes"]["new_in_window"] == ["1"]

    def partial(query):
        if query == first:
            raise EuropePMCError("offline")
        return [], 0

    later = NOW + timedelta(hours=1)
    monkeypatch.setattr(intake, "fetch", partial)
    updated, entries = intake.collect(watchlist, baseline, now=later)
    assert entries[0]["changes"] is None
    assert entries[0]["review_queue"] == []
    assert updated.batches[first.key] == baseline.batches[first.key]
    assert entries[1]["changes"]["outside_current_window"] == ["1"]
    assert updated.batches[second.key].last_success == later

    monkeypatch.setattr(intake, "fetch", lambda _: ([record], 5))
    _, entries = intake.collect(watchlist, updated, now=later)
    assert entries[0]["review_queue"] == []
    assert entries[1]["changes"]["new_in_window"] == ["1"]


def test_cli_does_not_rewrite_checkpoint_during_total_outage(monkeypatch, tmp_path, capsys):
    config = tmp_path / "watch.json"
    state = tmp_path / "state.json"
    config.write_text('{"queries":[{"provider":"europe_pmc","text":"fixture"}]}')
    monkeypatch.setattr(intake, "fetch", lambda _: ([], 0))
    args = [str(config), "--checkpoint", str(state)]
    assert intake.main(args) == 0
    prior = state.read_bytes()
    capsys.readouterr()

    def fail(_):
        raise EuropePMCError("offline")

    monkeypatch.setattr(intake, "fetch", fail)
    assert intake.main(args) == 1
    doc = json.loads(capsys.readouterr().out)
    assert doc["sources"][0]["status"] == "unavailable"
    assert doc["sources"][0]["last_success"]
    assert prior == state.read_bytes()


def test_cli_refuses_to_overwrite_corrupt_checkpoint(tmp_path):
    config = tmp_path / "watch.json"
    state = tmp_path / "state.json"
    config.write_text('{"queries":[{"provider":"europe_pmc","text":"fixture"}]}')
    state.write_text("{")
    assert intake.main([str(config), "--checkpoint", str(state)]) == 2
    assert state.read_text() == "{"
