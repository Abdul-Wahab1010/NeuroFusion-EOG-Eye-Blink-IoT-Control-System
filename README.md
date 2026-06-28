# NeuroFusion Dashboard

NeuroFusion is an EOG eye-blink controlled IoT system dashboard for Final Year Project demonstration. The Streamlit app is the central controller: it reads `data/eog_data.csv`, smooths and filters the EOG signal, detects peaks, classifies single and double blinks, publishes MQTT commands, provides manual ON/OFF controls, and logs each command event.

## Folder Structure

```text
NeuroFusion - EOG Eye Blink Controlled IoT System/
├── app.py
├── requirements.txt
├── README.md
├── .streamlit/
│   └── config.toml
├── data/
│   ├── eog_data.csv
│   └── sample_eog.csv
├── logs/
│   └── .gitkeep
└── neurofusion/
    ├── __init__.py
    ├── blink_detection.py
    ├── config.py
    ├── csv_reader.py
    ├── data_logger.py
    ├── mqtt_client.py
    └── signal_processing.py
```

## Installation

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

## Run

```bash
streamlit run app.py
```

Open the local URL shown by Streamlit, usually `http://localhost:8501`.

## MQTT Setup

1. Install and start Mosquitto.
2. Enter your broker IP in the dashboard sidebar. The code uses `192.168.xx.xx` as the placeholder broker and port `1883`.
3. ESP32 should subscribe to:
   - `home/bulb`
   - `home/fan`
4. Expected messages are `ON` and `OFF`.

## Controller Behavior

- Single blink toggles the bulb through `home/bulb`.
- Double blink toggles the fan through `home/fan`.
- Manual dashboard buttons can turn the bulb or fan explicitly `ON` or `OFF`.
- The dashboard refreshes every second by default.

## CSV Input

The dashboard reads directly from `data/eog_data.csv`, including future live CSV files appended by LabScribe.

Recommended CSV columns:

```csv
Time,FP1,FP2
0.00,-0.0305,-0.0564
0.01,-0.0268,-0.0497
```

If the CSV has multiple EOG channels, select the preferred time and signal columns in the dashboard sidebar.
