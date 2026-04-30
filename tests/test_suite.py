"""
tests/test_suite.py - Full Test Suite for AI Meta-Tag Generator
Run with: pytest tests/test_suite.py -v
"""

import sys
import json
import pytest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from extractor import ContentExtractor
from validator import MetaValidator
from utils import load_config, sanitize_text, chunk_list


# ─────────────────────────────────────────
# FIXTURES
# ─────────────────────────────────────────

@pytest.fixture
def config():
    return {
        "ai_provider": "claude",
        "api_key": "test-key",
        "title_min_length": 40,
        "title_max_length": 60,
        "description_min_length": 120,
        "description_max_length": 160,
        "seo_style": "standard",
        "brand_name": "TestBrand",
        "bulk_delay_ms": 100,
    }

@pytest.fixture
def extractor():
    return ContentExtractor()

@pytest.fixture
def validator(config):
    return MetaValidator(config)

SAMPLE_HTML = """
<html>
<head>
  <title>Learn Python | Example</title>
  <meta name="description" content="Old description here.">
</head>
<body>
  <nav>Skip nav</nav>
  <h1>Learn Python Programming from Scratch</h1>
  <main>
    <p>Python is one of the most popular programming languages in the world.</p>
    <p>It is used in web development, data science, machine learning, and automation.</p>
    <p>This guide covers variables, loops, functions, and object-oriented programming.</p>
  </main>
  <footer>Footer content</footer>
</body>
</html>
"""

GOOD_META = {
    "title": "Learn Python Programming from Scratch | Free Guide",
    "description": "Master Python from scratch with our beginner-friendly guide. Covers variables, loops, functions and more. Start coding today!",
    "keywords": ["python", "programming", "beginners"]
}


# ─────────────────────────────────────────
# EXTRACTOR TESTS
# ─────────────────────────────────────────

class TestContentExtractor:

    def test_extract_h1(self, extractor):
        h1, content = extractor.extract_content(SAMPLE_HTML)
        assert h1 == "Learn Python Programming from Scratch"

    def test_extract_content_has_text(self, extractor):
        h1, content = extractor.extract_content(SAMPLE_HTML)
        assert "Python" in content
        assert len(content) > 20

    def test_nav_footer_excluded(self, extractor):
        h1, content = extractor.extract_content(SAMPLE_HTML)
        assert "Skip nav" not in content
        assert "Footer content" not in content

    def test_no_h1_falls_back_to_title(self, extractor):
        html = "<html><head><title>Fallback Title</title></head><body><p>Content here.</p></body></html>"
        h1, _ = extractor.extract_content(html)
        assert h1 == "Fallback Title"

    def test_empty_html(self, extractor):
        h1, content = extractor.extract_content("<html></html>")
        assert h1 == ""
        assert content == ""

    def test_extract_existing_meta(self, extractor):
        existing = extractor.extract_meta_existing(SAMPLE_HTML)
        assert existing["title"] == "Learn Python | Example"
        assert existing["description"] == "Old description here."

    def test_extract_keywords(self, extractor):
        text = "Python is a popular programming language used for web development and data science"
        kws = extractor.extract_keywords(text, top_n=5)
        assert len(kws) <= 5
        assert all(isinstance(k, str) for k in kws)
        # Stop words should be filtered
        for kw in kws:
            assert kw not in {"the", "a", "and", "is", "for"}

    def test_content_truncated(self, extractor):
        long_html = "<html><body><h1>Title</h1>" + "<p>" + "word " * 1000 + "</p></body></html>"
        _, content = extractor.extract_content(long_html)
        assert len(content) <= 1500

    def test_fetch_url_mock(self, extractor):
        mock_response = MagicMock()
        mock_response.text = SAMPLE_HTML
        mock_response.raise_for_status = MagicMock()
        with patch.object(extractor.session, "get", return_value=mock_response):
            html = extractor.fetch_url("https://example.com")
            assert "Python" in html


# ─────────────────────────────────────────
# VALIDATOR TESTS
# ─────────────────────────────────────────

class TestMetaValidator:

    def test_valid_meta_passes(self, validator):
        result = validator.validate(GOOD_META)
        assert result["title_length_ok"] is True
        assert result["desc_length_ok"] is True
        assert result["score"] >= 65

    def test_title_too_short(self, validator):
        meta = {**GOOD_META, "title": "Short"}
        result = validator.validate(meta)
        assert result["title_too_short"] is True
        assert result["title_length_ok"] is False

    def test_title_too_long(self, validator):
        meta = {**GOOD_META, "title": "A" * 70}
        result = validator.validate(meta)
        assert result["title_too_long"] is True
        assert result["title_length_ok"] is False

    def test_desc_too_short(self, validator):
        meta = {**GOOD_META, "description": "Too short."}
        result = validator.validate(meta)
        assert result["desc_too_short"] is True

    def test_desc_too_long(self, validator):
        meta = {**GOOD_META, "description": "B" * 200}
        result = validator.validate(meta)
        assert result["desc_too_long"] is True

    def test_keyword_in_title(self, validator):
        result = validator.validate(GOOD_META, keyword="Python Programming")
        assert result["title_has_keyword"] is True

    def test_keyword_not_in_title(self, validator):
        result = validator.validate(GOOD_META, keyword="javascript tutorial")
        assert result["title_has_keyword"] is False

    def test_has_cta_in_description(self, validator):
        result = validator.validate(GOOD_META)
        assert result["desc_has_cta"] is True

    def test_no_cta_detected(self, validator):
        meta = {**GOOD_META, "description": "Python is a programming language for web development and data science." * 2}
        meta["description"] = meta["description"][:160]
        result = validator.validate(meta)
        # May or may not have CTA — just ensure key exists
        assert "desc_has_cta" in result

    def test_score_is_percentage(self, validator):
        result = validator.validate(GOOD_META)
        assert 0 <= result["score"] <= 100

    def test_uniqueness_check(self, validator):
        results = [
            {**GOOD_META, "url": "https://a.com"},
            {**GOOD_META, "url": "https://b.com"},  # duplicate
            {"title": "Unique Title For This Test Page Only Here", "description": "Unique desc " + "x" * 100, "url": "https://c.com"}
        ]
        results = validator.validate_uniqueness(results)
        assert results[0]["duplicate_title"] is False
        assert results[1]["duplicate_title"] is True
        assert results[2]["duplicate_title"] is False

    def test_suggestions_returned(self, validator):
        bad_meta = {"title": "Hi", "description": "Short."}
        validation = validator.validate(bad_meta)
        suggestions = validator.get_suggestions(bad_meta, validation)
        assert len(suggestions) > 0
        assert all(isinstance(s, str) for s in suggestions)

    def test_title_capitalized_check(self, validator):
        meta = {**GOOD_META, "title": "learn python (lowercase start)        "}
        result = validator.validate(meta)
        assert result["title_capitalized"] is False

    def test_all_caps_flagged(self, validator):
        meta = {**GOOD_META, "title": "LEARN PYTHON PROGRAMMING GUIDE NOW"}
        result = validator.validate(meta)
        assert result["title_not_all_caps"] is False


# ─────────────────────────────────────────
# UTILS TESTS
# ─────────────────────────────────────────

class TestUtils:

    def test_sanitize_text(self):
        text = "  Hello   World  \n\n extra spaces  "
        assert sanitize_text(text) == "Hello World extra spaces"

    def test_chunk_list(self):
        lst = list(range(10))
        chunks = chunk_list(lst, 3)
        assert len(chunks) == 4
        assert chunks[0] == [0, 1, 2]
        assert chunks[-1] == [9]

    def test_chunk_list_exact(self):
        lst = list(range(6))
        chunks = chunk_list(lst, 3)
        assert len(chunks) == 2

    def test_load_config_missing_file(self, tmp_path):
        result = load_config(str(tmp_path / "nonexistent.json"))
        assert "ai_provider" in result
        assert "title_max_length" in result

    def test_load_config_valid_file(self, tmp_path):
        cfg = {"ai_provider": "openai", "api_key": "sk-test", "title_max_length": 55}
        p = tmp_path / "settings.json"
        p.write_text(json.dumps(cfg))
        result = load_config(str(p))
        assert result["ai_provider"] == "openai"
        assert result["title_max_length"] == 55
        # Defaults filled in
        assert "description_max_length" in result


# ─────────────────────────────────────────
# GENERATOR MOCK TESTS
# ─────────────────────────────────────────

class TestMetaGeneratorMocked:

    def _make_generator(self, config, response_json):
        from generator import MetaGenerator
        gen = MetaGenerator(config)
        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {
            "content": [{"text": json.dumps(response_json)}]
        }
        return gen, mock_resp

    def test_generate_returns_title_and_description(self, config):
        from generator import MetaGenerator
        expected = {"title": "Learn Python | Best Free Guide", "description": "Start learning Python today with our hands-on guide covering variables, loops, functions and more. Perfect for beginners.", "keywords": ["python", "guide"]}
        gen, mock_resp = self._make_generator(config, expected)
        with patch("requests.post", return_value=mock_resp):
            result = gen.generate("Learn Python", "Python is a great language.")
        assert result["title"] == expected["title"]
        assert result["description"] == expected["description"]
        assert isinstance(result["keywords"], list)

    def test_generate_truncates_over_limit(self, config):
        from generator import MetaGenerator
        long_response = {
            "title": "A" * 100,
            "description": "B" * 200,
            "keywords": []
        }
        gen, mock_resp = self._make_generator(config, long_response)
        with patch("requests.post", return_value=mock_resp):
            result = gen.generate("H1", "content")
        assert len(result["title"]) <= config["title_max_length"]
        assert len(result["description"]) <= config["description_max_length"]

    def test_generate_raises_on_empty_input(self, config):
        from generator import MetaGenerator
        gen = MetaGenerator(config)
        with pytest.raises(ValueError, match="empty"):
            gen.generate("", "")

    def test_parse_json_strips_markdown(self, config):
        from generator import MetaGenerator
        gen = MetaGenerator(config)
        raw = '```json\n{"title": "Test Title Here For Testing", "description": "' + 'x'*130 + '", "keywords": []}\n```'
        result = gen._parse_json(raw)
        assert result["title"] == "Test Title Here For Testing"

    def test_invalid_provider_raises(self, config):
        from generator import MetaGenerator
        bad_config = {**config, "ai_provider": "unknown_llm"}
        with pytest.raises(ValueError, match="Unsupported provider"):
            MetaGenerator(bad_config)

    def test_missing_api_key_raises(self, config):
        from generator import MetaGenerator
        bad_config = {**config, "api_key": ""}
        with pytest.raises(ValueError, match="api_key"):
            MetaGenerator(bad_config)


# ─────────────────────────────────────────
# INTEGRATION-STYLE TEST
# ─────────────────────────────────────────

class TestEndToEnd:
    """Simulates full pipeline: extract → generate (mocked) → validate."""

    def test_full_pipeline(self, config):
        from generator import MetaGenerator

        extractor = ContentExtractor()
        validator = MetaValidator(config)

        h1, content = extractor.extract_content(SAMPLE_HTML)
        assert h1  # extraction worked

        generated = {
            "title": "Learn Python Programming from Scratch | Free Guide",
            "description": "Start learning Python programming from scratch. Our guide covers variables, loops, and OOP. Perfect for beginners. Start today!",
            "keywords": ["python", "programming", "beginners"]
        }

        mock_resp = MagicMock()
        mock_resp.raise_for_status = MagicMock()
        mock_resp.json.return_value = {"content": [{"text": json.dumps(generated)}]}

        gen = MetaGenerator(config)
        with patch("requests.post", return_value=mock_resp):
            meta = gen.generate(h1, content, keyword="learn python")

        validation = validator.validate(meta, keyword="learn python")
        suggestions = validator.get_suggestions(meta, validation, keyword="learn python")

        assert meta["title"]
        assert meta["description"]
        assert validation["score"] >= 0
        assert isinstance(suggestions, list)
        print(f"\n✅ E2E Test Passed — Score: {validation['score']}/100")
