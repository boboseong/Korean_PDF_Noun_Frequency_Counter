"""Filename sanitisation utilities."""
from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, Iterable, Tuple


def sanitize_filename(name: str) -> str:
    base = re.sub(r"[^0-9A-Za-z가-힣]+", "_", name)
    base = re.sub(r"_+", "_", base).strip("_")
    return base or "file"


def assign_safe_names(paths: Iterable[Path]) -> Tuple[Dict[str, str], Dict[Path, str]]:
    safe_to_original: Dict[str, str] = {}
    path_to_safe: Dict[Path, str] = {}
    for path in paths:
        original = path.stem
        safe = sanitize_filename(original)
        candidate = safe
        suffix = 1
        while candidate in safe_to_original and safe_to_original[candidate] != original:
            suffix += 1
            candidate = f"{safe}_{suffix}"
        safe_to_original[candidate] = original
        path_to_safe[path] = candidate
    return safe_to_original, path_to_safe


def build_filename_map(paths: Iterable[Path]) -> Dict[str, str]:
    mapping, _ = assign_safe_names(paths)
    return mapping


def save_filename_map(mapping: Dict[str, str], path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        json.dump(mapping, f, ensure_ascii=False, indent=2)
