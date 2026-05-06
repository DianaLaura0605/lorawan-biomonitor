// MedSense Industrial Monitor — ESP32 firmware
// Acquires ECG, SpO2, and temperature; transmits via LoRaWAN (SX1276)
// Author: [Tu nombre] | Biomedical Engineering

#include <Arduino.h>
#include <Wire.h>
#include <SPI.h>
#include <LoRa.h>
#include "config.h"
#include "sensors.h"
#include "lora_tx.h"

// ── State ──────────────────────────────────────────────────────────────────
static SensorData readings;
static uint32_t lastTx = 0;

// ── Setup ──────────────────────────────────────────────────────────────────
void setup() {
  Serial.begin(115200);
  Serial.println("[MedSense] Booting...");

  Wire.begin(PIN_SDA, PIN_SCL);

  if (!Sensors::init()) {
    Serial.println("[ERROR] Sensor init failed. Halting.");
    while (true) delay(1000);
  }

  if (!LoRaTx::init()) {
    Serial.println("[ERROR] LoRa init failed. Halting.");
    while (true) delay(1000);
  }

  Serial.println("[MedSense] Ready. Sampling at " + String(SAMPLE_RATE_HZ) + " Hz.");
}

// ── Main loop ──────────────────────────────────────────────────────────────
void loop() {
  // Acquire sensor data
  readings = Sensors::read();

  // Log to serial for debugging
  Serial.printf("[DATA] HR=%u bpm | SpO2=%.2f%% | Temp=%.2f°C | Status=0x%02X\n",
    readings.heartRate, readings.spo2, readings.tempC, readings.statusFlags);

  // Transmit every TX_INTERVAL_MS
  uint32_t now = millis();
  if (now - lastTx >= TX_INTERVAL_MS) {
    LoRaTx::send(readings);
    lastTx = now;
  }

  // Short sleep — main processing is interrupt-driven inside Sensors::read()
  delay(1000 / SAMPLE_RATE_HZ);
}
