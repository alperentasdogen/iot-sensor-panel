from contextlib import closing
from datetime import UTC, datetime, timedelta, timezone

import httpx
import pytest
from fastapi.testclient import TestClient

from api.app import create_app
from dashboard.api_client import ApiClient, ApiError
from storage.database import connect, insert_reading

BASE_URL = "http://api.test"


def client_with(handler):
    """Return an ApiClient whose requests are answered by handler instead of a server."""
    http = httpx.Client(base_url=BASE_URL, transport=httpx.MockTransport(handler))
    return ApiClient(BASE_URL, http_client=http)


def test_get_returns_parsed_json():
    client = client_with(lambda request: httpx.Response(200, json=[{"device_id": "MOTOR-001"}]))

    assert client.devices() == [{"device_id": "MOTOR-001"}]


def test_none_parameters_are_not_sent():
    seen = []

    def handler(request):
        seen.append(request.url)
        return httpx.Response(200, json=[])

    client_with(handler).readings(device_id="MOTOR-001")

    assert seen[0].path == "/readings"
    assert dict(seen[0].params) == {"device_id": "MOTOR-001"}


def test_datetimes_are_sent_as_iso_text_with_time_zone():
    seen = []

    def handler(request):
        seen.append(request.url.params)
        return httpx.Response(200, json=[])

    since = datetime(2026, 12, 1, 13, 0, tzinfo=timezone(timedelta(hours=3)))
    client_with(handler).stats(since=since, until=datetime(2026, 12, 1, 12, tzinfo=UTC))

    assert seen[0]["since"] == "2026-12-01T13:00:00+03:00"
    assert seen[0]["until"] == "2026-12-01T12:00:00+00:00"


def test_error_status_becomes_api_error():
    client = client_with(lambda request: httpx.Response(503, json={"detail": "x"}))

    with pytest.raises(ApiError, match="503"):
        client.health()


def test_connection_failure_becomes_api_error():
    def handler(request):
        raise httpx.ConnectError("connection refused", request=request)

    with pytest.raises(ApiError, match="ulaşılamıyor"):
        client_with(handler).latest_readings()


def test_timeout_becomes_api_error():
    def handler(request):
        raise httpx.ReadTimeout("too slow", request=request)

    with pytest.raises(ApiError, match="ulaşılamıyor"):
        client_with(handler).devices()


def test_invalid_json_becomes_api_error():
    client = client_with(lambda request: httpx.Response(200, text="<html>not json</html>"))

    with pytest.raises(ApiError, match="geçersiz"):
        client.devices()


def test_unreachable_real_server_becomes_api_error():
    # Port 1 is reserved and nothing listens there.
    client = ApiClient("http://127.0.0.1:1", timeout=1)

    with pytest.raises(ApiError):
        client.health()
    client.close()


@pytest.fixture
def api_backed_client(tmp_path):
    """An ApiClient talking to the real FastAPI app, without a network server."""
    path = str(tmp_path / "sensors.db")
    with closing(connect(path)) as conn:
        for hour, temperature in ((9, 20.0), (10, 30.0), (11, 40.0)):
            insert_reading(
                conn,
                {
                    "device_id": "MOTOR-001",
                    "timestamp": f"2026-12-01T{hour:02d}:00:00+00:00",
                    "temperature": temperature,
                    "humidity": 50.0,
                    "vibration": 3.0,
                    "current": 8.0,
                },
            )
    return ApiClient(BASE_URL, http_client=TestClient(create_app(path), base_url=BASE_URL))


def test_client_matches_the_real_api(api_backed_client):
    client = api_backed_client

    assert client.health() == {"status": "ok", "database": "ok"}
    assert [d["device_id"] for d in client.devices()] == ["MOTOR-001"]
    assert client.latest_readings()[0]["temperature"] == 40.0

    since = datetime(2026, 12, 1, 13, tzinfo=timezone(timedelta(hours=3)))  # 10:00 UTC
    assert [r["temperature"] for r in client.readings(device_id="MOTOR-001", since=since)] == [
        40.0,
        30.0,
    ]
    assert len(client.readings(limit=1)) == 1
    [stats] = client.stats(since=since)
    assert stats["temperature"] == {"min": 30.0, "avg": 35.0, "max": 40.0}


def test_validation_errors_of_the_real_api_become_api_error(api_backed_client):
    with pytest.raises(ApiError, match="422"):
        api_backed_client.readings(device_id="not valid!")
