"""CSV writer for word frequency tables."""
from __future__ import annotations

import csv
import functools
from pathlib import Path
from typing import Dict, List, Sequence


def write_word_counts(
    output_path: Path,
    corpus_counter: Dict[str, int],
    document_frequency: Dict[str, int],
    document_counters: Dict[str, Dict[str, int]],
    column_order: Sequence[str],
    sort_spec: Sequence[str] | None = None,
) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = ["단어", "빈도", "출현문서수", *column_order]
    rows = _build_rows(
        corpus_counter,
        document_frequency,
        document_counters,
        column_order,
        sort_spec or ("빈도:desc", "출현문서수:desc", "단어:asc"),
    )

    with output_path.open("w", encoding="utf-8", newline="") as csvfile:
        writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _build_rows(
    corpus_counter: Dict[str, int],
    document_frequency: Dict[str, int],
    document_counters: Dict[str, Dict[str, int]],
    column_order: Sequence[str],
    sort_spec: Sequence[str],
) -> List[Dict[str, int | str]]:
    parsed_spec = [_parse_sort_clause(clause) for clause in sort_spec]
    tokens = list(corpus_counter.keys())

    def compare(a: str, b: str) -> int:
        for field, descending in parsed_spec:
            value_a = _value_for_field(a, field, corpus_counter, document_frequency)
            value_b = _value_for_field(b, field, corpus_counter, document_frequency)
            if value_a == value_b:
                continue
            if isinstance(value_a, str) and isinstance(value_b, str):
                if value_a < value_b:
                    return -1 if not descending else 1
                return 1 if not descending else -1
            # Numeric comparison
            if value_a < value_b:
                return -1 if not descending else 1
            return 1 if not descending else -1
        return 0

    sorted_tokens = sorted(tokens, key=functools.cmp_to_key(compare))

    rows: List[Dict[str, int | str]] = []
    for token in sorted_tokens:
        row: Dict[str, int | str] = {
            "단어": token,
            "빈도": corpus_counter.get(token, 0),
            "출현문서수": document_frequency.get(token, 0),
        }
        for column in column_order:
            row[column] = document_counters.get(column, {}).get(token, 0)
        rows.append(row)
    return rows


def _parse_sort_clause(clause: str) -> tuple[str, bool]:
    if ":" in clause:
        field, direction = clause.split(":", 1)
        descending = direction.strip().lower() == "desc"
    else:
        field = clause
        descending = False
    return field.strip(), descending


def _value_for_field(
    token: str,
    field: str,
    corpus_counter: Dict[str, int],
    document_frequency: Dict[str, int],
) -> int | str:
    if field == "단어":
        return token
    if field == "빈도":
        return corpus_counter.get(token, 0)
    if field == "출현문서수":
        return document_frequency.get(token, 0)
    return 0
