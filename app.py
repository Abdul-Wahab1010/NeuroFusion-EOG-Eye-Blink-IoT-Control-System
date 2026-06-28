from __future__ import annotations

import time
from datetime import datetime

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from neurofusion.blink_detection import detect_blinks
from neurofusion.config import (
    DEFAULT_CSV_PATH,
    DEFAULT_MIN_PEAK_DISTANCE_SECONDS,
    DEFAULT_PEAK_PROMINENCE,
    DEFAULT_SAMPLING_RATE_HZ,
    DEFAULT_SIGNAL_COLUMN,
    DEFAULT_TIME_COLUMN,
    DEFAULT_WINDOW_SECONDS,
    EVENT_LOG_PATH,
    MQTT_BULB_TOPIC,
    MQTT_DEFAULT_BROKER,
    MQTT_DEFAULT_PORT,
    MQTT_FAN_TOPIC,
)
from neurofusion.csv_reader import estimate_sampling_rate, list_csv_columns, read_eog_csv
from neurofusion.data_logger import append_detection_event, read_detection_log
from neurofusion.mqtt_client import NeuroFusionMqttClient
from neurofusion.signal_processing import bandpass_filter, preprocess_signal, smooth_signal


st.set_page_config(
    page_title="NeuroFusion Dashboard",
    page_icon="NF",
    layout="wide",
    initial_sidebar_state="expanded",
)


CSS = """
<style>
    :root {
        --nf-bg: #0b1117;
        --nf-panel: #121b24;
        --nf-panel-2: #172431;
        --nf-line: #223446;
        --nf-text: #eef6f8;
        --nf-muted: #8fa5b5;
        --nf-cyan: #35d0ba;
        --nf-blue: #4ea1ff;
        --nf-amber: #ffbf5f;
        --nf-red: #ff6b6b;
        --nf-green: #59d98e;
    }
    .main .block-container {
        padding-top: 1.4rem;
        padding-bottom: 1.8rem;
        max-width: 1500px;
    }
    [data-testid="stSidebar"] {
        background: #0f1720;
        border-right: 1px solid var(--nf-line);
    }
    h1, h2, h3 {
        letter-spacing: 0;
    }
    .nf-header {
        border: 1px solid var(--nf-line);
        background: linear-gradient(135deg, #101b25 0%, #13283a 56%, #10221f 100%);
        padding: 22px 24px;
        border-radius: 8px;
        margin-bottom: 18px;
    }
    .nf-title {
        color: var(--nf-text);
        font-size: 2.1rem;
        font-weight: 760;
        margin: 0;
    }
    .nf-subtitle {
        color: var(--nf-muted);
        font-size: 1rem;
        margin: 7px 0 0;
        max-width: 980px;
    }
    .nf-card {
        border: 1px solid var(--nf-line);
        background: var(--nf-panel);
        border-radius: 8px;
        padding: 16px;
        min-height: 100%;
    }
    .nf-metric-label {
        color: var(--nf-muted);
        font-size: 0.78rem;
        text-transform: uppercase;
        letter-spacing: 0;
        margin-bottom: 6px;
    }
    .nf-metric-value {
        color: var(--nf-text);
        font-size: 1.35rem;
        font-weight: 700;
        margin: 0;
    }
    .nf-pill {
        display: inline-flex;
        align-items: center;
        gap: 7px;
        min-height: 32px;
        border-radius: 999px;
        padding: 6px 12px;
        border: 1px solid var(--nf-line);
        background: var(--nf-panel-2);
        color: var(--nf-text);
        font-weight: 650;
        white-space: nowrap;
    }
    .nf-pill.active {
        border-color: var(--nf-cyan);
        color: #061715;
        background: var(--nf-cyan);
    }
    .nf-pill.warn {
        border-color: var(--nf-amber);
        color: #1d1300;
        background: var(--nf-amber);
    }
    .nf-pill.off {
        color: var(--nf-muted);
    }
    .nf-section {
        color: var(--nf-text);
        font-size: 1.08rem;
        font-weight: 720;
        margin: 8px 0 12px;
    }
    .nf-flow {
        display: grid;
        grid-template-columns: repeat(9, minmax(82px, 1fr));
        gap: 8px;
        align-items: center;
    }
    .nf-flow-step {
        border: 1px solid var(--nf-line);
        background: var(--nf-panel);
        color: var(--nf-text);
        border-radius: 8px;
        padding: 12px 8px;
        min-height: 58px;
        display: flex;
        align-items: center;
        justify-content: center;
        text-align: center;
        font-size: 0.86rem;
        font-weight: 650;
    }
    .nf-arrow {
        display: none;
    }
    @media (max-width: 1000px) {
        .nf-flow {
            grid-template-columns: repeat(3, 1fr);
        }
    }
</style>
"""


def main() -> None:
    st.markdown(CSS, unsafe_allow_html=True)
    _initialize_state()

    settings = _sidebar()

    st.markdown(
        """
        <div class="nf-header">
            <p class="nf-title">NeuroFusion Dashboard</p>
            <p class="nf-subtitle">
                Central controller for live EOG processing, blink classification, MQTT relay control,
                manual device commands, and event logging for assistive smart home automation.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    try:
        eog_data = read_eog_csv(
            settings["csv_path"],
            settings["time_column"],
            settings["signal_column"],
            max_rows=settings["max_rows"],
        )
    except Exception as exc:
        st.error(f"Unable to read EOG CSV: {exc}")
        _project_information_panel()
        return

    frame = eog_data.frame
    sampling_rate = estimate_sampling_rate(
        frame,
        eog_data.time_column,
        settings["sampling_rate"],
    )
    preprocessed = preprocess_signal(frame[eog_data.signal_column].to_numpy())
    smoothed = smooth_signal(preprocessed)
    filtered = bandpass_filter(smoothed, sampling_rate)
    result = detect_blinks(
        frame[eog_data.time_column].to_numpy(),
        filtered,
        sampling_rate,
        peak_prominence=settings["peak_prominence"],
        min_peak_distance_seconds=settings["min_peak_distance"],
    )

    detection_fingerprint = _fingerprint_detection(result)
    should_run_automatic_action = (
        settings["automatic_actions"]
        and result.classification != "No Blink"
        and _mqtt_connected()
        and detection_fingerprint != st.session_state.last_detection_fingerprint
    )
    if should_run_automatic_action and _handle_detection(result):
        st.session_state.last_detection_fingerprint = detection_fingerprint

    _top_status_row(frame, sampling_rate, result)

    signal_left, signal_middle, signal_right = st.columns(3)
    with signal_left:
        st.markdown('<div class="nf-section">Raw EOG Signal</div>', unsafe_allow_html=True)
        st.plotly_chart(
            _signal_chart(
                frame[eog_data.time_column],
                frame[eog_data.signal_column],
                "Raw EOG",
                "#4ea1ff",
            ),
            width="stretch",
        )
    with signal_middle:
        st.markdown('<div class="nf-section">Filtered EOG Signal</div>', unsafe_allow_html=True)
        st.plotly_chart(
            _signal_chart(
                frame[eog_data.time_column],
                filtered,
                "Filtered EOG",
                "#35d0ba",
            ),
            width="stretch",
        )
    with signal_right:
        st.markdown('<div class="nf-section">Peak Detection</div>', unsafe_allow_html=True)
        st.plotly_chart(
            _signal_chart(
                frame[eog_data.time_column],
                filtered,
                "Detected Peaks",
                "#35d0ba",
                peak_times=result.peak_times,
                peak_values=result.peak_values,
            ),
            width="stretch",
        )

    processing_col, blink_col, iot_col = st.columns([1.05, 1.0, 1.25])
    with processing_col:
        _signal_processing_panel(result, sampling_rate, len(frame), bool(filtered.size))
    with blink_col:
        _blink_classification_panel(result.classification)
    with iot_col:
        _iot_control_panel()

    mqtt_col, device_col = st.columns(2)
    with mqtt_col:
        _mqtt_monitoring_panel()
    with device_col:
        _device_monitoring_panel()

    st.markdown('<div class="nf-section">System Logs</div>', unsafe_allow_html=True)
    st.dataframe(read_detection_log(EVENT_LOG_PATH, limit=50), width="stretch", hide_index=True)

    _architecture_diagram()
    _project_information_panel()

    if settings["auto_refresh"]:
        time.sleep(settings["refresh_seconds"])
        st.rerun()


def _initialize_state() -> None:
    defaults = {
        "bulb_on": False,
        "fan_on": False,
        "latest_command": "-",
        "last_detection_fingerprint": None,
        "esp32_connected": False,
        "last_communication": "-",
        "mqtt_client": None,
        "mqtt_config": None,
        "last_published_ok": False,
    }
    for key, value in defaults.items():
        st.session_state.setdefault(key, value)


def _sidebar() -> dict:
    st.sidebar.title("NeuroFusion")
    st.sidebar.caption("Central EOG + MQTT controller")

    csv_path = str(DEFAULT_CSV_PATH)
    st.sidebar.info(f"Reading EOG data from: {csv_path}")
    columns = list_csv_columns(csv_path)

    default_time_index = columns.index(DEFAULT_TIME_COLUMN) if DEFAULT_TIME_COLUMN in columns else 0
    default_signal_index = columns.index(DEFAULT_SIGNAL_COLUMN) if DEFAULT_SIGNAL_COLUMN in columns else min(1, len(columns) - 1)

    if columns:
        time_column = st.sidebar.selectbox("Time column", columns, index=default_time_index)
        signal_column = st.sidebar.selectbox("EOG signal column", columns, index=default_signal_index)
    else:
        time_column = st.sidebar.text_input("Time column", value=DEFAULT_TIME_COLUMN)
        signal_column = st.sidebar.text_input("EOG signal column", value=DEFAULT_SIGNAL_COLUMN)

    st.sidebar.divider()
    auto_refresh = st.sidebar.toggle("Auto refresh every second", value=True)
    refresh_seconds = 1
    window_seconds = st.sidebar.slider("Signal window (seconds)", 5, 60, DEFAULT_WINDOW_SECONDS)
    sampling_rate = st.sidebar.number_input("Fallback sampling rate (Hz)", 10.0, 2000.0, DEFAULT_SAMPLING_RATE_HZ, 10.0)
    max_rows = int(window_seconds * sampling_rate)

    st.sidebar.divider()
    peak_prominence = st.sidebar.slider("Peak prominence", 0.10, 3.00, DEFAULT_PEAK_PROMINENCE, 0.05)
    min_peak_distance = st.sidebar.slider("Min peak distance (seconds)", 0.10, 1.00, DEFAULT_MIN_PEAK_DISTANCE_SECONDS, 0.05)

    st.sidebar.divider()
    broker = st.sidebar.text_input("MQTT broker", value=MQTT_DEFAULT_BROKER)
    port = st.sidebar.number_input("MQTT port", min_value=1, max_value=65535, value=MQTT_DEFAULT_PORT, step=1)
    automatic_actions = st.sidebar.toggle("Automatic blink actions", value=True)

    connect_col, disconnect_col = st.sidebar.columns(2)
    with connect_col:
        if st.button("Connect", width="stretch"):
            _connect_mqtt(broker, int(port))
    with disconnect_col:
        if st.button("Disconnect", width="stretch"):
            _disconnect_mqtt()

    return {
        "csv_path": csv_path,
        "time_column": time_column,
        "signal_column": signal_column,
        "auto_refresh": auto_refresh,
        "refresh_seconds": refresh_seconds,
        "sampling_rate": float(sampling_rate),
        "max_rows": max_rows,
        "peak_prominence": float(peak_prominence),
        "min_peak_distance": float(min_peak_distance),
        "automatic_actions": automatic_actions,
    }


def _connect_mqtt(broker: str, port: int) -> None:
    config = (broker, port)
    if st.session_state.mqtt_client and st.session_state.mqtt_config == config:
        connected = st.session_state.mqtt_client.connect()
        if connected:
            st.session_state.last_detection_fingerprint = None
        return

    client = NeuroFusionMqttClient(broker, port)
    connected = client.connect()
    st.session_state.mqtt_client = client
    st.session_state.mqtt_config = config
    if connected:
        st.session_state.last_detection_fingerprint = None


def _disconnect_mqtt() -> None:
    client = st.session_state.mqtt_client
    if client:
        client.disconnect()


def _handle_detection(result) -> bool:
    if result.classification == "Single Blink":
        return _toggle_device("Bulb", MQTT_BULB_TOPIC, blink_type=result.classification)
    if result.classification == "Double Blink":
        return _toggle_device("Fan", MQTT_FAN_TOPIC, blink_type=result.classification)
    return False


def _toggle_device(device: str, topic: str, blink_type: str | None = None) -> bool:
    state_key = "bulb_on" if device == "Bulb" else "fan_on"
    next_state = not st.session_state[state_key]
    return _set_device(device, topic, next_state, blink_type=blink_type)


def _set_device(device: str, topic: str, turn_on: bool, blink_type: str | None = None) -> bool:
    state_key = "bulb_on" if device == "Bulb" else "fan_on"
    message = "ON" if turn_on else "OFF"
    command = f"{topic}:{message}"

    client = st.session_state.mqtt_client
    published = client.publish(topic, message) if client else False
    st.session_state.last_published_ok = bool(published)

    if not published:
        st.session_state.latest_command = f"{command} (publish failed)"
        return False

    st.session_state[state_key] = turn_on
    st.session_state.latest_command = command
    st.session_state.last_communication = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    st.session_state.esp32_connected = True

    append_detection_event(
        EVENT_LOG_PATH,
        timestamp=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        blink_type=blink_type or "Manual Control",
        mqtt_command=st.session_state.latest_command,
    )
    return True


def _fingerprint_detection(result) -> tuple[str, float | None]:
    latest_peak_time = float(result.peak_times[-1]) if result.peak_times.size else None
    return result.classification, latest_peak_time


def _top_status_row(frame: pd.DataFrame, sampling_rate: float, result) -> None:
    cols = st.columns(4)
    mqtt_connected = _mqtt_connected()
    esp32_connected = bool(st.session_state.esp32_connected)
    metrics = [
        ("MQTT Connected", "YES" if mqtt_connected else "NO"),
        ("ESP32 Connected", "YES" if esp32_connected else "NO"),
        ("Bulb Status", "ON" if st.session_state.bulb_on else "OFF"),
        ("Fan Status", "ON" if st.session_state.fan_on else "OFF"),
    ]
    for col, (label, value) in zip(cols, metrics):
        with col:
            st.markdown(
                f"""
                <div class="nf-card">
                    <div class="nf-metric-label">{label}</div>
                    <p class="nf-metric-value">{value}</p>
                </div>
                """,
                unsafe_allow_html=True,
            )


def _mqtt_connected() -> bool:
    client = st.session_state.mqtt_client
    return bool(client and client.status.connected)


def _signal_chart(x_values, y_values, name: str, color: str, peak_times=None, peak_values=None) -> go.Figure:
    figure = go.Figure()
    figure.add_trace(
        go.Scatter(
            x=x_values,
            y=y_values,
            mode="lines",
            name=name,
            line=dict(color=color, width=2),
        )
    )
    if peak_times is not None and len(peak_times) > 0:
        figure.add_trace(
            go.Scatter(
                x=peak_times,
                y=peak_values,
                mode="markers",
                name="Detected Peaks",
                marker=dict(color="#ffbf5f", size=9, symbol="diamond"),
            )
        )
    figure.update_layout(
        height=340,
        margin=dict(l=12, r=12, t=18, b=12),
        paper_bgcolor="#0b1117",
        plot_bgcolor="#121b24",
        font=dict(color="#eef6f8"),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
        xaxis=dict(title="Time (s)", gridcolor="#223446", zerolinecolor="#223446"),
        yaxis=dict(title="Amplitude", gridcolor="#223446", zerolinecolor="#223446"),
    )
    return figure


def _signal_processing_panel(result, sampling_rate: float, sample_count: int, filtered_ok: bool) -> None:
    st.markdown('<div class="nf-section">Signal Processing</div>', unsafe_allow_html=True)
    st.markdown(
        f"""
        <div class="nf-card">
            <p><span class="nf-pill active">Preprocessing Ready</span></p>
            <p><span class="nf-pill active">Smoothing Ready</span></p>
            <p><span class="nf-pill {'active' if filtered_ok else 'warn'}">Filtering {'Ready' if filtered_ok else 'Waiting'}</span></p>
            <p><span class="nf-pill active">Peak Detection Active</span></p>
            <div class="nf-metric-label">Peak Count</div>
            <p class="nf-metric-value">{result.peak_count}</p>
            <div class="nf-metric-label">Samples Processed</div>
            <p class="nf-metric-value">{sample_count:,}</p>
            <div class="nf-metric-label">Estimated Rate</div>
            <p class="nf-metric-value">{sampling_rate:.1f} Hz</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _blink_classification_panel(classification: str) -> None:
    st.markdown('<div class="nf-section">Blink Classification</div>', unsafe_allow_html=True)
    labels = ["No Blink", "Single Blink", "Double Blink"]
    pills = "".join(
        f'<p><span class="nf-pill {"active" if label == classification else "off"}">{label}</span></p>'
        for label in labels
    )
    st.markdown(
        f"""
        <div class="nf-card">
            {pills}
            <div class="nf-metric-label">Current Classification</div>
            <p class="nf-metric-value">{classification}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _iot_control_panel() -> None:
    st.markdown('<div class="nf-section">IoT Control</div>', unsafe_allow_html=True)
    bulb_status = "ON" if st.session_state.bulb_on else "OFF"
    fan_status = "ON" if st.session_state.fan_on else "OFF"
    st.markdown(
        f"""
        <div class="nf-card">
            <div class="nf-metric-label">Latest MQTT Command</div>
            <p class="nf-metric-value">{st.session_state.latest_command}</p>
            <p><span class="nf-pill {'active' if st.session_state.bulb_on else 'off'}">Bulb {bulb_status}</span></p>
            <p><span class="nf-pill {'active' if st.session_state.fan_on else 'off'}">Fan {fan_status}</span></p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    bulb_on, bulb_off = st.columns(2)
    with bulb_on:
        if st.button("Turn Bulb ON", width="stretch"):
            _set_device("Bulb", MQTT_BULB_TOPIC, True)
    with bulb_off:
        if st.button("Turn Bulb OFF", width="stretch"):
            _set_device("Bulb", MQTT_BULB_TOPIC, False)

    fan_on, fan_off = st.columns(2)
    with fan_on:
        if st.button("Turn Fan ON", width="stretch"):
            _set_device("Fan", MQTT_FAN_TOPIC, True)
    with fan_off:
        if st.button("Turn Fan OFF", width="stretch"):
            _set_device("Fan", MQTT_FAN_TOPIC, False)


def _mqtt_monitoring_panel() -> None:
    st.markdown('<div class="nf-section">MQTT Monitoring</div>', unsafe_allow_html=True)
    client = st.session_state.mqtt_client
    status = client.status if client else None
    connected = _mqtt_connected()
    broker = f"{status.broker}:{status.port}" if status else f"{MQTT_DEFAULT_BROKER}:{MQTT_DEFAULT_PORT}"
    last_topic = status.last_topic if status else "-"
    last_message = status.last_message if status else "-"
    error = status.last_error if status else "-"
    st.markdown(
        f"""
        <div class="nf-card">
            <p><span class="nf-pill {'active' if connected else 'warn'}">Broker {'Online' if connected else 'Offline'}</span></p>
            <div class="nf-metric-label">Broker</div>
            <p class="nf-metric-value">{broker}</p>
            <div class="nf-metric-label">MQTT Connected</div>
            <p class="nf-metric-value">{'Connected' if connected else 'Disconnected'}</p>
            <div class="nf-metric-label">Last Published Topic</div>
            <p class="nf-metric-value">{last_topic}</p>
            <div class="nf-metric-label">Last Published Message</div>
            <p class="nf-metric-value">{last_message}</p>
            <div class="nf-metric-label">Last Error</div>
            <p>{error}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _device_monitoring_panel() -> None:
    st.markdown('<div class="nf-section">Device Status</div>', unsafe_allow_html=True)
    connected = st.session_state.esp32_connected
    bulb_status = "ON" if st.session_state.bulb_on else "OFF"
    fan_status = "ON" if st.session_state.fan_on else "OFF"
    st.markdown(
        f"""
        <div class="nf-card">
            <p><span class="nf-pill {'active' if connected else 'warn'}">ESP32 {'Connected' if connected else 'Awaiting MQTT Ack'}</span></p>
            <div class="nf-metric-label">ESP32 Connected</div>
            <p class="nf-metric-value">{'Active' if connected else 'Not Confirmed'}</p>
            <div class="nf-metric-label">Bulb Status</div>
            <p class="nf-metric-value">{bulb_status}</p>
            <div class="nf-metric-label">Fan Status</div>
            <p class="nf-metric-value">{fan_status}</p>
            <div class="nf-metric-label">Last Communication Time</div>
            <p class="nf-metric-value">{st.session_state.last_communication}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def _architecture_diagram() -> None:
    st.markdown('<div class="nf-section">Architecture Diagram</div>', unsafe_allow_html=True)
    steps = [
        "EOG Signal",
        "LabScribe",
        "CSV File",
        "Python Processing",
        "Blink Detection",
        "MQTT",
        "ESP32",
        "Relay",
        "Bulb / Fan",
    ]
    html_steps = "".join(f'<div class="nf-flow-step">{step}</div>' for step in steps)
    st.markdown(f'<div class="nf-flow">{html_steps}</div>', unsafe_allow_html=True)


def _project_information_panel() -> None:
    st.markdown('<div class="nf-section">Project Information</div>', unsafe_allow_html=True)
    info = pd.DataFrame(
        [
            {"Field": "Project Name", "Value": "NeuroFusion"},
            {"Field": "Technology", "Value": "EOG + IoT"},
            {"Field": "Communication", "Value": "MQTT"},
            {"Field": "Controller", "Value": "ESP32"},
            {"Field": "Application", "Value": "Assistive Smart Home Automation"},
        ]
    )
    st.dataframe(info, width="stretch", hide_index=True)


if __name__ == "__main__":
    main()
