<p align="center">
  <a href="https://pivotek.mx"><img src="assets/pivotek-logo.svg" alt="PIVOTEK" width="200"></a>
</p>

<p align="center">
  <img src="assets/banner.svg" alt="gaceta-cdmx: el índice de la Gaceta Oficial de la Ciudad de México, archivado cada día" width="100%">
</p>

<p align="center">
  <a href="README.md">English</a> · <b>Español</b>
</p>

<p align="center">
  <a href="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/update.yml"><img alt="Actualización del dataset" src="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/update.yml/badge.svg"></a>
  <a href="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/BEG-lag/gaceta-cdmx/actions/workflows/ci.yml/badge.svg"></a>
  <img alt="Documentos archivados" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FBEG-lag%2Fgaceta-cdmx%2Fmain%2Fdata%2Fmeta.json&query=%24.entries&label=documentos%20archivados&color=ff5c93&labelColor=0a0c10">
  <img alt="Última Gaceta" src="https://img.shields.io/badge/dynamic/json?url=https%3A%2F%2Fraw.githubusercontent.com%2FBEG-lag%2Fgaceta-cdmx%2Fmain%2Fdata%2Fmeta.json&query=%24.last_publication&label=%C3%BAltima%20gaceta&color=7fd8ff&labelColor=0a0c10">
  <img alt="Licencia: MIT" src="https://img.shields.io/badge/licencia-MIT-eceee6?labelColor=0a0c10">
</p>

<!-- demo:start -->
<p align="center">
  <img src="assets/demo.gif" alt="Recorrido por el sitio en vivo: la búsqueda bebidas alcoholicas, escrita sin acento, encuentra alcohólicas; se filtra por Alcaldía Tlalpan y por 2026 y quedan 38 documentos; el primero, el acuerdo de suspensión de venta de bebidas alcohólicas en Parres El Guarda de la Gaceta No. 2007 del 10 de diciembre de 2026, abre el PDF oficial en su página 12; al final, las gráficas de documentos por mes y de las dependencias más activas." width="100%">
</p>
<p align="center"><sub>Recorrido real por <a href="https://beg-lag.github.io/gaceta-cdmx/">el sitio en vivo</a>, capturado con <a href="scripts/demo.py"><code>scripts/demo.py</code></a>. <a href="assets/demo.mp4">Versión MP4</a>.</sub></p>
<!-- demo:end -->

**gaceta-cdmx** es un dataset abierto y vivo del índice de la *Gaceta Oficial de la Ciudad de
México*, donde se publican las leyes, decretos, reglamentos, acuerdos, avisos, licitaciones y
edictos de la capital. Dos veces al día, GitHub Actions consulta el buscador oficial de la
Consejería Jurídica y de Servicios Legales, lee el índice impreso en la primera página de cada PDF
nuevo y guarda lo nuevo en el repositorio. Un sitio estático permite buscar en él y abre cada
documento en su página del PDF oficial.

Es el equivalente local de [dof-diario](https://github.com/BEG-lag/dof-diario), que hace lo mismo
con el Diario Oficial de la Federación.

**Sitio:** [beg-lag.github.io/gaceta-cdmx](https://beg-lag.github.io/gaceta-cdmx/) · **Datos:**
[`data/`](data) · **Esquema:** [`schema/day.schema.json`](schema/day.schema.json) · **Términos de
la fuente:** [`docs/terminos.md`](docs/terminos.md)

> [!IMPORTANT]
> No oficial y no constituye opinión legal. La versión oficial es la publicada en la Gaceta Oficial
> de la Ciudad de México.

## Qué contiene

<!-- stats:start -->
| | |
| --- | --- |
| Días con Gaceta | **492** (del 02-01-2025 al 14-12-2026) |
| PDF listados | **1,469**: 492 ordinarias, 81 Bis, 2 Ter, 56 tomos y 838 anexos |
| Documentos en el índice | **9,637** de **307** dependencias y órganos |
| Secciones con más documentos | Alcaldías 2,368 · Poder Ejecutivo 2,048 · Edictos 2,044 · Licitaciones y fallos 1,322 |
| Emisor más activo | Jefatura de Gobierno, 421 documentos (sin contar edictos) |
| Mes con más documentos | enero de 2026, 742 en 31 ejemplares |
| Tamaño | 5.8 MB de JSON en `data/`; el índice de búsqueda de 2026 pesa 0.23 MB comprimido |

Carga inicial hecha el 14-12-2026 con `gaceta-cdmx backfill` desde el 01-01-2025 (2,863
peticiones y 631 PDF leídos en 48 minutos). 5 documentos quedaron sin página y 3 PDF sin índice
legible (son escaneos sin texto).
<!-- stats:end -->

Los distintivos de arriba leen `data/meta.json`, así que se actualizan solos conforme el robot
agrega días.

## Usa los datos

Cada día con Gaceta es un archivo, `data/AAAA/MM/AAAA-MM-DD.json`, con los ejemplares del día
(`issues`: ordinaria, Bis, tomos y anexos, cada uno con su PDF) y las entradas de sus índices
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

Cada ejemplar trae `number` (el número impreso en el PDF, por ejemplo `2005` o `2005 Bis`),
`catalog_number` (el que muestra el buscador), `label`, `kind` (`ordinaria`, `bis`, `tomo`,
`extraordinaria`, `anexo`), `pages`, `has_index`, `entries` y `pdf_url`. Cada entrada trae `id`,
`issue` (posición del ejemplar), `order`, `section`, `agency` (dependencia u órgano), `title`,
`page` y `url` (el PDF oficial abierto en esa página). El [JSON Schema](schema/day.schema.json)
documenta cada campo y las pruebas validan todos los archivos contra él en cada actualización.

Los archivos no llevan marcas de tiempo y se escriben en orden determinista, así que sólo hay
commit cuando la Gaceta realmente cambió. Los días sin Gaceta no tienen archivo.

## Cómo funciona

```mermaid
flowchart LR
    A["cron 00:30 y 13:30<br/>Ciudad de México"] --> B["GitHub Actions<br/>gaceta-cdmx update"]
    B -- "buscador ZK, por fecha<br/>últimos 4 días, 1 s entre llamadas" --> C[("BusquedaGaceta<br/>Consejería Jurídica")]
    C -- "liga de cada PDF" --> D["descargar sólo PDF nuevos<br/>(sin anexos)"]
    D --> E["leer el Í N D I C E<br/>sección, dependencia,<br/>título, página"]
    E --> F["data/AAAA/MM/*.json<br/>sólo si cambió"]
    F --> G["pytest<br/>JSON Schema + integridad"]
    G --> H["commit como<br/>github-actions[bot]"]
    H --> I["docs/data<br/>índices de búsqueda"]
    I --> J["GitHub Pages"]
```

| Horario (cron, UTC) | Ciudad de México (UTC-6) | Para qué |
| --- | --- | --- |
| `30 6 * * *` | 00:30 | la Consejería suele subir la Gaceta la noche anterior a su fecha |
| `30 19 * * *` | 13:30 | ejemplares Bis y anexos agregados durante el día |

Cada corrida vuelve a revisar los últimos 4 días. Los PDF ya leídos se reutilizan, así que sólo se
descargan los nuevos. También se puede lanzar a mano desde la pestaña Actions (`workflow_dispatch`).

El buscador oficial está hecho con el framework ZK: no tiene API, la página se dibuja con
JavaScript y cada clic es una petición AJAX. El cliente ([`busqueda.py`](src/gaceta_cdmx/busqueda.py))
hace lo mismo que el navegador: abre la página, elige la fecha, da clic en buscar, pasa las páginas
del resultado y da clic en el botón PDF de cada renglón para obtener su liga. Una petición a la
vez, al menos un segundo entre peticiones, reintentos con espera exponencial y un `User-Agent`
descriptivo.

## Hallazgos de la fuente

- **El índice sólo está en el PDF.** Para 2025 y 2026 el campo "índice" del buscador dice
  únicamente "Gaceta Oficial" o "Gaceta ordinaria", así que el índice se lee de la primera página
  del PDF ([`indice.py`](src/gaceta_cdmx/indice.py)).
- **El número del buscador no siempre coincide con el impreso.** El 27 de febrero de 2026 y desde el
  8 de diciembre de 2026 el buscador muestra un número más que el PDF (por ejemplo, 2009 para la
  Gaceta No. 2008 del 11 de diciembre); entre el 7 y el 8 de diciembre se saltó el 2005. Se guardan los dos: `number` es el impreso y `catalog_number` el del buscador.
- **Un mismo anexo puede aparecer en dos Gacetas** y un mismo PDF dos veces en un día; los
  duplicados del mismo día se descartan.
- **Certificado incompleto.** El servidor manda un intermedio equivocado. El cliente no desactiva
  la verificación: completa la cadena con los intermedios públicos de Let's Encrypt
  ([`net.py`](src/gaceta_cdmx/net.py)).

## El sitio

HTML, CSS y JavaScript simples en [`docs/`](docs), sin paso de compilación ni scripts de terceros.
Carga un índice compacto por año y busca en el navegador: ignora acentos y mayúsculas, busca por
prefijo (`notar`), acepta `"frases"` y alternativas `a | b`, y filtra por dependencia, sección y
rango de fechas. Cada resultado abre el PDF oficial en su página. Las gráficas muestran
documentos por mes (clic en un mes para buscarlo) y las dependencias más activas (clic para
filtrar). En español e inglés, con URLs para compartir, y revisado en celular a 320 y 375 px.

## Córrelo tú

```bash
uv sync
uv run gaceta-cdmx backfill --start 2025-01-01   # se puede reanudar con --skip-existing
uv run gaceta-cdmx update --days 4               # lo que corre el flujo programado
uv run gaceta-cdmx build-site                    # regenera docs/data a partir de data/
uv run pytest                                    # pruebas + validación del dataset
python -m http.server 8000 --directory docs      # abre http://localhost:8000
```

## Estructura

```text
src/gaceta_cdmx/
  net.py         TLS con verificación: completa la cadena del certificado de la Consejería
  busqueda.py    cliente del buscador ZK: fecha, páginas, liga de cada PDF
  indice.py      lee el Í N D I C E impreso en el PDF (secciones, dependencias, páginas)
  normalize.py   de los renglones del buscador y los índices al registro diario estable
  store.py       un archivo por día, un renglón por ejemplar y por entrada
  site.py        índices de búsqueda y estadísticas para docs/data
  cli.py         update, backfill, build-site, stats
  certs/         intermedios públicos de Let's Encrypt
schema/          JSON Schema de un archivo diario
data/            el dataset (un JSON por día) y meta.json
docs/            el sitio de GitHub Pages, sus índices y las notas terminos.md y fase-2.md
tests/           pruebas: cliente, índice, normalización, guardado, sitio, validación del dataset
scripts/         banner.py (la gráfica del banner se dibuja con los datos) y demo.py (el GIF de arriba)
```

## Fase 2: leyes locales

Las leyes locales en Markdown versionado (Código Civil para el Distrito Federal, Ley del Notariado
para la Ciudad de México, Ley Registral para la Ciudad de México y Ley de Cultura Cívica de la
Ciudad de México) irán en un repositorio aparte, `leyes-cdmx`, con el formato de
[leyes-mx](https://github.com/BEG-lag/leyes-mx). La razón, en corto: en `leyes-mx` el historial de
git es el producto (cada reforma, un commit) y aquí el robot hace hasta dos commits de datos al
día. Detalle en [`docs/fase-2.md`](docs/fase-2.md).

## Limitaciones

- **Sólo el índice.** Sección, dependencia, título, página y liga, no el texto de los documentos.
- **Los anexos no se leen.** Se listan con su liga, pero no se descargan: son tablas, manuales o
  padrones sin índice propio.
- **El índice se lee de un PDF.** Si una Gaceta cambia de formato o su primera página no trae
  texto, `has_index` queda en `false` y el ejemplar se conserva sin entradas. Los títulos largos se
  unen línea por línea; puede haber cortes raros de guiones.
- **Escaneos.** Unos pocos PDF son imágenes sin texto (por ejemplo, los tomos del 16-02-2026); se
  listan con su liga y `has_index: false`, sin OCR.
- **La cobertura empieza el 01-01-2025.** Los años anteriores se pueden cargar con el mismo
  comando, pero el formato del índice era otro y no se ha probado.
- **Cambios en la fuente.** El buscador no está documentado; si cambia, la corrida programada falla
  de forma visible en vez de guardar datos malos. GitHub puede retrasar unos minutos las corridas
  programadas y pausarlas en repositorios inactivos.

## Aviso

No oficial y no constituye opinión legal. La versión oficial es la publicada en la Gaceta Oficial
de la Ciudad de México. Este proyecto no está afiliado al Gobierno de la Ciudad de México ni a la
Consejería Jurídica y de Servicios Legales. Los datos pueden tener errores u omisiones; verifica
contra la publicación oficial.

## Autor

Hecho por **Benjamín Esponda García**, abogado corporativo mexicano que construye con IA. Más en
[pivotek.mx](https://pivotek.mx) y en el [portafolio](https://github.com/BEG-lag/portafolio-ia).

Código bajo la [licencia MIT](LICENSE). Datos de la Gaceta Oficial de la Ciudad de México,
Consejería Jurídica y de Servicios Legales, Gobierno de la Ciudad de México, bajo la Licencia de
Gobierno Abierto de la Ciudad de México; lo que agrega el proyecto, en CC0
([DATA-LICENSE.md](DATA-LICENSE.md)).
