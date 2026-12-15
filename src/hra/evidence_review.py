"""Build an offline evidence snapshot from explicit reviews of intake records."""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from hra.evidence_intake import Checkpoint, Record, Watchlist
from hra.evidence_ledger import Entry, Hypothesis, IntakeProvenance, Snapshot, Text


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    query_key: Text
    record_id: Text
    metadata_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    entry: Entry


class ReviewManifest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    label: Text
    synthetic: bool = False
    hypotheses: list[Hypothesis]
    decisions: list[Decision]


def metadata_digest(record: Record) -> str:
    """Bind review to the provider metadata, not to the last fetch timestamp."""
    payload = json.dumps(record.model_dump(mode="json"), sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(payload.encode()).hexdigest()


def review_catalog(watchlist: Watchlist, checkpoint: Checkpoint) -> list[dict]:
    rows = []
    for query in watchlist.queries:
        batch = checkpoint.batches.get(query.key)
        if batch is None:
            continue
        for record_id, record in sorted(batch.records.items()):
            rows.append({
                "query_key": query.key,
                "provider": query.provider,
                "query": query.text,
                "record_id": record_id,
                "metadata_sha256": metadata_digest(record),
                "last_success": batch.last_success.isoformat(),
                "record": record.model_dump(mode="json"),
            })
    return rows


def _publication_ids(row: dict) -> tuple[tuple[str, str], ...]:
    if row["provider"] not in {"pubmed", "europe_pmc"}:
        return ()
    ids = row["record"]["identifiers"]
    pmid = ids.get("pmid", "").strip()
    doi = ids.get("doi", "").strip().lower()
    for prefix in ("https://doi.org/", "http://doi.org/", "https://dx.doi.org/", "http://dx.doi.org/", "doi:"):
        if doi.startswith(prefix):
            doi = doi[len(prefix):].strip()
            break
    keys = []
    if re.fullmatch(r"[1-9][0-9]*", pmid):
        keys.append(("pmid", pmid))
    if re.fullmatch(r"10\.[0-9]{4,9}/[^\s?#]+", doi):
        keys.append(("doi", doi))
    return tuple(keys)


def publication_groups(rows: list[dict]) -> list[dict]:
    """Group exact bibliographic IDs; quarantine incompatible identifier chains."""
    parents = list(range(len(rows)))

    def root(index):
        while parents[index] != index:
            parents[index] = parents[parents[index]]
            index = parents[index]
        return index

    indexed = {}
    keys_by_index = [_publication_ids(row) for row in rows]
    for index, keys in enumerate(keys_by_index):
        for key in keys:
            prior = indexed.setdefault(key, index)
            a, b = sorted((root(index), root(prior)))
            parents[b] = a

    members = {}
    for index in range(len(rows)):
        members.setdefault(root(index), []).append(index)
    groups = []
    for indices in members.values():
        pmids, dois = (sorted({v for i in indices for k, v in keys_by_index[i] if k == kind})
                      for kind in ("pmid", "doi"))
        conflict = len(pmids) > 1 or len(dois) > 1
        group_rows = [rows[i] for i in indices]
        groups.append({
            "status": "conflict" if conflict else "matched" if len(indices) > 1 else "single",
            "identifiers": {"pmid": pmids, "doi": dois},
            "records": group_rows,
            "correction_or_retraction_reported": any(
                row["record"]["retracted"] or row["record"]["correction"] for row in group_rows
            ),
        })
    return groups


def reviewed_snapshot(
    watchlist: Watchlist, checkpoint: Checkpoint, manifest: ReviewManifest
) -> Snapshot:
    """Never infer a result, approval, or study relationship from search metadata."""
    catalog = review_catalog(watchlist, checkpoint)
    records = {(row["query_key"], row["record_id"]): row for row in catalog}
    groups_by_key = {
        (row["query_key"], row["record_id"]): group
        for group in publication_groups(catalog) for row in group["records"]
    }
    flagged_urls = {
        row["record"]["url"] for row in catalog
        if row["record"]["retracted"] or row["record"]["correction"]
    }
    entries = []
    for decision in manifest.decisions:
        item = decision.entry
        row = records.get((decision.query_key, decision.record_id))
        if row is None:
            raise ValueError(f"{item.id}: record not in a saved window for this watchlist")
        if row["metadata_sha256"] != decision.metadata_sha256:
            raise ValueError(f"{item.id}: provider metadata changed; review the new version")
        if row["record"]["url"] != str(item.source_url):
            raise ValueError(f"{item.id}: evidence URL differs from the selected source")
        if str(item.source_url) in flagged_urls:
            raise ValueError(f"{item.id}: source has a correction or retraction flag; resolve manually")
        group = groups_by_key[(decision.query_key, decision.record_id)]
        if group["status"] == "conflict":
            raise ValueError(f"{item.id}: conflicting publication identifiers; resolve manually")
        if group["correction_or_retraction_reported"]:
            raise ValueError(
                f"{item.id}: a matching publication has a correction or retraction flag; resolve manually"
            )
        if item.review != "reviewed":
            raise ValueError(f"{item.id}: the manifest must explicitly mark the evidence reviewed")
        if row["provider"] == "clinical_trials" and item.direction != "not_assessed":
            raise ValueError(
                f"{item.id}: use a reviewed primary results source for a directional claim; "
                "registry metadata is not a result"
            )
        if item.intake is not None:
            raise ValueError(f"{item.id}: intake provenance is generated, not reviewer-supplied")
        entries.append(item.model_copy(update={"intake": IntakeProvenance(
            query_key=decision.query_key,
            record_id=decision.record_id,
            metadata_sha256=decision.metadata_sha256,
            provider=row["provider"],
        )}))
    return Snapshot(
        label=manifest.label,
        synthetic=manifest.synthetic,
        hypotheses=manifest.hypotheses,
        entries=entries,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("watchlist", type=Path)
    parser.add_argument("checkpoint", type=Path)
    parser.add_argument("--manifest", type=Path, help="Optional explicitly reviewed decisions JSON")
    args = parser.parse_args(argv)
    try:
        watchlist = Watchlist.model_validate_json(args.watchlist.read_text(encoding="utf-8"))
        checkpoint = Checkpoint.model_validate_json(args.checkpoint.read_text(encoding="utf-8"))
        if args.manifest:
            manifest = ReviewManifest.model_validate_json(args.manifest.read_text(encoding="utf-8"))
            output = reviewed_snapshot(watchlist, checkpoint, manifest).model_dump(mode="json")
        else:
            rows = review_catalog(watchlist, checkpoint)
            groups = publication_groups(rows)
            for group in groups:
                group["records"] = [
                    {"query_key": row["query_key"], "record_id": row["record_id"]}
                    for row in group["records"]
                ]
            output = {
                "records": rows,
                "publication_groups": groups,
                "limits": (
                    "Saved windows can be stale. Exact IDs link records, not independent studies. "
                    "Conflicts need manual review. Source metadata does not establish a result."
                ),
            }
    except (OSError, ValueError) as error:
        print(f"Evidence review not generated: {error}", file=sys.stderr)
        return 2
    print(json.dumps(output, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
