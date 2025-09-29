"""Counting utilities for corpus and per-document statistics."""
from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
from typing import Dict, Iterable


@dataclass
class CountingState:
    corpus_counter: Counter[str] = field(default_factory=Counter)
    document_counters: Dict[str, Counter[str]] = field(default_factory=dict)

    def add_document(self, name: str, tokens: Iterable[str]) -> None:
        counter = Counter(tokens)
        self.document_counters[name] = counter
        self.corpus_counter.update(counter)

    def document_frequency(self) -> Dict[str, int]:
        docfreq: Dict[str, int] = defaultdict(int)
        for counter in self.document_counters.values():
            for token in counter:
                docfreq[token] += 1
        return dict(docfreq)
