# slides-capture

Save every slide of a published, no-download Google Slides deck as a PDF —
for cases where "File > Share > Publish to web" is the only access you have
(no Download/Print option in the viewer).

Drives a real Chromium browser with [Playwright](https://playwright.dev/python/),
screenshots each slide, and merges them into a PDF with
[img2pdf](https://gitlab.mister-muffin.de/josch/img2pdf) — everything runs
locally, nothing is uploaded to a third-party PDF tool, and no browser
extension needs to be installed.

## Setup

```bash
cd slides-capture
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
playwright install chromium
```

## Usage

```bash
python capture_slides.py "<published-slides-url>" output.pdf
```

A visible Chromium window opens. If the deck needs a login (institutional
SSO, a subscription site, etc.), log in in that window until you can see the
first slide, then go back to the terminal and press Enter — the script takes
over from there, stepping through the deck by clicking the slide area (the
same "click to advance" gesture the viewer itself supports) and
screenshotting each slide.

If the deck is fully public and needs no login, you can skip the manual step
with `--headless`.

### Options

| Flag | Default | Purpose |
|---|---|---|
| `--workdir DIR` | next to the output PDF | where the intermediate PNGs are kept |
| `--delay SECONDS` | `1.5` | wait after each navigation (raise this on a slow connection or a deck with animations) |
| `--headless` | off | run without a visible window (only for decks that need no login) |
| `--max-slides N` | auto-detect | capture exactly N slides instead of auto-stopping on a repeated screenshot |

## How it decides the deck is over

After each right-arrow press it compares the new screenshot to the previous
one; if they're identical, the arrow key had no effect, so it assumes it's
on the last slide and stops (discarding that final duplicate capture).

**Caveat:** if the deck genuinely has two visually identical slides back to
back, this will stop one slide early. Pass `--max-slides <actual count>` to
override and force it to keep going.

## Requirements for the published link

This only works against the standard "Publish to web" viewer (the one with
left/right arrow navigation and keyboard support) — not a custom embed with
its own UI.
