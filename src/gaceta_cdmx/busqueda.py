"""Client for the Gaceta Oficial search app of the Consejería Jurídica (``/BusquedaGaceta``).

The app is built with the ZK framework: the page is drawn by JavaScript and
every click is an AJAX "AU" request (``POST /BusquedaGaceta/zkau``) whose answer
is a JavaScript-like list of widget updates. We drive it like a browser would:

1. ``GET operation/BusquedaGaceta.zul`` opens a desktop and returns the widgets.
2. On the "POR FECHA" tab, ``onChange`` on the date box and ``onClick`` on its
   search icon return a grid with one row per PDF published that day
   (description, date, number, an index button and a PDF button).
3. ``onClick`` on a row's PDF button answers with a redirect to the PDF URL.
4. The grid shows 9 rows per page; ``onPaging`` moves to the next one.

One request at a time, a fixed pause between requests, retries with backoff and
a descriptive User-Agent, as in dof-diario.
"""

from __future__ import annotations

import json
import random
import re
import time
from dataclasses import dataclass
from datetime import date
from typing import Any

import httpx

from . import __version__
from .net import context_for

HOST = "data.consejeria.cdmx.gob.mx"
BASE_URL = f"https://{HOST}"
APP_URL = f"{BASE_URL}/BusquedaGaceta/operation/BusquedaGaceta.zul"
AU_URL = f"{BASE_URL}/BusquedaGaceta/zkau"
PDF_PREFIX = f"{BASE_URL}/portal_old/uploads/gacetas/"
USER_AGENT = f"gaceta-cdmx/{__version__} (+https://github.com/BEG-lag/gaceta-cdmx)"
RETRY_STATUS = {429, 500, 502, 503, 504}
CLICK = {"pageX": 0, "pageY": 0, "which": 1, "x": 0, "y": 0}


class BusquedaError(RuntimeError):
    pass


@dataclass(frozen=True)
class Row:
    """One PDF listed for a date: what the search grid shows plus its PDF URL."""

    label: str
    date: str
    number: str
    pdf_url: str


# --------------------------------------------------------------- ZK parsing

_ESCAPES = {"n": "\n", "t": "\t", "r": "\r", "b": "\b", "f": "\f", "v": "\v", "0": "\0"}


def js_unescape(text: str) -> str:
    """Decode the body of a single-quoted JavaScript string literal."""

    def repl(match: re.Match[str]) -> str:
        token = match.group(1)
        if token[0] in "ux":
            return chr(int(token[1:], 16))
        return _ESCAPES.get(token, token)

    return re.sub(r"\\(u[0-9a-fA-F]{4}|x[0-9a-fA-F]{2}|.)", repl, text)


_WIDGET = re.compile(r"\['(zul\.[\w.]+)','(\w+)',\{(.*?)\},\[", re.S)
_STRING = r"'((?:[^'\\]|\\.)*)'"


def widgets(text: str) -> list[dict[str, Any]]:
    """Flat list of widgets in a ZK page or AU answer: type, uuid and a few properties."""
    found = []
    for match in _WIDGET.finditer(text):
        kind, uuid, props = match.groups()
        widget: dict[str, Any] = {"type": kind, "uuid": uuid}
        for key in ("id", "value", "label", "image"):
            prop = re.search(rf"(?:^|,){key}:{_STRING}", props)
            if prop:
                widget[key] = js_unescape(prop.group(1))
        size = re.search(r"(?:^|,)totalSize:(\d+)", props)
        if size:
            widget["totalSize"] = int(size.group(1))
        widget["onClick"] = "$onClick:true" in props
        found.append(widget)
    return found


def clean(text: str) -> str:
    return " ".join(text.replace("\xa0", " ").split())


def grid_rows(text: str) -> list[dict[str, Any]]:
    """Rows of the results grid in an AU answer: labels and the uuid of the PDF button."""
    rows: list[dict[str, Any]] = []
    current: dict[str, Any] | None = None
    for widget in widgets(text):
        if widget["type"] == "zul.grid.Row":
            current = {"labels": [], "buttons": []}
            rows.append(current)
        elif current is not None and widget["type"] == "zul.wgt.Label":
            current["labels"].append(widget.get("value", ""))
        elif current is not None and widget["type"] == "zul.wgt.Button" and widget["onClick"]:
            current["buttons"].append((widget["uuid"], widget.get("image", "")))
    parsed = []
    for row in rows:
        if len(row["labels"]) < 3:
            continue
        pdf = next((uuid for uuid, image in row["buttons"] if "pdf" in image), None)
        if pdf is None:
            continue
        label, when, number = (clean(v) for v in row["labels"][:3])
        parsed.append({"label": label, "date": when, "number": number, "pdf_button": pdf})
    return parsed


def redirect_url(text: str) -> str | None:
    match = re.search(r'\["redirect",\["((?:[^"\\]|\\.)*)"', text)
    return json.loads(f'"{match.group(1)}"') if match else None


def zk_date(day: date) -> str:
    """How the ZK client serializes a java.util.Date in AU requests."""
    return f"$z!t#d:{day:%Y.%m.%d}.00.00.00.000"


# ------------------------------------------------------------------- client


class Busqueda:
    def __init__(
        self,
        *,
        delay: float = 1.0,
        timeout: float = 60.0,
        max_retries: int = 4,
        backoff: float = 2.0,
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        self.delay = delay
        self.max_retries = max_retries
        self.backoff = backoff
        self.requests = 0
        self._last = 0.0
        self._desktop: dict[str, str] | None = None
        self._sid = 0
        self._http = httpx.Client(
            timeout=httpx.Timeout(timeout, connect=15.0),
            headers={"User-Agent": USER_AGENT},
            transport=transport,
            verify=True if transport else context_for(HOST),
            follow_redirects=True,
        )

    def close(self) -> None:
        self._http.close()

    def __enter__(self) -> Busqueda:
        return self

    def __exit__(self, *exc: object) -> None:
        self.close()

    def _pause(self) -> None:
        wait = self._last + self.delay - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        self._last = time.monotonic()

    def _request(self, method: str, url: str, **kwargs: Any) -> httpx.Response:
        error = "unknown error"
        for attempt in range(self.max_retries + 1):
            if attempt:
                time.sleep(self.backoff * 2 ** (attempt - 1) + random.uniform(0, self.backoff))
            self._pause()
            try:
                response = self._http.request(method, url, **kwargs)
                self.requests += 1
            except httpx.TransportError as exc:
                error = f"{type(exc).__name__}: {exc}"
                continue
            if response.status_code in RETRY_STATUS:
                error = f"HTTP {response.status_code}"
                continue
            if response.status_code >= 400:
                raise BusquedaError(f"HTTP {response.status_code} for {url}")
            return response
        raise BusquedaError(f"Giving up on {url} after {self.max_retries + 1} attempts ({error})")

    # -- desktop

    def open(self) -> dict[str, str]:
        """Load the app and remember the ids of the widgets we drive."""
        self._http.cookies.clear()
        text = self._request("GET", APP_URL).text
        dtid = re.search(r"\{dt:'(\w+)'", text)
        found = widgets(text)
        try:
            date_box = next(w for w in found if w.get("id") == "fechaBusqueda")
            after = found[found.index(date_box) + 1 :]
            search = next(w for w in after if w["type"] == "zul.wgt.Image" and w["onClick"])
        except StopIteration as exc:
            raise BusquedaError("The search page no longer has the expected widgets") from exc
        if not dtid:
            raise BusquedaError("The search page has no ZK desktop id")
        self._desktop = {"dtid": dtid.group(1), "date": date_box["uuid"], "search": search["uuid"]}
        self._sid = 0
        return self._desktop

    def _au(self, *commands: tuple[str, str, dict[str, Any]]) -> str:
        if self._desktop is None:
            self.open()
        assert self._desktop is not None
        self._sid += 1
        data = {"dtid": self._desktop["dtid"]}
        for i, (command, uuid, payload) in enumerate(commands):
            data[f"cmd_{i}"] = command
            data[f"uuid_{i}"] = uuid
            data[f"data_{i}"] = json.dumps(payload)
        text = self._request("POST", AU_URL, data=data, headers={"ZK-SID": str(self._sid)}).text
        if '"rs"' not in text[:20]:
            raise BusquedaError(f"Unexpected AU answer: {text[:120]!r}")
        if '["alert"' in text or "obsolete" in text.lower():
            raise BusquedaError(f"The app refused the request: {text[:200]!r}")
        return text

    def day(self, day: date) -> list[Row]:
        """Every PDF the app lists for ``day`` (empty if nothing was published)."""
        for attempt in (1, 2):
            try:
                return self._day(day)
            except BusquedaError:
                if attempt == 2:
                    raise
                self.open()  # the desktop may have expired; start a fresh one once
        return []

    def _day(self, day: date) -> list[Row]:
        if self._desktop is None:
            self.open()
        assert self._desktop is not None
        text = self._au(
            ("onChange", self._desktop["date"], {"value": zk_date(day), "start": 0}),
            ("onClick", self._desktop["search"], CLICK),
        )
        result: list[Row] = []
        sizes = [w for w in widgets(text) if w["type"] == "zul.mesh.Paging"]
        total = sizes[0]["totalSize"] if sizes else None
        page = 0
        while True:
            rows = grid_rows(text)
            # PDF buttons only work while their page of the grid is the one displayed.
            for row in rows:
                url = redirect_url(self._au(("onClick", row["pdf_button"], CLICK)))
                if not url or not url.startswith(PDF_PREFIX):
                    raise BusquedaError(
                        f"{day}: no PDF URL for row {row['number']} {row['label']!r}"
                    )
                result.append(Row(row["label"], row["date"], row["number"], url))
            if total is None or len(result) >= total or not rows:
                break
            page += 1
            # ZK sends a page change as {"": page number}.
            text = self._au(("onPaging", sizes[0]["uuid"], {"": page}))
        if total is not None and len(result) != total:
            raise BusquedaError(f"{day}: the grid says {total} rows but {len(result)} were read")
        # The catalog sometimes lists the same PDF twice (14-03-2025); keep the first.
        unique: dict[str, Row] = {}
        for row in result:
            unique.setdefault(row.pdf_url, row)
        return list(unique.values())

    def download(self, url: str, max_bytes: int = 200_000_000) -> bytes:
        """Download a PDF (one attempt per retry, same pause and backoff)."""
        response = self._request("GET", url)
        if len(response.content) > max_bytes:
            raise BusquedaError(f"{url} is larger than {max_bytes} bytes")
        if not response.content.startswith(b"%PDF"):
            raise BusquedaError(f"{url} is not a PDF")
        return response.content
