# Conventions (details)

## Terminology

| German | English | Note |
|---|---|---|
| Locktopf / Hivora Sense | bait station / Hivora Sense device | observation device, never "Falle"/"trap" |
| WLAN | Wi-Fi | |
| Sichtung | sighting | |
| HornetLog App | HornetLog app | |
| Asiatische Hornisse | Asian hornet (*Vespa velutina*) | |

Full multilingual list: `docs/hilfe/glossar.md` (currently a draft in `exclude_patterns`; the table is still the reference).

## Form of address

German pages address the reader informally with "du", always lowercase ("du", "dein", "dir", "dich"), never "Sie"/"Ihr"/"Ihnen". Use the short imperative where natural German allows it: "Steck", "Schieb", "Dreh", "Leg", "Klick"; keep the -e where the short form sounds wrong: "Öffne", "Prüfe", "Wähle", "Bestätige". Frontmatter `zusammenfassung` questions stay in the first person ("Wie bereite ich …?"). UI labels quoted in „…“ or bold must match the real Hivora Cloud/App text, even if the UI itself uses "Sie". English translations simply use "you".

## MyST syntax used here

- Cross-reference: ``{doc}`/sense/software` `` (absolute from `docs/`).
- Admonitions: `:::{note}` / `:::{warning}` (colon fence is enabled).
- Tables: `:::{list-table}` with `:header-rows: 1`.
- Image with alt text:

  ````markdown
  ```{image} /_assets/sense/name.png
  :alt: What the image shows
  :width: 45%
  ```
  ````
- Heading levels: one H1 per page, H2 per self-contained section (each H2 becomes one RAG chunk), H3 for substeps.

## Frontmatter fields

| Field | Required | Translated | Value |
|---|---|---|---|
| produkt | yes | no | cloud, app, sense, select, allgemein |
| zusammenfassung | yes | yes (via .po) | one plain German sentence |
| stand | yes | no | ISO date of last content review |
| thema | no | no | keyword |
| gilt_fuer | no | no | product/software version |
