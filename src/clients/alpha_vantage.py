import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.config import get_settings
from src.utils.logger import log

class AlphaVantageClient:
    def __init__(self):
        self.api_key = get_settings().alpha_vantage_api_key
        self.base_url = "https://www.alphavantage.co/query"

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, ValueError)),
        reraise=True
    )
    def fetch_daily_series(self, symbol: str) -> dict:
        url = f"{self.base_url}?function=TIME_SERIES_DAILY&symbol={symbol}&outputsize=compact&apikey={self.api_key}"
        return self._do_request(url, expected_key="Time Series (Daily)", endpoint_name="TIME_SERIES_DAILY")

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, ValueError)),
        reraise=True
    )
    def fetch_company_overview(self, symbol: str) -> dict:
        url = f"{self.base_url}?function=OVERVIEW&symbol={symbol}&apikey={self.api_key}"
        return self._do_request(url, expected_key="Symbol", endpoint_name="OVERVIEW")

    def _do_request(self, url: str, expected_key: str, endpoint_name: str) -> dict:
        log.info(f"[Alpha Vantage] GET request to {endpoint_name} endpoint")
        res = requests.get(url, timeout=15)
        res.raise_for_status()
        
        try:
            data = res.json()
        except ValueError as e:
            log.error(f"[Alpha Vantage] Response is not valid JSON from {endpoint_name}")
            raise ValueError("Invalid JSON format from API") from e
            
        # Detect clear API Errors
        if "Error Message" in data:
            raise ValueError(f"Alpha Vantage API explicit error: {data['Error Message']}")
            
        # Detect Rate Limits
        if "Information" in data and "rate limit" in data["Information"].lower():
            raise ValueError("Alpha Vantage API rate limit triggered via 'Information' key.")
            
        if "Note" in data and "frequency" in data["Note"].lower():
            raise ValueError("Alpha Vantage API rate limit triggered via 'Note' key.")
            
        # Hard fail if core shapes are completely missing
        if expected_key not in data:
            if not data: # empty {} 
                raise ValueError(f"Empty json dict returned for {endpoint_name}")
            raise ValueError(f"Expected vital key '{expected_key}' missing from payload. Received keys: {list(data.keys())}")
            
        log.info(f"[Alpha Vantage] Successfully collected data for {expected_key}")
        return data
