# What’s new? / Hva er nytt?

This is a preview for people who want to keep up with Huntington’s research without starting with a technical search query. It is not a treatment ranking, a clinical opinion, or an eligibility check.

## Try it locally

With Python 3.11 or newer, install the project and start Streamlit from the repository root:

```bash
python -m pip install -e ".[dev]"
python -m streamlit run app/streamlit_app.py
```

Choose **Norsk** in the sidebar if you prefer it. Open **Hva er nytt?** and click **Hent de siste oppdateringene**. There is no need for an account, AI model, or personal health information to load the overview.

- **New research:** Up to five recent, dated articles returned by a Huntington’s title/abstract search in Europe PMC, with PubMed as a clearly labelled fallback if Europe PMC fails. Retractions that are marked in source metadata are excluded, and corrections are flagged. A plain-language explanation of the registered publication type gives readers context. It does not assess efficacy, certainty, or the individual paper’s findings.
- **Studies:** Recruiting is the study-level status from ClinicalTrials.gov, not a promise that a particular site is recruiting. The Norway view uses listed sites and separately shows explicit site statuses where present. Entries with an explicitly recruiting site in Norway are shown first in the Norway view. Each card also labels the recorded study type, or says that it is unavailable. Each entry links to the actual study. The date shown is the registry record’s public update date, not an independent verification of recruitment.
- **Other ways to participate:** Oslo University Hospital’s Enroll-HD page is available even before loading or when the registry fails. This is an observational study, not a treatment trial. Follow the hospital link to check current status, criteria and contact details. This is not another registry feed or a claim about eligibility.
- Each source is independent: when one fails, the other can still be shown. Source fetch times are displayed. The overview uses a 15-minute in-process cache and is not a comprehensive registry or literature review.

## Try the overview by itself

To test the public-facing experience without the search and reading-list tools, start the
app with `HRA_PUBLIC_OVERVIEW_ONLY=true`. This mode shows the overview and source links
only. It does not open the app’s SQLite history, run local AI, or present free-text
inputs. It still fetches public data on request and caches the results in memory.

PowerShell:

```powershell
$env:HRA_PUBLIC_OVERVIEW_ONLY = 'true'
python -m streamlit run app/streamlit_app.py
```

Bash:

```bash
HRA_PUBLIC_OVERVIEW_ONLY=true python -m streamlit run app/streamlit_app.py
```

## Validate the idea before hosting

Ask a few willing testers, without collecting personal health or genetic information, to try three tasks:

1. Find one recent publication and tell whether its record is a preprint, a protocol, another type, or unclear.
2. Find a study they want to read about, and point to where they would check a site’s recruitment or eligibility in the original registry.
3. Say what the overview helped with and what they still could not understand or do.

The useful next improvement is a **reviewed plain-language explanation of individual findings**, distinct from the type labels. A preview card should link each material statement to the original source and separate what the study observed from what it cannot establish. Start with a few hand-reviewed examples before producing summaries automatically. See the [plain-language draft examples](PLAIN_LANGUAGE_EXAMPLES.md) for reviewer and reader testing; these are not displayed in the app.

Before making the full application public, audit session isolation for reading lists, search history and the SQLite cache; avoid collecting personal health data; check upstream terms, caching and outage behavior; and verify the Norwegian wording and mobile experience. This branch has not been deployed.

### Symptom guide preview

Choose **Symptomer** (or **Symptoms (Norwegian)**) above the research overview.
The guide works without live providers in both app modes and collects no health
information. It is a sourced education draft, not a diagnostic checklist. Before
hosting, have a clinician independently review the wording, scope and source
links; also test navigation on phones and with a keyboard.
