import json
from datetime import date

from gaceta_cdmx.store import day_path, dumps_day, iter_day_files, write_day

DAY = date(2026, 12, 8)


def test_day_path_layout(tmp_path) -> None:
    assert day_path(DAY, tmp_path) == tmp_path / "2026" / "12" / "2026-12-08.json"


def test_dumps_day_round_trips_with_one_row_per_line(record) -> None:
    text = dumps_day(record)
    assert json.loads(text) == record
    assert len([line for line in text.splitlines() if line.startswith('    {"id"')]) == 14
    assert len([line for line in text.splitlines() if line.startswith('    {"number"')]) == 3


def test_write_day_reports_changes(record, tmp_path) -> None:
    assert write_day(record, tmp_path) == "created"
    assert write_day(record, tmp_path) == "unchanged"
    record["entries"][0]["title"] += " (nota aclaratoria)"
    assert write_day(record, tmp_path) == "updated"
    assert [p.name for p in iter_day_files(tmp_path)] == ["2026-12-08.json"]


def test_empty_answer_never_deletes_a_stored_day(record, tmp_path) -> None:
    write_day(record, tmp_path)
    empty = {**record, "issues": [], "entries": [], "total_issues": 0, "total_entries": 0}
    assert write_day(empty, tmp_path) == "empty"
    assert day_path(DAY, tmp_path).exists()
