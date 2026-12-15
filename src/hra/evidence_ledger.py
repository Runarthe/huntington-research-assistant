"""Offline, source-linked evidence snapshots for the Huntington watchlist."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, StringConstraints, ValidationError, model_validator

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
Stage = Literal["computed", "in_vitro", "animal", "human", "unreported"]
Outcome = Literal["interaction", "biological", "biomarker", "symptoms", "progression", "safety"]
Direction = Literal["supports", "contradicts", "inconclusive", "not_assessed"]
Review = Literal["unreviewed", "reviewed"]


class Hypothesis(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Text
    question: Text


class IntakeProvenance(BaseModel):
    model_config = ConfigDict(extra="forbid")
    provider: Literal["europe_pmc", "pubmed", "clinical_trials"]
    query_key: Text
    record_id: Text
    metadata_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")


class Entry(BaseModel):
    model_config = ConfigDict(extra="forbid")
    id: Text
    hypothesis_id: Text
    study_key: Text
    title: Text
    source_url: HttpUrl
    locator: Text
    stage: Stage
    outcome: Outcome
    observation: Text
    limitation: Text
    direction: Direction = "not_assessed"
    review: Review = "unreviewed"
    intake: IntakeProvenance | None = None


class Snapshot(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: Text
    synthetic: bool = False
    hypotheses: list[Hypothesis]
    entries: list[Entry]

    @model_validator(mode="after")
    def check_references(self) -> Snapshot:
        ids = {hypothesis.id for hypothesis in self.hypotheses}
        if len(ids) != len(self.hypotheses):
            raise ValueError("duplicate hypothesis ID")
        if len({entry.id for entry in self.entries}) != len(self.entries):
            raise ValueError("duplicate evidence ID")
        if any(entry.hypothesis_id not in ids for entry in self.entries):
            raise ValueError("evidence refers to an unknown hypothesis ID")
        return self


@dataclass(frozen=True)
class Changes:
    added: tuple[str, ...]
    revised: tuple[str, ...]
    missing: tuple[str, ...]


def changes(before: Snapshot | None, after: Snapshot) -> Changes:
    if before is not None and before.synthetic != after.synthetic:
        raise ValueError("cannot compare synthetic and nonsynthetic snapshots")
    old = {item.id: item for item in before.entries} if before is not None else {}
    new = {item.id: item for item in after.entries}
    return Changes(
        tuple(sorted(new.keys() - old.keys())),
        tuple(sorted(key for key in new.keys() & old.keys() if new[key] != old[key])),
        tuple(sorted(old.keys() - new.keys())),
    )


def report(current: Snapshot, previous: Snapshot | None = None) -> dict:
    diff = changes(previous, current)
    evidence: dict[str, dict[str, list[dict]]] = {
        item.id: {} for item in sorted(current.hypotheses, key=lambda item: item.id)
    }
    for item in sorted(current.entries, key=lambda item: (item.study_key, item.id)):
        evidence[item.hypothesis_id].setdefault(item.study_key, []).append(item.model_dump(mode="json"))
    return {
        "label": current.label,
        "synthetic": current.synthetic,
        "previous_label": previous.label if previous is not None else None,
        "limits": (
            "Review queue only. Study keys group known related records, not independent replications. "
            "A missing entry is not a negative finding. Calculations are not safety or efficacy evidence."
        ),
        "changes": {"added": diff.added, "revised": diff.revised, "missing": diff.missing},
        "hypotheses": [
            {"id": item.id, "question": item.question, "study_groups": evidence[item.id]}
            for item in sorted(current.hypotheses, key=lambda item: item.id)
        ],
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("snapshot", type=Path, help="Current evidence snapshot JSON")
    parser.add_argument("--previous", type=Path, help="Optional earlier snapshot JSON")
    args = parser.parse_args(argv)
    try:
        current = Snapshot.model_validate_json(args.snapshot.read_text(encoding="utf-8"))
        previous = (
            Snapshot.model_validate_json(args.previous.read_text(encoding="utf-8"))
            if args.previous is not None
            else None
        )
        output = report(current, previous)
    except (OSError, ValidationError, ValueError) as error:
        print(f"Evidence report not generated: {error}", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
