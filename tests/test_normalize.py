import jsonschema

from gaceta_cdmx.busqueda import Row
from gaceta_cdmx.normalize import (
    build_day,
    index_from_record,
    kind_of,
    reusable,
    should_read,
)


def test_kinds() -> None:
    assert kind_of("Gaceta ordinaria") == "ordinaria"
    assert kind_of("Gaceta Oficial Bis") == "bis"
    assert kind_of("Gaceta Oficial", "1518 Bis") == "bis"
    assert kind_of("GACETA TOMO I 1880") == "tomo"
    assert kind_of("Anexo IV") == "anexo"
    assert not should_read(Row("Anexo I", "2026-12-08", "2006", "x"))


def test_day_totals_and_printed_numbers(record) -> None:
    assert record["total_issues"] == 3
    assert record["total_entries"] == len(record["entries"]) == 14
    main, bis, anexo = record["issues"]
    assert (main["number"], main["catalog_number"], main["kind"]) == ("2005", "2006", "ordinaria")
    assert (bis["number"], bis["kind"], bis["entries"]) == ("2005 Bis", "bis", 1)
    # The annex is not read; it takes the printed number of its main issue.
    assert (anexo["number"], anexo["pages"], anexo["has_index"]) == ("2005", None, False)


def test_entry_fields(record) -> None:
    first = record["entries"][0]
    assert first["id"] == "49409d8ca3-001"
    assert first["issue"] == 0
    assert first["page"] == 3
    assert first["url"].endswith("49409d8ca312788ff26addc17c68f37e.pdf#page=3")
    closing = record["entries"][12]
    assert closing["title"] == "Aviso"
    assert closing["section"] is None
    assert closing["agency"] is None
    assert record["entries"][13]["issue"] == 1


def test_record_matches_the_schema(record, schema) -> None:
    jsonschema.validate(record, schema, format_checker=jsonschema.FormatChecker())


def test_stored_issues_rebuild_the_same_record(record, day_parts) -> None:
    known = reusable(record)
    parts = []
    for row, _ in day_parts:
        issue, entries = known[row.pdf_url]
        index = index_from_record(issue, entries) if issue["pages"] is not None else None
        parts.append((row, index))
    assert build_day("2026-12-08", parts) == record


def test_build_day_is_deterministic(day_parts) -> None:
    assert build_day("2026-12-08", day_parts) == build_day("2026-12-08", day_parts)


def test_sections_are_matched_to_the_printed_list() -> None:
    from gaceta_cdmx.normalize import canonical_section

    assert canonical_section("POD ER EJ EC UTI VO") == "PODER EJECUTIVO"
    assert canonical_section("ALCALDIAS") == "ALCALDÍAS"
    assert canonical_section("CONVOCATORIAS DE LICITACIÓN Y FA LLOS") == (
        "CONVOCATORIAS DE LICITACIÓN Y FALLOS"
    )
    assert canonical_section("PROGRAMAS ANUALES") == "PROGRAMAS ANUALES"
    assert canonical_section(None) is None


def test_renormalize_is_offline_and_idempotent(record, tmp_path) -> None:
    from gaceta_cdmx.cli import renormalize
    from gaceta_cdmx.store import write_day

    write_day(record, tmp_path)
    assert renormalize(tmp_path)["unchanged"] == 1
