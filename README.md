# Huntington Research Assistant

Huntington Research Assistant is a small open-source app for searching, summarizing, and navigating Huntington's disease research papers and registered clinical studies.

The current public release is **v0.11.0**. Development is now focused on a bounded **v0.12 BioNeMo runtime experiment**. See [docs/PROJECT_STATE.md](docs/PROJECT_STATE.md) for a concise current-state overview and [CHANGELOG.md](CHANGELOG.md) for release details.

The app uses [Europe PMC](https://europepmc.org/RestfulWebService) and [NCBI E-utilities](https://www.ncbi.nlm.nih.gov/books/NBK25501/) for publications, plus the [ClinicalTrials.gov API](https://clinicaltrials.gov/data-api/api) for registered study information. It is intended as an educational public-good project for research navigation.

> [!IMPORTANT]
> This tool is for educational and research navigation purposes only. It is not medical advice. Always consult qualified healthcare professionals for diagnosis, treatment, or genetic counselling.

## Medical Disclaimer

This tool is for educational and research navigation purposes only. It is not medical advice. Always consult qualified healthcare professionals for diagnosis, treatment, or genetic counselling.

The app does not provide diagnosis, treatment recommendations, personalized health guidance, or interpretation of personal medical situations. Do not enter personal health data.

This project is not affiliated with any medical association, including the Norwegian Huntington's disease association, at this stage.

## Features

- Search Europe PMC and PubMed for Huntington-related research papers.
- Expand simple user queries into a Huntington's disease literature context.
- Display titles, authors, year, journal, DOI, PMID, abstract snippets, source links, citation counts, and open-access flags where available.
- Display publication types and prominent Europe PMC retraction/correction notices.
- Add simple rule-based topic tags.
- Filter Europe PMC results by topic category, publication year, and open-access status.
- Browse provider-backed result pages instead of only filtering a small local batch.
- Deduplicate combined Europe PMC/PubMed results by PMID, DOI, and title/year.
- Download each paper's metadata and abstract, with direct open-access PDF links where Europe PMC provides them.
- Export the visible publication page as CSV or BibTeX with source links.
- Save papers to a local reading list and export the saved set for later review.
- Mark papers as seen and optionally hide saved or seen papers from search results.
- Compare two to five saved papers in a source-linked Evidence Explorer with conservative study-design and research-context signals.
- Export Evidence Explorer comparisons and inspect exact abstract passages used as navigation aids.
- Show a publication dashboard with yearly Europe PMC result counts, the selected-period total, and the current-year count.
- Track registered Huntington's disease studies by status, phase, country, intervention, sponsor, and registry update date.
- Export visible registered studies as CSV.
- Include a dedicated view for recent publications from the last couple of years.
- Explore source-linked genes, proteins, biomarkers, pathways, and compounds with canonical catalogue entries, exact evidence passages, and clearly labelled paper-level co-occurrences.
- Review an experimental Protein Lab tab with curated HTT, BDNF, and NEFL identifiers, planned sequence manifests, and read-only provenance reports.
- Build evidence-grounded Protein Lab reports from locally saved reading-list papers and controlled entity mentions.
- Optionally run a pinned small local ESM-2 checkpoint on an explicit protein-sequence window and download a provenance-rich embedding artifact.
- Compare the local ESM-2 provenance contract with a gated BioNeMo Framework workflow, download a credential-free Linux/GPU execution bundle, and validate returned provenance without importing full vectors.
- Run an explicit, non-networking BioNeMo host preflight that records local GPU, driver, Docker, and runtime readiness without inspecting credentials or starting a container.
- Optionally run one explicit, network-disabled GPU visibility check in an already-local immutable container image; this does not pull an image or execute BioNeMo.
- Inspect and export the pinned BioNeMo Framework 2.7.1 container review, including its immutable digest, archived lifecycle, licence boundary, and independent registry-manifest resolution.
- Review a maintained BioNeMo Recipes `v3.0.0` path with static source findings, immutable model and runtime identities, and a credential-free bundle for one bounded Linux/CUDA fixture inference.
- Run a non-networking Recipes readiness check that distinguishes missing local preparation from invalid artifacts without pulling an image or executing a model.
- After separate terms review and local preparation, use an explicitly confirmed CLI command to build the exact Recipes fixture image offline; the command cannot pull or run the model.
- Offer English and Norwegian UI labels and safety disclaimers.
- Offer English plain-language and research-detail summary modes.
- Keep experimental Norwegian generation available to developers, but disabled by default until it passes linguistic and biomedical review.
- Optionally summarize abstracts with a local Ollama model such as Qwen.
- Keep a small local SQLite cache/history.
- Continue to work without any LLM by showing retrieved papers only.
- Keep optional scientific-AI experiments isolated in a documented Digital Biology Lab that is not required for literature search.
- Plan bounded Blueprint-style lab experiments with offline mock manifests, explicit provider-adapter configs, and public UniProt provenance before any live NVIDIA, BioNeMo, NIM, or AlphaFold provider is connected.

Norwegian UI labels and safety information are available. Norwegian translation of abstracts and generated summaries is planned for a later update; the current experimental implementation is disabled by default.

## Screenshots

### Search and filters

![Disclaimer and search filters](docs/screenshots/Disclaimer_and_searchfilters_options.png)

### Publication dashboard

![Publication dashboard](docs/screenshots/Publication_dashboard.png)

### Search results

![Search results](docs/screenshots/Two_results_for_search_gene_splicing.png)

### Clinical-trial literature and publication trends

![Clinical trials search and trends](docs/screenshots/Clinical_trials_search_tab_and_some_publishing_trends.png)

This literature view remains useful for finding papers about clinical trials. The app also includes a separate ClinicalTrials.gov tracker for registered-study metadata.

### Recent publications

![Recent publications](docs/screenshots/Recent_publication_tab.png)

### Optional local plain-language summary

![Example English plain-language summary](<docs/screenshots/Example_paper_summarized_in_simpler_english_language(plain_Language).png>)

## Setup

Requirements:

- Python 3.11+

Create a virtual environment and install locally:

```bash
python -m venv .venv
python -m pip install -e .
```

Activate the environment first when preferred:

```powershell
# Windows PowerShell
.\.venv\Scripts\Activate.ps1
```

```bash
# macOS or Linux
source .venv/bin/activate
```

For development and tests:

```bash
python -m pip install -e ".[dev]"
python -m pytest
python -m build
```

The literature app does not require scientific-model packages. To evaluate the experimental local ESM-2 workflow, install the optional extra separately:

```bash
python -m pip install -e ".[scientific-ai]"
```

PyTorch is much larger than the approximately 31 MB ESM-2 checkpoint. For NVIDIA GPU support, use the install command generated for your operating system and CUDA setup by the [official PyTorch installer](https://pytorch.org/get-started/locally/), then install the remaining project extra. CPU execution is sufficient for the bundled short fragments. See [docs/LOCAL_ESM2_EXPERIMENT.md](docs/LOCAL_ESM2_EXPERIMENT.md) and [docs/V0_11_PROVIDER_PARITY.md](docs/V0_11_PROVIDER_PARITY.md).

## Automated Tests

GitHub Actions runs the test suite automatically on Python 3.11 and 3.12 whenever code is pushed or a pull request is opened. It also verifies that the package can be built. The workflow does not require Ollama, an API key, or access to personal data.

The workflow is defined in [`.github/workflows/tests.yml`](.github/workflows/tests.yml). A green check means the automated tests passed; it does not certify medical or scientific accuracy.

## Run

```bash
streamlit run app/streamlit_app.py
```

If the app appears to show stale labels or old behavior, check that you are using the newest Streamlit server. Older local servers can keep running on previous ports. See [docs/STREAMLIT_TROUBLESHOOTING.md](docs/STREAMLIT_TROUBLESHOOTING.md).

## Optional Local Summaries

Summaries are optional and run locally through [Ollama](https://ollama.com/). No cloud LLM API key is used or needed. English summaries use the small Qwen 2.5 1.5B model:

```bash
ollama pull qwen2.5:1.5b
ollama serve
```

Then run the Streamlit app normally. If Ollama is not installed, not running, or the model is not pulled, the app shows retrieved papers only.

An experimental NorMistral-based Norwegian pipeline remains in the codebase for evaluation, but is disabled in the public configuration because current testing found unreliable medical terminology and occasional meaning changes. Developer opt-in instructions are documented in [docs/NORWEGIAN_LANGUAGE.md](docs/NORWEGIAN_LANGUAGE.md).

## Environment Variables

Copy `.env.example` if you want local defaults. Environment files are optional and ignored by Git:

```powershell
Copy-Item .env.example .env
```

Supported variables:

- `OLLAMA_HOST`: local Ollama server URL. Defaults to `http://localhost:11434`.
- `OLLAMA_MODEL`: local English summary model. Defaults to `qwen2.5:1.5b`.
- `OLLAMA_NORWEGIAN_MODEL`: experimental Norwegian rendering model. Defaults to `hf.co/norallm/normistral-7b-warm-instruct:Q4_K_M`.
- `HRA_ENABLE_EXPERIMENTAL_NORWEGIAN_SUMMARIES`: developer-only opt-in for unreviewed Norwegian generation. Defaults to `false`.
- `HRA_CACHE_PATH`: optional SQLite cache path override. By default the app stores cache in the OS local app data/cache directory, outside the repo. If that location is unavailable, it falls back to the system temp directory. This avoids SQLite I/O problems in synced folders such as OneDrive.
- `HRA_PROTEIN_CACHE_DIR`: optional cache path for explicitly retrieved UniProt sequences. The default is an OS-local user data/cache directory outside the repository.
- `HRA_EUROPE_PMC_EMAIL`: optional contact email sent in the Europe PMC user agent.
- `HRA_NCBI_EMAIL`: optional contact email sent to NCBI E-utilities. NCBI recommends including a contact email for tools that use E-utilities.
- `HRA_NCBI_API_KEY`: optional NCBI API key for higher E-utilities rate limits. It is not required for normal local use.
- `HRA_TRUST_ENV`: set to `true` only if provider requests should use system proxy environment variables. Defaults to `false` to avoid broken local proxy settings.

No API keys are required or hardcoded. If local summarization is unavailable, the app still searches literature sources.

## Data and Privacy

- Search queries are sent to the selected literature providers, such as Europe PMC and PubMed.
- Clinical-trial filter queries are sent to ClinicalTrials.gov when the tracker is used.
- Ollama summaries remain local unless `OLLAMA_HOST` is deliberately pointed elsewhere.
- Search history is stored in a local SQLite database.
- Do not enter personal health or identifying information.
- Generated summaries may be incomplete or inaccurate; always inspect the linked source paper.

## Roadmap

The released v0.11 milestone compares the local ESM-2 artifact contract with a gated BioNeMo Framework workflow. The v0.12 experiment adds passive environment checks, an archived reproduction candidate, an explicit GPU probe, and a maintained BioNeMo Recipes `v3.0.0` path. That path now includes a bounded static source review and an immutable Linux/CUDA/TransformerEngine fixture bundle. HRA has not pulled the NVIDIA base, built the derived image, or run the fixture; those remain explicit actions after licence review. GPU infrastructure stays optional and outside the core app. Personalized medical features and automated claims about study suitability remain out of scope.

See [docs/ROADMAP.md](docs/ROADMAP.md).

For a shorter explanation of what is stable, experimental, planned, and not yet implemented, see [docs/PROJECT_STATE.md](docs/PROJECT_STATE.md).

The first v0.8 planning notes are in [docs/V0_8_BLUEPRINT_PLAN.md](docs/V0_8_BLUEPRINT_PLAN.md).

The v0.9 provider-adapter notes are in [docs/V0_9_PROVIDER_ADAPTERS.md](docs/V0_9_PROVIDER_ADAPTERS.md).

Norwegian quality and accessibility are documented in [docs/NORWEGIAN_LANGUAGE.md](docs/NORWEGIAN_LANGUAGE.md) and [docs/ACCESSIBILITY.md](docs/ACCESSIBILITY.md).

The experimental research map and its strict "mentioned in" semantics are documented in [docs/KNOWLEDGE_GRAPH.md](docs/KNOWLEDGE_GRAPH.md).

The optional scientific-AI learning track is documented in [docs/DIGITAL_BIOLOGY_LAB.md](docs/DIGITAL_BIOLOGY_LAB.md) and isolated under [`labs/`](labs/README.md).

Maintainers can use [docs/RELEASE_CHECKLIST.md](docs/RELEASE_CHECKLIST.md) before creating a GitHub release.

## Contributing

Contributions are welcome. Please keep the project focused on education and research navigation, avoid collecting sensitive user data, and do not add features that provide medical advice or personalized health guidance.

Read [docs/CONTRIBUTING.md](docs/CONTRIBUTING.md) and [docs/SAFETY.md](docs/SAFETY.md) before opening a pull request.

Good first issues:

- Add more tagging keywords.
- Improve README examples.
- Add tests for Europe PMC response parsing.
- Improve Streamlit result layout.

## License

This project is released under the MIT License. See `LICENSE`.
