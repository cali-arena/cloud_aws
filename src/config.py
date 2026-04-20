import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

_ROOT = Path(__file__).resolve().parent.parent
load_dotenv(_ROOT / ".env")

@dataclass(frozen=True)
class Settings:
    aws_access_key_id: str
    aws_secret_access_key: str
    aws_default_region: str
    s3_bucket_name: str
    alpha_vantage_api_key: str
    execution_mode: str # 'S3' or 'LOCAL_FALLBACK'
    
    @classmethod
    def from_env(cls) -> "Settings":
        mode = os.getenv("EXECUTION_MODE", "S3").upper()
        if mode not in ["S3", "LOCAL_FALLBACK"]:
            mode = "S3"
            
        return cls(
            aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", ""),
            aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", ""),
            aws_default_region=os.getenv("AWS_DEFAULT_REGION", "us-east-1"),
            s3_bucket_name=os.getenv("S3_BUCKET_NAME", ""),
            alpha_vantage_api_key=os.getenv("ALPHA_VANTAGE_API_KEY", ""),
            execution_mode=mode,
        )

def get_settings() -> Settings:
    return Settings.from_env()

def get_project_root() -> Path:
    return _ROOT
