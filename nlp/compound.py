"""Utilities for creating compound nouns from morphological tokens."""
from __future__ import annotations

from typing import Iterable, List, Sequence, Tuple

from .tokenize_mecab import Token


def extract_nouns_and_compounds(
    tokens: Sequence[Token],
    include_pos: Iterable[str],
    exclude_pos: Iterable[str],
    max_len: int = 3,
) -> tuple[list[str], list[str]]:
    include = {pos.upper() for pos in include_pos}
    exclude = {pos.upper() for pos in exclude_pos}
    singles: list[str] = []
    compounds: list[str] = []
    current_run: list[str] = []

    def flush_run() -> None:
        nonlocal current_run
        if current_run:
            singles.extend(current_run)
            compounds.extend(generate_compounds(current_run, max_len))
            current_run = []

    for token, pos in tokens:
        upos = pos.upper()
        if include and upos not in include:
            flush_run()
            continue
        if exclude and upos in exclude:
            flush_run()
            continue
        cleaned = token.replace(" ", "")
        if not cleaned:
            flush_run()
            continue
        current_run.append(cleaned)
    flush_run()
    return singles, compounds


def generate_compounds(tokens: Sequence[str], max_len: int = 3) -> List[str]:
    if max_len < 2:
        return []
    compounds: list[str] = []
    n = len(tokens)
    for i in range(n):
        for length in range(2, max_len + 1):
            if i + length > n:
                break
            window = tokens[i : i + length]
            compound = _join_compound(window)
            if compound:
                compounds.append(compound)
    return compounds


def _join_compound(parts: Sequence[str]) -> str:
    compound = "".join(part.replace("-", "").replace("/", "") for part in parts)
    return compound
