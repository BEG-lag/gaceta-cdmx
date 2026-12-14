"""Build the dataset's day record from the catalog rows and the parsed PDF indexes.

The record is deliberately stable: no fetch timestamps and a deterministic
order, so re-running the archiver only produces a git diff when the Gaceta
really changed.
"""

from __future__ import annotations

import difflib
import hashlib
import re
import unicodedata
from collections.abc import Iterable, Mapping
from typing import Any

from .busqueda import APP_URL, Row
from .indice import Index

SCHEMA_VERSION = 1
KINDS = ("ordinaria", "bis", "ter", "tomo", "extraordinaria", "anexo")


# Section headings as the Gaceta prints them. Text extraction of letter-spaced
# capitals loses or adds spaces ("POD ER EJ EC UTI VO") and accents vary
# ("ALCALDIAS"), so headings are matched to this list ignoring both.
SECTIONS = (
    "PODER EJECUTIVO",
    "PODER LEGISLATIVO",
    "PODER JUDICIAL",
    "ALCALDÍAS",
    "ORGANISMOS AUTÓNOMOS",
    "ORGANISMOS DESCENTRALIZADOS",
    "ÓRGANOS DESCONCENTRADOS",
    "ÓRGANOS DESCENTRALIZADOS",
    "FIDEICOMISOS",
    "EMPRESAS DE PARTICIPACIÓN ESTATAL",
    "TRIBUNAL DE JUSTICIA ADMINISTRATIVA",
    "ENTIDADES FEDERATIVAS",
    "AUTORIDADES FEDERALES",
    "CONVOCATORIAS DE LICITACIÓN Y FALLOS",
    "SECCIÓN DE AVISOS",
    "EDICTOS",
)


def _letters(text: str) -> str:
    plain = unicodedata.normalize("NFD", text)
    return "".join(c for c in plain if c.isalnum() and not unicodedata.combining(c)).upper()


_SECTION_KEYS = {_letters(name): name for name in SECTIONS}


def canonical_section(name: str | None) -> str | None:
    """Map a heading read from the PDF to the fixed list; unknown headings are kept."""
    if not name:
        return name
    key = _letters(name)
    if key in _SECTION_KEYS:
        return _SECTION_KEYS[key]
    close = difflib.get_close_matches(key, list(_SECTION_KEYS), n=1, cutoff=0.9)
    return _SECTION_KEYS[close[0]] if close else name


def kind_of(label: str, header_number: str | None = None) -> str:
    text = label.lower()
    if "anexo" in text:
        return "anexo"
    if "extraordinari" in text:
        return "extraordinaria"
    if "tomo" in text:
        return "tomo"
    printed = (header_number or "").lower()
    if re.search(r"\bter\b", text) or "ter" in printed:
        return "ter"
    if "bis" in text or "bis" in printed:
        return "bis"
    return "ordinaria"


def pdf_key(url: str) -> str:
    """The PDF file name without extension (an opaque hash chosen by the Consejería)."""
    return url.rsplit("/", 1)[-1].removesuffix(".pdf")


def entry_id(url: str, order: int) -> str:
    """First 10 characters of the PDF's hash name, or of a SHA-1 of its name when it is
    not a hash (a few are named like ``gacetaumh1101.pdf``), plus the order."""
    key = pdf_key(url)
    if not re.fullmatch(r"[0-9a-f]{32}", key):
        key = hashlib.sha1(key.encode()).hexdigest()
    return f"{key[:10]}-{order:03d}"


def should_read(row: Row) -> bool:
    """Annexes are skipped: they are attachments (tables, manuals) without an index."""
    return kind_of(row.label) != "anexo"


def _number(row: Row, index: Index | None) -> str:
    if index and index.header_number:
        return index.header_number
    return re.sub(r"\s+", " ", row.number).strip()


def build_issue(row: Row, index: Index | None) -> dict[str, Any]:
    return {
        "number": _number(row, index),
        "catalog_number": row.number,
        "label": row.label,
        "kind": kind_of(row.label, index.header_number if index else None),
        "pages": index.pages if index else None,
        "has_index": bool(index and index.found),
        "entries": len(index.entries) if index else 0,
        "pdf_url": row.pdf_url,
    }


def build_entries(
    issue: dict[str, Any], position: int, index: Index | None
) -> list[dict[str, Any]]:
    if not index:
        return []
    entries = []
    last = len(index.entries)
    for order, entry in enumerate(index.entries, start=1):
        section, agency = canonical_section(entry.section), entry.agency
        if order == last and entry.title == "Aviso" and order > 1:
            # The closing "Aviso" is the Gaceta's own notice to readers, not part of the
            # section printed above it.
            section, agency = None, None
        url = issue["pdf_url"] + (f"#page={entry.page}" if entry.page else "")
        entries.append(
            {
                "id": entry_id(issue["pdf_url"], order),
                "issue": position,
                "order": order,
                "section": section,
                "agency": agency,
                "title": entry.title,
                "page": entry.page,
                "url": url,
            }
        )
    return entries


def build_day(day: str, parts: Iterable[tuple[Row, Index | None]]) -> dict[str, Any]:
    """Record for one date. ``parts`` is every catalog row with its parsed index (or None)."""
    issues: list[dict[str, Any]] = []
    entries: list[dict[str, Any]] = []
    for position, (row, index) in enumerate(parts):
        issue = build_issue(row, index)
        issues.append(issue)
        entries.extend(build_entries(issue, position, index))
    # Annexes are not read, so they carry the catalog number. The catalog has been off by
    # one at times (Dec 2026), so give them the printed number of their main issue.
    printed = {}
    for issue in issues:
        if issue["kind"] != "anexo" and issue["has_index"]:
            printed.setdefault(
                issue["catalog_number"], re.sub(r" (Bis|Ter).*", "", issue["number"])
            )
    for issue in issues:
        if issue["kind"] == "anexo" and issue["catalog_number"] in printed:
            issue["number"] = printed[issue["catalog_number"]]
    return {
        "schema_version": SCHEMA_VERSION,
        "date": day,
        "source": APP_URL,
        "total_issues": len(issues),
        "total_entries": len(entries),
        "issues": issues,
        "entries": entries,
    }


def reusable(previous: Mapping[str, Any] | None) -> dict[str, tuple[dict, list[dict]]]:
    """Issues already stored for a day, keyed by PDF URL, so their PDFs are not downloaded again."""
    if not previous:
        return {}
    found = {}
    for position, issue in enumerate(previous.get("issues", [])):
        mine = [e for e in previous.get("entries", []) if e["issue"] == position]
        found[issue["pdf_url"]] = (issue, mine)
    return found


def index_from_record(issue: Mapping[str, Any], entries: list[Mapping[str, Any]]) -> Index:
    """Rebuild a parsed index from what was stored (inverse of build_issue/build_entries)."""
    from .indice import Entry

    number = issue["number"] if issue["number"] != issue["catalog_number"] else None
    index = Index(header_number=number, pages=issue["pages"] or 0, found=issue["has_index"])
    for e in entries:
        section, agency = e["section"], e["agency"]
        index.entries.append(Entry(section, agency, e["title"], e["page"]))
    return index
