#!/usr/bin/env python3
"""Save every slide of a published, no-download Google Slides deck as a PDF.

Drives a real Chromium browser (via Playwright), steps through the deck one
slide at a time by clicking the slide area (the same "click to advance"
gesture the published viewer itself supports), screenshots each slide, and
merges the screenshots into a PDF with img2pdf. No third-party browser
extensions, no uploading anything to an external PDF tool.

If the deck sits behind a login (institutional SSO, a subscription site,
etc.), run without --headless: a visible browser window opens, you log in
and get to the first slide yourself, then press Enter in the terminal to
hand control back to the script.
"""
import argparse
import hashlib
import sys
import urllib.parse
from pathlib import Path

import img2pdf
from playwright.sync_api import sync_playwright


def normalize_url(url: str) -> str:
    """Force autoplay off so the deck waits on slide 1 until we advance it."""
    parts = urllib.parse.urlsplit(url)
    query = dict(urllib.parse.parse_qsl(parts.query))
    query["start"] = "false"
    query["loop"] = "false"
    query.setdefault("delayms", "60000")
    new_query = urllib.parse.urlencode(query)
    return urllib.parse.urlunsplit((parts.scheme, parts.netloc, parts.path, new_query, parts.fragment))


def capture(url: str, out_pdf: Path, workdir: Path, delay: float, headless: bool, max_slides: int | None):
    workdir.mkdir(parents=True, exist_ok=True)
    url = normalize_url(url)
    png_paths = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=headless)
        page = browser.new_page(viewport={"width": 1920, "height": 1080})
        # some decks keep background network activity going forever, so "load"
        # can time out even though the content has already rendered
        page.goto(url, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(int(delay * 1000))

        if not headless:
            input(
                "Browser window opened. Log in / dismiss any prompts until the "
                "FIRST slide is visible, then press Enter here to start capturing... "
            )

        vw = page.viewport_size
        cx, cy = vw["width"] // 2, vw["height"] // 2

        prev_hash = None
        index = 1
        while True:
            if max_slides and index > max_slides:
                print(f"Reached --max-slides limit ({max_slides}); stopping.", file=sys.stderr)
                break

            png_path = workdir / f"slide_{index:03d}.png"
            data = page.screenshot(path=str(png_path))

            if max_slides is None:
                cur_hash = hashlib.sha256(data).hexdigest()
                if prev_hash is not None and cur_hash == prev_hash:
                    png_path.unlink()  # duplicate of the previous slide: the click had no effect, deck is over
                    break
                prev_hash = cur_hash

            png_paths.append(png_path)
            print(f"captured slide {index}")

            page.mouse.click(cx, cy)  # clicking the slide area advances to the next slide
            page.wait_for_timeout(int(delay * 1000))
            index += 1

        browser.close()

    if not png_paths:
        print("No slides captured.", file=sys.stderr)
        sys.exit(1)

    out_pdf.parent.mkdir(parents=True, exist_ok=True)
    with open(out_pdf, "wb") as f:
        f.write(img2pdf.convert([str(p) for p in png_paths]))
    print(f"Wrote {out_pdf} ({len(png_paths)} slides)")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("url", help="Published Google Slides URL (File > Share > Publish to web link)")
    ap.add_argument("output", help="Output PDF path, e.g. deck.pdf")
    ap.add_argument("--workdir", help="Where to keep the intermediate PNGs (default: next to the output PDF)")
    ap.add_argument("--delay", type=float, default=1.5, help="Seconds to wait after each navigation (default 1.5)")
    ap.add_argument("--headless", action="store_true", help="Run without a visible window (only for decks that need no login)")
    ap.add_argument(
        "--max-slides",
        type=int,
        default=None,
        help="Force capturing exactly this many slides instead of auto-stopping on a repeated slide "
        "(use this if the deck has two identical slides in a row, which would otherwise stop capture early)",
    )
    args = ap.parse_args()

    out_pdf = Path(args.output)
    workdir = Path(args.workdir) if args.workdir else out_pdf.with_suffix("")
    capture(args.url, out_pdf, workdir, delay=args.delay, headless=args.headless, max_slides=args.max_slides)


if __name__ == "__main__":
    main()
