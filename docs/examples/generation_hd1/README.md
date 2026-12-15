# GENERATION HD1: Et bedre laboratoriemål er ikke nødvendigvis en bedre hverdag

**Kildebelagt utkast til formidling. Avventer uavhengig faglig gjennomgang. Ikke til klinisk bruk.**

Forskerne undersøkte om tominersen kunne bremse Huntingtons sykdom. De målte
både et protein i væsken rundt hjernen og hvordan deltakerne fungerte. Det
er to ulike spørsmål.

- **Hva endret seg i prøvene?** Mengden av den endrede formen av huntingtin
  sank i spinalvæsken. Det alene viser ikke at deltakerne fikk det bedre.
- **Hva skjedde med deltakerne?** Gruppen som fikk behandling oftest,
  skåret dårligere enn placebogruppen på et samlet klinisk mål, men forskjellen
  var ikke statistisk sikker på det separate målet for daglig funksjon.
  Gruppen som fikk behandling sjeldnere, hadde ingen statistisk sikker
  forskjell fra placebo på noen av målene. Behandlingen ble stoppet tidlig,
  så resultatene kommer fra en analyse ved et tidligere tidspunkt enn planlagt.
- **Hva vet vi om sikkerhet?** Flere deltakere i gruppen som fikk behandling
  oftest, opplevde alvorlige uønskede hendelser enn i de andre gruppene.
  Det er ikke klart om forskjellen skyldtes selve legemidlet eller senkningen
  av samlet huntingtin. Studien sier ikke hvordan andre tilnærminger vil virke.

[Kilde: studiens originalrapport, figur 1](https://www.nejm.org/doi/full/10.1056/NEJMc2300400) ·
[Alvorlige hendelser: tabell S7](https://www.nejm.org/doi/suppl/10.1056/NEJMc2300400/suppl_file/nejmc2300400_appendix.pdf#page=66) ·
[Registeroppføring NCT03761849](https://clinicaltrials.gov/study/NCT03761849)

## Reproduce the pipeline check offline

This pinned example binds a manually assembled editorial draft to the PubMed
source record. It is not a review of all relevant literature or an independent
clinical sign-off. The manifest's `reviewed` value means that the draft entries
were checked against the cited figures and text, not that they are approved for
publication. All four entries refer to one trial; the registry is a related
record and is not a second result.

From the repository root, with the project installed:

```sh
example=docs/examples/generation_hd1
python -m hra.evidence_review "$example/watchlist.json" "$example/checkpoint.json" --manifest "$example/review.json" > /tmp/hra-hd1-snapshot.json
python -m hra.evidence_ledger /tmp/hra-hd1-snapshot.json
```

The checkpoint records one live lookup per provider on 15 December 2026. It
is pinned for reproducibility, not a claim about current status.
Do not copy a reviewed entry to new metadata without checking the original
source again.
