"""
app.py - Flask Web API Server
Provides REST API endpoints and serves the browser UI.
Run: python app.py
"""

import sys
import os
import json
import logging
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

from flask import Flask, request, jsonify, send_from_directory
from flask_cors import CORS

from extractor import ContentExtractor
from generator import MetaGenerator
from validator import MetaValidator
from utils import load_config, setup_logging

setup_logging()
logger = logging.getLogger("app")

app = Flask(__name__, static_folder="frontend")
CORS(app)

config = load_config("config/settings.json")
extractor = ContentExtractor()
validator = MetaValidator(config)

try:
    generator = MetaGenerator(config)
    logger.info("MetaGenerator ready.")
except ValueError as e:
    logger.warning(f"Generator init warning: {e}")
    generator = None


@app.route("/")
def index():
    return send_from_directory("frontend", "index.html")


@app.route("/api/generate", methods=["POST"])
def generate():
    """Generate meta tags for a single page."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body provided"}), 400

    h1 = data.get("h1", "").strip()
    content = data.get("content", "").strip()
    url = data.get("url", "")
    keyword = data.get("keyword", "")

    if not h1 and not content:
        return jsonify({"error": "Provide at least h1 or content"}), 400

    if not generator:
        return jsonify({"error": "API key not configured. Update config/settings.json"}), 503

    try:
        meta = generator.generate(h1, content, keyword=keyword)
        validation = validator.validate(meta, keyword=keyword)
        suggestions = validator.get_suggestions(meta, validation, keyword=keyword)
        return jsonify({
            "url": url,
            "title": meta["title"],
            "description": meta["description"],
            "keywords": meta.get("keywords", []),
            "validation": validation,
            "suggestions": suggestions
        })
    except Exception as e:
        logger.error(f"Generation error: {e}")
        return jsonify({"error": str(e)}), 500


@app.route("/api/generate/url", methods=["POST"])
def generate_from_url():
    """Fetch a URL and generate meta tags from its content."""
    data = request.get_json()
    url = data.get("url", "").strip() if data else ""
    keyword = data.get("keyword", "") if data else ""

    if not url:
        return jsonify({"error": "url is required"}), 400

    try:
        html = extractor.fetch_url(url)
        h1, content = extractor.extract_content(html)
        existing = extractor.extract_meta_existing(html)
    except Exception as e:
        return jsonify({"error": f"Failed to fetch URL: {e}"}), 400

    if not generator:
        return jsonify({"error": "API key not configured"}), 503

    try:
        meta = generator.generate(h1, content, keyword=keyword)
        validation = validator.validate(meta, keyword=keyword)
        return jsonify({
            "url": url,
            "extracted_h1": h1,
            "extracted_content_preview": content[:300],
            "existing_meta": existing,
            "title": meta["title"],
            "description": meta["description"],
            "keywords": meta.get("keywords", []),
            "validation": validation
        })
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route("/api/bulk", methods=["POST"])
def bulk_generate():
    """Generate meta tags for multiple pages (JSON array input)."""
    data = request.get_json()
    pages = data.get("pages", []) if data else []

    if not pages:
        return jsonify({"error": "pages array is required"}), 400
    if len(pages) > 100:
        return jsonify({"error": "Maximum 100 pages per request"}), 400

    if not generator:
        return jsonify({"error": "API key not configured"}), 503

    results = generator.generate_batch(pages, delay_ms=config.get("bulk_delay_ms", 800))
    results = validator.validate_uniqueness(results)
    return jsonify({"results": results, "total": len(results)})


@app.route("/api/validate", methods=["POST"])
def validate_meta():
    """Validate existing meta tags without generating new ones."""
    data = request.get_json()
    if not data:
        return jsonify({"error": "No JSON body"}), 400

    meta = {
        "title": data.get("title", ""),
        "description": data.get("description", "")
    }
    keyword = data.get("keyword", "")
    validation = validator.validate(meta, keyword=keyword)
    suggestions = validator.get_suggestions(meta, validation, keyword=keyword)

    return jsonify({"validation": validation, "suggestions": suggestions})


@app.route("/api/health")
def health():
    return jsonify({
        "status": "ok",
        "provider": config.get("ai_provider", "unknown"),
        "generator_ready": generator is not None
    })


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    print(f"\n🚀 Server running at http://localhost:{port}\n")
    app.run(host="0.0.0.0", port=port, debug=debug)
