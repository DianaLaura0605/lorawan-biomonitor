#pragma once

// ── Pin map (ESP32 + SX1276 breakout) ─────────────────────────────────────
#define PIN_SDA         21
#define PIN_SCL         22
#define PIN_LORA_SS     5
#define PIN_LORA_RST    14
#define PIN_LORA_DIO0   2
#define PIN_ECG_LO_P    34   // AD8232 lead-off detection +
#define PIN_ECG_LO_N    35   // AD8232 lead-off detection –
#define PIN_ECG_OUT     36   // ADC1_CH0

// ── LoRa / TTN credentials ─────────────────────────────────────────────────
// Replace with your TTN credentials before flashing
#define LORA_FREQUENCY      915E6          // 915 MHz (Americas)
#define LORA_BANDWIDTH      125E3
#define LORA_SPREAD_FACTOR  7              // SF7 — good range/speed trade-off
#define LORA_TX_POWER       14             // dBm

// ── Sampling & transmission ────────────────────────────────────────────────
#define SAMPLE_RATE_HZ      500            // ADC samples per second
#define TX_INTERVAL_MS      10000          // LoRa TX every 10 seconds

// ── Alert thresholds ───────────────────────────────────────────────────────
#define ALERT_HR_LOW        40             // BPM
#define ALERT_HR_HIGH       180            // BPM
#define ALERT_SPO2_LOW      90.0f          // %
#define ALERT_TEMP_HIGH     38.5f          // °C

// ── Status flags bitmask ───────────────────────────────────────────────────
#define FLAG_LEAD_OFF       (1 << 0)       // ECG leads disconnected
#define FLAG_ALERT_HR       (1 << 1)       // Heart rate out of range
#define FLAG_ALERT_SPO2     (1 << 2)       // SpO2 below threshold
#define FLAG_ALERT_TEMP     (1 << 3)       // Temperature above threshold
#define FLAG_SENSOR_ERR     (1 << 7)       // General sensor error
