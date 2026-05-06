#pragma once
#include <Arduino.h>
#include <Wire.h>
#include "MAX30105.h"       // SparkFun MAX3010x library
#include "heartRate.h"
#include "config.h"

// ── Data structure transmitted per packet ─────────────────────────────────
struct SensorData {
  uint16_t heartRate;       // BPM × 1
  uint16_t spo2;            // % × 100  (e.g. 9850 = 98.50%)
  int16_t  tempC;           // °C × 100 (e.g. 3680 = 36.80°C)
  uint32_t timestamp;       // Unix epoch seconds
  uint8_t  statusFlags;     // Bitmask — see config.h FLAG_*
  int8_t   rssiProxy;       // Last known RSSI (dBm), updated after TX
};

// ── MLX90614 I2C address and register ─────────────────────────────────────
#define MLX90614_ADDR   0x5A
#define MLX90614_TOBJ1  0x07

namespace Sensors {

  static MAX30105 particleSensor;

  // Rolling buffer for Pan-Tompkins-lite beat detection
  static const uint8_t RATE_SIZE = 4;
  static uint8_t rates[RATE_SIZE];
  static uint8_t rateIndex = 0;
  static long lastBeat = 0;
  static float bpmAvg = 0;

  // ── MLX90614: read object temperature via I2C ─────────────────────────
  static float readTempMLX() {
    Wire.beginTransmission(MLX90614_ADDR);
    Wire.write(MLX90614_TOBJ1);
    Wire.endTransmission(false);
    Wire.requestFrom(MLX90614_ADDR, 3);
    if (Wire.available() < 3) return -999.0f;
    uint16_t raw = Wire.read() | (Wire.read() << 8);
    return raw * 0.02f - 273.15f;   // Kelvin → Celsius
  }

  // ── Initialize all sensors ────────────────────────────────────────────
  bool init() {
    // MAX30102
    if (!particleSensor.begin(Wire, I2C_SPEED_FAST)) {
      Serial.println("[Sensors] MAX30102 not found");
      return false;
    }
    particleSensor.setup();
    particleSensor.setPulseAmplitudeRed(0x0A);
    particleSensor.setPulseAmplitudeGreen(0);

    // MLX90614 — just verify it ACKs
    Wire.beginTransmission(MLX90614_ADDR);
    if (Wire.endTransmission() != 0) {
      Serial.println("[Sensors] MLX90614 not found");
      return false;
    }

    // AD8232 lead-off pins
    pinMode(PIN_ECG_LO_P, INPUT);
    pinMode(PIN_ECG_LO_N, INPUT);

    Serial.println("[Sensors] All sensors OK");
    return true;
  }

  // ── Read one sample from all sensors ──────────────────────────────────
  SensorData read() {
    SensorData d = {};
    d.timestamp = (uint32_t)(millis() / 1000UL);  // Replace with NTP in production
    d.statusFlags = 0;

    // --- ECG lead-off check ---
    if (digitalRead(PIN_ECG_LO_P) || digitalRead(PIN_ECG_LO_N)) {
      d.statusFlags |= FLAG_LEAD_OFF;
    }

    // --- MAX30102: SpO2 + heart rate ---
    long irValue = particleSensor.getIR();
    if (checkForBeat(irValue)) {
      long delta = millis() - lastBeat;
      lastBeat = millis();
      float bpm = 60.0f / (delta / 1000.0f);
      if (bpm >= 20.0f && bpm <= 255.0f) {
        rates[rateIndex++ % RATE_SIZE] = (uint8_t)bpm;
        bpmAvg = 0;
        for (uint8_t i = 0; i < RATE_SIZE; i++) bpmAvg += rates[i];
        bpmAvg /= RATE_SIZE;
      }
    }
    d.heartRate = (uint16_t)bpmAvg;

    // Simplified SpO2: ratio of AC/DC on Red vs IR
    // In production, use the full Maxim algorithm (MAX30102 datasheet §3)
    long redValue = particleSensor.getRed();
    float ratio = (irValue > 0) ? ((float)redValue / irValue) : 0;
    float spo2 = 110.0f - 25.0f * ratio;
    spo2 = constrain(spo2, 0.0f, 100.0f);
    d.spo2 = (uint16_t)(spo2 * 100.0f);

    // --- MLX90614: temperature ---
    float temp = readTempMLX();
    d.tempC = (int16_t)(temp * 100.0f);

    // --- Alert flags ---
    if (d.heartRate < ALERT_HR_LOW || d.heartRate > ALERT_HR_HIGH)
      d.statusFlags |= FLAG_ALERT_HR;
    if (spo2 < ALERT_SPO2_LOW)
      d.statusFlags |= FLAG_ALERT_SPO2;
    if (temp > ALERT_TEMP_HIGH)
      d.statusFlags |= FLAG_ALERT_TEMP;

    return d;
  }

} // namespace Sensors
