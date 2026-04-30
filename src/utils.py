"""
utils.py - Utility Functions
Logging, config loading, output saving, and helpers.
"""

import json
import logging
import os
import sys
from pathlib import Path
from typing import Optional


def setup_logging(level: str = "INFO") -> logging.Logger:
    """Configure and return the root logger."""
    logging.basicConfig(
        level=getattr(logging, level.upper(), logging.INFO),
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler("meta_generator.log", encoding="utf-8")
        ]
    )
    return logging.getLogger("meta_generator")


def load_config(config_path: str = "config/settings.json") -> dict:
    """Load configuration from JSON file."""
    path = Path(config_path)
    if not path.exists():
        print(f"⚠️  Config not found at '{config_path}'. Using defaults.")
        return _default_config()

    with open(path, "r", encoding="utf-8") as f:
        config = json.load(f)

    # Merge with defaults for any missing keys
    defaults = _default_config()
    for key, value in defaults.items():
        config.setdefault(key, value)

    return config


def _default_config() -> dict:
    return {
        "ai_provider": "claude",
        "api_key": os.getenv("ANTHROPIC_API_KEY", ""),
        "title_min_length": 40,
        "title_max_length": 60,
        "description_min_length": 120,
        "description_max_length": 160,
        "seo_style": "standard",
        "brand_name": "",
        "bulk_delay_ms": 800,
        "output_file": "data/output_meta.csv",
        "log_level": "INFO"
    }


def save_results(results: list, output_path: str, fmt: str = "csv"):
    """Save results to CSV, JSON, or both."""
    path = Path(output_path)
    path.parent.mkdir(parents=True, exist_ok=True)

    if fmt in ("csv", "both"):
        csv_path = path.with_suffix(".csv")
        _save_csv(results, csv_path)
        print(f"📄 CSV saved: {csv_path}")

    if fmt in ("json", "both"):
        json_path = path.with_suffix(".json")
        _save_json(results, json_path)
        print(f"📄 JSON saved: {json_path}")


def _save_csv(results: list, path: Path):
    """Save results as CSV using pandas."""
    import pandas as pd

    rows = []
    for r in results:
        rows.append({
            "url": r.get("url", ""),
            "h1": r.get("h1", ""),
            "meta_title": r.get("title", ""),
            "meta_description": r.get("description", ""),
            "keywords": ", ".join(r.get("keywords", [])),
            "title_chars": len(r.get("title", "")),
            "desc_chars": len(r.get("description", "")),
            "seo_score": r.get("validation", {}).get("score", ""),
            "status": r.get("status", "success"),
            "error": r.get("error", "")
        })

    df = pd.DataFrame(rows)
    df.to_csv(path, index=False, encoding="utf-8-sig")


def _save_json(results: list, path: Path):
    """Save results as formatted JSON."""
    # Remove non-serializable objects
    clean = []
    for r in results:
        clean.append({k: v for k, v in r.items() if isinstance(v, (str, int, float, bool, list, dict, type(None)))})

    with open(path, "w", encoding="utf-8") as f:
        json.dump(clean, f, indent=2, ensure_ascii=False)


def print_banner():
    """Print ASCII banner."""
    banner = """
╔══════════════════════════════════════════════════════════╗
║         AI META-TAG GENERATOR  v1.0                     ║
║         Automated SEO Metadata for Large-Scale Sites    ║
╚══════════════════════════════════════════════════════════╝
"""
    print(banner)


def chunk_list(lst: list, size: int) -> list:
    """Split a list into chunks of given size."""
    return [lst[i:i + size] for i in range(0, len(lst), size)]


def sanitize_text(text: str) -> str:
    """Clean text for safe API submission."""
    import re
    text = re.sub(r"\s+", " ", text)
    text = text.strip()
    return text


def count_tokens_approx(text: str) -> int:
    """Rough token count approximation (1 token ≈ 4 chars)."""
    return len(text) // 4
