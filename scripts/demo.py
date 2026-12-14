"""Film the README demo from the live site: assets/demo.mp4 and assets/demo.gif.

    uv run --with playwright python scripts/demo.py

A real walk through https://beg-lag.github.io/gaceta-cdmx/ (or GACETA_URL): an
accent-free search, a filter by issuing body and dates, one result opened at its
page of the official PDF, and the charts. It drives the installed Google Chrome
(CHROME_PATH to use another Chromium) and needs ffmpeg.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from playwright.sync_api import Page, sync_playwright

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "assets"
URL = os.environ.get("GACETA_URL", "https://beg-lag.github.io/gaceta-cdmx/")
CHROME = os.environ.get(
    "CHROME_PATH", "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"
)
SIZE = {"width": 1280, "height": 720}

QUERY = "bebidas alcoholicas"  # finds "alcohólicas": the search ignores accents
AGENCY = "Alcaldía Tlalpan"
FROM, TO = "2026-01-01", "2026-12-14"


class Film:
    """Lossless screenshots of the live page, each held for a time, turned into MP4 and GIF.

    Screenshots instead of a screen recording: video noise changes every pixel of every
    frame, which makes a GIF several megabytes; still frames compress to a few hundred KB.
    """

    def __init__(self, page: Page, folder: Path) -> None:
        self.page = page
        self.folder = folder
        self.frames: list[tuple[Path, float]] = []

    def shot(self, hold: float) -> None:
        path = self.folder / f"{len(self.frames):04d}.png"
        self.page.screenshot(path=str(path))
        self.frames.append((path, hold))

    def render(self, mp4: Path, gif: Path) -> None:
        listing = self.folder / "frames.txt"
        lines = [f"file '{path}'\nduration {hold}" for path, hold in self.frames]
        lines.append(f"file '{self.frames[-1][0]}'")  # the concat demuxer drops the last duration
        listing.write_text("\n".join(lines) + "\n")
        base = [
            "ffmpeg",
            "-y",
            "-loglevel",
            "error",
            "-f",
            "concat",
            "-safe",
            "0",
            "-i",
            str(listing),
        ]
        video = ["-vf", "fps=10,format=yuv420p", "-c:v", "libx264", "-crf", "26"]
        subprocess.run([*base, *video, "-movflags", "+faststart", "-an", str(mp4)], check=True)
        palette = (
            "scale=960:-1:flags=lanczos,split[a][b];"
            "[a]palettegen=max_colors=48:stats_mode=diff[p];"
            "[b][p]paletteuse=dither=none:diff_mode=rectangle"
        )
        subprocess.run([*base, "-vf", palette, "-fps_mode", "vfr", str(gif)], check=True)


def scroll_to(page: Page, selector: str, offset: int = 70) -> None:
    page.evaluate(
        """([selector, offset]) => {
            const el = document.querySelector(selector);
            document.documentElement.style.scrollBehavior = "auto";
            window.scrollTo(0, el.getBoundingClientRect().top + window.scrollY - offset);
        }""",
        [selector, offset],
    )
    page.wait_for_timeout(300)


def walk(film: Film) -> None:
    page = film.page
    page.goto(URL)
    page.wait_for_function("document.querySelectorAll('#results li.note').length > 0")
    page.wait_for_timeout(800)
    film.shot(2.2)

    scroll_to(page, "#buscar")
    page.click("#q")
    film.shot(0.6)
    typed = ""
    for word in QUERY.split(" "):
        for i in range(0, len(word), 3):
            typed += word[i : i + 3]
            page.fill("#q", typed)
            page.wait_for_timeout(200)
            film.shot(0.18)
        typed += " "
    page.wait_for_timeout(400)
    film.shot(1.8)

    value = page.eval_on_selector_all(
        "#agency option",
        "(options, name) => options.find(o => o.textContent.startsWith(name + ' ('))?.value",
        AGENCY,
    )
    if value is None:
        raise SystemExit(f"{AGENCY} is not in the issuing body list")
    page.select_option("#agency", value)
    page.wait_for_timeout(300)
    film.shot(1.4)
    for selector, day in (("#from", FROM), ("#to", TO)):
        page.fill(selector, day)
        page.dispatch_event(selector, "change")
        page.wait_for_timeout(300)
        film.shot(1.0)
    page.locator("#q").blur()
    scroll_to(page, "#count", 130)
    film.shot(2.4)

    first = page.locator("#results li.note h3 a").first
    first.hover()
    page.wait_for_timeout(300)
    film.shot(1.2)
    href = first.get_attribute("href")
    if not href or "#page=" not in href:
        raise SystemExit(f"The first result has no page link: {href}")
    # Results open in a new tab; follow the same link here so it stays in one film.
    page.goto(href)
    page.wait_for_timeout(3500)
    film.shot(3.6)

    page.go_back()
    page.wait_for_function("document.querySelectorAll('#results li.note').length > 0")
    scroll_to(page, "#estadisticas", 64)
    page.mouse.move(0, 0)
    film.shot(3.6)


def main() -> None:
    if not shutil.which("ffmpeg"):
        raise SystemExit("ffmpeg is required")
    with tempfile.TemporaryDirectory() as tmp, sync_playwright() as p:
        browser = p.chromium.launch(executable_path=CHROME)
        page = browser.new_page(viewport=SIZE, locale="es-MX")
        film = Film(page, Path(tmp))
        walk(film)
        browser.close()
        mp4, gif = OUT / "demo.mp4", OUT / "demo.gif"
        film.render(mp4, gif)
    for path in (mp4, gif):
        print(f"{path.relative_to(ROOT)}: {path.stat().st_size / 1024:.0f} KB")


if __name__ == "__main__":
    main()
