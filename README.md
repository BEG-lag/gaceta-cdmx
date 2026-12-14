<p align="center">
  <a href="https://pivotek.mx"><img src="assets/pivotek-logo.svg" alt="PIVOTEK" width="200"></a>
</p>

<p align="center">
  <img src="assets/banner.svg" alt="gaceta-cdmx: the table of contents of Mexico City's official gazette, archived every day" width="100%">
</p>

<p align="center">
  <b>English</b> · <a href="README.es.md">Español</a>
</p>

<p align="center">
  <a href="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/update.yml"><img alt="Dataset update" src="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/update.yml/badge.svg"></a>
  <a href="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Documents archived" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FBEG-lag%2Fgaceta-cdmx%2Fmain%2Fdata%2Fmeta.json&query=%24.entries&label=documents%20archived&color=ff5c93&labelColor=0a0c10">
  <img alt="Latest Gaceta" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FBEG-lag%2Fgaceta-cdmx%2Fmain%2Fdata%2Fmeta.json&query=%24.last_publication&label=latest%20gaceta&color=7fd8ff&labelColor=0a0c10">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-eceee6?labelColor=0a0c10">
</p>

<!-- demo:start -->
<p align="center">
  <img src="assets/demo.gif" alt="Walk through the live site: the search bebidas alcoholicas, typed without the accent, finds alcohólicas; filtering by Alcaldía Tlalpan and by 2026 leaves 38 documents; the first, the order suspending alcohol sales in Parres El Guarda from Gaceta No. 2007 of 10 December 2026, opens the official PDF at page 12; last, the charts of documents per month and of the most active issuing bodies." width="100%">
</p>
<p align="center"><sub>Real walk through <a href="https://beg-lag.github.io/gaceta-cdmx/">the live site</a>, captured with <a href="scripts/demo.py"><code>scripts/demo.py</code></a>. <a href="assets/demo.mp4">MP4 version</a>.</sub></p>
<!-- demo:end -->

**gaceta-cdmx** is an open, living dataset of the table of contents of the *Gaceta Oficial de la
Ciudad de México*, Mexico City's official gazette, where the city's laws, decrees, regulations,
agreements, notices, tenders and court edicts are published. Twice a day, GitHub Actions queries
the official search app of the Consejería Jurídica y de Servicios Legales, reads the index printed
on the first page of every new PDF, and commits what is new to this repository. A static site
lets you search it and opens each document at its page of the official PDF.

It is the local counterpart of [dof-diario](https://github.com/BEG-lag/dof-diario), which does the
same for Mexico's federal Diario Oficial.

**Site:** [beg-lag.github.io/gaceta-cdmx](https://beg-lag.github.io/gaceta-cdmx/) · **Data:**
[`data/`](data) · **Schema:** [`schema/day.schema.json`](schema/day.schema.json) · **Source terms:**
[`docs/terminos.md`](docs/terminos.md) (in Spanish)

> [!IMPORTANT]
> Unofficial and not legal advice. The official version is the one published in the Gaceta Oficial
> de la Ciudad de México.

## What is in it

<!-- stats:start -->
| | |
| --- | --- |
| Days with a Gaceta | **492** (2025-01-02 to 2026-12-14) |
| PDFs listed | **1,469**: 492 ordinary, 81 Bis, 2 Ter, 56 volumes and 838 annexes |
| Documents in the index | **9,637** from **307** issuing bodies |
| Largest sections | Alcaldías 2,368 · Poder Ejecutivo 2,048 · Edictos 2,044 · Tenders and awards 1,322 |
| Most active issuer | Jefatura de Gobierno, 421 documents (edicts aside) |
| Busiest month | January 2026, 742 documents in 31 issues |
| Size | 5.8 MB of JSON in `data/`; the 2026 search index is 0.23 MB compressed |

Initial load done on 2026-12-14 with `gaceta-cdmx backfill` from 2025-01-01 (2,863 requests and
631 PDFs read in 48 minutes). 5 documents have no page and 3 PDFs have no readable index (they are
scans without text).
<!-- stats:end -->

The badges above read `data/meta.json`, so they update themselves as the robot adds days.

## Use the data

Each day with a Gaceta is one file, `data/YYYY/MM/YYYY-MM-DD.json`, with the day's issues
(`issues`: ordinary, Bis, volumes and annexes, each with its PDF) and the entries of their indexes
(`entries`):

```bash
curl -s https://raw.githubusercontent.com/BEG-lag/gaceta-cdmx/main/data/2026/12/2026-12-08.json \
  | jq '.entries[0]'
```

```json
{
  "id": "49409d8ca3-001",
  "issue": 0,
  "order": 1,
  "section": "PODER EJECUTIVO",
  "agency": "Jefatura de Gobierno de la Ciudad de México",
  "title": "Reglamento de la Ley del Sistema de Cuidados de la Ciudad de México",
  "page": 3,
  "url": "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/49409d8ca312788ff26addc17c68f37e.pdf#page=3"
}
```

```python
import json, pathlib

entries = [
    entry
    for path in sorted(pathlib.Path("data").glob("2026/*/*.json"))
    for entry in json.loads(path.read_text())["entries"]
    if entry["agency"] and "Alcaldía" in entry["agency"]
]
```

Each issue has `number` (printed on the PDF, for example `2005` or `2005 Bis`), `catalog_number`
(what the search app shows), `label`, `kind` (`ordinaria`, `bis`, `tomo`, `extraordinaria`,
`anexo`), `pages`, `has_index`, `entries` and `pdf_url`. Each entry has `id`, `issue` (position of
its issue), `order`, `section`, `agency` (issuing body), `title`, `page` and `url` (the official PDF
opened at that page). The [JSON Schema](schema/day.schema.json) documents every field and the tests
validate every file against it on each update.

Files carry no timestamps and are written in a deterministic order, so there is a commit only when
the Gaceta really changed. Days without a Gaceta have no file.

## How it works

```mermaid
flowchart LR
    A["cron 00:30 and 13:30<br/>Mexico City"] --> B["GitHub Actions<br/>gaceta-cdmx update"]
    B -- "ZK search app, by date<br/>last 4 days, 1 s between calls" --> C[("BusquedaGaceta<br/>Consejería Jurídica")]
    C -- "link of each PDF" --> D["download new PDFs only<br/>(no annexes)"]
    D --> E["read the Í N D I C E<br/>section, issuing body,<br/>title, page"]
    E --> F["data/YYYY/MM/*.json<br/>only if changed"]
    F --> G["pytest<br/>JSON Schema + integrity"]
    G --> H["commit as<br/>github-actions[bot]"]
    H --> I["docs/data<br/>search indexes"]
    I --> J["GitHub Pages"]
```

| Schedule (cron, UTC) | Mexico City (UTC-6) | Why |
| --- | --- | --- |
| `30 6 * * *` | 00:30 | the Consejería usually uploads the Gaceta the night before its date |
| `30 19 * * *` | 13:30 | Bis issues and annexes added during the day |

Each run re-checks the last 4 days. PDFs already read are reused, so only new ones are downloaded.
It can also be started by hand from the Actions tab (`workflow_dispatch`).

The official search app is built with the ZK framework: there is no API, the page is drawn by
JavaScript and every click is an AJAX request. The client
([`busqueda.py`](src/gaceta_cdmx/busqueda.py)) does what a browser does: opens the page, picks the
date, clicks search, pages through the results and clicks each row's PDF button to get its link.
One request at a time, at least one second apart, retries with exponential backoff and a
descriptive `User-Agent`.

## Source findings

- **The index lives only in the PDF.** For 2025 and 2026 the search app's "index" field only says
  "Gaceta Oficial" or "Gaceta ordinaria", so the index is read from the PDF's first page
  ([`indice.py`](src/gaceta_cdmx/indice.py)).
- **The search app's number does not always match the printed one.** On 27 February 2026 and since
  8 December 2026 the app shows one more than the PDF (for example 2009 for Gaceta No. 2008 of 11
  December); it skipped 2005 between 7 and 8 December. Both are kept:
  `number` is the printed one and `catalog_number` the app's.
- **The same annex can appear under two issues**, and the same PDF twice on one day; same-day
  duplicates are dropped.
- **Incomplete certificate chain.** The server sends the wrong intermediate. The client does not
  turn verification off: it completes the chain with Let's Encrypt's public intermediates
  ([`net.py`](src/gaceta_cdmx/net.py)).

## The site

Plain HTML, CSS and JavaScript in [`docs/`](docs), no build step and no third-party scripts. It
loads a compact index per year and searches in the browser: accent and case insensitive, prefix
matching (`notar`), `"phrases"` and `a | b` alternatives, and filters by issuing body, section and
date range. Each result opens the official PDF at its page. Charts show documents per month (click
a month to search it) and the most active issuing bodies (click to filter). In Spanish and English,
with shareable URLs, and checked on phones at 320 and 375 px.

## Run it yourself

```bash
uv sync
uv run gaceta-cdmx backfill --start 2025-01-01   # resumable with --skip-existing
uv run gaceta-cdmx update --days 4               # what the scheduled workflow runs
uv run gaceta-cdmx build-site                    # rebuild docs/data from data/
uv run pytest                                    # tests + dataset validation
python -m http.server 8000 --directory docs      # open http://localhost:8000
```

## Layout

```text
src/gaceta_cdmx/
  net.py         verified TLS: completes the Consejería's certificate chain
  busqueda.py    ZK search app client: date, pages, link of each PDF
  indice.py      reads the Í N D I C E printed in the PDF (sections, bodies, pages)
  normalize.py   from search rows and indexes to the stable day record
  store.py       one file per day, one line per issue and per entry
  site.py        search indexes and stats for docs/data
  cli.py         update, backfill, build-site, stats
  certs/         Let's Encrypt public intermediates
schema/          JSON Schema of a day file
data/            the dataset (one JSON per day) and meta.json
docs/            the GitHub Pages site, its indexes, and the notes terminos.md and fase-2.md
tests/           tests: client, index, normalization, storage, site, dataset validation
scripts/         banner.py (the banner chart is drawn from the data) and demo.py (the GIF above)
```

## Phase 2: local laws

Local laws as versioned Markdown (Código Civil para el Distrito Federal, Ley del Notariado para la
Ciudad de México, Ley Registral para la Ciudad de México and Ley de Cultura Cívica de la Ciudad de
México) will live in a separate repository, `leyes-cdmx`, in the format of
[leyes-mx](https://github.com/BEG-lag/leyes-mx). In short: in `leyes-mx` the git history is the
product (every reform a commit), while here the robot makes up to two data commits a day. Details
in [`docs/fase-2.md`](docs/fase-2.md) (in Spanish).

## Limitations

- **Index only.** Section, issuing body, title, page and link, not the text of the documents.
- **Annexes are not read.** They are listed with their link but not downloaded: they are tables,
  manuals or registers without an index of their own.
- **The index is read from a PDF.** If a Gaceta changes format or its first page has no text,
  `has_index` is `false` and the issue is kept without entries. Long titles are joined line by
  line; odd hyphen breaks may remain.
- **Scans.** A few PDFs are images without text (for example the volumes of 2026-02-16); they are
  listed with their link and `has_index: false`, without OCR.
- **Coverage starts on 2025-01-01.** Earlier years can be loaded with the same command, but the
  index format was different and has not been tested.
- **Source changes.** The search app is undocumented; if it changes, the scheduled run fails
  visibly instead of storing bad data. GitHub may delay scheduled runs by a few minutes and pauses
  them in inactive repositories.

## Disclaimer

Unofficial and not legal advice. The official version is the one published in the Gaceta Oficial de
la Ciudad de México. This project is not affiliated with the Mexico City Government or the
Consejería Jurídica y de Servicios Legales. The data may contain errors or omissions; check against
the official publication.

## Author

Made by **Benjamín Esponda García**, a Mexican corporate lawyer who builds with AI. More at
[pivotek.mx](https://pivotek.mx) and in the [portfolio](https://github.com/BEG-lag/portafolio-ia).

Code under the [MIT License](LICENSE). Data from the Gaceta Oficial de la Ciudad de México,
Consejería Jurídica y de Servicios Legales, Mexico City Government, under the Licencia de Gobierno
Abierto de la Ciudad de México; what this project adds is CC0 ([DATA-LICENSE.md](DATA-LICENSE.md)).
