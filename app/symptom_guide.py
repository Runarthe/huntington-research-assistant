"""Curated Norwegian explainer. This view has no live queries or user inputs."""

import streamlit as st


OUS = "https://www.oslo-universitetssykehus.no/behandlinger/huntingtons-sykdom/"
NINDS = "https://www.ninds.nih.gov/health-information/disorders/huntingtons-disease"
NHS = "https://www.nhs.uk/conditions/huntingtons-disease/"
TREMOR = "https://medlineplus.gov/tremor.html"


def render_symptom_guide(language: str) -> None:
    st.header("Symptomer ved Huntingtons sykdom")
    if language != "no":
        st.caption("This draft guide is in Norwegian. The linked NHS and NIH guides are in English.")
    st.caption("Forhåndsvisning · Innholdet skal faglig gjennomgås før offentlig publisering.")
    st.markdown(
        "Huntingtons sykdom kan påvirke hvordan man beveger seg, tenker og har det. "
        "Hvilke symptomer som kommer først, og hvordan de endrer seg, varierer. "
        "Ikke alle får alle symptomene. Mange av dem kan også ha andre årsaker. "
        "Denne guiden er ikke en sjekkliste for å stille en diagnose."
    )

    st.subheader("Bevegelser: chorea, tremor, stivhet og balanse")
    st.markdown(
        f"- **Chorea** er et typisk bevegelsessymptom. Det er ufrivillige, uregelmessige "
        f"bevegelser som kan se ut som små rykk og for eksempel vises i fingrene, "
        f"ansiktet eller overkroppen. [Oslo universitetssykehus]({OUS}) · [NIH]({NINDS})\n"
        f"- **Tremor** er skjelving som gjerne gjentar seg i en rytme, for eksempel i en hånd. "
        f"Det kan forekomme, men er ikke det samme som chorea og sier ikke i seg selv hva årsaken er. "
        f"[MedlinePlus om tremor]({TREMOR}) · [NIH om Huntington]({NINDS})\n"
        f"- **Stivhet og langsomme bevegelser** kan gjøre det vanskeligere å komme i gang "
        f"med en bevegelse. **Dystoni** betyr at muskler trekker seg sammen ufrivillig og "
        f"kan trekke en kroppsdel inn i en uvanlig stilling. Balanse og presisjon kan også "
        f"endre seg, for eksempel når man går eller knepper en knapp. [NHS]({NHS}) · [NIH]({NINDS})"
    )

    st.subheader("Tenking, hukommelse og demens")
    st.markdown(
        f"Det kan ta lengre tid å tenke gjennom en oppgave. Å holde oppmerksomheten, "
        f"planlegge flere steg eller lære noe nytt kan bli vanskeligere. "
        f"Hukommelsen kan også påvirkes. **Demens** betyr her at vanskene med tankefunksjoner "
        f"er blitt så store at de går ut over evnen til å klare daglige oppgaver. "
        f"Det er ikke det samme som å glemme noe av og til. [NIH]({NINDS}) · [NHS]({NHS})"
    )

    st.subheader("Humør, initiativ og personlighetsforandringer")
    st.markdown(
        f"Noen opplever nedstemthet, depresjon, angst eller kortere lunte. "
        f"De nærmeste legger kanskje først merke til mer impulsive reaksjoner "
        f"eller til at det blir vanskeligere å ta initiativ (**apati**). "
        f"Apati kan for eksempel bety at man strever med å komme i gang med noe man liker. "
        f"Slike endringer kan oppleves som personlighetsforandringer. "
        f"[Oslo universitetssykehus]({OUS}) · [NHS]({NHS})"
    )

    st.subheader("Tale, svelging og andre endringer i hverdagen")
    st.markdown(
        f"Talen kan bli utydelig, og det kan bli vanskeligere å tygge eller svelge. "
        f"Ufrivillig vekttap kan forekomme. Noen opplever også søvnvansker eller lite energi. "
        f"[Oslo universitetssykehus]({OUS}) · [NIH]({NINDS})"
    )
    st.markdown(
        f"**Mer informasjon på norsk:** [Huntingtons sykdom hos Oslo universitetssykehus]({OUS})."
    )
