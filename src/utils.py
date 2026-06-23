"""Small, dependency-light helpers."""

from __future__ import annotations

import json
import re
from functools import lru_cache
from typing import Any

from .config import get_settings

DATA_DIR = get_settings().data_dir


@lru_cache(maxsize=16)
def load_json_records(filename: str) -> list[dict[str, Any]]:
    """Load and cache a JSON fixture containing a list of records."""
    return json.loads((DATA_DIR / filename).read_text(encoding="utf-8"))


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9']+", text.lower())


def compact(text: str, limit: int = 180) -> str:
    normalized = " ".join(text.split())
    return normalized if len(normalized) <= limit else normalized[: limit - 3].rstrip() + "..."
