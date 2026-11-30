"""Streamlit dashboard. Run from the project folder:

    python -m streamlit run dashboard/app.py

It reads everything through the REST API, which must be running
(python -m api.main).
"""

from datetime import UTC, datetime, timedelta

import streamlit as st

from config import load_settings
from dashboard.alarms import DEFAULT_THRESHOLDS, MEASUREMENTS, Threshold, find_alarms
from dashboard.api_client import ApiClient, ApiError
from dashboard.views import (
    alarm_table,
    device_state,
    local_time_zone,
    measurement_chart,
    readings_frame,
)

TIME_WINDOWS = {"Son 5 dakika": 5, "Son 15 dakika": 15, "Son 30 dakika": 30}
REFRESH_INTERVALS = {"2 saniye": 2, "5 saniye": 5, "10 saniye": 10, "Kapalı": None}
# The API returns at most 1000 readings per request; 30 minutes at the
# default 2 second interval is 900 readings per device.
READINGS_PER_DEVICE = 1000
API_HINT = "API çalışıyor mu? Başlatmak için: `python -m api.main`"


@st.cache_resource
def get_api() -> ApiClient:
    return ApiClient(load_settings().api_url)


def threshold_inputs() -> dict[str, Threshold]:
    """Show min/max inputs for every measurement and return the chosen thresholds."""
    thresholds = {}
    for measurement, info in MEASUREMENTS.items():
        default = DEFAULT_THRESHOLDS[measurement]
        st.markdown(f"**{info.label} ({info.unit})**")
        left, right = st.columns(2)
        minimum = left.number_input(
            "Alt sınır",
            value=default.minimum,
            step=0.5,
            placeholder="yok",
            key=f"{measurement}-min",
        )
        maximum = right.number_input(
            "Üst sınır",
            value=default.maximum,
            step=0.5,
            placeholder="yok",
            key=f"{measurement}-max",
        )
        try:
            thresholds[measurement] = Threshold(minimum, maximum)
        except ValueError:
            st.warning(f"{info.label}: alt sınır üst sınırdan büyük, varsayılan kullanılıyor.")
            thresholds[measurement] = default
    return thresholds


def device_cards(latest: list[dict], thresholds: dict[str, Threshold]) -> None:
    now = datetime.now(UTC)
    zone = local_time_zone()
    for column, reading in zip(st.columns(len(latest)), latest, strict=True):
        state = device_state(reading, thresholds, now)
        with column.container(border=True):
            st.subheader(reading["device_id"])
            st.markdown(f"**{state.value}**")
            alarming = {alarm.measurement for alarm in find_alarms([reading], thresholds)}
            left, right = st.columns(2)
            for index, (measurement, info) in enumerate(MEASUREMENTS.items()):
                # The unit goes into the label so the value fits in a narrow card.
                label = f"{info.label} ({info.unit})"
                if measurement in alarming:
                    label = f"⚠️ {label}"
                (left if index % 2 == 0 else right).metric(label, f"{reading[measurement]:g}")
            seen = datetime.fromisoformat(reading["timestamp"]).astimezone(zone)
            st.caption(f"Son ölçüm: {seen:%H:%M:%S}")


def render_dashboard(
    api: ApiClient, device_ids: list[str], window_minutes: int, thresholds: dict[str, Threshold]
) -> None:
    since = datetime.now(UTC) - timedelta(minutes=window_minutes)
    try:
        latest = [r for r in api.latest_readings() if r["device_id"] in device_ids]
        readings = [
            reading
            for device_id in device_ids
            for reading in api.readings(device_id=device_id, since=since, limit=READINGS_PER_DEVICE)
        ]
    except ApiError as error:
        st.error(f"Veriler alınamadı: {error}\n\n{API_HINT}")
        return

    if not latest:
        st.info("Seçili cihazlardan henüz ölçüm gelmedi.")
        return

    device_cards(latest, thresholds)

    frame = readings_frame(readings)
    st.subheader("Ölçümler")
    if frame.empty:
        st.info("Seçilen zaman aralığında ölçüm yok.")
    else:
        charts = st.columns(2)
        for index, measurement in enumerate(MEASUREMENTS):
            charts[index % 2].plotly_chart(
                measurement_chart(frame, measurement, thresholds[measurement]),
                key=f"chart-{measurement}",
            )

    newest_first = sorted(readings, key=lambda reading: reading["timestamp"], reverse=True)
    alarms = find_alarms(newest_first, thresholds)
    st.subheader(f"Alarmlar ({len(alarms)})")
    if alarms:
        st.dataframe(
            alarm_table(alarms),
            hide_index=True,
            column_config={"Zaman": st.column_config.DatetimeColumn(format="HH:mm:ss")},
        )
    else:
        st.success("Seçilen zaman aralığında eşik aşımı yok.")
    st.caption(f"Son güncelleme: {datetime.now(local_time_zone()):%H:%M:%S}")


def main() -> None:
    st.set_page_config(page_title="IoT Sensör Paneli", page_icon="📟", layout="wide")
    st.title("📟 IoT Sensör Paneli")

    api = get_api()
    try:
        devices = [device["device_id"] for device in api.devices()]
    except ApiError as error:
        st.error(f"API'ye bağlanılamadı: {error}\n\n{API_HINT}")
        st.stop()

    if not devices:
        st.info(
            "Henüz hiç ölçüm yok. Subscriber ve publisher'ı başlatın: "
            "`python -m collector.subscriber`, `python -m simulator.publisher`"
        )
        st.stop()

    with st.sidebar:
        st.header("Ayarlar")
        selected = st.multiselect("Cihazlar", devices, default=devices)
        window = st.selectbox("Zaman aralığı", list(TIME_WINDOWS), index=1)
        refresh = st.selectbox("Otomatik yenileme", list(REFRESH_INTERVALS), index=0)
        with st.expander("Alarm eşikleri"):
            thresholds = threshold_inputs()

    if not selected:
        st.info("Yan menüden en az bir cihaz seçin.")
        return

    live_view = st.fragment(run_every=REFRESH_INTERVALS[refresh])(render_dashboard)
    live_view(api, selected, TIME_WINDOWS[window], thresholds)


main()
