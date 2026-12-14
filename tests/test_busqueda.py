from datetime import date

import httpx
import pytest

from gaceta_cdmx.busqueda import (
    APP_URL,
    USER_AGENT,
    Busqueda,
    BusquedaError,
    grid_rows,
    js_unescape,
    redirect_url,
    widgets,
    zk_date,
)

PDF = "https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/98f7988e433c448ee094be910e3c28e5.pdf"


def test_js_strings_are_decoded() -> None:
    assert js_unescape(r"“Bienestar”") == "“Bienestar”"
    assert js_unescape(r"No\x2E 1880\'s") == "No. 1880's"


def test_the_page_has_the_widgets_we_drive(page) -> None:
    found = widgets(page)
    ids = {w.get("id") for w in found}
    assert {"fechaBusqueda", "numero", "grid", "finicial", "ffinal"} <= ids


def test_grid_rows_of_a_day(day_answer) -> None:
    rows = grid_rows(day_answer)
    assert [(r["label"], r["date"], r["number"]) for r in rows] == [
        ("Gaceta oficial", "2026-06-15", "1880"),
        ("GACETA TOMO I 1880", "2026-06-15", "1880"),
    ]
    assert all(r["pdf_button"] for r in rows)


def test_redirect_url(pdf_answer) -> None:
    assert redirect_url(pdf_answer) == PDF
    assert redirect_url('{"rs":[]}') is None


def test_zk_date() -> None:
    assert zk_date(date(2026, 6, 15)) == "$z!t#d:2026.06.15.00.00.00.000"


def make_client(page, day_answer, pdf_answer, calls):
    def handler(request: httpx.Request) -> httpx.Response:
        calls.append(request)
        if request.method == "GET" and str(request.url) == APP_URL:
            return httpx.Response(200, text=page)
        body = request.content.decode()
        if "onChange" in body:
            return httpx.Response(200, text=day_answer)
        clicks = sum(1 for c in calls if c.method == "POST") - 1
        return httpx.Response(200, text=pdf_answer.replace("98f7988e", f"{clicks:08x}"))

    return Busqueda(transport=httpx.MockTransport(handler), delay=0, backoff=0, max_retries=1)


def test_day_lists_every_pdf(page, day_answer, pdf_answer) -> None:
    calls: list[httpx.Request] = []
    with make_client(page, day_answer, pdf_answer, calls) as client:
        rows = client.day(date(2026, 6, 15))
    assert [r.label for r in rows] == ["Gaceta oficial", "GACETA TOMO I 1880"]
    assert rows[0].pdf_url == PDF.replace("98f7988e", "00000001")
    assert rows[1].pdf_url == PDF.replace("98f7988e", "00000002")
    assert calls[0].headers["User-Agent"] == USER_AGENT
    search = calls[1].content.decode()
    assert "cmd_0=onChange" in search
    assert "cmd_1=onClick" in search
    assert "2026.06.15" in httpx.QueryParams(search)["data_0"]
    sids = [c.headers.get("ZK-SID") for c in calls[1:]]
    assert sids == ["1", "2", "3"]  # ZK drops a request that reuses a sequence id


def test_alerts_raise(page) -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=page)
        return httpx.Response(200, text='{"rs":[["alert",["Failed to convert"]]]}')

    client = Busqueda(transport=httpx.MockTransport(handler), delay=0, backoff=0, max_retries=0)
    with pytest.raises(BusquedaError):
        client.day(date(2026, 6, 15))


def test_day_reads_every_page_of_the_grid(page) -> None:
    from conftest import fixture_text

    # 14-03-2025 lists 29 PDFs, 9 per page. With the size set to 18 the two saved pages are all.
    first = fixture_text("au_fecha_14-03-2025.txt").replace("totalSize:29", "totalSize:18")
    second = fixture_text("au_pagina_2_14-03-2025.txt")
    clicks = []

    def handler(request: httpx.Request) -> httpx.Response:
        if request.method == "GET":
            return httpx.Response(200, text=page)
        params = httpx.QueryParams(request.content.decode())
        if params.get("cmd_0") == "onChange":
            return httpx.Response(200, text=first)
        if params.get("cmd_0") == "onPaging":
            assert params["data_0"] == '{"": 1}'
            return httpx.Response(200, text=second)
        clicks.append(params["uuid_0"])
        name = f"{len(clicks) % 17:032x}"  # 17 distinct files: one PDF is listed twice
        url = f"https://data.consejeria.cdmx.gob.mx/portal_old/uploads/gacetas/{name}.pdf"
        return httpx.Response(200, text=f'{{"rs":[["redirect",["{url}","_blank"]]],"rid":9}}')

    client = Busqueda(transport=httpx.MockTransport(handler), delay=0, backoff=0, max_retries=0)
    rows = client.day(date(2025, 3, 14))
    assert len(clicks) == 18
    assert len(rows) == 17
    assert rows[0].label == "Gaceta Ordinaria"
