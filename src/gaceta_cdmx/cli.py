"""Command line entry point: ``gaceta-cdmx update | backfill | build-site | stats``."""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections import Counter
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from .busqueda import Busqueda, BusquedaError, Row
from .indice import Index, read_index
from .normalize import build_day, index_from_record, reusable, should_read
from .site import DOCS_DATA, build_site
from .store import DATA_DIR, day_path, load_days, read_meta, write_day, write_meta

MX_TZ = ZoneInfo("America/Mexico_City")
COVERAGE_FROM = date(2025, 1, 1)


def today_mx() -> date:
    return datetime.now(MX_TZ).date()


def _parse_day(text: str) -> date:
    if text in {"today", "hoy"}:
        return today_mx()
    return date.fromisoformat(text)


def _stored(day: date, data_dir: Path) -> dict | None:
    path = day_path(day, data_dir)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def fetch_day(
    client: Busqueda, day: date, data_dir: Path, counts: Counter[str], *, reread: bool = False
) -> dict:
    """Catalog rows for ``day`` plus their indexes, reusing PDFs already read."""
    known = {} if reread else reusable(_stored(day, data_dir))
    parts: list[tuple] = []
    for row in client.day(day):
        index: Index | None = None
        if row.pdf_url in known:
            issue, entries = known[row.pdf_url]
            index = index_from_record(issue, entries) if issue["pages"] is not None else None
            counts["reused"] += 1
        elif should_read(row):
            pdf = client.download(row.pdf_url)
            counts["pdfs"] += 1
            try:
                index = read_index(pdf)
            except Exception as exc:  # a damaged PDF must not stop the archive
                print(f"  ! {day}: cannot read {row.pdf_url}: {exc}", file=sys.stderr)
                counts["unreadable"] += 1
                index = Index()
        parts.append((row, index))
    return build_day(day.isoformat(), parts)


def archive(
    start: date,
    end: date,
    *,
    delay: float,
    skip_existing: bool = False,
    reread: bool = False,
    data_dir: Path = DATA_DIR,
    client: Busqueda | None = None,
) -> Counter[str]:
    """Fetch every day in ``[start, end]`` and store the ones with publications."""
    counts: Counter[str] = Counter()
    total = (end - start).days + 1
    began = time.monotonic()
    owned = client is None
    busqueda = client or Busqueda(delay=delay)
    try:
        for i in range(total):
            day = start + timedelta(days=i)
            if skip_existing and day_path(day, data_dir).exists():
                counts["skipped"] += 1
                continue
            try:
                record = fetch_day(busqueda, day, data_dir, counts, reread=reread)
            except (BusquedaError, ValueError) as exc:
                counts["failed"] += 1
                print(f"  ! {day}: {exc}", file=sys.stderr)
                continue
            status = write_day(record, data_dir)
            counts[status] += 1
            counts["entries"] += record["total_entries"]
            if status in {"created", "updated"}:
                print(
                    f"  {status:>8} {day} ({record['total_issues']} PDFs,"
                    f" {record['total_entries']} entries)",
                    flush=True,
                )
            if (i + 1) % 25 == 0:
                elapsed = time.monotonic() - began
                print(f"  ... {i + 1}/{total} days in {elapsed:.0f}s", flush=True)
    finally:
        if owned:
            busqueda.close()
    counts["requests"] = busqueda.requests
    return counts


def renormalize(data_dir: Path = DATA_DIR) -> Counter[str]:
    """Rebuild every stored day from what it already holds (no network).

    Use it after changing normalization rules, such as the list of sections.
    """
    counts: Counter[str] = Counter()
    for record in load_days(data_dir):
        parts = []
        for position, issue in enumerate(record["issues"]):
            row = Row(issue["label"], record["date"], issue["catalog_number"], issue["pdf_url"])
            entries = [e for e in record["entries"] if e["issue"] == position]
            index = index_from_record(issue, entries) if issue["pages"] is not None else None
            parts.append((row, index))
        counts[write_day(build_day(record["date"], parts), data_dir)] += 1
    return counts


def refresh_meta(data_dir: Path = DATA_DIR) -> dict:
    days = load_days(data_dir)
    meta = {
        "schema_version": 1,
        "coverage_from": COVERAGE_FROM.isoformat(),
        "first_publication": days[0]["date"] if days else None,
        "last_publication": days[-1]["date"] if days else None,
        "last_number": days[-1]["issues"][0]["number"] if days else None,
        "days_with_publications": len(days),
        "pdfs": sum(d["total_issues"] for d in days),
        "entries": sum(d["total_entries"] for d in days),
    }
    previous = read_meta(data_dir)
    write_meta(meta, data_dir)
    if previous != meta:
        print(f"meta: {meta['days_with_publications']} days, {meta['entries']} entries")
    return meta


def _summary(label: str, counts: Counter[str], seconds: float) -> None:
    keys = (
        "created", "updated", "unchanged", "empty", "skipped", "failed",
        "requests", "pdfs", "reused", "unreadable", "entries",
    )  # fmt: skip
    parts = ", ".join(f"{k}={counts[k]}" for k in keys if counts[k])
    print(f"{label}: {parts} in {seconds:.1f}s")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gaceta-cdmx", description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    update = sub.add_parser("update", help="re-fetch the last N days (default 4), then rebuild")
    update.add_argument("--days", type=int, default=4)
    update.add_argument("--delay", type=float, default=1.0)

    backfill = sub.add_parser("backfill", help="fetch a historical range")
    backfill.add_argument("--start", type=_parse_day, default=COVERAGE_FROM)
    backfill.add_argument("--end", type=_parse_day, default=None)
    backfill.add_argument("--delay", type=float, default=1.0)
    backfill.add_argument("--skip-existing", action="store_true")
    backfill.add_argument(
        "--reread", action="store_true", help="download and read every PDF again (new parser)"
    )

    sub.add_parser("renormalize", help="rebuild stored days with the current rules (offline)")
    sub.add_parser("build-site", help="rebuild docs/data indexes from data/")
    sub.add_parser("stats", help="print dataset statistics")

    args = parser.parse_args(argv)
    began = time.monotonic()

    if args.command == "update":
        end = today_mx()
        start = end - timedelta(days=args.days - 1)
        print(f"Updating {start} to {end} (Mexico City date)")
        counts = archive(start, end, delay=args.delay)
        _summary("update", counts, time.monotonic() - began)
        refresh_meta()
        build_site()
        ok = counts["created"] or counts["updated"] or counts["unchanged"] or counts["empty"]
        return 1 if counts["failed"] and not ok else 0

    if args.command == "backfill":
        end = args.end or today_mx()
        print(f"Backfilling {args.start} to {end}")
        counts = archive(
            args.start, end, delay=args.delay, skip_existing=args.skip_existing, reread=args.reread
        )
        _summary("backfill", counts, time.monotonic() - began)
        refresh_meta()
        return 1 if counts["failed"] else 0

    if args.command == "renormalize":
        counts = renormalize()
        _summary("renormalize", counts, time.monotonic() - began)
        refresh_meta()
        return 0

    if args.command == "build-site":
        meta = refresh_meta()
        written = build_site()
        print(f"Wrote {len(written)} files to {DOCS_DATA} ({meta['entries']} entries)")
        return 0

    if args.command == "stats":
        meta = refresh_meta()
        for key, value in meta.items():
            print(f"{key:>24}: {value}")
        return 0

    return 2


if __name__ == "__main__":
    raise SystemExit(main())
