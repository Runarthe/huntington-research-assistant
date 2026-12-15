from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch

import streamlit as st
from streamlit.testing.v1 import AppTest

from hra.clients.clinical_trials import ClinicalTrialsClient, ClinicalTrialsError
from hra.clients.europe_pmc import EuropePMCClient, EuropePMCError
from hra.clients.pubmed import PubMedClient, PubMedError
from hra.models import ClinicalTrial, ClinicalTrialResponse, Paper, SearchResponse, TrialLocation

APP = Path(__file__).parents[1] / "app" / "streamlit_app.py"
TODAY = datetime.now(timezone.utc).date()


def _trial(
    nct_id: str, title: str, country: str, site_status: str | None,
    *, study_type: str | None = None,
) -> ClinicalTrial:
    return ClinicalTrial(
        nct_id=nct_id,
        brief_title=title,
        overall_status="RECRUITING",
        study_type=study_type,
        last_update="2026-12-01",
        source_url=f"https://clinicaltrials.gov/study/{nct_id}",
        locations=[TrialLocation(city="Oslo" if country == "Norway" else "Berlin",
                                 country=country, status=site_status)],
    )


def test_research_home_can_load_sources_and_switch_region_without_refetch(monkeypatch, tmp_path):
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "home.sqlite3"))
    st.cache_data.clear()
    paper = Paper(
        id="epmc-1", title="News fixture", first_publication_date=TODAY,
        source_url="https://europepmc.org/article/MED/1", publication_types=["preprint"],
    )
    trials = ClinicalTrialResponse(
        studies=[
            _trial("NCT10000001", "Study with Norway site", "Norway", None,
                   study_type="OBSERVATIONAL"),
            _trial("NCT10000002", "Study with German site", "Germany", "RECRUITING"),
        ]
    )
    with (
        patch.object(EuropePMCClient, "search", return_value=SearchResponse(
            query="fixture", page=1, page_size=25, papers=[paper]
        )) as literature,
        patch.object(ClinicalTrialsClient, "search", return_value=trials) as registry,
    ):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        assert app.tabs[0].label == "What’s new?"
        literature.assert_not_called()
        registry.assert_not_called()

        app.selectbox(key="ui-language").select("Norsk").run()
        assert app.tabs[0].label == "Hva er nytt?"
        app.button(key="home-load").click().run()
        assert not app.exception
        home = app.tabs[0]
        assert "News fixture" in " ".join(x.value for x in home.markdown)
        assert any("Forhåndspublisert" in x.value for x in home.caption)
        assert any("Ingen norske studiesteder" in x.value for x in home.caption)
        assert any(x.value.startswith("Observasjonsstudie:") for x in home.caption)
        assert "Study with Norway site" in " ".join(x.value for x in home.markdown)
        assert "Study with German site" not in " ".join(x.value for x in home.markdown)
        assert {b.label for b in home.get("link_button")} >= {
            "Åpne originalkilden", "Sjekk studien i registeret",
            "Landsforeningen: informasjon og lokale lag",
        }

        app.radio(key="home-region").set_value("all").run()
        assert "Study with German site" in " ".join(x.value for x in app.tabs[0].markdown)
        assert any("Studietype er ikke oppgitt" in x.value for x in app.tabs[0].caption)
        literature.assert_called_once()
        registry.assert_called_once()
        assert registry.call_args.kwargs["statuses"] == ["RECRUITING"]
        assert "sort_date:y" in literature.call_args.args[0]


def test_home_still_shows_registry_when_literature_is_unavailable(monkeypatch, tmp_path):
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "home.sqlite3"))
    st.cache_data.clear()
    trial = _trial("NCT10000001", "Study with Norway site", "Norway", "RECRUITING")
    with (
        patch.object(EuropePMCClient, "search", side_effect=EuropePMCError("Fixture outage")),
        patch.object(PubMedClient, "search", side_effect=PubMedError("Fixture outage")),
        patch.object(ClinicalTrialsClient, "search", return_value=ClinicalTrialResponse(
            studies=[trial]
        )),
    ):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        app.button(key="home-load").click().run()

    home = app.tabs[0]
    assert not app.exception
    assert any("Could not load Europe PMC" in x.value for x in home.warning)
    assert any("Listed as recruiting at these sites: Oslo" in x.value for x in home.caption)
    assert "Study with Norway site" in " ".join(x.value for x in home.markdown)


def test_home_uses_pubmed_and_labels_that_source_after_europe_pmc_failure(monkeypatch, tmp_path):
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "home.sqlite3"))
    st.cache_data.clear()
    paper = Paper(
        id="pubmed-1", title="Fallback publication", first_publication_date=TODAY,
        source_url="https://pubmed.ncbi.nlm.nih.gov/1/",
    )
    with (
        patch.object(EuropePMCClient, "search", side_effect=EuropePMCError("Fixture outage")),
        patch.object(PubMedClient, "search", return_value=SearchResponse(
            query="fixture", page=1, page_size=25, papers=[paper]
        )) as fallback,
        patch.object(ClinicalTrialsClient, "search", return_value=ClinicalTrialResponse()),
    ):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        app.button(key="home-load").click().run()

    home = app.tabs[0]
    assert not app.exception and not home.warning
    assert any("Showing PubMed results instead" in x.value for x in home.caption)
    assert "Fallback publication" in " ".join(x.value for x in home.markdown)
    assert "[dp]" in fallback.call_args.args[0]


def test_overview_only_mode_omits_local_history_free_text_and_ai(monkeypatch, tmp_path):
    cache = tmp_path / "should-not-exist.sqlite3"
    monkeypatch.setenv("HRA_CACHE_PATH", str(cache))
    monkeypatch.setenv("HRA_PUBLIC_OVERVIEW_ONLY", "true")
    st.cache_data.clear()
    with (
        patch("hra.summarization.local_llm_status") as llm,
        patch.object(EuropePMCClient, "search", return_value=SearchResponse(
            query="fixture", page=1, page_size=25
        )) as literature,
        patch.object(ClinicalTrialsClient, "search", return_value=ClinicalTrialResponse()),
    ):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        assert not app.tabs and not app.text_input
        assert not cache.exists()
        literature.assert_not_called()
        app.button(key="home-load").click().run()
        assert not app.exception and not app.text_input
        assert not cache.exists()
        assert any("ClinicalTrials.gov · Retrieved" in x.value for x in app.caption)
        llm.assert_not_called()



def test_norwegian_participation_link_survives_registry_failure(monkeypatch, tmp_path):
    monkeypatch.setenv("HRA_CACHE_PATH", str(tmp_path / "home.sqlite3"))
    st.cache_data.clear()
    with (
        patch.object(EuropePMCClient, "search", return_value=SearchResponse(
            query="fixture", page=1, page_size=25
        )),
        patch.object(ClinicalTrialsClient, "search", side_effect=ClinicalTrialsError("Offline")) as registry,
    ):
        app = AppTest.from_file(str(APP), default_timeout=30).run()
        app.selectbox(key="ui-language").select("Norsk").run()
        registry.assert_not_called()

        def assert_participation():
            home = app.tabs[0]
            assert not app.exception
            assert any("prøver ikke ut en behandling" in x.value for x in home.markdown)
            assert any(
                button.label == "Enroll-HD hos Oslo universitetssykehus"
                and button.proto.url == (
                    "https://www.oslo-universitetssykehus.no/kliniske-studier/"
                    "global-registerstudie-av-huntingtons-sykdom-enroll-hd/"
                )
                for button in home.get("link_button")
            )

        assert_participation()
        app.button(key="home-load").click().run()
        registry.assert_called_once()
        assert any("ClinicalTrials.gov" in x.value for x in app.tabs[0].warning)
        assert_participation()
