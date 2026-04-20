"""Safe JSON persistence to disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def save_json_safely(path: Path, data: Any) -> None:
    """
    Write ``data`` as UTF-8 JSON with atomic replace (temp file then rename).

    Creates parent directories as needed.
    """
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    tmp.replace(path)
