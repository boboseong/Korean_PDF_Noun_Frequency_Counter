"""Tokenizer factory supporting Mecab/Khaiii/OKT with graceful fallbacks."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from typing import Iterable, List, Sequence, Tuple


Token = Tuple[str, str]

LOGGER = logging.getLogger(__name__)


class TokenizerProtocol:
    """Simple protocol for tokenizers."""

    def tokenize(self, text: str) -> Sequence[Token]:  # pragma: no cover - protocol definition
        raise NotImplementedError


@dataclass
class TokenizerConfig:
    name: str = "mecab"
    include_pos: Iterable[str] = ("NNG", "NNP")
    exclude_pos: Iterable[str] = ("NNB", "NR", "XSN")


def create_tokenizer(config: TokenizerConfig) -> TokenizerProtocol:
    name = (config.name or "mecab").lower()
    if name == "mecab":
        tokenizer = _try_create_mecab()
        if tokenizer:
            return tokenizer
        LOGGER.warning("Falling back to simple tokenizer because MeCab is unavailable.")
        return SimpleTokenizer()
    if name == "khaiii":
        tokenizer = _try_create_khaiii()
        if tokenizer:
            return tokenizer
        LOGGER.warning("Falling back to simple tokenizer because Khaiii is unavailable.")
        return SimpleTokenizer()
    if name == "okt":
        tokenizer = _try_create_okt()
        if tokenizer:
            return tokenizer
        LOGGER.warning("Falling back to simple tokenizer because OKT is unavailable.")
        return SimpleTokenizer()
    LOGGER.warning("Unknown tokenizer '%s', using simple tokenizer.", config.name)
    return SimpleTokenizer()


class SimpleTokenizer(TokenizerProtocol):
    """Whitespace tokenizer that marks tokens as NNG.

    This is not linguistically accurate but allows the pipeline to run when
    external morphological analyzers are not installed. Each whitespace token
    is tagged as an NNG noun.
    """

    def tokenize(self, text: str) -> Sequence[Token]:
        return [(token, "NNG") for token in text.split() if token]


class MecabTokenizer(TokenizerProtocol):
    def __init__(self) -> None:
        try:
            from konlpy.tag import Mecab  # type: ignore
        except (ImportError, OSError) as exc:  # pragma: no cover - import guard
            raise RuntimeError("konlpy with MeCab is not installed") from exc
        self.mecab = Mecab()

    def tokenize(self, text: str) -> Sequence[Token]:
        return list(self.mecab.pos(text))


class KhaiiiTokenizer(TokenizerProtocol):
    def __init__(self) -> None:
        try:
            from khaiii import KhaiiiApi  # type: ignore
        except ImportError as exc:  # pragma: no cover - import guard
            raise RuntimeError("khaiii is not installed") from exc
        self.api = KhaiiiApi()

    def tokenize(self, text: str) -> Sequence[Token]:
        results: List[Token] = []
        for word in self.api.analyze(text):
            for morph in word.morphs:
                results.append((morph.lex, morph.tag))
        return results


class OktTokenizer(TokenizerProtocol):
    def __init__(self) -> None:
        try:
            from konlpy.tag import Okt  # type: ignore
        except ImportError as exc:  # pragma: no cover - import guard
            raise RuntimeError("konlpy with Okt is not installed") from exc
        self.okt = Okt()

    def tokenize(self, text: str) -> Sequence[Token]:
        return list(self.okt.pos(text, stem=True))


def _try_create_mecab() -> TokenizerProtocol | None:
    try:
        return MecabTokenizer()
    except RuntimeError as exc:
        LOGGER.debug("Failed to create MeCab tokenizer: %s", exc)
        return None


def _try_create_khaiii() -> TokenizerProtocol | None:
    try:
        return KhaiiiTokenizer()
    except RuntimeError as exc:
        LOGGER.debug("Failed to create Khaiii tokenizer: %s", exc)
        return None


def _try_create_okt() -> TokenizerProtocol | None:
    try:
        return OktTokenizer()
    except RuntimeError as exc:
        LOGGER.debug("Failed to create Okt tokenizer: %s", exc)
        return None


def filter_tokens(tokens: Sequence[Token], include_pos: Iterable[str], exclude_pos: Iterable[str]) -> List[str]:
    include = {pos.upper() for pos in include_pos}
    exclude = {pos.upper() for pos in exclude_pos}
    filtered: List[str] = []
    for token, pos in tokens:
        upos = pos.upper()
        if include and upos not in include:
            continue
        if exclude and upos in exclude:
            continue
        filtered.append(token)
    return filtered
