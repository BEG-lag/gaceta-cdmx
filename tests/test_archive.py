from datetime import date

from gaceta_cdmx.busqueda import BusquedaError, Row
from gaceta_cdmx.cli import archive

BIS = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/735b05baeff5abc1ca53bcd2aad0c432.pdf"
ANEXO = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/c28d9667ee9fcaaf2753c30d6ee545d0.pdf"


class FakeBusqueda:
    """Stands in for the search app: one Bis plus an annex on 08-12, a failure on 09-12."""

    def __init__(self, pdf: bytes) -> None:
        self.pdf = pdf
        self.requests = 0
        self.downloads: list[str] = []

    def day(self, day: date) -> list[Row]:
        self.requests += 1
        if day == date(2026, 12, 9):
            raise BusquedaError("HTTP 503")
        if day == date(2026, 12, 8):
            return [
                Row("Gaceta Oficial Bis", "2026-12-08", "2006", BIS),
                Row("Anexo I", "2026-12-08", "2006", ANEXO),
            ]
        return []

    def download(self, url: str) -> bytes:
        self.downloads.append(url)
        return self.pdf

    def close(self) -> None:
        pass


def test_archive_stores_days_and_reads_each_pdf_once(bis_pdf, tmp_path) -> None:
    fake = FakeBusqueda(bis_pdf)
    counts = archive(date(2026, 12, 7), date(2026, 12, 9), delay=0, data_dir=tmp_path, client=fake)
    assert (counts["created"], counts["empty"], counts["failed"]) == (1, 1, 1)
    assert counts["entries"] == 1
    assert fake.downloads == [BIS]  # the annex is never downloaded
    stored = (tmp_path / "2026" / "12" / "2026-12-08.json").read_text()

    again = archive(date(2026, 12, 8), date(2026, 12, 8), delay=0, data_dir=tmp_path, client=fake)
    assert again["unchanged"] == 1
    assert again["reused"] == 2
    assert fake.downloads == [BIS]
    assert (tmp_path / "2026" / "12" / "2026-12-08.json").read_text() == stored


def test_archive_can_skip_existing_days(bis_pdf, tmp_path) -> None:
    fake = FakeBusqueda(bis_pdf)
    archive(date(2026, 12, 8), date(2026, 12, 8), delay=0, data_dir=tmp_path, client=fake)
    counts = archive(
        date(2026, 12, 8), date(2026, 12, 8), delay=0, data_dir=tmp_path, client=fake,
        skip_existing=True,
    )  # fmt: skip
    assert counts["skipped"] == 1
    assert fake.requests == 1
