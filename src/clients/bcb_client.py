"""Client for Banco Central do Brasil (BCB) SGS public API."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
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

BCB_SGS_BASE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs"

# SGS code 432: taxa Selic (ajustada pelo COPOM), série diária a partir de 2012.
DEFAULT_SELIC_SERIES_CODE = 432


class BCBClient:
    """Thin wrapper around BCB SGS JSON endpoints (no API key)."""

    def __init__(
        self,
        session: requests.Session | None = None,
        timeout_seconds: float = 120.0,
    ) -> None:
        self._session = session or requests.Session()
        self._timeout = timeout_seconds
        # BCB may respond with 406 unless JSON is explicitly accepted.
        self._session.headers.setdefault("Accept", "application/json")

    @staticmethod
    def default_selic_date_window_years(years: int = 10) -> tuple[str, str]:
        """
        Build ``(dataInicial, dataFinal)`` for the SGS API in ``DD/MM/YYYY`` (UTC “today”).

        Very wide ranges can make the BCB endpoint return HTTP 406; 10 years is a safe default.
        """
        end = datetime.now(timezone.utc).date()
        start = end - timedelta(days=365 * years)
        return start.strftime("%d/%m/%Y"), end.strftime("%d/%m/%Y")

    @retry(
        reraise=True,
        stop=stop_after_attempt(4),
        wait=wait_exponential(multiplier=1, min=2, max=30),
        retry=retry_if_exception_type((RequestException, Timeout)),
    )
    def fetch_series_json(
        self,
        series_code: int,
        *,
        formato: str = "json",
        data_inicial: str | None = None,
        data_final: str | None = None,
        extra_params: dict[str, str] | None = None,
    ) -> Any:
        """
        Fetch a SGS series as JSON from ``.../dados``.

        When ``data_inicial`` and ``data_final`` are set (``DD/MM/YYYY``), they are sent as
        query parameters. This avoids 406/400 issues seen on unbounded ``/dados`` and on
        some ``/dados/ultimos/{n}`` values.

        Returns the parsed JSON (typically a list of ``{"data": "...", "valor": "..."}``).
        """
        # BCB expects DD/MM/YYYY with literal slashes; ``params=`` URL-encodes ``/`` as
        # ``%2F``, which can trigger HTTP 406 on this API.
        base = f"{BCB_SGS_BASE}.{series_code}/dados"
        q = [f"formato={formato}"]
        if data_inicial and data_final:
            q.append(f"dataInicial={data_inicial}")
            q.append(f"dataFinal={data_final}")
        if extra_params:
            for k, v in extra_params.items():
                q.append(f"{k}={v}")
        url = f"{base}?{'&'.join(q)}"

        logger.debug("BCB GET %s", url)
        response = self._session.get(url, timeout=self._timeout)
        try:
            response.raise_for_status()
        except HTTPError as e:
            logger.error("BCB HTTP error: %s", e)
            raise
        return response.json()

    def fetch_selic_series(self, series_code: int = DEFAULT_SELIC_SERIES_CODE) -> Any:
        """Fetch Selic history (default SGS code 432) for a multi-year UTC window."""
        di, df = self.default_selic_date_window_years(10)
        return self.fetch_series_json(series_code, data_inicial=di, data_final=df)
