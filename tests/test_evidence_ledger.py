import json
import os
import subprocess
import sys
from pathlib import Path

import pytest
from pydantic import ValidationError

from hra.evidence_ledger import Snapshot, changes, report


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "docs" / "examples" / "evidence_snapshot.synthetic.json"


def cli_env():
    return {**os.environ, "PYTHONPATH": str(ROOT / "src")}


def example():
    return json.loads(EXAMPLE.read_text(encoding="utf-8"))


def test_cli_demo_is_offline_and_groups_related_sources():
    result = subprocess.run(
        [sys.executable, "-m", "hra.evidence_ledger", str(EXAMPLE), "--previous", str(EXAMPLE)],
        cwd=ROOT, env=cli_env(), capture_output=True, text=True, check=True,
    )
    output = json.loads(result.stdout)
    assert output["synthetic"] is True
    assert output["changes"] == {"added": [], "revised": [], "missing": []}
    groups = output["hypotheses"][0]["study_groups"]
    assert list(groups) == ["synthetic-1"]
    assert [entry["outcome"] for entry in groups["synthetic-1"]] == ["interaction", "safety"]
    assert all(entry["review"] == "unreviewed" for entry in groups["synthetic-1"])


def test_changed_and_missing_records_are_not_interpreted_as_results():
    previous = Snapshot.model_validate(example())
    current_data = example()
    kept = current_data["entries"][0]
    kept["limitation"] = "Revised context"
    current_data["entries"] = [kept, {**kept, "id": "fresh"}]
    current = Snapshot.model_validate(current_data)
    diff = changes(previous, current)
    assert diff.added == ("fresh",)
    assert diff.revised == ("demo-model",)
    assert diff.missing == ("demo-safety",)
    assert "not a negative finding" in report(current, previous)["limits"]


@pytest.mark.parametrize("invalid", ["duplicate", "orphan", "missing_source"])
def test_snapshot_rejects_invalid_evidence(invalid):
    data = example()
    if invalid == "duplicate":
        data["entries"].append(data["entries"][0])
    elif invalid == "orphan":
        data["entries"][0]["hypothesis_id"] = "unlisted"
    else:
        del data["entries"][0]["source_url"]
    with pytest.raises(ValidationError):
        Snapshot.model_validate(data)


def test_does_not_compare_demo_and_real_snapshot():
    data = example()
    older = Snapshot.model_validate(data)
    data["synthetic"] = False
    with pytest.raises(ValueError, match="synthetic"):
        changes(older, Snapshot.model_validate(data))


def test_cli_rejects_bad_json(tmp_path):
    invalid = tmp_path / "invalid.json"
    invalid.write_text("{", encoding="utf-8")
    result = subprocess.run(
        [sys.executable, "-m", "hra.evidence_ledger", str(invalid)],
        cwd=ROOT, env=cli_env(), capture_output=True, text=True,
    )
    assert result.returncode == 2
    assert not result.stdout
    assert "Evidence report not generated" in result.stderr
