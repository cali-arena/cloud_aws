"""Path helpers: S3 bronze keys and local tmp layout."""

from __future__ import annotations

import re
from pathlib import Path


def normalize_path_segment(segment: str) -> str:
    """
    Normalize a source or dataset label for S3 keys and local folders.

    Lowercases, trims, and replaces unsafe characters with a single underscore.
    """
    s = segment.lower().strip()
    s = re.sub(r"[^a-z0-9._-]+", "_", s)
    s = re.sub(r"_+", "_", s).strip("_")
    return s or "unknown"


def local_bronze_tmp_path(
    source: str,
    dataset: str,
    ingestion_date: str,
    *,
    base_dir: str | Path = "tmp",
) -> Path:
    """
    Local JSON path: ``{base}/{source}/{dataset}_{ingestion_date}.json``.

    ``source`` and ``dataset`` are normalized before use.
    """
    norm_src = normalize_path_segment(source)
    norm_ds = normalize_path_segment(dataset)
    file_name = f"{norm_ds}_{ingestion_date}.json"
    return Path(base_dir) / norm_src / file_name


def generate_s3_bronze_key(
    source: str,
    dataset: str,
    ingestion_date: str,
    file_name: str,
) -> str:
    """
    Build the bronze S3 object key:

    ``bronze/<source>/<dataset>/ingestion_date=YYYY-MM-DD/<file_name>``
    """
    norm_src = normalize_path_segment(source)
    norm_ds = normalize_path_segment(dataset)
    safe_file = Path(file_name).name.lower()
    return (
        f"bronze/{norm_src}/{norm_ds}/ingestion_date={ingestion_date}/{safe_file}"
    )
