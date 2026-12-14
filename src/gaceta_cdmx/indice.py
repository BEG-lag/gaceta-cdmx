"""Read the table of contents (Í N D I C E) printed on the first pages of a Gaceta PDF.

The index is set in a fixed style that survives text extraction well::

     P O D E R   E J E C U T I V O                  <- section, letter-spaced capitals
     Secretaría de la Contraloría General ...       <- issuing body (dependencia)
    \\uf0a8  Acuerdo por el que se dispone ...      <- entry, starts with a bullet glyph
    Comité de Administración de Riesgos ... 4       <- continuation, ends with its page

An entry ends when a line ends with a page number that is plausible (not
smaller than the previous entry's page and not beyond the end of the PDF), so a
year that happens to end a wrapped line is not mistaken for a page. The index
continues on the next page while the current one says "Continúa en la Pág.".
"""

from __future__ import annotations

import io
import re
import unicodedata
from dataclasses import dataclass, field
from typing import Any

from pypdf import PdfReader

BULLETS = "▪■•➢●►➔"
MAX_INDEX_PAGES = 6

_MONTHS = {
    "ENERO": 1, "FEBRERO": 2, "MARZO": 3, "ABRIL": 4, "MAYO": 5, "JUNIO": 6, "JULIO": 7,
    "AGOSTO": 8, "SEPTIEMBRE": 9, "SETIEMBRE": 9, "OCTUBRE": 10, "NOVIEMBRE": 11, "DICIEMBRE": 12,
}  # fmt: skip
_HEADER = re.compile(
    r"(?P<day>\d{1,2})\s+DE\s+(?P<month>[A-ZÁÉÍÓÚ]+)\s+DE\s+(?P<year>\d{4})"
    r"\s+No\.\s*(?P<number>\d+(?:\s*(?:BIS|TER)\b(?:\s*[A-Z]\b)?)?)"
)
_BODY = re.compile(
    r"(?:Secretar[íi]a|Alcald[íi]a|Instituto|Consejer[íi]a|Fiscal[íi]a|Agencia|Sistema|Servicios?"
    r"|Tribunal|Comisi[óo]n|Junta|Procuradur[íi]a|Congreso|Universidad|Fideicomiso|Jefatura"
    r"|Órgano|Organismo|Mecanismo|Autoridad|Coordinaci[óo]n|Centro|Caja|Red|Metro|Escuela"
    r"|Heroico|Oficial[íi]a|Contralor[íi]a|Auditor[íi]a|Defensor[íi]a|Subsistema)\b"
    r"(?!.*\b(?:por el que|mediante|se da a conocer|se dan a conocer)\b)"
)
_PAGE_COLUMN = re.compile(r"^(?P<text>.*?)\s{6,}(?P<page>\d{1,4})\s*$")
_ENDS_WITH_PAGE = re.compile(r"^(?P<text>.*?)[\s.]+(?P<page>\d{1,4})$")
_SKIP = re.compile(
    r"^(?:\d+\s+)?GACETA OFICIAL DE LA CIUDAD DE M[ÉE]XICO"
    r"|GACETA OFICIAL DE LA CIUDAD DE M[ÉE]XICO\s+\d+$"
    r"|^Í?ndice$|^INDICE$|^ÍNDICE$|^Í\s+N\s+D\s+I\s+C\s+E$"
    r"|^Viene de la P[áa]g"
    r"|^Contin[úu]a en la P[áa]g"
    r"|^Este ejemplar se acompaña"
    r"|^Órgano de Difusión del Gobierno"
    r"|ÉPOCA\s"
)


@dataclass
class Entry:
    section: str | None
    agency: str | None
    title: str
    page: int | None


@dataclass
class Index:
    header_number: str | None = None
    header_date: str | None = None
    pages: int = 0
    found: bool = False
    entries: list[Entry] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "header_number": self.header_number,
            "header_date": self.header_date,
            "pages": self.pages,
            "found": self.found,
            "entries": [e.__dict__ for e in self.entries],
        }


def squash(text: str) -> str:
    return " ".join(text.split())


def spaced_caps(line: str) -> str | None:
    """'P O D E R   E J E C U T I V O' -> 'PODER EJECUTIVO'; None if the line is not like that.

    Words are separated by two or more spaces and letters by one. A stray pair of
    letters ('D E S C O N C E N T R AD O S') is tolerated.
    """
    words = re.split(r" {2,}", line.strip())
    tokens = [token for word in words for token in word.split(" ")]
    if not tokens or any(len(t) > 2 for t in tokens):
        return None
    if sum(len(t) == 1 for t in tokens) < 0.8 * len(tokens):
        return None
    joined = [w.replace(" ", "") for w in words]
    letters = "".join(joined)
    if len(letters) < 3 or letters.upper() != letters or not any(c.isalpha() for c in letters):
        return None
    if max(len(w) for w in joined) < 3:
        return None  # 'A B C' style noise: every word is a single letter
    return " ".join(joined)


def is_index_page(text: str) -> bool:
    head = unicodedata.normalize("NFC", text[:1500])
    return bool(
        re.search(r"Í\s*N\s*D\s*I\s*C\s*E|\bÍNDICE\b|\bINDICE\b|^\s*Índice\s*$", head, re.M)
    )


def parse_header(text: str) -> tuple[str | None, str | None]:
    match = _HEADER.search(unicodedata.normalize("NFC", text[:1500]).upper().replace("NO.", "No."))
    if not match:
        return None, None
    month = _MONTHS.get(match.group("month").replace("É", "E"))
    when = None
    if month:
        when = f"{int(match.group('year')):04d}-{month:02d}-{int(match.group('day')):02d}"
    number = squash(match.group("number")).replace("BIS", "Bis").replace("TER", "Ter")
    return number, when


def parse_lines(lines: list[str], pages: int, *, layout: bool = False) -> list[Entry]:
    """Entries of an index. ``layout`` lines keep the page column apart (wide gap)."""
    entries: list[Entry] = []
    section: str | None = None
    agency: str | None = None
    agency_open = False  # True right after an agency line, so a wrapped name can continue
    current: list[str] | None = None
    last_page = 0
    # Text extraction sometimes emits a block's page numbers before its entries
    # ("3", "53", "67", then three entries without numbers). Keep them in order and
    # give them to the entries that end without one.
    pending: list[int] = []

    def plausible(page: int) -> bool:
        return last_page <= page <= max(pages, 1)

    def close(text_parts: list[str], page: int | None) -> None:
        nonlocal last_page, agency
        title = squash(" ".join(text_parts)).strip(" .")
        if not title:
            return
        if page is None and pending and plausible(pending[0]):
            page = pending.pop(0)
        if page is None and len(title) < 150 and _BODY.match(title):
            agency = title  # a bullet printed by mistake before an issuing body
            return
        if page is not None:
            last_page = page
        entries.append(Entry(section, agency, title, page))

    for raw in lines:
        line = unicodedata.normalize("NFC", raw).rstrip()
        stripped = line.strip()
        if not stripped or _SKIP.search(stripped):
            continue
        if current is None and re.fullmatch(r"\d{1,4}", stripped):
            pending.append(int(stripped))
            continue
        gap = _PAGE_COLUMN.match(line) if layout else None
        alone = gap and current is not None and not gap.group("text").strip()
        if alone and plausible(int(gap.group("page"))):
            # A page number alone on its line closes the open entry.
            close(current, int(gap.group("page")))
            current = None
            continue
        bullet = stripped[0] in BULLETS
        caps = None if bullet else spaced_caps(stripped)
        if caps:
            if current is not None:
                close(current, None)
                current = None
            section, agency, agency_open = caps, None, False
            continue
        if bullet:
            if current is not None:
                close(current, None)
            current = [stripped.lstrip(BULLETS).strip()]
            agency_open = False
        elif current is not None:
            current.append(stripped)
        else:
            agency = squash(f"{agency} {stripped}") if agency_open and agency else squash(stripped)
            agency_open = True
            continue
        if layout:
            if gap and plausible(int(gap.group("page"))):
                current[-1] = gap.group("text").strip().lstrip(BULLETS).strip()
                if current[-1] == "":
                    current.pop()
                close(current, int(gap.group("page")))
                current = None
            continue
        match = _ENDS_WITH_PAGE.match(squash(" ".join(current)))
        if match and plausible(int(match.group("page"))):
            close([match.group("text")], int(match.group("page")))
            current = None
    if current is not None:
        close(current, None)
    return entries


def mend(text: str, reference: str) -> str:
    """Undo the word splits of layout extraction ('regist ralmente', 'Federal ,').

    Two neighbouring pieces are joined when the joined form occurs in the plain
    extraction of the same pages (``reference``, whitespace squashed) and the
    spaced form does not.
    """
    words = text.split()
    if not words:
        return text
    out = [words[0]]
    for word in words[1:]:
        if f"{out[-1]}{word}" in reference and f"{out[-1]} {word}" not in reference:
            out[-1] += word
        else:
            out.append(word)
    return " ".join(out)


def _score(entries: list[Entry]) -> tuple[int, int]:
    return (sum(e.page is not None for e in entries), -len(entries))


def read_index(pdf: bytes) -> Index:
    """Parse the index of a Gaceta PDF.

    The layout extraction keeps the page column apart, so it decides where entries
    end; titles are then mended against the plain extraction. If the plain reading
    finds more pages (an unusual PDF), it wins.
    """
    reader = PdfReader(io.BytesIO(pdf))
    index = Index(pages=len(reader.pages))
    if not reader.pages:
        return index
    first = reader.pages[0].extract_text() or ""
    index.header_number, index.header_date = parse_header(first)
    if not is_index_page(first):
        return index
    index.found = True
    plain: list[str] = []
    layout: list[str] = []
    for number in range(min(MAX_INDEX_PAGES, len(reader.pages))):
        page = reader.pages[number]
        text = first if number == 0 else (page.extract_text() or "")
        if number and not re.search(r"Viene de la P[áa]g|Índice|ÍNDICE", text[:600]):
            break
        plain.extend(text.splitlines())
        layout.extend((page.extract_text(extraction_mode="layout") or "").splitlines())
        if not re.search(r"Contin[úu]a en la P[áa]g", text):
            break
    from_plain = parse_lines(plain, index.pages)
    from_layout = parse_lines(layout, index.pages, layout=True)
    reference = unicodedata.normalize("NFC", squash(" ".join(plain)))
    for entry in from_layout:
        entry.title = mend(entry.title, reference)
        if entry.agency:
            entry.agency = mend(entry.agency, reference)
    index.entries = from_layout if _score(from_layout) >= _score(from_plain) else from_plain
    return index
