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

## Validation before scheduling

Use a small fixed set with a duplicate, a protocol, a null or inconclusive result, a correction, and a provider outage. A reviewer should be able to open the source behind every material statement. Re-running the same inputs should add no new alerts; repeated papers from the same participants must not inflate the evidence; an outage must never masquerade as ‘nothing new’. Start with a dry run and a private review queue, then decide the cadence and publish only reviewed explanations.

First deliverable: a local, repeatable watchlist run and evidence-change report. No GPU, new lab pipeline, automated compound design or patient data is required.
