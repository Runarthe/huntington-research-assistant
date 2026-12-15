"""Streamlit entry page for source-linked updates and recruiting studies."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone

import streamlit as st

from hra.clients.clinical_trials import ClinicalTrialsClient, ClinicalTrialsError
from hra.clients.europe_pmc import EuropePMCClient, EuropePMCError
from hra.clients.pubmed import PubMedClient, PubMedError
from hra.i18n import translate
from hra.models import ClinicalTrialResponse, Paper
from hra.updates import (
    publication_kind,
    recent_publication_query,
    recent_publications,
    recent_pubmed_query,
    recruiting_studies,
)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_home_papers(today: date) -> tuple[list[Paper], datetime]:
    response = EuropePMCClient(timeout=10).search(
        recent_publication_query(today), page_size=25
    )
    return recent_publications(response.papers, today), datetime.now(timezone.utc)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_home_pubmed(today: date) -> tuple[list[Paper], datetime]:
    response = PubMedClient(timeout=10).search(recent_pubmed_query(today), page_size=25)
    return recent_publications(response.papers, today), datetime.now(timezone.utc)


@st.cache_data(ttl=900, show_spinner=False)
def fetch_home_trials() -> tuple[ClinicalTrialResponse, datetime]:
    response = ClinicalTrialsClient(timeout=10).search(
        statuses=["RECRUITING"], page_size=1000
    )
    return response, datetime.now(timezone.utc)


def _plain_heading(value: str) -> str:
    # Provider titles are text, not Markdown links or special Streamlit markup.
    return re.sub(r"([!#$%&()*+<>\[\]\\_`{|}~])", r"\\\1", " ".join(value.split()))


def _retrieved_stamp(value: datetime) -> str:
    return value.strftime("%Y-%m-%d %H:%M UTC")


def _render_links(language: str) -> None:
    st.subheader(translate(language, "home_participation"))
    st.write(translate(language, "home_enroll_description"))
    st.caption(translate(language, "home_enroll_check"))
    st.link_button(
        translate(language, "home_open_enroll"),
        "https://www.oslo-universitetssykehus.no/kliniske-studier/"
        "global-registerstudie-av-huntingtons-sykdom-enroll-hd/",
    )
    st.subheader(translate(language, "home_more"))
    st.link_button(
        translate(language, "home_open_registry"),
        "https://clinicaltrials.gov/search?cond=Huntington+Disease",
    )
    st.link_button(
        translate(language, "home_open_community"),
        "https://www.huntington.no/",
    )


def render_research_home(language: str) -> None:
    def t(key: str, **values: object) -> str:
        return translate(language, f"home_{key}", **values)

    st.subheader(t("tab"))
    st.write(t("intro"))
    st.caption(t("scope"))

    if st.button(t("load"), key="home-load", type="primary"):
        with st.spinner(t("loading")):
            today = datetime.now(timezone.utc).date()
            try:
                st.session_state["home-papers"] = ("Europe PMC", *fetch_home_papers(today))
            except EuropePMCError:
                try:
                    st.session_state["home-papers"] = ("PubMed", *fetch_home_pubmed(today))
                except PubMedError:
                    st.session_state["home-papers"] = None
            try:
                st.session_state["home-trials"] = fetch_home_trials()
            except ClinicalTrialsError:
                st.session_state["home-trials"] = None
            st.session_state["home-loaded"] = True

    st.subheader(t("papers"))
    st.caption(t("papers_scope"))
    if not st.session_state.get("home-loaded", False):
        st.info(t("not_loaded"))
        st.subheader(t("trials"))
        st.caption(t("trials_scope"))
        _render_links(language)
        return

    paper_result = st.session_state.get("home-papers")
    if paper_result is None:
        st.warning(t("source_unavailable", source="Europe PMC / PubMed"))
    else:
        source, papers, retrieved = paper_result
        if source == "PubMed":
            st.caption(t("literature_fallback"))
        st.caption(t("source_stamp", source=source, stamp=_retrieved_stamp(retrieved)))
        if not papers:
            st.info(t("no_papers"))
        for paper in papers:
            kind = publication_kind(paper)
            with st.container(border=True):
                st.markdown(f"**{_plain_heading(paper.title)}**")
                st.caption(f"{paper.first_publication_date} · {t('kind_' + kind)}")
                st.write(t("meaning_" + kind))
                if paper.has_correction:
                    st.warning(t("corrected"))
                st.link_button(t("open_paper"), str(paper.source_url))

    st.subheader(t("trials"))
    st.caption(t("trials_scope"))
    trial_result = st.session_state.get("home-trials")
    if trial_result is None:
        st.warning(t("source_unavailable", source="ClinicalTrials.gov"))
        _render_links(language)
        return
    registry, retrieved = trial_result
    st.caption(t("source_stamp", source="ClinicalTrials.gov", stamp=_retrieved_stamp(retrieved)))
    region = st.radio(
        t("region"),
        ("norway", "all"),
        format_func=lambda option: t("region_" + option),
        horizontal=True,
        key="home-region",
    )
    norway_only = region == "norway"
    trials = recruiting_studies(registry.studies, country="Norway" if norway_only else None)
    if registry.next_page_token:
        st.caption(t("partial_registry"))
    if not trials:
        st.info(t("no_trials_norway" if norway_only else "no_trials"))
    for trial in trials:
        with st.container(border=True):
            st.markdown(f"**{_plain_heading(trial.brief_title)}**")
            st.caption(
                t("trial_stamp", identifier=trial.nct_id, date=trial.last_update or t("date_unknown"))
            )
            study_kind = {
                "OBSERVATIONAL": "observational",
                "INTERVENTIONAL": "interventional",
                "EXPANDED_ACCESS": "expanded_access",
            }.get((trial.study_type or "").strip().upper(), "unknown")
            st.caption(t(f"trial_kind_{study_kind}"))
            if norway_only:
                sites = [site for site in trial.locations if site.country == "Norway"]
                site_names = sorted({
                    site.city or site.facility for site in sites if site.city or site.facility
                })
                if site_names:
                    st.write(t("trial_norway_sites", locations=", ".join(site_names)))
                recruiting_sites = sorted({
                    site.city or site.facility or t("site_unnamed")
                    for site in sites if site.status == "RECRUITING"
                })
                if recruiting_sites:
                    st.caption(t("trial_norway_recruiting", locations=", ".join(recruiting_sites)))
                else:
                    st.caption(t("trial_norway_not_confirmed"))
            elif trial.countries:
                countries = ", ".join(trial.countries[:5])
                if len(trial.countries) > 5:
                    countries += " …"
                st.write(t("trial_locations", locations=countries))
            st.link_button(t("open_trial"), str(trial.source_url))
    st.info(t("next_step"))
    _render_links(language)
