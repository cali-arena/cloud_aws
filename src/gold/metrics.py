import sys
import pandas as pd
from datetime import datetime
from pathlib import Path
from src.storage.client import get_storage
from src.config import get_settings, get_project_root
from src.utils.logger import log

root = get_project_root()
tmp_silver = root / "tmp" / "silver"
tmp_gold = root / "tmp" / "gold"

def get_latest_silver_file(category: str) -> Path:
    category_dir = tmp_silver / category
    if not category_dir.exists():
        raise FileNotFoundError(f"Missing silver directory for {category}")
    files = list(category_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No csv files found in {category_dir}")
    files.sort()
    return files[-1]

def build_metrics():
    log.info("Starting Gold Metrics Generation phase")
    settings = get_settings()
    storage = get_storage()
    symbol = "IBM"
    
    try:
        # Read Silver Artifacts
        selic_df = pd.read_csv(get_latest_silver_file("selic"))
        profile_df = pd.read_csv(get_latest_silver_file(f"profile_{symbol}"))
        stock_df = pd.read_csv(get_latest_silver_file(f"stock_daily_{symbol}"))
        
        if selic_df.empty or stock_df.empty or profile_df.empty:
            raise ValueError("One or more Silver dataframes are totally empty. Cannot calculate Gold metrics safely.")
            
        selic_df['date'] = pd.to_datetime(selic_df['date'])
        stock_df['date'] = pd.to_datetime(stock_df['date'])
        selic_df = selic_df.sort_values(by='date', ascending=True).reset_index(drop=True)
        stock_df = stock_df.sort_values(by='date', ascending=True).reset_index(drop=True)
        
        selic_atual = selic_df['value'].iloc[-1]
        selic_media_periodo = selic_df['value'].mean()
        
        stock_last_close = stock_df['close'].iloc[-1]
        stock_first_close = stock_df['close'].iloc[0]
        stock_max_close = stock_df['close'].max()
        stock_min_close = stock_df['close'].min()
        
        if float(stock_first_close) == 0.0:
            log.warning("Stock base period is 0. Applying 0.0% to prevent DivByZero.")
            stock_return_pct = 0.0
        else:
            stock_return_pct = ((stock_last_close - stock_first_close) / stock_first_close) * 100.0
            
        company_market_cap = profile_df['marketCap'].iloc[0]
        company_sector = profile_df['sector'].iloc[0]
        
        gold_payload = {
            "symbol": symbol,
            "report_date": datetime.now().strftime("%Y-%m-%d"),
            "period_end_date": stock_df['date'].iloc[-1].strftime("%Y-%m-%d"),
            "selic_atual": float(selic_atual),
            "selic_media_periodo": float(selic_media_periodo),
            "stock_last_close": float(stock_last_close),
            "stock_max_close": float(stock_max_close),
            "stock_min_close": float(stock_min_close),
            "stock_return_pct": float(stock_return_pct),
            "company_market_cap": float(company_market_cap) if pd.notna(company_market_cap) else 0.0,
            "company_sector": str(company_sector) if pd.notna(company_sector) else "Unknown"
        }
        
        for k, v in gold_payload.items():
            if pd.isna(v):
                gold_payload[k] = 0.0 if isinstance(v, float) else "N/A"
                
        gold_df = pd.DataFrame([gold_payload])
        
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"analise_consolidada_{timestamp_str}.csv"
        
        local_dir = tmp_gold
        local_dir.mkdir(parents=True, exist_ok=True)
        local_file = local_dir / filename
        gold_df.to_csv(local_file, index=False)
        log.info(f"[Gold] Saved metric index locally to {local_file}")
        
        cloud_key = f"gold/{filename}"
        storage_key = f"tmp/{cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else cloud_key
        storage.upload_csv(storage_key, gold_df)
        
        # Notebook static export
        nb_cloud_key = "notebook/notebook_kpis.csv"
        nb_storage_key = f"tmp/{nb_cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else nb_cloud_key
        storage.upload_csv(nb_storage_key, gold_df)
        
    except Exception as e:
        log.error(f"[Gold] Critical metrics failure: {e}")
        sys.exit(1)
        
    log.info("[Gold] Transformation and Integration output successfully mapped.")

if __name__ == "__main__":
    build_metrics()
