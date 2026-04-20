"""Upload local files to S3 using boto3."""

from __future__ import annotations

import logging
from pathlib import Path

import boto3
from botocore.exceptions import BotoCoreError, ClientError

logger = logging.getLogger(__name__)


def upload_file_to_s3(
    local_path: Path,
    bucket: str,
    key: str,
    *,
    region_name: str | None = None,
) -> None:
    """
    Upload a file to S3 at ``s3://{bucket}/{key}``.

    Uses default boto3 credential chain when access keys are not passed explicitly.
    """
    local_path = Path(local_path)
    if not local_path.is_file():
        raise FileNotFoundError(f"Local file not found: {local_path}")

    client_kwargs: dict[str, str] = {}
    if region_name:
        client_kwargs["region_name"] = region_name

    s3 = boto3.client("s3", **client_kwargs)
    try:
        s3.upload_file(str(local_path), bucket, key)
    except (ClientError, BotoCoreError) as e:
        logger.error("S3 upload failed bucket=%s key=%s: %s", bucket, key, e)
        raise RuntimeError(f"S3 upload failed for s3://{bucket}/{key}") from e
