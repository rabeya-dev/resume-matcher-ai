"""Canonical skill extraction and normalization using safe token lookarounds."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Dict, List, Optional, Tuple

DEFAULT_TAXONOMY_PATH = Path(__file__).resolve().parents[3] / "data" / "taxonomy.json"

# Safe token boundaries keeping punctuation skills intact (C++, C#, .NET, Node.js)
# while allowing sentence-ending periods (e.g., "CSS.").
_LEFT_BOUNDARY = r"(?<![A-Za-z0-9_+#.])"
_RIGHT_BOUNDARY = r"(?![A-Za-z0-9_+#]|\.[A-Za-z0-9_])"


def load_taxonomy(path: Optional[Path | str] = None) -> Dict[str, List[str]]:
    """Load canonical skill -> list of alias strings from JSON."""
    taxonomy_file = Path(path) if path is not None else DEFAULT_TAXONOMY_PATH
    with taxonomy_file.open("r", encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict):
        raise ValueError("Taxonomy JSON must be a mapping of canonical skill to alias list.")
    return data


def _build_compiled_patterns(
    taxonomy: Dict[str, List[str]],
) -> List[Tuple[str, str, re.Pattern[str]]]:
    """Build case-insensitive regex patterns sorted longest-alias-first."""
    entries: List[Tuple[str, str]] = []
    for canonical, aliases in taxonomy.items():
        for alias in aliases:
            cleaned = alias.strip()
            if cleaned:
                entries.append((canonical, cleaned))

    # Match longer/more specific aliases first (e.g., "node js" before "js").
    entries.sort(key=lambda item: len(item[1]), reverse=True)

    compiled: List[Tuple[str, str, re.Pattern[str]]] = []
    for canonical, alias in entries:
        escaped = re.escape(alias)
        pattern = re.compile(f"{_LEFT_BOUNDARY}{escaped}{_RIGHT_BOUNDARY}", re.IGNORECASE)
        compiled.append((canonical, alias, pattern))
    return compiled


_DEFAULT_TAXONOMY = load_taxonomy()
_DEFAULT_PATTERNS = _build_compiled_patterns(_DEFAULT_TAXONOMY)


def extract_skills(
    text: str,
    taxonomy: Optional[Dict[str, List[str]]] = None,
) -> Dict[str, List[str]]:
    """Extract normalized canonical skills and raw matched aliases from text."""
    if not text or not isinstance(text, str):
        return {"canonical_skills": [], "matched_aliases": []}

    patterns = _DEFAULT_PATTERNS if taxonomy is None else _build_compiled_patterns(taxonomy)

    canonical_set = set()
    matched_aliases_set = set()
    claimed_spans: List[Tuple[int, int]] = []

    for canonical, _alias_key, pattern in patterns:
        for match in pattern.finditer(text):
            start, end = match.span()
            if any(start < c_end and end > c_start for c_start, c_end in claimed_spans):
                continue
            claimed_spans.append((start, end))
            canonical_set.add(canonical)
            matched_aliases_set.add(match.group(0))

    return {
        "canonical_skills": sorted(canonical_set),
        "matched_aliases": sorted(matched_aliases_set),
    }