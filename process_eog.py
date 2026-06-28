import pandas as pd
import numpy as np
from scipy.signal import savgol_filter, find_peaks
import paho.mqtt.client as mqtt

# ======================================
# MQTT CONFIGURATION
# ======================================

MQTT_BROKER = "192.168.43.117"
MQTT_PORT = 1883

BULB_TOPIC = "home/bulb"
FAN_TOPIC = "home/fan"

client = mqtt.Client()
client.connect(MQTT_BROKER, MQTT_PORT)

# ======================================
# CSV FILE PATH
# ======================================

csv_file = r"C:\Users\aw267\Documents\NeuroFusion – EOG Eye Blink Controlled IoT System\data\eog_data1.csv"

# ======================================
# SETTINGS
# ======================================

PEAK_HEIGHT = 0.05
PEAK_DISTANCE = 50

DOUBLE_BLINK_THRESHOLD = 200

# ======================================
# READ CSV
# ======================================

try:

    print("Reading CSV File...")

    data = pd.read_csv(csv_file)

except Exception as e:

    print("CSV Read Error:", e)

    exit()

# ======================================
# SELECT SIGNAL COLUMN
# ======================================

signal = data.iloc[:, 1].values

# ======================================
# PREPROCESSING
# ======================================

print("Filtering Signal...")

signal = signal - np.mean(signal)

filtered_signal = savgol_filter(signal, 11, 3)

# ======================================
# PEAK DETECTION
# ======================================

print("Detecting Peaks...")

peaks, _ = find_peaks(
    filtered_signal,
    height=PEAK_HEIGHT,
    distance=PEAK_DISTANCE
)

print("Total Peaks:", len(peaks))

# ======================================
# BLINK LOGIC
# ======================================

if len(peaks) >= 2:

    peak_diff = peaks[-1] - peaks[-2]

    print("Peak Difference:", peak_diff)

    # ======================================
    # DOUBLE BLINK -> FAN ON
    # ======================================

    if peak_diff < DOUBLE_BLINK_THRESHOLD:

        print("DOUBLE BLINK DETECTED")

        client.publish(FAN_TOPIC, "ON")

        print("Fan ON Command Sent")

    # ======================================
    # SINGLE BLINK -> BULB ON
    # ======================================

    else:

        print("SINGLE BLINK DETECTED")

        client.publish(BULB_TOPIC, "ON")

        print("Bulb ON Command Sent")

# ======================================
# ONLY ONE PEAK -> SINGLE BLINK
# ======================================

elif len(peaks) == 1:

    print("SINGLE BLINK DETECTED")

    client.publish(BULB_TOPIC, "ON")

    print("Bulb ON Command Sent")

# ======================================
# NO BLINK
# ======================================

else:

    print("No Intentional Blink Detected")

# ======================================
# FINISH
# ======================================

print("Processing Complete")

client.disconnect()