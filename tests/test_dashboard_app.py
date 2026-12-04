"""Run the Streamlit page headlessly with AppTest against a fake API client."""

from datetime import UTC, datetime, timedelta
from pathlib import Path

import pytest
import streamlit as st
from streamlit.testing.v1 import AppTest

import dashboard.api_client
from dashboard.api_client import ApiError

APP_PATH = str(Path(__file__).resolve().parents[1] / "dashboard" / "app.py")


def recent(seconds_ago):
    return (datetime.now(UTC) - timedelta(seconds=seconds_ago)).isoformat()


def make_reading(device_id, seconds_ago=1, **values):
    reading = {
        "id": 1,
        "device_id": device_id,
        "timestamp": recent(seconds_ago),
        "temperature": 50.0,
        "humidity": 50.0,
        "vibration": 3.0,
        "current": 8.0,
        "received_at": recent(seconds_ago),
    }
    reading.update(values)
    return reading


class FakeApi:
    """Stands in for ApiClient; serves fixed data or fails like an unreachable API."""

    readings_by_device: dict = {}
    fail = False

    def __init__(self, base_url, *args, **kwargs):
        self.base_url = base_url

    def _check(self):
        if self.fail:
            raise ApiError("API'ye ulaşılamıyor (test)")

    def devices(self):
        self._check()
        return [{"device_id": device} for device in self.readings_by_device]

    def latest_readings(self):
        self._check()
        return [readings[0] for readings in self.readings_by_device.values() if readings]

    def readings(self, device_id=None, since=None, until=None, limit=None):
        self._check()
        return self.readings_by_device.get(device_id, [])[:limit]


@pytest.fixture
def fake_api(monkeypatch):
    monkeypatch.setattr(dashboard.api_client, "ApiClient", FakeApi)
    FakeApi.fail = False
    FakeApi.readings_by_device = {
        "MOTOR-001": [make_reading("MOTOR-001", 1), make_reading("MOTOR-001", 3)],
        "MOTOR-002": [
            make_reading("MOTOR-002", 1, temperature=92.5),
            make_reading("MOTOR-002", 3),
        ],
    }
    # get_api() is cached across runs; start every test with a fresh client.
    st.cache_resource.clear()
    yield FakeApi
    st.cache_resource.clear()


def run_app():
    app = AppTest.from_file(APP_PATH, default_timeout=30)
    app.run()
    assert not app.exception
    return app


def markdown_text(app):
    return " ".join(element.value for element in app.markdown)


def test_shows_device_cards_charts_and_alarms(fake_api):
    app = run_app()

    assert app.title[0].value == "📟 IoT Sensör Paneli"
    assert [h.value for h in app.subheader][:2] == ["MOTOR-001", "MOTOR-002"]
    assert "🟢 Normal" in markdown_text(app)
    assert "🔴 Alarm" in markdown_text(app)
    assert len(app.metric) == 8
    assert "⚠️ Sıcaklık (°C)" in [metric.label for metric in app.metric]
    assert app.metric[0].value == "50"
    assert "Alarmlar (1)" in [h.value for h in app.subheader]
    assert app.dataframe[0].value.iloc[0]["Cihaz"] == "MOTOR-002"


def test_device_that_stopped_sending_is_marked(fake_api):
    fake_api.readings_by_device["MOTOR-001"] = [make_reading("MOTOR-001", 120)]

    app = run_app()

    assert "⚪ Veri gelmiyor" in markdown_text(app)


def test_lower_threshold_raises_more_alarms(fake_api):
    app = run_app()

    app.number_input(key="humidity-max").set_value(40.0).run()

    assert not app.exception
    assert "Alarmlar (5)" in [h.value for h in app.subheader]


def test_minimum_above_maximum_shows_warning_and_keeps_default(fake_api):
    app = run_app()

    app.number_input(key="current-min").set_value(20.0).run()

    assert any("alt sınır üst sınırdan büyük" in w.value for w in app.warning)
    assert "Alarmlar (1)" in [h.value for h in app.subheader]


def test_only_selected_devices_are_shown(fake_api):
    app = run_app()

    app.multiselect[0].set_value(["MOTOR-001"]).run()

    assert [h.value for h in app.subheader][0] == "MOTOR-001"
    assert "MOTOR-002" not in [h.value for h in app.subheader]
    assert "Alarmlar (0)" in [h.value for h in app.subheader]


def test_no_selected_device_asks_for_one(fake_api):
    app = run_app()

    app.multiselect[0].set_value([]).run()

    assert "en az bir cihaz" in app.info[0].value


def test_unreachable_api_shows_error_with_hint(fake_api):
    fake_api.fail = True

    app = run_app()

    assert "API'ye bağlanılamadı" in app.error[0].value
    assert "python -m api.main" in app.error[0].value


def test_empty_database_explains_what_to_start(fake_api):
    fake_api.readings_by_device = {}

    app = run_app()

    assert "collector.subscriber" in app.info[0].value
