"""The static site must only reference files that exist (no build step to catch it)."""

import json
import re
from pathlib import Path

import pytest

from gaceta_cdmx.site import COLUMNS

DOCS = Path(__file__).resolve().parents[1] / "docs"
SUMMARY = DOCS / "data" / "summary.json"
EM_DASH = chr(0x2014)  # BEG's style rule: never use it


def test_local_references_in_index_html_exist() -> None:
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    refs = re.findall(r'(?:href|src)="([^"#:]+)"', html)
    local = [r for r in refs if not r.startswith(("//", "./")) and r != "./"]
    assert local, "expected local references such as styles.css and app.js"
    for ref in local:
        assert (DOCS / ref).exists(), f"index.html references missing file {ref}"


@pytest.mark.skipif(not SUMMARY.exists(), reason="site data not built yet")
def test_site_data_files_exist_for_every_year() -> None:
    summary = json.loads(SUMMARY.read_text(encoding="utf-8"))
    total = 0
    for year in summary["years"]:
        index = json.loads((DOCS / "data" / f"index-{year}.json").read_text(encoding="utf-8"))
        assert index["columns"] == COLUMNS
        assert all(row[1].startswith(year) for row in index["entries"])
        total += len(index["entries"])
    assert total == summary["entries"]


def test_site_has_disclaimers_and_no_external_scripts() -> None:
    html = (DOCS / "index.html").read_text(encoding="utf-8")
    assert "no constituye opinión legal" in html
    assert "la versión oficial es la publicada en la Gaceta Oficial de la Ciudad de México" in html
    assert not re.search(r'<script[^>]+src="https?://', html)


def test_no_em_dashes_anywhere() -> None:
    root = DOCS.parent
    skip = {".venv", ".git", "data", ".pytest_cache", ".ruff_cache"}
    suffixes = {".md", ".py", ".html", ".js", ".css", ".yml", ".toml", ".svg"}
    for path in root.rglob("*"):
        if path.suffix in suffixes and not skip & set(path.relative_to(root).parts):
            assert EM_DASH not in path.read_text(encoding="utf-8"), path
