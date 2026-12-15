from pathlib import Path
from unittest.mock import patch

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

from hra.clients.clinical_trials import ClinicalTrialsClient, ClinicalTrialsError
from hra.clients.europe_pmc import EuropePMCClient, EuropePMCError
from hra.clients.pubmed import PubMedClient, PubMedError
from hra.models import ClinicalTrial, ClinicalTrialResponse, Paper, SearchResponse
from app.streamlit_app import (
    _blueprint_available_execution_modes,
    _blueprint_cli_commands,
    _blueprint_provider_status_key,
)


APP_PATH = Path(__file__).parents[1] / "app" / "streamlit_app.py"


def test_entity_explorer_builds_map_from_provider_response() -> None:
    response = SearchResponse(
        query="fixture",
        page=1,
        page_size=10,
        total_results=1,
        papers=[
            Paper(
                id="fixture-1",
                title="HTT gene and autophagy",
                abstract=(
                    "Mutant huntingtin and NfL were measured. "
                    "Tominersen was discussed."
                ),
                source_url="https://europepmc.org/article/MED/fixture-1",
            )
        ],
    )

    st.cache_data.clear()
    with patch.object(EuropePMCClient, "search", return_value=response):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        build_button = next(
            button
            for button in app.button
            if button.label == "Build map from Europe PMC"
        )

        build_button.click().run()

    assert not app.exception
    assert "Also catalogued in the same source papers" in {
        subheader.value for subheader in app.subheader
    }
    assert any(
        subheader.value.startswith("Papers mentioning")
        for subheader in app.subheader
    )


def test_protein_lab_tab_renders_without_live_calls() -> None:
    st.cache_data.clear()
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()

    assert not app.exception
    assert "Protein Lab (experimental)" in {subheader.value for subheader in app.subheader}
    assert "Blueprint Lab preview" in {subheader.value for subheader in app.subheader}
    assert any("No model runs automatically" in info.value for info in app.caption)
    assert any(
        "deterministic local fixture data" in info.value
        for info in app.info
    )
    assert "Step 1: Select a curated target" in {
        caption.value for caption in app.caption
    }
    assert "Download planned manifest JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Download mock manifest JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Report source" in {radio.label for radio in app.radio}
    assert "Explanations" in {radio.label for radio in app.radio}
    assert "Local ESM-2 experiment" in {subheader.value for subheader in app.subheader}
    assert "Download ESM-2 plan JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Run local ESM-2" in {button.label for button in app.button}
    assert "Provider parity review" in {
        subheader.value for subheader in app.subheader
    }
    assert "Download BioNeMo plan JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Download parity report JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Download Linux/GPU execution bundle" in {
        button.label for button in app.get("download_button")
    }
    assert "Import BioNeMo result JSON" in {
        uploader.label for uploader in app.get("file_uploader")
    }
    assert "Use offline result fixture" in {
        checkbox.label for checkbox in app.checkbox
    }


def test_provider_parity_fixture_is_not_presented_as_a_provider_run() -> None:
    st.cache_data.clear()
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    fixture_checkbox = next(
        checkbox
        for checkbox in app.checkbox
        if checkbox.label == "Use offline result fixture"
    )

    fixture_checkbox.set_value(True).run()

    assert not app.exception
    assert any(
        "test data, not BioNeMo model output" in warning.value
        for warning in app.warning
    )
    assert "Fixture validated" in {metric.value for metric in app.metric}


def test_blueprint_provider_status_keys_distinguish_provider_boundaries() -> None:
    assert (
        _blueprint_provider_status_key(
            {"provider_type": "mock", "live_enabled": False}
        )
        == "blueprint_lab_provider_mock_fixture"
    )
    assert (
        _blueprint_provider_status_key(
            {"provider_type": "uniprot", "live_enabled": False}
        )
        == "blueprint_lab_provider_public_data_gated"
    )
    assert (
        _blueprint_provider_status_key(
            {"provider_type": "bionemo", "live_enabled": False}
        )
        == "blueprint_lab_provider_planned_only"
    )
    assert (
        _blueprint_provider_status_key(
            {"provider_type": "bionemo", "live_enabled": True}
        )
        == "blueprint_lab_provider_live_ready"
    )


def test_blueprint_preview_exposes_only_safe_execution_modes() -> None:
    assert _blueprint_available_execution_modes("mock") == ("offline",)
    assert _blueprint_available_execution_modes("uniprot") == ("planned",)
    assert _blueprint_available_execution_modes("bionemo") == ("planned",)


def test_blueprint_cli_commands_only_offer_mock_run_for_mock_provider() -> None:
    mock_commands = _blueprint_cli_commands("mock", "offline", "HTT")
    bionemo_commands = _blueprint_cli_commands("bionemo", "planned", "HTT")

    assert any("run-mock" in command for command in mock_commands)
    assert all("run-mock" not in command for command in bionemo_commands)
    assert any("--provider-type bionemo" in command for command in bionemo_commands)


def test_blueprint_preview_hides_mock_artifacts_for_planned_provider() -> None:
    st.cache_data.clear()
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    provider_select = next(
        selectbox
        for selectbox in app.selectbox
        if selectbox.label == "Provider family"
    )

    provider_select.select("bionemo").run()

    assert not app.exception
    assert any("planning target only" in info.value for info in app.info)
    assert "Download planned manifest JSON" in {
        button.label for button in app.get("download_button")
    }
    assert "Download mock manifest JSON" not in {
        button.label for button in app.get("download_button")
    }


def test_literature_form_combines_and_deduplicates_provider_results(
    monkeypatch, tmp_path
) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    paper = Paper(id="epmc-fixture", pmid="12345678", title="Literature search fixture")
    pubmed_duplicate = paper.model_copy(
        update={"id": "pubmed-fixture", "source_provider": "PubMed"}
    )
    first_page = SearchResponse(query="fixture", page=1, page_size=10, total_results=1)
    with (
        patch.object(
            EuropePMCClient, "search",
            return_value=first_page.model_copy(update={"papers": [paper]}),
        ) as europe_search,
        patch.object(EuropePMCClient, "count_by_year", return_value=[]),
        patch.object(
            PubMedClient, "search",
            return_value=first_page.model_copy(update={"papers": [pubmed_duplicate]}),
        ) as pubmed_search,
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.text_input(key="general-query").set_value("biomarkers")
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(button for button in app.button if button.label == "Search literature").click().run()

    assert not app.exception
    assert [heading.value for heading in app.subheader].count(paper.title) == 1
    assert "biomarkers" in europe_search.call_args.args[0]
    assert "biomarkers" in pubmed_search.call_args.args[0]


def test_trial_tracker_recovers_after_registry_error(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    trial = ClinicalTrial(
        nct_id="NCT12345678",
        brief_title="Trial tracker fixture",
        overall_status="RECRUITING",
        source_url="https://clinicaltrials.gov/study/NCT12345678",
    )
    response = ClinicalTrialResponse(total_results=1, studies=[trial])
    with patch.object(
        ClinicalTrialsClient,
        "search",
        side_effect=[ClinicalTrialsError("Unexpected response format"), response],
    ) as search:
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.text_input(key="trial-other-terms").set_value("  clinical   outcomes ")
        next(
            button for button in app.button if button.label == "Search ClinicalTrials.gov"
        ).click().run()
        assert not app.exception
        assert any("Unexpected response format" in error.value for error in app.error)

        next(
            button for button in app.button if button.label == "Search ClinicalTrials.gov"
        ).click().run()
        assert not app.exception
        assert not app.error
        assert trial.brief_title in {heading.value for heading in app.subheader}

    assert search.call_args.kwargs["other_terms"] == "clinical outcomes"


@pytest.mark.parametrize("europe_failure", [True, False])
def test_literature_search_keeps_working_when_one_provider_fails(
    monkeypatch, tmp_path, europe_failure
) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    working = PubMedClient if europe_failure else EuropePMCClient
    failing = EuropePMCClient if europe_failure else PubMedClient
    error_class = EuropePMCError if europe_failure else PubMedError
    failed_name = "Europe PMC" if europe_failure else "PubMed"
    paper = Paper(id="outage-test", title="Result from the working source")
    response = SearchResponse(query="test", page=1, page_size=10, papers=[paper])
    with (
        patch.object(working, "search", return_value=response),
        patch.object(failing, "search", side_effect=error_class("Private transport details")),
        patch.object(EuropePMCClient, "count_by_year", return_value=[]) as dashboard,
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(b for b in app.button if b.label == "Search literature").click().run()

    assert not app.exception and not app.error
    assert paper.title in {heading.value for heading in app.subheader}
    assert any(f"{failed_name} did not respond" in warning.value for warning in app.warning)
    assert not any("Private transport details" in warning.value for warning in app.warning)
    assert dashboard.call_count == (0 if europe_failure else 1)


@pytest.mark.parametrize(
    "europe_state", ["outage", "exhausted", "repeated_cursor", "last_page_with_cursor"]
)
def test_pubmed_can_page_past_europe_pmc_when_no_new_cursor(
    monkeypatch, tmp_path, europe_state
) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    retry_error = EuropePMCError("Unavailable") if europe_state == "outage" else None
    europe_response = SearchResponse(
        query="test", page=1, page_size=10,
        total_results=20 if europe_state == "repeated_cursor" else 1,
        next_cursor_mark={"repeated_cursor": "*", "last_page_with_cursor": "extra"}.get(
            europe_state
        ),
    )

    def pubmed_response(query, page, page_size):
        return SearchResponse(
            query=query, page=page, page_size=page_size, total_results=20,
            papers=[Paper(id=f"pubmed-{page}", title=f"PubMed result page {page}")],
        )

    with (
        patch.object(
            EuropePMCClient, "search", return_value=europe_response, side_effect=retry_error
        ) as europe,
        patch.object(EuropePMCClient, "count_by_year", return_value=[]),
        patch.object(PubMedClient, "search", side_effect=pubmed_response) as pubmed,
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(b for b in app.button if b.label == "Search literature").click().run()
        assert not app.button(key="general-top-next-page").disabled
        app.button(key="general-top-next-page").click().run()
        assert not app.exception and not app.error
        assert "PubMed result page 2" in {heading.value for heading in app.subheader}
        assert app.button(key="general-top-next-page").disabled
        app.button(key="general-top-previous-page").click().run()
        assert "PubMed result page 1" in {heading.value for heading in app.subheader}

    assert [call.kwargs["page"] for call in pubmed.call_args_list] == [1, 2]
    assert all(call.kwargs["page"] == 1 for call in europe.call_args_list)


def test_literature_search_shows_error_when_both_providers_fail(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    with (
        patch.object(EuropePMCClient, "search", side_effect=EuropePMCError("Offline")),
        patch.object(PubMedClient, "search", side_effect=PubMedError("Offline")),
        patch.object(EuropePMCClient, "count_by_year") as dashboard,
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(b for b in app.button if b.label == "Search literature").click().run()

    assert not app.exception
    assert [error.value for error in app.error] == [
        "Could not search Europe PMC, PubMed. Please try again."
    ]
    dashboard.assert_not_called()


def test_combined_search_does_not_sum_provider_page_counts(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()
    response = SearchResponse(
        query="test", page=1, page_size=10, total_results=10,
        papers=[Paper(id="single-page", title="Single-page fixture")],
    )
    with (
        patch.object(EuropePMCClient, "search", return_value=response),
        patch.object(EuropePMCClient, "count_by_year", return_value=[]),
        patch.object(PubMedClient, "search", return_value=response),
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(b for b in app.button if b.label == "Search literature").click().run()

    assert not app.exception and not app.error
    assert app.button(key="general-top-next-page").disabled


def test_europe_pmc_can_page_when_pubmed_is_down(monkeypatch, tmp_path) -> None:
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "test.sqlite3"))
    st.cache_data.clear()

    def europe_response(query, *, page, page_size, cursor_mark):
        assert cursor_mark == ("*" if page == 1 else "next-page")
        return SearchResponse(
            query=query, page=page, page_size=page_size, total_results=20,
            next_cursor_mark="next-page",
            papers=[Paper(id=f"europe-{page}", title=f"Europe PMC result page {page}")],
        )

    with (
        patch.object(EuropePMCClient, "search", side_effect=europe_response),
        patch.object(EuropePMCClient, "count_by_year", return_value=[]),
        patch.object(PubMedClient, "search", side_effect=PubMedError("Offline")),
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
        app.multiselect(key="general-sources").set_value(["Europe PMC", "PubMed"])
        next(b for b in app.button if b.label == "Search literature").click().run()
        assert not app.button(key="general-top-next-page").disabled
        app.button(key="general-top-next-page").click().run()

    assert not app.exception and not app.error
    assert "Europe PMC result page 2" in {heading.value for heading in app.subheader}
    assert app.button(key="general-top-next-page").disabled


@pytest.mark.parametrize("overview_only", ["1", "0"])
def test_norwegian_symptom_preview_is_separate_and_offline(
    monkeypatch: pytest.MonkeyPatch, overview_only: str
) -> None:
    monkeypatch.setenv("HRA_PUBLIC_OVERVIEW_ONLY", overview_only)
    with (
        patch.object(PubMedClient, "search") as pubmed,
        patch.object(EuropePMCClient, "search") as europe_pmc,
        patch.object(ClinicalTrialsClient, "search") as clinical_trials,
    ):
        app = AppTest.from_file(str(APP_PATH), default_timeout=30)
        app.session_state["top-level-view"] = "symptoms"
        app.run()
        assert not app.exception
        assert "Symptomer ved Huntingtons sykdom" in {heading.value for heading in app.header}
        text = " ".join(markdown.value for markdown in app.markdown)
        for phrase in ("Chorea", "Tremor", "Dystoni", "Demens", "apati", "svelge", "oslo-universitetssykehus.no"):
            assert phrase in text
        assert "ikke en sjekkliste" in text
        assert any("faglig gjennomgås" in caption.value for caption in app.caption)
        assert not app.tabs
        assert not app.text_input
        for client in (pubmed, europe_pmc, clinical_trials):
            client.assert_not_called()


def test_overview_navigation_opens_symptoms_and_returns_to_research(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("HRA_PUBLIC_OVERVIEW_ONLY", "1")
    app = AppTest.from_file(str(APP_PATH), default_timeout=30).run()
    app.selectbox(key="ui-language").select("Norsk").run()
    assert app.radio(key="top-level-view").options == ["Forskning", "Symptomer"]
    assert app.button(key="home-load")
    app.radio(key="top-level-view").set_value("symptoms").run()
    assert not app.exception
    assert all(button.key != "home-load" for button in app.button)
    app.radio(key="top-level-view").set_value("research").run()
    assert not app.exception
    assert app.button(key="home-load")
