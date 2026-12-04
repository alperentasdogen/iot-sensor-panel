"""Small HTTP client the dashboard uses to read data from the REST API."""

from datetime import datetime
from typing import Any

import httpx

DEFAULT_TIMEOUT_SECONDS = 5.0


def _iso(moment: datetime | None) -> str | None:
    """Format a datetime for a query parameter; the API needs the time zone in it."""
    return moment.isoformat() if moment else None


class ApiError(Exception):
    """The API could not be reached or answered with an error."""


class ApiClient:
    """Read-only access to the sensor API.

    Every failure (connection refused, timeout, 4xx/5xx answer, invalid JSON)
    is raised as ApiError, so the dashboard has a single error to handle.
    """

    def __init__(
        self,
        base_url: str,
        timeout: float = DEFAULT_TIMEOUT_SECONDS,
        http_client: httpx.Client | None = None,
    ) -> None:
        self.base_url = base_url
        self._http = http_client or httpx.Client(base_url=base_url, timeout=timeout)

    def close(self) -> None:
        self._http.close()

    def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        query = {key: value for key, value in (params or {}).items() if value is not None}
        try:
            response = self._http.get(path, params=query)
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as error:
            raise ApiError(f"API {error.response.status_code} hatası döndürdü: {path}") from error
        except httpx.HTTPError as error:
            raise ApiError(f"API'ye ulaşılamıyor ({self.base_url}): {error}") from error
        except ValueError as error:
            raise ApiError(f"API geçersiz bir yanıt döndürdü: {path}") from error

    def health(self) -> dict:
        return self._get("/health")

    def devices(self) -> list[dict]:
        return self._get("/devices")

    def latest_readings(self) -> list[dict]:
        return self._get("/readings/latest")

    def readings(
        self,
        device_id: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
        limit: int | None = None,
    ) -> list[dict]:
        params = {
            "device_id": device_id,
            "since": _iso(since),
            "until": _iso(until),
            "limit": limit,
        }
        return self._get("/readings", params)

    def stats(
        self,
        device_id: str | None = None,
        since: datetime | None = None,
        until: datetime | None = None,
    ) -> list[dict]:
        params = {
            "device_id": device_id,
            "since": _iso(since),
            "until": _iso(until),
        }
        return self._get("/stats", params)
