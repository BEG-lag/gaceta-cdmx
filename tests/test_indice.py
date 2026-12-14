from gaceta_cdmx.indice import mend, parse_header, parse_lines, read_index, spaced_caps

B = "\uf0a8"  # the bullet glyph the Gaceta index uses (private use area)


def entries_of(pages: list[str]):
    return parse_lines([line for text in pages for line in text.splitlines()], pages=48)


def test_spaced_capitals_become_section_names() -> None:
    assert spaced_caps(" P O D E R   E J E C U T I V O  ") == "PODER EJECUTIVO"
    assert spaced_caps(
        "C O N V O C A T O R I A S   D E   L I C I T A C I Ó N   Y   F A L L O S"
    ) == ("CONVOCATORIAS DE LICITACIÓN Y FALLOS")
    assert spaced_caps("Alcaldía Iztapalapa") is None
    assert spaced_caps("TRIBUNAL DE JUSTICIA ADMINISTRATIVA") is None


def test_header_number_and_date() -> None:
    text = "VIGÉSIMA PRIMERA ÉPOCA 8 DE DICIEMBRE DE 2026 No. 2005 Bis \n"
    assert parse_header(text) == ("2005 Bis", "2026-12-08")
    assert parse_header("VIGÉSIMA PRIMERA ÉPOCA 10 DE SEPTIEMBRE DE 2025 No. 1692") == (
        "1692",
        "2025-09-10",
    )
    assert parse_header("sin encabezado") == (None, None)


def test_index_over_two_pages(index_pages) -> None:
    entries = entries_of(index_pages)
    assert len(entries) == 13
    first = entries[0]
    assert first.section == "PODER EJECUTIVO"
    assert first.agency == "Jefatura de Gobierno de la Ciudad de México"
    assert first.title == "Reglamento de la Ley del Sistema de Cuidados de la Ciudad de México"
    assert first.page == 3
    pages = [e.page for e in entries]
    assert pages == sorted(pages)
    assert {e.section for e in entries} >= {"ALCALDÍAS", "EDICTOS", "SECCIÓN DE AVISOS"}


def test_wrapped_titles_are_joined_and_pages_removed(index_pages) -> None:
    entries = entries_of(index_pages)
    contreras = [e for e in entries if e.agency == "Alcaldía La Magdalena Contreras"]
    assert len(contreras) == 4
    assert all("  " not in e.title and not e.title[-1].isdigit() for e in contreras)
    edicto = next(e for e in entries if e.section == "EDICTOS")
    assert edicto.agency is None
    assert edicto.title.startswith("Juicio de extinción de dominio.- Expediente número 27/2026-III")


def test_a_year_at_the_end_of_a_line_is_not_a_page() -> None:
    lines = [
        " P O D E R   E J E C U T I V O ",
        " Secretaría de Finanzas ",
        f"{B}  Acuerdo por el que se dan a conocer los lineamientos para el ejercicio fiscal 2026",
        "y sus anexos 12",
    ]
    (entry,) = parse_lines(lines, pages=40)
    assert entry.title.endswith("ejercicio fiscal 2026 y sus anexos")
    assert entry.page == 12


def test_read_index_from_a_pdf(bis_pdf) -> None:
    index = read_index(bis_pdf)
    assert index.found
    assert index.header_number == "2005 Bis"
    assert index.header_date == "2026-12-08"
    assert index.pages == 2
    (entry,) = index.entries
    assert entry.agency == "Jefatura de Gobierno de la Ciudad de México"
    assert entry.title.startswith("Acuerdo por el que se designa a la Agencia Digital")
    assert entry.page == 2


def test_page_numbers_extracted_before_their_entries() -> None:
    # Text order of the index of No. 1519 Bis (03-01-2025): pages first, entries after.
    lines = [
        "Ó R G A N O S   D E S C O N C E N T R A D O S ",
        "Subsistema de Educación Comunitaria “Pilares” ",
        "3 ",
        "53 ",
        "67 ",
        f"{B} Aviso mediante el cual se dan a conocer las Reglas del programa social “Ponte",
        "pila 2025”",
        f"{B} Aviso por el que se da a conocer la Convocatoria del programa “Ponte pila 2025”",
        f"{B} Aviso por el cual se dan a conocer las Reglas de Operación del programa “Talleres”",
        f"{B} Aviso mediante el cual se da a conocer la Convocatoria del programa “Talleres” 108 ",
        "A L C A L D Í A S ",
        "Alcaldía en Gustavo A. Madero ",
        f"{B} Aviso 126 ",
    ]
    entries = parse_lines(lines, pages=128)
    assert [e.page for e in entries] == [3, 53, 67, 108, 126]
    assert entries[0].agency == "Subsistema de Educación Comunitaria “Pilares”"
    assert entries[0].title.endswith("“Ponte pila 2025”")


def test_mend_rejoins_words_split_by_layout_extraction() -> None:
    plain = "se expropia el inmueble identificado registralmente como Distrito Federal, actualmente"
    layout = (
        "se expropia el inmueble identificado regist ralmente como Distrito Federal , actualmente"
    )
    assert mend(layout, plain) == plain
