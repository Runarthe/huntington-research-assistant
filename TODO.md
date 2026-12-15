# TODO: Huntington Research Assistant

The research engine is the main track. The public overview presents reviewed results and helps readers find practical next steps. These are research questions and product goals, not treatment recommendations or claims of efficacy.

## P0 — Evidence ledger and review loop

- [x] Define a typed, source-linked evidence format: hypothesis, evidence stage, study key, outcome type, direction and review status.
- [x] Add a local CLI that compares two snapshots. Report new, revised and missing entries; do not interpret missing as a negative result. Show related sources together without assuming they are independent.
- [x] Add query provenance, attempted and last successful timestamps, source outage reporting, and atomic local checkpoints of the last successful query window.
- [x] Collect bounded public metadata from existing PubMed, Europe PMC and ClinicalTrials.gov clients in a local review queue.
- [x] Connect explicitly reviewed intake records to the evidence ledger offline; bind each review to a saved source version and surface correction/retraction flags for manual resolution.
- [x] Match publication records by exact PMID or normalized DOI without dropping source records; block conflicting identifiers and carry provider correction/retraction flags across matched records.
- [ ] Record verified relationships between distinct publications, preprints, registries, and reused cohorts. Handle related notices without assuming they are the same publication.
- [x] Verify the full review-to-ledger path with one real [GENERATION HD1 example](docs/examples/generation_hd1/README.md).
- [ ] Validate with more primary sources and known overlaps; schedule a private change digest only after that manual test.

## P1 — Treatment hypotheses and cross-disease research

- [ ] Track lowering mutant huntingtin while preserving normal huntingtin separately from lowering total huntingtin and from the question of restoring normal function. Add other published gene-based approaches as separate hypotheses to assess, not instructions for engineering them.
- [ ] Review related work from chemistry, biophysics, basic biology and other conditions. Track candidate protective or compensatory mechanisms, where they were observed, what may transfer to Huntington, and what would disprove the connection.
- [ ] Separate molecular or cellular effects, changes in biomarkers, symptom relief, and slowing disease progression. Never promote a biomarker change alone into patient benefit.
- [x] Draft a source-checked [GENERATION HD1 evidence card](docs/examples/generation_hd1/README.md) separating the biomarker, clinical results and safety. Keep it out of the public feed pending specialist review.

## P2 — Molecular plausibility and safety

- [ ] Compare published molecular interaction estimates with measured results and known negative cases. Record assumptions, model coverage and uncertainty. Keep estimates separate from measurements and clinical findings.
- [ ] Add a separate evidence track for predicted and observed toxicity or other safety signals. Track endpoint, exposure context, source, model applicability and missing data; do not turn the absence of a signal into a claim of safety. Start by comparing published predictions with measured outcomes using the [OECD assessment framework](https://www.oecd.org/en/publications/q-sar-assessment-framework-guidance-for-the-regulatory-assessment-of-quantitative-structure-activity-relationship-models-and-predictions-second-edition_bbdac345-en.html).
- [ ] Add checks for cell or tissue context, delivery constraints and unwanted effects reported in literature. No autonomous molecular design, wet-lab execution, clinical ranking or dosing advice.

## P3 — Public overview and usability

- [x] Provide a recent-research and studies overview with a Norway filter and an official route for observational research.
- [ ] Publish only reviewed plain-language cards: what was tested, what changed, what is uncertain and original sources.
- [ ] Keep local study status, link to the study owner, and practical ways to participate separate from research findings.
- [x] Build a separate Norwegian symptom-guide preview, including chorea vs. tremor, thinking and memory (including dementia), mood and behaviour, and speech and swallowing. Link clinical sources and explain that symptom patterns vary and cannot diagnose anyone.
- [ ] Have a clinician independently review the Norwegian symptom guide and its scope before any public release; validate mobile and keyboard navigation with readers.
- [ ] Test mobile, keyboard access and source outages with a few readers. Consider a read-only preview only after the site is useful and privacy has been checked.

Start with [the monitor plan](docs/RESEARCH_EVIDENCE_MONITOR.md) and its local CLI demo.
