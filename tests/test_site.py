from gaceta_cdmx.site import COLUMNS, Names, build_site, build_summary, build_year_index, fold
from gaceta_cdmx.store import write_day


def test_fold() -> None:
    assert fold("ALCALDÍAS  Tláhuac") == "alcaldias tlahuac"


def test_spellings_that_differ_in_case_or_accents_are_grouped(record) -> None:
    other = {**record, "entries": [dict(e) for e in record["entries"]]}
    for entry in other["entries"]:
        if entry["agency"] == "Jefatura de Gobierno de la Ciudad de México":
            entry["agency"] = "JEFATURA DE GOBIERNO DE LA CIUDAD DE MEXICO"
            break
    names = Names([record, other])
    assert names("JEFATURA DE GOBIERNO DE LA CIUDAD DE MEXICO") == (
        "Jefatura de Gobierno de la Ciudad de México"
    )


def test_summary_counts(record) -> None:
    summary = build_summary([record])
    assert summary["entries"] == 14
    assert summary["pdfs"] == 3
    assert summary["kinds"] == {"ordinaria": 1, "bis": 1, "anexo": 1}
    assert summary["by_month"] == [{"month": "2026-12", "entries": 14, "issues": 2}]
    assert summary["last_number"] == "2005"
    top = summary["top_issuers"][0]
    assert top == {"name": "Alcaldía La Magdalena Contreras", "entries": 4}


def test_year_index_uses_lookup_tables(record) -> None:
    index = build_year_index("2026", [record])
    assert index["columns"] == COLUMNS
    assert len(index["entries"]) == 14
    entry_id, when, number, section, issuer, page, title, pdf = index["entries"][0]
    assert (entry_id, when, number, page) == ("49409d8ca3-001", "2026-12-08", "2005", 3)
    assert index["sections"][section] == "PODER EJECUTIVO"
    assert index["issuers"][issuer] == "Jefatura de Gobierno de la Ciudad de México"
    assert index["pdfs"][pdf] == "49409d8ca312788ff26addc17c68f37e"
    assert title.startswith("Reglamento de la Ley del Sistema de Cuidados")
    assert build_year_index("2025", [record])["entries"] == []


def test_build_site_is_idempotent(record, tmp_path) -> None:
    data, out = tmp_path / "data", tmp_path / "out"
    write_day(record, data)
    first = {p.name: p.read_text() for p in build_site(data, out)}
    second = {p.name: p.read_text() for p in build_site(data, out)}
    assert first == second
    assert set(first) == {"summary.json", "index-2026.json"}
