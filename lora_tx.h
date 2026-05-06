#pragma once
#include <Arduino.h>
#include <LoRa.h>
#include "config.h"
#include "sensors.h"

// Packet format (12 bytes, little-endian):
//   [0-1]  heartRate  uint16
//   [2-3]  spo2       uint16   (% × 100)
//   [4-5]  tempC      int16    (°C × 100)
//   [6-9]  timestamp  uint32
//   [10]   flags      uint8
//   [11]   rssi       int8

namespace LoRaTx {

  bool init() {
    LoRa.setPins(PIN_LORA_SS, PIN_LORA_RST, PIN_LORA_DIO0);
    if (!LoRa.begin(LORA_FREQUENCY)) {
      Serial.println("[LoRa] begin() failed");
      return false;
    }
    LoRa.setSpreadingFactor(LORA_SPREAD_FACTOR);
    LoRa.setSignalBandwidth(LORA_BANDWIDTH);
    LoRa.setTxPower(LORA_TX_POWER);
    LoRa.setCodingRate4(5);           // CR 4/5
    LoRa.enableCrc();
    Serial.printf("[LoRa] Ready @ %.0f MHz SF%d\n",
      LORA_FREQUENCY / 1E6, LORA_SPREAD_FACTOR);
    return true;
  }

  void send(const SensorData &d) {
    uint8_t buf[12];
    buf[0]  = d.heartRate & 0xFF;
    buf[1]  = (d.heartRate >> 8) & 0xFF;
    buf[2]  = d.spo2 & 0xFF;
    buf[3]  = (d.spo2 >> 8) & 0xFF;
    buf[4]  = d.tempC & 0xFF;
    buf[5]  = (d.tempC >> 8) & 0xFF;
    buf[6]  = d.timestamp & 0xFF;
    buf[7]  = (d.timestamp >> 8) & 0xFF;
    buf[8]  = (d.timestamp >> 16) & 0xFF;
    buf[9]  = (d.timestamp >> 24) & 0xFF;
    buf[10] = d.statusFlags;
    buf[11] = (int8_t)d.rssiProxy;

    LoRa.beginPacket();
    LoRa.write(buf, sizeof(buf));
    LoRa.endPacket();

    Serial.printf("[LoRa] TX sent — %d bytes | flags=0x%02X\n",
      sizeof(buf), d.statusFlags);
  }

} // namespace LoRaTx
