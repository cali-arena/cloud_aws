import json
import io
import boto3
from typing import Any
import pandas as pd
from src.config import get_settings
from src.utils.logger import log

class S3Storage:
    def __init__(self):
        self.settings = get_settings()
        self.client = boto3.client(
            's3',
            aws_access_key_id=self.settings.aws_access_key_id,
            aws_secret_access_key=self.settings.aws_secret_access_key,
            region_name=self.settings.aws_default_region
        )
        self.bucket = self.settings.s3_bucket_name

    def upload_json(self, path: str, data: Any):
        try:
            body = json.dumps(data)
            self.client.put_object(Bucket=self.bucket, Key=path, Body=body.encode('utf-8'))
            log.info(f"[S3] Uploaded JSON to s3://{self.bucket}/{path}")
        except Exception as e:
            log.error(f"[S3] Failed to upload JSON {path}: {e}")
            if self.settings.execution_mode == 'S3':
                raise

    def upload_csv(self, path: str, df: pd.DataFrame):
        try:
            csv_buffer = io.StringIO()
            df.to_csv(csv_buffer, index=False)
            self.client.put_object(Bucket=self.bucket, Key=path, Body=csv_buffer.getvalue().encode('utf-8'))
            log.info(f"[S3] Uploaded CSV to s3://{self.bucket}/{path}")
        except Exception as e:
            log.error(f"[S3] Failed to upload CSV {path}: {e}")
            if self.settings.execution_mode == 'S3':
                raise
            
    def read_json(self, path: str) -> Any:
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=path)
            data = json.loads(obj['Body'].read().decode('utf-8'))
            log.info(f"[S3] Read JSON from s3://{self.bucket}/{path}")
            return data
        except Exception as e:
            log.error(f"[S3] Failed to read JSON {path}: {e}")
            return None

    def read_csv(self, path: str) -> pd.DataFrame:
        try:
            return self.download_csv(path)
        except Exception as e:
            log.error(f"[S3] Failed to read CSV {path}: {e}")
            return pd.DataFrame()

    def download_text(self, path: str) -> str:
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=path)
            log.info(f"[S3] Downloaded text from s3://{self.bucket}/{path}")
            return obj['Body'].read().decode('utf-8')
        except Exception as e:
            log.error(f"[S3] Failed to download text {path}: {e}")
            if self.settings.execution_mode == 'S3':
                raise
            return ""

    def download_csv(self, path: str) -> pd.DataFrame:
        try:
            obj = self.client.get_object(Bucket=self.bucket, Key=path)
            df = pd.read_csv(io.BytesIO(obj['Body'].read()))
            log.info(f"[S3] Downloaded CSV from s3://{self.bucket}/{path}")
            return df
        except Exception as e:
            log.error(f"[S3] Failed to download CSV {path}: {e}")
            if self.settings.execution_mode == 'S3':
                raise
            return pd.DataFrame()

    def object_exists(self, path: str) -> bool:
        try:
            self.client.head_object(Bucket=self.bucket, Key=path)
            return True
        except Exception:
            return False

    def list_prefix(self, prefix: str) -> list:
        try:
            res = self.client.list_objects_v2(Bucket=self.bucket, Prefix=prefix)
            if 'Contents' in res:
                return [item['Key'] for item in res['Contents']]
            return []
        except Exception as e:
            log.error(f"[S3] Failed to list prefix {prefix}: {e}")
            return []
