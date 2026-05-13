# Ekantipur Scraper

![Python](https://img.shields.io/badge/Python-3.11+-blue.svg)
![Playwright](https://img.shields.io/badge/Playwright-1.59-green.svg)
![Chromium](https://img.shields.io/badge/Chromium-latest-orange.svg)
![uv](https://img.shields.io/badge/uv-latest-purple.svg)

A small Python utility that uses [Playwright](https://playwright.dev/python/) to scrape public pages on [ekantipur.com](https://ekantipur.com): the Entertainment section (top stories) and the Cartoon of the Day. It returns structured JSON with titles, image URLs, categories, and authors where the site exposes them.

## Requirements

- Python **3.11+**
- Chromium (installed via Playwright; see below)

## Installation

From the project root:

```bash
uv sync
```

Or with pip in a virtual environment:

```bash
python -m venv .venv
.venv\Scripts\activate   # Windows
# source .venv/bin/activate  # macOS / Linux
pip install "playwright>=1.59.0"
```

Install the browser Playwright uses:

```bash
playwright install chromium
```

## Usage

### Run the script (writes `output.json`)

```bash
python scrapper.py
```

By default this:

1. Scrapes `https://ekantipur.com/entertainment` for the top **5** entertainment items.
2. Scrapes `https://ekantipur.com/cartoon` for the featured cartoon.
3. Merges both results and saves them to **`output.json`** in the current directory (UTF-8, non-ASCII preserved).

### Use as a module

```python
from scrapper import scrape_top_k_news, scrape_cartoon_of_the_day

base = "https://ekantipur.com"

news = scrape_top_k_news(base, k=5)
cartoon = scrape_cartoon_of_the_day(base)

combined = {**news, **cartoon}
```

- `scrape_top_k_news(url, k=5)` — navigates to `{url}/entertainment` and returns `{"entertainment_news": [...]}`.
- `scrape_cartoon_of_the_day(url)` — navigates to `{url}/cartoon` and returns `{"cartoon_of_the_day": {...}}`.

Pass the **site base URL** (e.g. `https://ekantipur.com` without a trailing path); paths `/entertainment` and `/cartoon` are appended inside the functions.

## Output shape

**Entertainment** — each item may omit fields if the DOM does not provide them:

```json
{
  "entertainment_news": [
    {
      "title": "...",
      "image_url": "https://...",
      "category": "...",
      "author": "..."
    }
  ]
}
```

**Cartoon** — single object:

```json
{
  "cartoon_of_the_day": {
    "title": "...",
    "image_url": "https://...",
    "author": "..."
  }
}
```

On timeouts or critical errors, functions return empty lists or `null` fields where appropriate so callers always get the expected keys.

## Behavior notes

- Runs **headless** Chromium with navigation and selector timeouts; logs warnings/errors via the standard `logging` module.
- Uses several CSS selectors and fallbacks to tolerate minor layout changes and lazy-loaded images (`data-src`, `data-image-url`, etc.).
- Relative image URLs are normalized to `https://ekantipur.com` when needed.

