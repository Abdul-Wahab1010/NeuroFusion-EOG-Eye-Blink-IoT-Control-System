# 👁️ NeuroFusion – EOG Eye Blink Controlled IoT System

<p align="center">
  <img src="images/Architecture.png" alt="NeuroFusion Architecture" width="900"/>
</p>

<p align="center">

![Python](https://img.shields.io/badge/Python-3.11-blue?style=for-the-badge&logo=python)
![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-red?style=for-the-badge&logo=streamlit)
![ESP32](https://img.shields.io/badge/ESP32-IoT-orange?style=for-the-badge)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto-blueviolet?style=for-the-badge)
![Scikit-Learn](https://img.shields.io/badge/Scikit--Learn-SVC-yellow?style=for-the-badge&logo=scikitlearn)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

</p>

---

# 📖 Overview

**NeuroFusion** is an **Electrooculography (EOG)-based Brain-Computer Interface (BCI)** system that enables users to control IoT devices using **eye blink signals**.

The system captures EOG signals through **FP1** and **FP2** electrodes using the **iWorx IX-EEG Recording System**, processes the signals in Python, classifies blink patterns using a trained **Support Vector Classifier (SVC)** model, and wirelessly controls smart home appliances via **MQTT** and **ESP32**.

A real-time **Streamlit Dashboard** provides live visualization of signals, classification results, MQTT communication status, and appliance control.

This project was developed as the **Final Year Design Project (FYDP)** for the **Bachelor of Computer Engineering** at the **Department of Electrical & Computer Engineering**, **Faculty of Engineering & Technology**, **International Islamic University Islamabad (IIUI)**.

---

# 🎯 Objectives

- Develop an EOG-based human-computer interaction system.
- Detect eye blink patterns in real time.
- Classify blink signals using Machine Learning.
- Control IoT devices wirelessly.
- Build a real-time monitoring dashboard.
- Provide a low-cost assistive smart home solution.

---

# ✨ Features

- 👁️ Real-time EOG Signal Acquisition
- 📈 Signal Visualization
- 🔍 Signal Filtering & Preprocessing
- 🤖 Machine Learning Blink Classification (SVC)
- 📡 MQTT Communication
- 📶 ESP32-Based IoT Control
- 💡 Bulb Control
- 🌀 Fan Control
- 📊 Streamlit Dashboard
- 📁 CSV Signal Processing
- ⚡ Real-Time Device Status Monitoring

---

# 🏗 System Architecture

<p align="center">
<img src="images/Architecture.png" width="900">
</p>

### Workflow

```
Eye Blink
      │
      ▼
FP1 & FP2 Electrodes
      │
      ▼
iWorx IX-EEG Recorder
      │
      ▼
LabScribe
      │
      ▼
CSV Export
      │
      ▼
Signal Preprocessing
(Filtering • Smoothing • Normalization)
      │
      ▼
Feature Extraction
      │
      ▼
Support Vector Classifier (SVC)
      │
      ▼
MQTT Publisher
      │
      ▼
Mosquitto MQTT Broker
      │
      ▼
ESP32
      │
      ▼
Relay Module
      │
 ┌────┴────┐
 ▼         ▼
Bulb      Fan
```

---

# 🧠 Machine Learning Pipeline

- Signal Acquisition
- Noise Removal
- Savitzky-Golay Filtering
- Signal Normalization
- Window Segmentation
- Feature Extraction
- Support Vector Classifier (SVC)
- Blink Classification
- MQTT Command Generation

---

# 📊 Dashboard

The project includes a **Streamlit Dashboard** for real-time monitoring.

### Dashboard Features

- Live EOG Signal
- Processed Signal
- Blink Classification
- MQTT Status
- Device Status
- Event Log
- Signal Statistics

<p align="center">
<img src="images/dashboard.png" width="900">
</p>

---

# ⚙️ Hardware Components

| Component | Purpose |
|------------|---------|
| iWorx IX-EEG Recorder | Signal Acquisition |
| FP1 & FP2 Electrodes | EOG Recording |
| ESP32 | IoT Controller |
| Relay Module | Appliance Switching |
| Bulb | Smart Device |
| Fan | Smart Device |
| Wi-Fi | Communication |
| Laptop | Processing & Dashboard |

---

# 💻 Software Stack

| Software | Purpose |
|----------|---------|
| Python | Signal Processing |
| Streamlit | Dashboard |
| LabScribe | Signal Recording |
| Scikit-Learn | Machine Learning |
| NumPy | Numerical Computing |
| Pandas | Data Processing |
| SciPy | Signal Processing |
| Paho MQTT | MQTT Client |
| Mosquitto | MQTT Broker |
| Arduino IDE | ESP32 Programming |

---

# 📂 Project Structure

```
NeuroFusion-EOG-Eye-Blink-IoT-Control-System
│
├── app.py
├── process_eog.py
├── requirements.txt
├── README.md
│
├── data
│   └── sample_eog.csv
│
├── models
│   ├── svm_model.pkl
│   └── scaler.pkl
│
├── neurofusion
│   ├── blink_detection.py
│   ├── config.py
│   ├── csv_reader.py
│   ├── data_logger.py
│   ├── mqtt_client.py
│   └── signal_processing.py
│
├── esp32
│   └── neurofusion_esp32.ino
│
├── docs
│   ├── Project_Report.pdf
│   └── Presentation.pdf
│
├── images
│   ├── Architecture.png
│   ├── dashboard.png
│   ├── Hardware_Setup.png
│   ├── eog_sample.png
│   └── Flowchart.png
│
└── results
    ├── Confusion Matrix.png
    ├── accuracy.png
    └── accuracy1.png
```

---

# 🚀 Installation

## Clone Repository

```bash
git clone https://github.com/Abdul-Wahab1010/NeuroFusion-EOG-Eye-Blink-IoT-Control-System.git
```

Go to project

```bash
cd NeuroFusion-EOG-Eye-Blink-IoT-Control-System
```

Install dependencies

```bash
pip install -r requirements.txt
```

Run Dashboard

```bash
streamlit run app.py
```

---

# 📈 Results

The developed system successfully demonstrates:

- Real-time EOG signal acquisition
- Signal preprocessing
- Machine learning classification
- MQTT communication
- ESP32 device control
- Relay-based appliance switching
- Interactive dashboard visualization

---

# 📷 Project Images

## Hardware Setup

<p align="center">
<img src="images/Hardware_Setup.png" width="700">
</p>

## Sample EOG Signal

<p align="center">
<img src="images/eog_sample.png" width="800">
</p>

## Signal Flow

<p align="center">
<img src="images/Flowchart.png" width="850">
</p>

## Confusion Matrix

<p align="center">
<img src="results/Confusion%20Matrix.png" width="600">
</p>

---

# 🔮 Future Improvements

- Live Signal Streaming (Without CSV)
- Wireless Wearable EOG Headset
- Deep Learning (CNN/LSTM)
- Raspberry Pi Standalone System
- Mobile Application
- Cloud Integration
- Additional Smart Home Devices
- Voice + Eye Gesture Fusion

---

# 🎓 Academic Information

**Project Title**

**NeuroFusion – EOG Eye Blink Controlled IoT System**

**Degree**

Bachelor of Computer Engineering

**Department**

Department of Electrical & Computer Engineering

**Faculty**

Faculty of Engineering & Technology (FET)

**University**

International Islamic University Islamabad (IIUI)

---

# 👨‍💻 Author

**Abdul Wahab**

Computer Engineering Student

International Islamic University Islamabad

GitHub: https://github.com/Abdul-Wahab1010

LinkedIn: *www.linkedin.com/in/wahab-ul-hassan-subhani-44022b2bb*

---

# ⭐ If you found this project interesting, don't forget to Star ⭐ the repository!
