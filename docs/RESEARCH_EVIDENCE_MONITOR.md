# Huntington evidence monitor

## Purpose

Track plausible treatment hypotheses for Huntington's disease over time. The monitor finds and organizes published evidence, including failed experiments, conflicting results and missing data. It helps a reviewer decide what deserves a closer look. It does not discover or validate a cure on its own and does not make treatment recommendations.

The public overview can explain reviewed findings. The monitor is a separate, private-by-default review workflow until a human approves what to show.

## Start with a watchlist, not an open-ended agent

Choose two or three narrowly stated questions from the published literature. Illustrative structure: “Does a reported change in a disease-related measurement correspond to a benefit people can notice?” Keep the intervention, population, comparator and outcome explicit when the source supports them. Record what would strengthen or weaken the hypothesis before looking at new results. New questions suggested by the software are drafts, not conclusions.

## First end-to-end slice

1. **Find and reconcile.** Reuse the Europe PMC, PubMed and ClinicalTrials.gov clients on explicit watchlist queries. Fetch updated records on a schedule only after a manual trial. Keep query, time and source. Deduplicate identifiers and link related records where the connection is explicit: a preprint and its journal article, a registry record and its results paper, or reports using the same cohort. Do not count these as independent replications.
2. **Extract into a review queue.** Store source link and identifier, exact supporting passage or registry field, study stage and design, population or model, comparator, outcome, and major stated limits. Distinguish patient-relevant outcomes from surrogate measurements. Mark missing fields explicitly. Unreported outcomes are not negative results. Any generated suggestion must link to a source and stay unreviewed by default.
3. **Track the change, not the hype.** Compare with the last successfully checked evidence record. Show whether new information supports, weakens, contradicts, or leaves the question unresolved. Keep study registrations and protocols separate from actual results. Treat corrections, retractions and inconclusive findings as meaningful changes. No automatic “best treatment” leaderboard.
4. **Deliver a review digest.** Show what changed, what it does not establish, and the original source. If a provider fails, keep the last good data, show the failure and last successful check, and retry without marking the evidence current. Do not alert on a duplicate or on an unchanged result.

Illustrative digest (synthetic, not a claim about a real treatment): “A new paper reports a change in a laboratory measurement. The study did not measure whether participants functioned better in daily life. No change to the current assessment of patient benefit.”

## Cross-disease evidence and molecular plausibility

Search for the **mechanism**, not only the disease name. Start from a source-backed watchlist, then find relevant work in chemistry, biophysics, basic biology and other disease areas. Examples of searchable concepts include protein quality control, cellular energy use and inflammatory signalling. These are examples for navigation, not endorsements of treatment targets. Extend beyond papers and trial registries with curated sources for protein functions, known interactions and measured compound activity. Record the original source, version and date; shared database records must not count as independent studies.

Every proposed transfer from another condition should answer: What is shared? In which cells, tissue or disease stage? What differs? Which part has been shown in Huntington-specific evidence, and which part is an inference? Look for opposing evidence and unknowns before promoting the hypothesis. A shared pathway name alone is not evidence of a shared disease mechanism.

Keep these evidence layers separate:

- **Estimated physical interaction:** Where documented models and suitable reference data exist, report a preliminary estimate for a defined molecule or interaction. Include inputs, assumptions, uncertainty, model limitations, known controls and comparisons with existing measurements. Do not infer that a binding estimate is target engagement in a living system.
- **Measured interaction and biological effect:** Keep observed binding, effects in cells, and findings in animal models distinct. Record what was measured and whether the pathway or mechanism was tested rather than merely mentioned.
- **Human evidence:** Preserve population, outcome, comparator, uncertainty and possible harms. Symptom relief, changes in biomarkers and slowing disease progression are separate hypotheses. A model score, an effect in cells or a biomarker response does not by itself establish a meaningful benefit to people. See the [FDA introduction to biomarkers and surrogate endpoints](https://www.fda.gov/about-fda/innovation-fda/fda-facts-biomarkers-and-surrogate-endpoints).

The output is a reviewable evidence chain, not an automatic clinical verdict: **claim from another field → why it might transfer → supporting and contrary Huntington-specific sources → what to verify next**. Keep unreviewed estimates out of the public overview. Begin with retrospective checks against published findings and known negative examples before adding optional simulation. No automated ranking or suggestions for use in patients.

## Validation before scheduling

Use a small fixed set with a duplicate, a protocol, a null or inconclusive result, a correction, and a provider outage. A reviewer should be able to open the source behind every material statement. Re-running the same inputs should add no new alerts; repeated papers from the same participants must not inflate the evidence; an outage must never masquerade as ‘nothing new’. Start with a dry run and a private review queue, then decide the cadence and publish only reviewed explanations.

## Try the first local slice

From the repository root:

```bash
python -m pip install -e ".[dev]"
python -m hra.evidence_ledger docs/examples/evidence_snapshot.synthetic.json
```

Use `--previous path/to/older.json` to compare two compatible snapshots. Repeating the same snapshot should report no changes. The provided example is explicitly synthetic. The CLI reads local records only; it does not fetch sources, judge hypotheses, predict toxicity, or run continuously. A study key is a stable, manually assigned grouping label for known related records. Review, direction and study grouping are supplied in the input, never inferred from missing data.

See the [implementation TODO](../TODO.md) for the next slice: linking reviewed intake records to this evidence ledger.

## Collect a public metadata baseline

```bash
python -m hra.evidence_intake docs/examples/public_watchlist.json --checkpoint ./hra-watchlist-state.json
```

The checkpoint belongs on your computer; do not commit it. The collector reads the
first bounded results window per explicit query using the existing public clients.
Run one process at a time. A successful query replaces only its own window, while
an unavailable source retains its last successful window. The report prints
query settings, returned counts, last success and unreviewed new or revised records.
Exit 1 means one or more sources failed but the JSON report is still available;
exit 2 means the report could not be produced. A changed window is not a statement
about whether a paper was retracted or a result was negative. Provider identifiers
are retained, not automatically treated as independent confirmations. The intake
report does not yet assign outcomes, infer relationships or feed the public site.

### Review a saved intake window

Run `python -m hra.evidence_review docs/examples/public_watchlist.json /tmp/hra-watchlist-state.json`
to list records with their query key, record ID, metadata fingerprint and last
successful fetch. This reads saved records, including those from a temporarily
unavailable source. A bounded window may be stale or incomplete.

To produce an evidence snapshot, supply `--manifest review.json`. The manifest
has `label`, `synthetic`, `hypotheses`, and `decisions`. Each decision contains
`query_key`, `record_id`, `metadata_sha256` (from the catalog), and `entry`
(the format in [the synthetic snapshot](examples/evidence_snapshot.synthetic.json)).
After reading the original source, the reviewer supplies the locator, observation,
limitation, study key and `review: "reviewed"`. No findings are extracted or
approved automatically. The bridge confirms that the source URL and metadata
fingerprint match, attaches provenance, and emits the snapshot on stdout.
It does not merge it into any existing ledger.

A changed or missing record asks for re-review; it does not imply a negative
result or retraction. Correction or retraction flags on the exact URL or an exact PMID/DOI match
stop export until manually resolved outside this workflow. The catalog shows
verbatim source rows and a group index, keeps registry and publication records
separate, and never matches on title or trial registration number. A group
containing competing PMIDs or DOIs is marked conflicted and cannot export.
Distinct records may still share participants; group counts are not counts of
independent studies. Registry metadata can
document what was planned or registered, not the direction of clinical results.
No output from this workflow is published automatically.
