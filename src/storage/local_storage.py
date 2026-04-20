import json
import os
from pathlib import Path
from typing import Any
import pandas as pd
from src.config import get_project_root
from src.utils.logger import log

class LocalStorage:
    def __init__(self):
        self.root = get_project_root()
        
    def _ensure_dir(self, file_path: str):
        full_path = self.root / file_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        return full_path

    def upload_json(self, path: str, data: Any):
        full_path = self._ensure_dir(path)
        try:
            with open(full_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)
            log.info(f"[LOCAL] Saved JSON to {path}")
        except Exception as e:
            log.error(f"[LOCAL] Failed to save JSON {path}: {e}")

    def upload_csv(self, path: str, df: pd.DataFrame):
        full_path = self._ensure_dir(path)
        try:
            df.to_csv(full_path, index=False)
            log.info(f"[LOCAL] Saved CSV to {path}")
        except Exception as e:
            log.error(f"[LOCAL] Failed to save CSV {path}: {e}")
            
    def read_json(self, path: str) -> Any:
        full_path = self.root / path
        try:
            if not full_path.exists():
                return None
            with open(full_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            log.info(f"[LOCAL] Read JSON from {path}")
            return data
        except Exception as e:
            log.error(f"[LOCAL] Failed to read JSON {path}: {e}")
            return None

    def read_csv(self, path: str) -> pd.DataFrame:
        full_path = self.root / path
        try:
            if not full_path.exists():
                return pd.DataFrame()
            df = pd.read_csv(full_path)
            log.info(f"[LOCAL] Read CSV from {path}")
            return df
        except Exception as e:
            log.error(f"[LOCAL] Failed to read CSV {path}: {e}")
            return pd.DataFrame()
