"""
extractor.py - Content Extraction Module
Extracts H1, paragraphs, and keywords from HTML pages or URLs.
"""

import re
import requests
from bs4 import BeautifulSoup
from typing import Tuple, List, Optional
import logging

logger = logging.getLogger(__name__)


class ContentExtractor:
    """Extracts SEO-relevant content from HTML pages."""

    def __init__(self, timeout: int = 15):
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (compatible; MetaTagBot/1.0; +https://github.com/ai-meta-generator)"
        })

    def fetch_url(self, url: str) -> str:
        """Fetch HTML content from a URL."""
        try:
            response = self.session.get(url, timeout=self.timeout)
            response.raise_for_status()
            return response.text
        except requests.RequestException as e:
            logger.error(f"Failed to fetch {url}: {e}")
            raise

    def extract_content(self, html: str) -> Tuple[str, str]:
        """
        Extract H1 heading and main content from HTML.
        Returns: (h1_text, content_text)
        """
        soup = BeautifulSoup(html, "html.parser")

        # Remove unwanted tags
        for tag in soup(["script", "style", "nav", "footer", "header", "aside", "form"]):
            tag.decompose()

        # Extract H1
        h1_tag = soup.find("h1")
        h1 = h1_tag.get_text(strip=True) if h1_tag else ""

        # If no H1, try title tag
        if not h1:
            title_tag = soup.find("title")
            h1 = title_tag.get_text(strip=True) if title_tag else ""

        # Extract main content (try article/main first, then all paragraphs)
        main_content = soup.find("article") or soup.find("main") or soup.find("div", class_=re.compile(r"content|main|article", re.I))

        if main_content:
            paragraphs = main_content.find_all("p")
        else:
            paragraphs = soup.find_all("p")

        content = " ".join(p.get_text(strip=True) for p in paragraphs if len(p.get_text(strip=True)) > 30)

        # Truncate to 1500 chars for API efficiency
        content = content[:1500]

        logger.debug(f"Extracted H1: '{h1[:50]}' | Content: {len(content)} chars")
        return h1, content

    def extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        """
        Simple keyword extraction based on word frequency.
        Filters out common stop words.
        """
        stop_words = {
            "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
            "for", "of", "with", "by", "from", "is", "are", "was", "were",
            "be", "been", "have", "has", "had", "do", "does", "did", "will",
            "would", "could", "should", "may", "might", "this", "that", "these",
            "those", "it", "its", "we", "you", "they", "he", "she", "i", "my",
            "your", "our", "their", "not", "no", "so", "if", "as", "than",
            "then", "can", "all", "also", "more", "about", "what", "how"
        }

        words = re.findall(r"\b[a-zA-Z]{3,}\b", text.lower())
        freq = {}
        for word in words:
            if word not in stop_words:
                freq[word] = freq.get(word, 0) + 1

        sorted_words = sorted(freq.items(), key=lambda x: x[1], reverse=True)
        return [word for word, _ in sorted_words[:top_n]]

    def extract_from_file(self, filepath: str) -> Tuple[str, str]:
        """Extract content from a local HTML file."""
        with open(filepath, "r", encoding="utf-8") as f:
            html = f.read()
        return self.extract_content(html)

    def extract_meta_existing(self, html: str) -> dict:
        """Extract existing meta tags from HTML (for comparison)."""
        soup = BeautifulSoup(html, "html.parser")
        existing = {
            "title": "",
            "description": "",
            "keywords": ""
        }

        title_tag = soup.find("title")
        if title_tag:
            existing["title"] = title_tag.get_text(strip=True)

        desc_tag = soup.find("meta", attrs={"name": re.compile(r"description", re.I)})
        if desc_tag:
            existing["description"] = desc_tag.get("content", "")

        kw_tag = soup.find("meta", attrs={"name": re.compile(r"keywords", re.I)})
        if kw_tag:
            existing["keywords"] = kw_tag.get("content", "")

        return existing
