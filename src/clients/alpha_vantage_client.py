"""Client for Alpha Vantage market data API."""

from __future__ import annotations

import logging
from typing import Any

import requests
from requests.exceptions import HTTPError, RequestException, Timeout
from tenacity import (
    retry,
    retry_if_exception_type,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)

ALPHA_VANTAGE_URL = "https://www.alphavantage.co/query"


class AlphaVantageClient:
    """Alpha Vantage REST client (requires ``ALPHA_VANTAGE_API_KEY``)."""

    def __init__(
        self,
        api_key: str,
        session: requests.Session | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        if not api_key.strip():
            raise ValueError("Alpha Vantage API key is required")
        self._api_key = api_key.strip()
        self._session = session or requests.Session()
        self._timeout = timeout_seconds

    @retry(
        reraise=True,
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((RequestException, Timeout)),
    )
    def fetch_time_series_daily(
        self,
        symbol: str,
        *,
        outputsize: str = "compact",
    ) -> dict[str, Any]:
        """
        Call ``TIME_SERIES_DAILY`` for ``symbol``.

        ``outputsize`` is ``compact`` (latest 100 points) or ``full``.
        """
        params = {
            "function": "TIME_SERIES_DAILY",
            "symbol": symbol.strip().upper(),
            "apikey": self._api_key,
            "outputsize": outputsize,
        }
        logger.debug("Alpha Vantage GET %s symbol=%s", ALPHA_VANTAGE_URL, symbol)
        response = self._session.get(
            ALPHA_VANTAGE_URL, params=params, timeout=self._timeout
        )
        try:
            response.raise_for_status()
        except HTTPError as e:
            logger.error("Alpha Vantage HTTP error: %s", e)
            raise
        data: dict[str, Any] = response.json()
        return data
