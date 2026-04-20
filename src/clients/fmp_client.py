"""Client for Financial Modeling Prep (FMP) API."""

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

FMP_PROFILE_URL = "https://financialmodelingprep.com/api/v3/profile/{symbol}"


class FMPClient:
    """FMP REST client (requires ``FMP_API_KEY``)."""

    def __init__(
        self,
        api_key: str,
        session: requests.Session | None = None,
        timeout_seconds: float = 60.0,
    ) -> None:
        if not api_key.strip():
            raise ValueError("FMP API key is required")
        self._api_key = api_key.strip()
        self._session = session or requests.Session()
        self._timeout = timeout_seconds

    @retry(
        reraise=True,
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((RequestException, Timeout)),
    )
    def fetch_company_profile(self, symbol: str) -> list[dict[str, Any]] | dict[str, Any]:
        """
        Fetch company profile for ``symbol``.

        Returns the parsed JSON (usually a list with one profile object).
        """
        sym = symbol.strip().upper()
        url = FMP_PROFILE_URL.format(symbol=sym)
        params = {"apikey": self._api_key}
        logger.debug("FMP GET %s", url)
        response = self._session.get(url, params=params, timeout=self._timeout)
        try:
            response.raise_for_status()
        except HTTPError as e:
            logger.error("FMP HTTP error: %s", e)
            raise
        data: Any = response.json()
        return data
