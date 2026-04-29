#  AI Meta-Tag Generator
### Automated SEO Metadata Creation for Large-Scale Websites

> Generate SEO-optimized meta titles and descriptions at scale using Claude AI, GPT-4o, or Gemini - with a beautiful browser UI, REST API, and Python CLI.

---

##  Project Structure

```
ai-meta-generator/
├── src/
│   ├── main.py          # CLI entry point
│   ├── extractor.py     # HTML content extraction
│   ├── generator.py     # AI meta tag generation (Claude / OpenAI / Gemini)
│   ├── validator.py     # SEO validation & scoring
│   └── utils.py         # Config, logging, output helpers
├── frontend/
│   └── index.html       # Full browser UI (Single, Bulk, Validate tabs)
├── data/
│   ├── input_pages.csv  # Sample input CSV
│   └── output_meta.csv  # Generated output
├── config/
│   └── settings.json    # Configuration file
├── tests/
│   └── test_suite.py    # Full pytest test suite
├── app.py               # Flask web server + REST API
├── requirements.txt
└── README.md
```

---

##  Quick Start

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure your API key

Edit `config/settings.json`:
```json
{
  "ai_provider": "claude",
  "api_key": "your_anthropic_api_key_here"
}
```

Or set environment variable:
```bash
export ANTHROPIC_API_KEY=your_key_here   # Claude
export OPENAI_API_KEY=your_key_here      # GPT-4o
export GEMINI_API_KEY=your_key_here      # Gemini
```

### 3. Run the web app
```bash
python app.py
```
Open **http://localhost:5000** in your browser.

---

##  CLI Usage

### Single page (from HTML file)
```bash
python src/main.py single --file path/to/page.html --keyword "your target keyword"
```

### Single page (from live URL)
```bash
python src/main.py single --url https://example.com/page --keyword "seo keyword"
```

### Bulk processing (CSV input)
```bash
python src/main.py bulk --input data/input_pages.csv --output data/output_meta.csv --format both
```

### CLI Options
| Flag | Description |
|------|-------------|
| `--input, -i` | Input CSV file (bulk mode) |
| `--output, -o` | Output file path |
| `--keyword, -k` | Target SEO keyword (single mode) |
| `--format` | `csv`, `json`, or `both` |
| `--config, -c` | Path to settings.json |
| `--url` | URL to fetch and process |
| `--file` | Local HTML file to process |

---

##  REST API Endpoints

### `POST /api/generate`
Generate meta tags from H1 + content.
```json
{
  "h1": "Learn Python Programming",
  "content": "Python is a versatile language...",
  "url": "https://example.com/python",
  "keyword": "learn python"
}
```

### `POST /api/generate/url`
Fetch a live URL and generate meta tags.
```json
{ "url": "https://example.com/page", "keyword": "optional keyword" }
```

### `POST /api/bulk`
Process multiple pages at once (max 100 per request).
```json
{
  "pages": [
    { "url": "...", "h1": "...", "content": "...", "keyword": "..." }
  ]
}
```

### `POST /api/validate`
Validate existing meta tags.
```json
{ "title": "Your title", "description": "Your description", "keyword": "target kw" }
```

### `GET /api/health`
Check server and generator status.

---

##  CSV Input Format

Your CSV must have these columns:

| Column | Description |
|--------|-------------|
| `url` | Page URL (used as reference) |
| `h1` |  Page H1 heading |
| `content` |  Page body content / description |
| `keyword` |  Target SEO keyword (optional) |

Example:
```csv
url,h1,content,keyword
https://site.com/python,Learn Python,"Python is a popular language for beginners...",learn python
https://site.com/html,HTML Basics,"HTML structures every webpage using tags...",html tutorial
```

---

##  Configuration (`config/settings.json`)

| Key | Default | Description |
|-----|---------|-------------|
| `ai_provider` | `"claude"` | `claude`, `openai`, or `gemini` |
| `api_key` | `""` | Your API key |
| `title_max_length` | `60` | Max meta title characters |
| `description_max_length` | `160` | Max meta description characters |
| `seo_style` | `"standard"` | `standard`, `aggressive`, `brand`, `conversational`, `ecommerce` |
| `brand_name` | `""` | Appended to title in brand style |
| `bulk_delay_ms` | `800` | Delay between API calls (rate limiting) |

---

##  Running Tests

```bash
# Install pytest
pip install pytest pytest-mock

# Run all tests
pytest tests/test_suite.py -v

# Run specific test class
pytest tests/test_suite.py::TestMetaValidator -v

# Run with coverage
pip install pytest-cov
pytest tests/test_suite.py --cov=src --cov-report=term-missing
```

---

##  Output Format

### CSV Output
```
url, h1, meta_title, meta_description, keywords, title_chars, desc_chars, seo_score, status
```

### JSON Output
```json
[
  {
    "url": "https://example.com/python",
    "title": "Learn Python Programming from Scratch | Free Guide",
    "description": "Master Python with our beginner-friendly guide...",
    "keywords": ["python", "programming", "beginners"],
    "validation": { "score": 95, "title_length_ok": true, ... }
  }
]
```

---

##  Advanced Features

- **SEO Validation** — Scores each page 0–100 with actionable suggestions
- **Duplicate Detection** — Flags identical titles/descriptions across bulk runs
- **Multi-Provider** — Switch between Claude, GPT-4o, and Gemini via config
- **5 SEO Styles** — Standard, Aggressive, Brand, Conversational, E-commerce
- **Google Preview** — Live SERP snippet preview in the browser UI
- **Export** — CSV and JSON export from the browser UI
- **Rate Limit Protection** — Configurable delay between bulk API calls

---

##  Tech Stack

| Layer | Technology |
|-------|-----------|
| AI | Anthropic Claude / OpenAI GPT-4o / Google Gemini |
| Backend | Python 3.10+, Flask |
| Parsing | BeautifulSoup4, lxml |
| Data | Pandas |
| Frontend | Vanilla HTML/CSS/JS (zero dependencies) |
| Testing | pytest, pytest-mock |

---
