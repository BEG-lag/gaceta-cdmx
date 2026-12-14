"""Build the static indexes the GitHub Pages site loads (``docs/data``).

Everything here is derived from ``data/`` only, with no timestamps, so the
files change only when the dataset changes.

* ``summary.json``: totals, entries per month, top issuing bodies and sections.
* ``index-YYYY.json``: a compact search index per year, with lookup tables for
  issuers, sections and PDFs so each row stays short.
"""

from __future__ import annotations

import json
import unicodedata
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .normalize import KINDS, pdf_key
from .store import DATA_DIR, ROOT, load_days

DOCS_DATA = ROOT / "docs" / "data"
NO_ISSUER = "SIN DEPENDENCIA"
COLUMNS = ["id", "date", "number", "section", "issuer", "page", "title", "pdf"]


def fold(text: str) -> str:
    plain = unicodedata.normalize("NFD", text)
    plain = "".join(c for c in plain if not unicodedata.combining(c))
    return " ".join(plain.casefold().split())


def issuer(entry: dict[str, Any]) -> str:
    return entry.get("agency") or entry.get("section") or NO_ISSUER


class Names:
    """Group spellings that differ only in case or accents, and show the most common one."""

    def __init__(self, days: list[dict[str, Any]]) -> None:
        spellings: dict[str, Counter[str]] = defaultdict(Counter)
        for day in days:
            for entry in day["entries"]:
                name = issuer(entry)
                spellings[fold(name)][name] += 1
        self.display = {key: counts.most_common(1)[0][0] for key, counts in spellings.items()}

    def __call__(self, name: str) -> str:
        return self.display.get(fold(name), name)


def _dumps(data: Any) -> str:
    """Compact JSON, but with one row per line for ``entries`` so git can delta it."""
    if isinstance(data, dict) and isinstance(data.get("entries"), list):
        head = {k: v for k, v in data.items() if k != "entries"}
        rows = ",\n".join(
            json.dumps(r, ensure_ascii=False, separators=(",", ":")) for r in data["entries"]
        )
        prefix = json.dumps(head, ensure_ascii=False, separators=(",", ":"))[:-1]
        return f'{prefix},"entries":[\n{rows}\n]}}\n'
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")) + "\n"


def _write(path: Path, data: Any) -> bool:
    text = _dumps(data)
    if path.exists() and path.read_text(encoding="utf-8") == text:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return True


def build_summary(days: list[dict[str, Any]]) -> dict[str, Any]:
    names = Names(days)
    by_month: dict[str, Counter[str]] = defaultdict(Counter)
    issuers: Counter[str] = Counter()
    sections: Counter[str] = Counter()
    kinds: Counter[str] = Counter()
    for day in days:
        month = day["date"][:7]
        for issue in day["issues"]:
            kinds[issue["kind"]] += 1
            if issue["kind"] != "anexo":
                by_month[month]["issues"] += 1
        for entry in day["entries"]:
            by_month[month]["entries"] += 1
            issuers[names(issuer(entry))] += 1
            sections[entry.get("section") or NO_ISSUER] += 1
    entries = sum(d["total_entries"] for d in days)
    return {
        "first_publication": days[0]["date"] if days else None,
        "last_publication": days[-1]["date"] if days else None,
        "last_number": days[-1]["issues"][0]["number"] if days else None,
        "days_with_publications": len(days),
        "pdfs": sum(d["total_issues"] for d in days),
        "entries": entries,
        "issuers_count": len(issuers),
        "kinds": {kind: kinds[kind] for kind in KINDS if kinds[kind]},
        "by_month": [
            {"month": month, "entries": counts["entries"], "issues": counts["issues"]}
            for month, counts in sorted(by_month.items())
        ],
        "top_issuers": [
            {"name": name, "entries": count}
            for name, count in issuers.most_common(16)
            if name != NO_ISSUER
        ][:15],
        "sections": [{"name": name, "entries": count} for name, count in sections.most_common()],
        "years": sorted({d["date"][:4] for d in days}),
    }


def build_year_index(year: str, days: list[dict[str, Any]]) -> dict[str, Any]:
    names = Names(days)
    tables: dict[str, list[str]] = {"issuers": [], "sections": [], "pdfs": []}
    positions: dict[str, dict[str, int]] = {key: {} for key in tables}

    def code(table: str, value: str) -> int:
        if value not in positions[table]:
            positions[table][value] = len(tables[table])
            tables[table].append(value)
        return positions[table][value]

    rows: list[list[Any]] = []
    for day in days:
        if not day["date"].startswith(year):
            continue
        for entry in day["entries"]:
            issue = day["issues"][entry["issue"]]
            rows.append(
                [
                    entry["id"],
                    day["date"],
                    issue["number"],
                    code("sections", entry.get("section") or NO_ISSUER),
                    code("issuers", names(issuer(entry))),
                    entry["page"],
                    entry["title"],
                    code("pdfs", pdf_key(issue["pdf_url"])),
                ]
            )
    return {"year": year, "columns": COLUMNS, **tables, "entries": rows}


def build_site(data_dir: Path = DATA_DIR, out_dir: Path = DOCS_DATA) -> list[Path]:
    days = load_days(data_dir)
    summary = build_summary(days)
    written: list[Path] = []
    target = out_dir / "summary.json"
    _write(target, summary)
    written.append(target)
    for year in summary["years"]:
        target = out_dir / f"index-{year}.json"
        _write(target, build_year_index(year, days))
        written.append(target)
    return written
