from __future__ import annotations

import json
from pathlib import Path

import pytest

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parents[1]


def fixture_text(name: str) -> str:
    return (FIXTURES / name).read_text(encoding="utf-8")


@pytest.fixture
def page() -> str:
    """The search app as served (ZK desktop), session ids replaced."""
    return fixture_text("busqueda.zul.html")


@pytest.fixture
def day_answer() -> str:
    """AU answer to a search for 15-06-2026: the Gaceta and its Tomo I."""
    return fixture_text("au_fecha_15-06-2026.txt")


@pytest.fixture
def pdf_answer() -> str:
    """AU answer to a click on a PDF button: a redirect to the file."""
    return fixture_text("au_pdf.txt")


@pytest.fixture
def index_pages() -> list[str]:
    """Text of the two index pages of the Gaceta of 08-12-2026 (No. 2005, 48 pages)."""
    return fixture_text("indice_08-12-2026.txt").split("\f")


@pytest.fixture
def bis_pdf() -> bytes:
    """First two pages of the Gaceta No. 2005 Bis (08-12-2026)."""
    return (FIXTURES / "gaceta_2005_bis.pdf").read_bytes()


@pytest.fixture
def schema() -> dict:
    return json.loads((ROOT / "schema" / "day.schema.json").read_text(encoding="utf-8"))


MAIN_PDF = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/49409d8ca312788ff26addc17c68f37e.pdf"
BIS_PDF = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/735b05baeff5abc1ca53bcd2aad0c432.pdf"
ANEXO_PDF = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/c28d9667ee9fcaaf2753c30d6ee545d0.pdf"


@pytest.fixture
def day_parts(index_pages, bis_pdf):
    """Catalog rows of 08-12-2026 (plus an annex) with their parsed indexes."""
    from gaceta_cdmx.busqueda import Row
    from gaceta_cdmx.indice import Index, parse_header, parse_lines, read_index

    number, when = parse_header(index_pages[0])
    lines = [line for text in index_pages for line in text.splitlines()]
    main = Index(number, when, 48, True, parse_lines(lines, 48))
    return [
        (Row("Gaceta ordinaria", "2026-12-08", "2006", MAIN_PDF), main),
        (Row("Gaceta Oficial Bis", "2026-12-08", "2006", BIS_PDF), read_index(bis_pdf)),
        (Row("Anexo I", "2026-12-08", "2006", ANEXO_PDF), None),
    ]


@pytest.fixture
def record(day_parts) -> dict:
    from gaceta_cdmx.normalize import build_day

    return build_day("2026-12-08", day_parts)
