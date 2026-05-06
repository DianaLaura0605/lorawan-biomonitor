# MedSense Industrial Monitor

> Real-time biomedical signal acquisition and transmission system using LoRaWAN and ESP32, designed for long-range, low-power industrial monitoring environments.

![Dashboard demo](docs/medsense_dashboard.gif)


---

## Overview

MedSense Industrial Monitor is an end-to-end IoT pipeline that:

1. **Acquires** ECG, SpO2, and body temperature signals via medical-grade sensors connected to an ESP32
2. **Transmits** compressed data packets over LoRaWAN (SX1276 / 915 MHz) to a gateway
3. **Processes** incoming signals in a Python backend with DSP filtering, anomaly detection, and time-series storage
4. **Visualizes** all data in a live web dashboard with alerts, CSV export, and trend analysis

This project demonstrates integration of biomedical instrumentation with industrial IoT protocols — bridging healthcare-grade sensing with the reliability standards of industrial automation.

---

## Stack

| Layer         | Technology                                   |
|---------------|----------------------------------------------|
| Firmware      | C/C++ (Arduino framework), ESP-IDF           |
| Wireless      | LoRaWAN via SX1276 — Semtech chipset         |
| Protocol      | MQTT over TLS, The Things Network (TTN)      |
| Backend       | Python 3.11 — paho-mqtt, scipy, InfluxDB     |
| Dashboard     | Vanilla JS + Chart.js + WebSocket            |
| DSP           | MATLAB prototype → Python (scipy.signal)     |

---

## Hardware

| Component          | Part number     | Purpose                        |
|--------------------|-----------------|--------------------------------|
| Microcontroller    | ESP32-WROOM-32  | Main compute + WiFi fallback   |
| LoRa transceiver   | Semtech SX1276  | 915 MHz long-range comms       |
| ECG frontend       | AD8232          | Heart rate + ECG waveform      |
| Pulse oximeter     | MAX30102        | SpO2 + heart rate (optical)    |
| IR thermometer     | MLX90614        | Contactless body temperature   |
| Power              | LiPo 3.7V 2000mAh | ~48h battery life            |

---

## Repository structure

```
medsense-industrial-monitor/
├── firmware/
│   ├── main.cpp            # ESP32 main loop
│   ├── sensors.h           # Sensor abstraction layer
│   ├── lora_tx.h           # LoRa packet encoding + TX
│   └── config.h            # Pin map, keys, thresholds
├── backend/
│   ├── receiver.py         # MQTT subscriber + dispatcher
│   ├── dsp_filters.py      # Bandpass, notch, Pan-Tompkins
│   ├── anomaly_detector.py # Threshold + Z-score alerts
│   └── db_writer.py        # InfluxDB / SQLite writer
├── dashboard/
│   ├── index.html
│   ├── css/style.css
│   └── js/dashboard.js     # WebSocket + Chart.js live plots
├── tests/
│   ├── test_dsp.py
│   └── test_anomaly.py
├── docs/
│   └── wiring_diagram.png
└── README.md
```

---

## Quick start

### 1. Flash firmware

```bash
# Install PlatformIO
pip install platformio

# Clone and build
git clone https://github.com/<your-username>/medsense-industrial-monitor
cd medsense-industrial-monitor/firmware
pio run --target upload
```

Edit `config.h` with your TTN App EUI, Dev EUI and App Key before flashing.

### 2. Run backend

```bash
cd backend
pip install -r requirements.txt
python receiver.py
```

### 3. Open dashboard

```bash
cd dashboard
python -m http.server 8080
# Open http://localhost:8080
```

---

## Signal processing pipeline

```
Raw ADC signal (12-bit, 500 Hz)
        │
        ▼
  Bandpass filter (0.5–40 Hz)     ← removes baseline wander + HF noise
        │
        ▼
  Notch filter (60 Hz)            ← removes power line interference
        │
        ▼
  Pan-Tompkins QRS detector       ← extracts R-peaks → heart rate (BPM)
        │
        ▼
  Anomaly detection               ← Z-score + threshold on HR, SpO2, Temp
        │
        ▼
  DB write + WebSocket broadcast
```

Filters are prototyped in MATLAB (`docs/filter_design.mlx`) then exported as second-order sections (SOS) and implemented with `scipy.signal.sosfilt` in Python.

---

## LoRa packet format

Each transmission is a 12-byte binary payload (little-endian):

| Bytes | Field       | Type    | Resolution      |
|-------|-------------|---------|-----------------|
| 0–1   | Heart rate  | uint16  | 1 BPM           |
| 2–3   | SpO2        | uint16  | 0.01 %          |
| 4–5   | Temperature | int16   | 0.01 °C         |
| 6–9   | Timestamp   | uint32  | Unix epoch (s)  |
| 10    | Status      | uint8   | flags bitmask   |
| 11    | RSSI proxy  | int8    | dBm             |

Encoding uses little-endian packing to minimize payload size and extend battery life (fewer retransmissions).

---

## Anomaly detection

Three independent detectors run in parallel:

- **Threshold**: HR < 40 or > 180 BPM → immediate alert
- **Z-score**: rolling 60-sample window, z > 3.0 → statistical outlier alert  
- **Trend**: SpO2 dropping > 5% in 2 min → desaturation warning

Alerts are published to an MQTT `alerts/` topic and surfaced in the dashboard.

---

## Relevance to industrial IoT

This project directly mirrors the challenges addressed by:

- **Semtech SX1276/SX1278** — the same LoRa chipset used in industrial asset tracking, smart agriculture, and factory floor monitoring
- **Bosch BME sensor family** — similar multi-parameter environmental sensing and fusion strategies
- **Balluff BNI IoT sensors** — shared architecture of embedded acquisition → industrial protocol → cloud processing

The techniques implemented here — packet encoding, DSP filtering, anomaly detection, and real-time dashboarding — are directly transferable to industrial sensor networks.

---

## Author

**Diana Laura Bocardo González**  
Biomedical Engineering student | Aguascalientes, MX  
# MedSense Industrial Monitor

> Real-time biomedical signal acquisition and transmission system using LoRaWAN and ESP32, designed for long-range, low-power industrial monitoring environments.

![Dashboard demo](docs/medsense_dashboard.gif)


---

## Overview

MedSense Industrial Monitor is an end-to-end IoT pipeline that:

1. **Acquires** ECG, SpO2, and body temperature signals via medical-grade sensors connected to an ESP32
2. **Transmits** compressed data packets over LoRaWAN (SX1276 / 915 MHz) to a gateway
3. **Processes** incoming signals in a Python backend with DSP filtering, anomaly detection, and time-series storage
4. **Visualizes** all data in a live web dashboard with alerts, CSV export, and trend analysis

This project demonstrates integration of biomedical instrumentation with industrial IoT protocols — bridging healthcare-grade sensing with the reliability standards of industrial automation.

---

## Stack

| Layer         | Technology                                   |
|---------------|----------------------------------------------|
| Firmware      | C/C++ (Arduino framework), ESP-IDF           |
| Wireless      | LoRaWAN via SX1276 — Semtech chipset         |
| Protocol      | MQTT over TLS, The Things Network (TTN)      |
| Backend       | Python 3.11 — paho-mqtt, scipy, InfluxDB     |
| Dashboard     | Vanilla JS + Chart.js + WebSocket            |
| DSP           | MATLAB prototype → Python (scipy.signal)     |

---

## Hardware

| Component          | Part number     | Purpose                        |
|--------------------|-----------------|--------------------------------|
| Microcontroller    | ESP32-WROOM-32  | Main compute + WiFi fallback   |
| LoRa transceiver   | Semtech SX1276  | 915 MHz long-range comms       |
| ECG frontend       | AD8232          | Heart rate + ECG waveform      |
| Pulse oximeter     | MAX30102        | SpO2 + heart rate (optical)    |
| IR thermometer     | MLX90614        | Contactless body temperature   |
| Power              | LiPo 3.7V 2000mAh | ~48h battery life            |

---

## Repository structure

```
medsense-industrial-monitor/
├── firmware/
│   ├── main.cpp            # ESP32 main loop
│   ├── sensors.h           # Sensor abstraction layer
│   ├── lora_tx.h           # LoRa packet encoding + TX
│   └── config.h            # Pin map, keys, thresholds
├── backend/
│   ├── receiver.py         # MQTT subscriber + dispatcher
│   ├── dsp_filters.py      # Bandpass, notch, Pan-Tompkins
│   ├── anomaly_detector.py # Threshold + Z-score alerts
│   └── db_writer.py        # InfluxDB / SQLite writer
├── dashboard/
│   ├── index.html
│   ├── css/style.css
│   └── js/dashboard.js     # WebSocket + Chart.js live plots
├── tests/
│   ├── test_dsp.py
│   └── test_anomaly.py
├── docs/
│   └── wiring_diagram.png
└── README.md
```

---

## Quick start

### 1. Flash firmware

```bash
# Install PlatformIO
pip install platformio

# Clone and build
git clone https://github.com/<your-username>/medsense-industrial-monitor
cd medsense-industrial-monitor/firmware
pio run --target upload
```

Edit `config.h` with your TTN App EUI, Dev EUI and App Key before flashing.

### 2. Run backend

```bash
cd backend
pip install -r requirements.txt
python receiver.py
```

### 3. Open dashboard

```bash
cd dashboard
python -m http.server 8080
# Open http://localhost:8080
```

---

## Signal processing pipeline

```
Raw ADC signal (12-bit, 500 Hz)
        │
        ▼
  Bandpass filter (0.5–40 Hz)     ← removes baseline wander + HF noise
        │
        ▼
  Notch filter (60 Hz)            ← removes power line interference
        │
        ▼
  Pan-Tompkins QRS detector       ← extracts R-peaks → heart rate (BPM)
        │
        ▼
  Anomaly detection               ← Z-score + threshold on HR, SpO2, Temp
        │
        ▼
  DB write + WebSocket broadcast
```

Filters are prototyped in MATLAB (`docs/filter_design.mlx`) then exported as second-order sections (SOS) and implemented with `scipy.signal.sosfilt` in Python.

---

## LoRa packet format

Each transmission is a 12-byte binary payload (little-endian):

| Bytes | Field       | Type    | Resolution      |
|-------|-------------|---------|-----------------|
| 0–1   | Heart rate  | uint16  | 1 BPM           |
| 2–3   | SpO2        | uint16  | 0.01 %          |
| 4–5   | Temperature | int16   | 0.01 °C         |
| 6–9   | Timestamp   | uint32  | Unix epoch (s)  |
| 10    | Status      | uint8   | flags bitmask   |
| 11    | RSSI proxy  | int8    | dBm             |

Encoding uses little-endian packing to minimize payload size and extend battery life (fewer retransmissions).

---

## Anomaly detection

Three independent detectors run in parallel:

- **Threshold**: HR < 40 or > 180 BPM → immediate alert
- **Z-score**: rolling 60-sample window, z > 3.0 → statistical outlier alert  
- **Trend**: SpO2 dropping > 5% in 2 min → desaturation warning

Alerts are published to an MQTT `alerts/` topic and surfaced in the dashboard.

---

## Relevance to industrial IoT

This project directly mirrors the challenges addressed by:

- **Semtech SX1276/SX1278** — the same LoRa chipset used in industrial asset tracking, smart agriculture, and factory floor monitoring
- **Bosch BME sensor family** — similar multi-parameter environmental sensing and fusion strategies
- **Balluff BNI IoT sensors** — shared architecture of embedded acquisition → industrial protocol → cloud processing

The techniques implemented here — packet encoding, DSP filtering, anomaly detection, and real-time dashboarding — are directly transferable to industrial sensor networks.

---

## Author

**Diana Laura Bocardo González**  
Biomedical Engineering student | Aguascalientes, MX  
www.linkedin.com/in/diana-bocardo · dlaurag2001@hotmail.com
