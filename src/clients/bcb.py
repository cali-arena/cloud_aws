import requests
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.utils.logger import log

class BCBClient:
    def __init__(self):
        self.base_url = "https://api.bcb.gov.br/dados/serie"

    @retry(
        stop=stop_after_attempt(3), 
        wait=wait_exponential(multiplier=1, min=2, max=10),
        retry=retry_if_exception_type((requests.RequestException, ValueError)),
        reraise=True
    )
    def fetch_selic(self) -> list:
        log.info("[BCB] GET request to Selic API")
        
        # Hardcoding the last ~5 years. Avoids the 10-year limit error discovered in the validator phase, 
        # while keeping the data robust for aggregations and modeling.
        url = f"{self.base_url}/bcdata.sgs.11/dados?formato=json&dataInicial=01/01/2020"
        
        res = requests.get(url, timeout=15)
        res.raise_for_status()
        
        try:
            data = res.json()
        except ValueError as e:
            log.error("[BCB] Response is not valid JSON")
            raise ValueError("Invalid JSON format from API") from e
            
        if not isinstance(data, list):
            raise ValueError(f"Expected a payload list array from BCB. Got {type(data)}.")
            
        if len(data) == 0:
            raise ValueError("Empty array returned from BCB endpoint. Cannot process historical.")
            
        if "data" not in data[0] or "valor" not in data[0]:
            raise ValueError(f"Missing essential 'data' or 'valor' target keys in BCB response sample: {data[0]}")
            
        log.info(f"[BCB] Successfully fetched {len(data)} rows of Selic historicals.")
        return data
