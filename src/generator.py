"""
generator.py - AI Meta Tag Generation Module
Supports Claude (Anthropic) and OpenAI GPT-4o APIs.
"""

import json
import re
import logging
import requests
from typing import Optional

logger = logging.getLogger(__name__)


class MetaGenerator:
    """
    Generates SEO-optimized meta titles and descriptions using LLM APIs.
    Supports: Anthropic Claude, OpenAI GPT-4o, Google Gemini (via REST)
    """

    PROVIDERS = ["claude", "openai", "gemini"]

    def __init__(self, config: dict):
        self.config = config
        self.provider = config.get("ai_provider", "claude").lower()
        self.title_max = config.get("title_max_length", 60)
        self.desc_max = config.get("description_max_length", 160)
        self.style = config.get("seo_style", "standard")
        self.brand = config.get("brand_name", "")
        self.api_key = config.get("api_key", "")

        if self.provider not in self.PROVIDERS:
            raise ValueError(f"Unsupported provider '{self.provider}'. Choose from: {self.PROVIDERS}")

        if not self.api_key:
            raise ValueError("api_key is missing from config/settings.json")

        logger.info(f"MetaGenerator initialized with provider: {self.provider}")

    def _build_prompt(self, h1: str, content: str, keyword: Optional[str] = None) -> str:
        """Build the LLM prompt for meta generation."""

        style_instructions = {
            "standard": "Write balanced, informative meta tags that are clear and compelling.",
            "aggressive": "Prioritize the target keyword prominently at the start. Use strong action words. Be direct and urgent.",
            "brand": f'Include the brand name "{self.brand}" naturally in the meta title (e.g., "Topic | {self.brand}").',
            "conversational": "Use a conversational tone. Consider phrasing the title as a relatable question or statement.",
            "ecommerce": "Focus on product benefits, value, and a clear purchase intent call-to-action."
        }.get(self.style, "Write balanced, informative meta tags.")

        keyword_line = f"Target keyword: {keyword}" if keyword else "No specific target keyword provided — infer the main topic."

        return f"""You are an expert SEO copywriter with 10+ years of experience.
Generate a highly optimized meta title and meta description for the following webpage.

--- PAGE DETAILS ---
H1 Heading: {h1}
Content Preview: {content[:800]}
{keyword_line}

--- RULES ---
1. Meta title: {self.title_max} characters MAX (aim for {self.title_max - 15}–{self.title_max} chars)
2. Meta description: {self.desc_max} characters MAX (aim for {self.desc_max - 25}–{self.desc_max} chars)
3. Naturally include the target keyword in both title and description
4. {style_instructions}
5. Description must end with a clear, natural call-to-action
6. Never keyword-stuff — write for humans first, search engines second
7. Make the description genuinely enticing so users want to click

--- OUTPUT FORMAT ---
Respond ONLY with a valid JSON object. No markdown, no explanation, no extra text:
{{"title": "your meta title here", "description": "your meta description here", "keywords": ["keyword1", "keyword2", "keyword3"]}}"""

    def _call_claude(self, prompt: str) -> dict:
        """Call Anthropic Claude API."""
        response = requests.post(
            "https://api.anthropic.com/v1/messages",
            headers={
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json"
            },
            json={
"model": "claude-3-5-sonnet-20241022",
                "max_tokens": 512,
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        raw_text = data["content"][0]["text"]
        return self._parse_json(raw_text)

    def _call_openai(self, prompt: str) -> dict:
        """Call OpenAI GPT-4o API."""
        response = requests.post(
            "https://api.openai.com/v1/chat/completions",
            headers={
                "Authorization": f"Bearer {self.api_key}",
                "Content-Type": "application/json"
            },
            json={
                "model": "gpt-4o",
                "max_tokens": 512,
                "temperature": 0.7,
                "messages": [{"role": "user", "content": prompt}]
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        raw_text = data["choices"][0]["message"]["content"]
        return self._parse_json(raw_text)

    def _call_gemini(self, prompt: str) -> dict:
        """Call Google Gemini API."""
        url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-pro:generateContent?key={self.api_key}"
        response = requests.post(
            url,
            json={
                "contents": [{"parts": [{"text": prompt}]}],
                "generationConfig": {"maxOutputTokens": 512, "temperature": 0.7}
            },
            timeout=30
        )
        response.raise_for_status()
        data = response.json()
        raw_text = data["candidates"][0]["content"]["parts"][0]["text"]
        return self._parse_json(raw_text)

    def _parse_json(self, text: str) -> dict:
        """Parse JSON from LLM response, handling markdown fences."""
        # Strip markdown code fences if present
        clean = re.sub(r"```(?:json)?", "", text).strip().rstrip("```").strip()

        # Find JSON object in case there's extra text
        match = re.search(r"\{.*\}", clean, re.DOTALL)
        if match:
            clean = match.group(0)

        try:
            return json.loads(clean)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse JSON: {e}\nRaw text: {text[:200]}")
            raise ValueError(f"LLM returned invalid JSON: {e}")

    def generate(self, h1: str, content: str, keyword: Optional[str] = None) -> dict:
        """
        Generate meta tags for a single page.
        Returns dict with: title, description, keywords
        """
        if not h1.strip() and not content.strip():
            raise ValueError("Both H1 and content are empty — cannot generate meta tags.")

        prompt = self._build_prompt(h1, content, keyword)

        logger.info(f"Calling {self.provider} API for: {h1[:50]}")

        if self.provider == "claude":
            result = self._call_claude(prompt)
        elif self.provider == "openai":
            result = self._call_openai(prompt)
        elif self.provider == "gemini":
            result = self._call_gemini(prompt)
        else:
            raise ValueError(f"Unknown provider: {self.provider}")

        # Ensure required fields exist
        if "title" not in result or "description" not in result:
            raise ValueError("LLM response missing 'title' or 'description' fields.")

        # Truncate to max lengths as safety net
        result["title"] = result["title"][:self.title_max]
        result["description"] = result["description"][:self.desc_max]
        result["keywords"] = result.get("keywords", [])

        logger.info(f"Generated: '{result['title'][:50]}...' ({len(result['title'])} chars)")
        return result

    def generate_batch(self, pages: list, delay_ms: int = 800) -> list:
        """
        Generate meta tags for multiple pages.
        pages: list of dicts with keys: h1, content, url, keyword (optional)
        """
        import time
        results = []
        for i, page in enumerate(pages):
            try:
                meta = self.generate(
                    h1=page.get("h1", ""),
                    content=page.get("content", ""),
                    keyword=page.get("keyword", "")
                )
                results.append({"url": page.get("url", ""), **meta, "status": "success"})
            except Exception as e:
                logger.error(f"Error on page {i+1}: {e}")
                results.append({"url": page.get("url", ""), "status": "error", "error": str(e)})

            if i < len(pages) - 1:
                time.sleep(delay_ms / 1000)

        return results
