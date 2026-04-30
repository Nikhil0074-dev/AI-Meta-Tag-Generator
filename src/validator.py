"""
validator.py - SEO Validation Module
Validates meta tags against SEO best practices and rules.
"""

import re
import logging
from typing import Optional

logger = logging.getLogger(__name__)

STOP_WORDS = {
    "a", "an", "the", "and", "or", "but", "in", "on", "at", "to",
    "for", "of", "with", "by", "from", "is", "are", "was", "were"
}

POWER_WORDS = [
    "best", "top", "guide", "learn", "free", "easy", "ultimate",
    "complete", "how to", "tips", "proven", "step-by-step", "expert",
    "fast", "simple", "official", "trusted", "powerful", "essential"
]

CTA_PHRASES = [
    "learn", "discover", "explore", "find out", "get started", "start",
    "try", "see", "read", "download", "sign up", "join", "shop", "buy",
    "check out", "visit", "click", "today", "now", "here"
]


class MetaValidator:
    """Validates SEO meta tags against best practice rules."""

    def __init__(self, config: dict):
        self.title_min = config.get("title_min_length", 40)
        self.title_max = config.get("title_max_length", 60)
        self.desc_min = config.get("description_min_length", 120)
        self.desc_max = config.get("description_max_length", 160)

    def validate(self, meta: dict, keyword: Optional[str] = None) -> dict:
        """
        Run full validation on generated meta tags.
        Returns a dict with all check results and an overall score.
        """
        title = meta.get("title", "")
        description = meta.get("description", "")

        checks = {}

        # --- Title checks ---
        title_len = len(title)
        checks["title_length_ok"] = self.title_min <= title_len <= self.title_max
        checks["title_length"] = title_len
        checks["title_too_short"] = title_len < self.title_min
        checks["title_too_long"] = title_len > self.title_max

        checks["title_capitalized"] = bool(title and title[0].isupper())
        checks["title_no_duplicate_words"] = self._no_duplicate_words(title)
        checks["title_has_power_word"] = self._has_power_word(title)
        checks["title_not_all_caps"] = not title.isupper()
        checks["title_no_special_chars"] = not bool(re.search(r"[<>\"{}|\\^`]", title))

        if keyword:
            checks["title_has_keyword"] = keyword.lower() in title.lower()
        else:
            checks["title_has_keyword"] = None  # N/A

        # --- Description checks ---
        desc_len = len(description)
        checks["desc_length_ok"] = self.desc_min <= desc_len <= self.desc_max
        checks["desc_length"] = desc_len
        checks["desc_too_short"] = desc_len < self.desc_min
        checks["desc_too_long"] = desc_len > self.desc_max

        checks["desc_has_cta"] = self._has_cta(description)
        checks["desc_no_duplicate_words"] = self._no_duplicate_words(description)
        checks["desc_not_all_caps"] = not description.isupper()
        checks["desc_ends_properly"] = description.strip()[-1] in ".!?" if description.strip() else False

        if keyword:
            checks["desc_has_keyword"] = keyword.lower() in description.lower()
        else:
            checks["desc_has_keyword"] = None

        # --- Overall score (out of 100) ---
        scoreable = {k: v for k, v in checks.items()
                     if isinstance(v, bool) and v is not None}
        passed = sum(1 for v in scoreable.values() if v)
        total = len(scoreable)
        checks["score"] = round((passed / total) * 100) if total else 0
        checks["passed"] = passed
        checks["total_checks"] = total

        # Convenience aliases
        checks["title_ok"] = checks["title_length_ok"]
        checks["description_ok"] = checks["desc_length_ok"]

        return checks

    def validate_uniqueness(self, results: list) -> list:
        """
        Check for duplicate titles/descriptions across a batch.
        Adds 'duplicate_title' and 'duplicate_desc' flags to each result.
        """
        titles_seen = {}
        descs_seen = {}

        for i, r in enumerate(results):
            t = r.get("title", "").lower().strip()
            d = r.get("description", "").lower().strip()

            r["duplicate_title"] = t in titles_seen
            r["duplicate_desc"] = d in descs_seen

            if t:
                titles_seen[t] = i
            if d:
                descs_seen[d] = i

        dupes_t = sum(1 for r in results if r.get("duplicate_title"))
        dupes_d = sum(1 for r in results if r.get("duplicate_desc"))
        logger.info(f"Uniqueness check: {dupes_t} duplicate titles, {dupes_d} duplicate descriptions")
        return results

    def get_suggestions(self, meta: dict, validation: dict, keyword: Optional[str] = None) -> list:
        """Return human-readable improvement suggestions."""
        suggestions = []
        title = meta.get("title", "")
        description = meta.get("description", "")

        if validation.get("title_too_short"):
            suggestions.append(f"Title is too short ({len(title)} chars). Aim for {self.title_min}–{self.title_max} chars.")
        if validation.get("title_too_long"):
            suggestions.append(f"Title is too long ({len(title)} chars). Keep it under {self.title_max} chars.")
        if not validation.get("title_has_power_word"):
            suggestions.append("Add a power word to the title (e.g., 'best', 'ultimate', 'guide').")
        if keyword and not validation.get("title_has_keyword"):
            suggestions.append(f"Include target keyword '{keyword}' in the title.")

        if validation.get("desc_too_short"):
            suggestions.append(f"Description is too short ({len(description)} chars). Aim for {self.desc_min}–{self.desc_max} chars.")
        if validation.get("desc_too_long"):
            suggestions.append(f"Description is too long ({len(description)} chars). Keep it under {self.desc_max} chars.")
        if not validation.get("desc_has_cta"):
            suggestions.append("Add a call-to-action to the description (e.g., 'Learn more', 'Get started today').")
        if not validation.get("desc_ends_properly"):
            suggestions.append("End the description with punctuation (period, exclamation, or question mark).")
        if keyword and not validation.get("desc_has_keyword"):
            suggestions.append(f"Include target keyword '{keyword}' in the description.")

        return suggestions

    def _has_power_word(self, text: str) -> bool:
        text_lower = text.lower()
        return any(pw in text_lower for pw in POWER_WORDS)

    def _has_cta(self, text: str) -> bool:
        text_lower = text.lower()
        return any(cta in text_lower for cta in CTA_PHRASES)

    def _no_duplicate_words(self, text: str) -> bool:
        words = [w.lower() for w in re.findall(r"\b\w{4,}\b", text)
                 if w.lower() not in STOP_WORDS]
        return len(words) == len(set(words))
