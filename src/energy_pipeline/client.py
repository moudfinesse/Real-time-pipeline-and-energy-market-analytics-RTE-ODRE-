"""Client de l'API Explore v2.1 d'ODRE."""

import logging
from typing import Any

import requests
from tenacity import (
    before_sleep_log,
    retry,
    retry_if_exception,
    stop_after_attempt,
    wait_exponential,
)

logger = logging.getLogger(__name__)

BASE_URL = "https://odre.opendatasoft.com/api/explore/v2.1/catalog/datasets"
PAGE_SIZE = 100
MAX_WINDOW = 10_000


def is_retryable(error: BaseException) -> bool:
    """Indique si l'erreur est probablement temporaire."""
    if isinstance(error, (requests.ConnectionError, requests.Timeout)):
        return True
    if isinstance(error, requests.HTTPError) and error.response is not None:
        status = error.response.status_code
        return status == 429 or status >= 500
    return False


class OdreClient:
    def __init__(self, session: requests.Session | None = None, timeout: int = 30) -> None:
        self.session = session or requests.Session()
        self.timeout = timeout

    @retry(
        retry=retry_if_exception(is_retryable),
        stop=stop_after_attempt(5),
        wait=wait_exponential(multiplier=1, max=30),
        before_sleep=before_sleep_log(logger, logging.WARNING),
        reraise=True,
    )
    def _get(self, url: str, params: dict[str, Any]) -> dict[str, Any]:
        response = self.session.get(url, params=params, timeout=self.timeout)
        response.raise_for_status()
        return response.json()

    def fetch_records(self, dataset: str, where: str, order_by: str) -> list[dict[str, Any]]:
        """Récupère toutes les pages correspondant au filtre."""
        url = f"{BASE_URL}/{dataset}/records"
        records: list[dict[str, Any]] = []

        while True:
            payload = self._get(
                url,
                {"where": where, "order_by": order_by, "limit": PAGE_SIZE, "offset": len(records)},
            )
            total = payload["total_count"]
            if total > MAX_WINDOW:
                raise ValueError(f"{total} lignes : réduisez la période demandée.")

            page = payload["results"]
            records.extend(page)
            logger.info("%d / %d lignes", len(records), total)

            if not page or len(records) >= total:
                return records