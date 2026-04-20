import json
import sys
import time
from datetime import datetime
from pathlib import Path
from src.clients.alpha_vantage import AlphaVantageClient
from src.clients.bcb import BCBClient
from src.storage.client import get_storage
from src.config import get_settings, get_project_root
from src.utils.logger import log

def run_bronze_ingestion():
    log.info("Starting Bronze Ingestion phase")
    settings = get_settings()
    storage = get_storage()
    
    av_client = AlphaVantageClient()
    bcb_client = BCBClient()
    
    symbol = "IBM" # Targeting standard liquid equity
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    root = get_project_root()
    tmp_bronze = root / "tmp" / "bronze"
    
    def save_raw_artifact(data: dict, local_folder: str, s3_subpath: str):
        if not data:
            log.error(f"Empty payload detected for {local_folder}. Halting save.")
            raise ValueError(f"Empty payload for {local_folder}")

        filename = f"{local_folder}_{timestamp_str}.json"
        
        # 1. ALWAYS save explicit trace back to local tmp/bronze
        local_dir = tmp_bronze / local_folder
        local_dir.mkdir(parents=True, exist_ok=True)
        local_file = local_dir / filename
        
        with open(local_file, "w", encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        log.info(f"[Bronze] Dumped explicit local raw artifact to {local_file}")
        
        # 2. Sync to S3 abstraction
        cloud_key = f"bronze/{s3_subpath}/{filename}"
        storage_key = f"tmp/{cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else cloud_key
        storage.upload_json(storage_key, data)

    try:
        log.info("Fetching AV Company Profile...")
        profile_data = av_client.fetch_company_overview(symbol)
        save_raw_artifact(profile_data, f"profile_{symbol}", f"profile/{symbol}")
        
        time.sleep(2)
        
        log.info("Fetching AV Daily Stock Series...")
        stock_data = av_client.fetch_daily_series(symbol)
        save_raw_artifact(stock_data, f"stock_daily_{symbol}", f"stock_daily/{symbol}")
        
        log.info("Fetching BCB Selic history...")
        selic_data = bcb_client.fetch_selic()
        save_raw_artifact(selic_data, "selic", "selic")
        
    except Exception as e:
        log.error(f"[Bronze] Critical ingestion failure: {e}")
        sys.exit(1)
        
    log.info("[Bronze] Ingestion successfully completed payload preservations.")

if __name__ == "__main__":
    run_bronze_ingestion()
