"""Text normalization utilities for the noun frequency counter."""
from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass


@dataclass
class NormalizationConfig:
    unicode_form: str = "NFKC"
    lowercase_english: bool = True
    remove_punctuation: bool = True
    collapse_spaces: bool = True
    exclude_numeric_only: bool = True
    include_mixed_alnum: bool = True


class Normalizer:
    """Apply the normalization pipeline described in the functional spec."""

    def __init__(self, config: NormalizationConfig | None = None) -> None:
        self.config = config or NormalizationConfig()

    def normalize_text(self, text: str) -> str:
        cfg = self.config
        if cfg.unicode_form:
            try:
                text = unicodedata.normalize(cfg.unicode_form, text)
            except ValueError:
                # Fallback to NFC when the requested form is invalid
                text = unicodedata.normalize("NFC", text)
        if cfg.lowercase_english:
            text = re.sub(r"[A-Z]", lambda m: m.group(0).lower(), text)
        if cfg.remove_punctuation:
            text = self._remove_punctuation(text)
        if cfg.collapse_spaces:
            text = re.sub(r"\s+", " ", text)
        return text.strip()

    def filter_tokens(self, tokens: list[str]) -> list[str]:
        """Remove tokens that should be excluded according to the config."""
        cfg = self.config
        if not cfg.exclude_numeric_only:
            return tokens
        filtered: list[str] = []
        for token in tokens:
            if not token:
                continue
            if token.isdigit():
                continue
            if not cfg.include_mixed_alnum and re.fullmatch(r"[0-9A-Za-z]+", token):
                continue
            filtered.append(token)
        return filtered

    @staticmethod
    def _remove_punctuation(text: str) -> str:
        builder: list[str] = []
        for ch in text:
            category = unicodedata.category(ch)
            if category.startswith("P"):
                builder.append(" ")
            else:
                builder.append(ch)
        return "".join(builder)
