import sys
import pandas as pd
from datetime import datetime
from pathlib import Path
from typing import List
from src.storage.client import get_storage
from src.config import get_settings, get_project_root
from src.utils.logger import log
import json

root = get_project_root()
tmp_bronze = root / "tmp" / "bronze"
tmp_silver = root / "tmp" / "silver"

def get_latest_bronze_file(category: str) -> Path:
    category_dir = tmp_bronze / category
    if not category_dir.exists():
        raise FileNotFoundError(f"Missing bronze directory for {category}")
    
    files = list(category_dir.glob("*.json"))
    if not files:
        raise FileNotFoundError(f"No json files found in {category_dir}")
    
    files.sort()
    return files[-1]

def enforce_schema(df: pd.DataFrame, expected_columns: List[str], dataset_name: str) -> pd.DataFrame:
    log.info(f"[{dataset_name}] Enforcing schema...")
    missing_cols = set(expected_columns) - set(df.columns)
    if missing_cols:
        log.error(f"[{dataset_name}] Schema violation! Missing columns: {missing_cols}")
        raise ValueError(f"Schema validation failed for {dataset_name}. Missing: {missing_cols}")
    
    return df[expected_columns]

def transform_selic() -> pd.DataFrame:
    file_path = get_latest_bronze_file("selic")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    df = pd.DataFrame(data)
    if df.empty:
        raise ValueError("Selic DataFrame is empty.")
    
    df = df.rename(columns={"data": "date", "valor": "value"})
    df['source'] = 'BCB'
    df['date'] = pd.to_datetime(df['date'], format="%d/%m/%Y").dt.strftime('%Y-%m-%d')
    df['value'] = df['value'].astype(float)
    
    return enforce_schema(df, ['date', 'value', 'source'], 'Selic')

def transform_profile(symbol: str) -> pd.DataFrame:
    file_path = get_latest_bronze_file(f"profile_{symbol}")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    df = pd.DataFrame([data])
    if df.empty:
        raise ValueError("Profile DataFrame is empty.")
        
    df = df.rename(columns={
        "Symbol": "symbol",
        "Name": "companyName",
        "Sector": "sector",
        "Industry": "industry",
        "Country": "country",
        "MarketCapitalization": "marketCap"
    })
    df['source'] = 'AlphaVantage'
    df['marketCap'] = pd.to_numeric(df['marketCap'], errors='coerce')
    
    expected = ['symbol', 'companyName', 'sector', 'industry', 'country', 'marketCap', 'source']
    return enforce_schema(df, expected, 'Profile')

def transform_stock(symbol: str) -> pd.DataFrame:
    file_path = get_latest_bronze_file(f"stock_daily_{symbol}")
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
        
    time_series = data.get("Time Series (Daily)", {})
    if not time_series:
        raise ValueError("Stock Time Series payload cannot be extracted.")
        
    df = pd.DataFrame.from_dict(time_series, orient='index').reset_index()
    df = df.rename(columns={
        "index": "date",
        "1. open": "open",
        "2. high": "high",
        "3. low": "low",
        "4. close": "close",
        "5. volume": "volume"
    })
    
    df['symbol'] = symbol
    df['source'] = 'AlphaVantage'
    df['date'] = pd.to_datetime(df['date']).dt.strftime('%Y-%m-%d')
    cols_to_float = ['open', 'high', 'low', 'close', 'volume']
    for c in cols_to_float:
        df[c] = df[c].astype(float)
        
    expected = ['date', 'open', 'high', 'low', 'close', 'volume', 'symbol', 'source']
    return enforce_schema(df, expected, 'Stock')

def run_silver_transform():
    log.info("Starting Silver Transformation phase")
    settings = get_settings()
    storage = get_storage()
    symbol = "IBM"
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    try:
        dict_dfs = [
            ("selic", "selic", "notebook_selic.csv", transform_selic()),
            (f"profile_{symbol}", f"profile/{symbol}", "notebook_profile.csv", transform_profile(symbol)),
            (f"stock_daily_{symbol}", f"stock_daily/{symbol}", "notebook_stock.csv", transform_stock(symbol))
        ]
        
        for name, subpath_s3, nb_name, df in dict_dfs:
            filename = f"{name}_{timestamp_str}.csv"
            
            # Local Save Standard
            local_dir = tmp_silver / name
            local_dir.mkdir(parents=True, exist_ok=True)
            local_file = local_dir / filename
            df.to_csv(local_file, index=False)
            log.info(f"[Silver] Saved normalized CSV locally to {local_file}")
            
            # S3 Save Standard
            cloud_key = f"silver/{subpath_s3}/{filename}"
            storage_key = f"tmp/{cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else cloud_key
            storage.upload_csv(storage_key, df)
            
            # Notebook static export
            nb_cloud_key = f"notebook/{nb_name}"
            nb_storage_key = f"tmp/{nb_cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else nb_cloud_key
            storage.upload_csv(nb_storage_key, df)
            
    except Exception as e:
        log.error(f"[Silver] Critical transformation failure: {e}")
        sys.exit(1)
        
    log.info("[Silver] Transformation and Validation fully executed.")

if __name__ == "__main__":
    run_silver_transform()
