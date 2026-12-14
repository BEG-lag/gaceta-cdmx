"""Integrity checks over the committed dataset. They run in CI after every update."""

import json
from datetime import date

import jsonschema
import pytest

from gaceta_cdmx.site import build_summary
from gaceta_cdmx.store import DATA_DIR, iter_day_files, load_days, read_meta

FILES = list(iter_day_files(DATA_DIR))
pytestmark = pytest.mark.skipif(not FILES, reason="no data committed yet")


def test_every_day_file_matches_the_schema(schema) -> None:
    validator = jsonschema.Draft202012Validator(schema, format_checker=jsonschema.FormatChecker())
    for path in FILES:
        record = json.loads(path.read_text(encoding="utf-8"))
        errors = sorted(validator.iter_errors(record), key=lambda e: e.path)
        assert not errors, f"{path.name}: {errors[0].message}"


def test_file_names_match_their_dates_and_totals() -> None:
    for path in FILES:
        record = json.loads(path.read_text(encoding="utf-8"))
        day = date.fromisoformat(record["date"])
        assert path.name == f"{day.isoformat()}.json"
        assert path.parent.name == f"{day:%m}"
        assert path.parent.parent.name == f"{day:%Y}"
        assert record["total_issues"] == len(record["issues"])
        assert record["total_entries"] == len(record["entries"])
        for position, issue in enumerate(record["issues"]):
            mine = [e for e in record["entries"] if e["issue"] == position]
            assert issue["entries"] == len(mine), f"{path.name}: issue {position}"


def test_ids_and_pdfs_are_unique_across_the_dataset() -> None:
    ids: dict[str, str] = {}
    pdfs: dict[str, str] = {}
    for record in load_days():
        for entry in record["entries"]:
            assert entry["id"] not in ids, (
                f"{entry['id']} in {ids.get(entry['id'])} and {record['date']}"
            )
            ids[entry["id"]] = record["date"]
        urls = [issue["pdf_url"] for issue in record["issues"]]
        assert len(urls) == len(set(urls)), f"{record['date']}: a PDF is listed twice"
        for issue in record["issues"]:
            # The catalog has listed one annex under two issues (20 and 24 March 2025), so
            # only issues with an index must be unique across days.
            if issue["kind"] == "anexo":
                continue
            assert issue["pdf_url"] not in pdfs, f"{issue['pdf_url']} in {pdfs[issue['pdf_url']]}"
            pdfs[issue["pdf_url"]] = record["date"]


def test_pages_within_each_index_never_go_back() -> None:
    for record in load_days():
        for position in range(len(record["issues"])):
            pages = [e["page"] for e in record["entries"] if e["issue"] == position and e["page"]]
            assert pages == sorted(pages), f"{record['date']} issue {position}"


def test_meta_and_site_summary_agree_with_the_files() -> None:
    days = load_days()
    meta = read_meta()
    assert meta["days_with_publications"] == len(days)
    assert meta["entries"] == sum(d["total_entries"] for d in days)
    published = json.loads((DATA_DIR.parent / "docs" / "data" / "summary.json").read_text())
    assert published == build_summary(days)
