import sys
import pandas as pd
import numpy as np
from datetime import datetime
from pathlib import Path
from sklearn.linear_model import LinearRegression
from src.storage.client import get_storage
from src.config import get_settings, get_project_root
from src.utils.logger import log

root = get_project_root()
tmp_silver = root / "tmp" / "silver"
tmp_ml = root / "tmp" / "ml"

def get_latest_silver_file(category: str) -> Path:
    category_dir = tmp_silver / category
    if not category_dir.exists():
        raise FileNotFoundError(f"Missing silver directory for {category}")
    files = list(category_dir.glob("*.csv"))
    if not files:
        raise FileNotFoundError(f"No csv files found in {category_dir}")
    files.sort()
    return files[-1]

def build_forecast():
    log.info("Starting ML Forecast Generation phase")
    settings = get_settings()
    storage = get_storage()
    symbol = "IBM"
    forecast_horizon = 5
    
    try:
        stock_df = pd.read_csv(get_latest_silver_file(f"stock_daily_{symbol}"))
        
        stock_df['date'] = pd.to_datetime(stock_df['date'])
        stock_df = stock_df.sort_values(by='date', ascending=True).reset_index(drop=True)
        
        if len(stock_df) < 30:
            raise ValueError(f"Insufficient data for a statistically valid trajectory forecast. Received: {len(stock_df)}")
            
        train_df = stock_df.tail(30).copy().reset_index(drop=True)
        
        X_train = np.arange(len(train_df)).reshape(-1, 1)
        y_train = train_df['close'].values
        
        model = LinearRegression()
        model.fit(X_train, y_train)
        
        slope = model.coef_[0]
        trend_direction = "UP" if slope > 0 else "DOWN" if slope < 0 else "FLAT"
        
        last_date = train_df['date'].iloc[-1]
        last_close = train_df['close'].iloc[-1]
        last_index = len(train_df) - 1
        
        forecasts = []
        for i in range(1, forecast_horizon + 1):
            pred_index = np.array([[last_index + i]])
            pred_val = float(model.predict(pred_index)[0])
            pred_date = last_date + pd.Timedelta(days=i) 
            
            forecasts.append({
                "symbol": symbol,
                "forecast_date": pred_date.strftime("%Y-%m-%d"),
                "forecast_close": round(pred_val, 2)
            })
            
        first_forecast = forecasts[0]["forecast_close"]
            
        df_out = pd.DataFrame(forecasts)
        df_out['model_type'] = "Linear Regression"
        df_out['generated_at'] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        df_out['trend_direction'] = str(trend_direction)
        
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"forecast_{symbol}_{timestamp_str}.csv"
        
        local_dir = tmp_ml
        local_dir.mkdir(parents=True, exist_ok=True)
        local_file = local_dir / filename
        df_out.to_csv(local_file, index=False)
        log.info(f"[ML] Saved valid statistical forecast locally to {local_file}")
        
        cloud_key = f"ml/{filename}"
        storage_key = f"tmp/{cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else cloud_key
        storage.upload_csv(storage_key, df_out)
        
        # Notebook static export
        nb_cloud_key = "notebook/notebook_forecast.csv"
        nb_storage_key = f"tmp/{nb_cloud_key}" if settings.execution_mode == 'LOCAL_FALLBACK' else nb_cloud_key
        storage.upload_csv(nb_storage_key, df_out)
        
    except Exception as e:
        log.error(f"[ML] Critical statistical forecast failure: {e}")
        sys.exit(1)
        
    log.info("[ML] Short-term localized forecast generated perfectly.")

if __name__ == "__main__":
    build_forecast()
