"""
MedSense Industrial Monitor — Backend receiver
Subscribes to MQTT, decodes LoRa packets, applies DSP filters,
runs anomaly detection, writes to DB, and broadcasts via WebSocket.
"""

import struct
import logging
import asyncio
import json
from datetime import datetime

import paho.mqtt.client as mqtt
import websockets

from dsp_filters import ECGProcessor
from anomaly_detector import AnomalyDetector
from db_writer import DBWriter

# ── Config ─────────────────────────────────────────────────────────────────
MQTT_BROKER   = "eu1.cloud.thethings.network"
MQTT_PORT     = 8883
MQTT_USER     = "your-app-id@ttn"
MQTT_PASSWORD = "your-api-key"
MQTT_TOPIC    = "v3/+/devices/+/up"

WS_HOST = "0.0.0.0"
WS_PORT = 8765

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s [%(levelname)s] %(message)s")
log = logging.getLogger("medsense")

# ── WebSocket clients registry ─────────────────────────────────────────────
ws_clients: set = set()

# ── Packet decoder ─────────────────────────────────────────────────────────
PACKET_FMT = "<HHhIBb"   # 12 bytes little-endian
PACKET_SIZE = struct.calcsize(PACKET_FMT)

def decode_packet(raw: bytes) -> dict | None:
    """Decode a 12-byte LoRa payload into a dictionary."""
    if len(raw) < PACKET_SIZE:
        log.warning(f"Packet too short: {len(raw)} bytes")
        return None
    hr, spo2_raw, temp_raw, ts, flags, rssi = struct.unpack(PACKET_FMT, raw[:PACKET_SIZE])
    return {
        "heart_rate": hr,
        "spo2":       round(spo2_raw / 100.0, 2),
        "temp_c":     round(temp_raw  / 100.0, 2),
        "timestamp":  ts,
        "flags":      flags,
        "rssi":       rssi,
        "datetime":   datetime.utcfromtimestamp(ts).isoformat() + "Z",
        "alerts":     decode_flags(flags),
    }

def decode_flags(flags: int) -> list[str]:
    flag_map = {
        0: "LEAD_OFF",
        1: "ALERT_HR",
        2: "ALERT_SPO2",
        3: "ALERT_TEMP",
        7: "SENSOR_ERR",
    }
    return [name for bit, name in flag_map.items() if flags & (1 << bit)]

# ── MQTT callbacks ─────────────────────────────────────────────────────────
ecg_proc  = ECGProcessor(sample_rate=500)
anomaly   = AnomalyDetector()
db        = DBWriter()

def on_connect(client, userdata, flags, rc):
    if rc == 0:
        log.info(f"MQTT connected → subscribing to {MQTT_TOPIC}")
        client.subscribe(MQTT_TOPIC)
    else:
        log.error(f"MQTT connection failed: rc={rc}")

def on_message(client, userdata, msg):
    try:
        payload = json.loads(msg.payload)
        raw_b64 = payload["uplink_message"]["frm_payload"]
        import base64
        raw = base64.b64decode(raw_b64)
    except (KeyError, ValueError) as e:
        log.warning(f"Could not parse TTN payload: {e}")
        return

    data = decode_packet(raw)
    if data is None:
        return

    log.info(f"RX → HR={data['heart_rate']} bpm | SpO2={data['spo2']}% "
             f"| Temp={data['temp_c']}°C | alerts={data['alerts']}")

    # Run anomaly detector
    extra_alerts = anomaly.check(data)
    data["alerts"] = list(set(data["alerts"] + extra_alerts))

    # Persist
    db.write(data)

    # Broadcast to dashboard
    asyncio.run(broadcast(json.dumps(data)))

async def broadcast(message: str):
    if not ws_clients:
        return
    disconnected = set()
    for ws in ws_clients:
        try:
            await ws.send(message)
        except websockets.exceptions.ConnectionClosed:
            disconnected.add(ws)
    ws_clients -= disconnected

# ── WebSocket server ───────────────────────────────────────────────────────
async def ws_handler(websocket):
    ws_clients.add(websocket)
    log.info(f"Dashboard connected: {websocket.remote_address}")
    try:
        await websocket.wait_closed()
    finally:
        ws_clients.discard(websocket)
        log.info(f"Dashboard disconnected: {websocket.remote_address}")

# ── Main ───────────────────────────────────────────────────────────────────
async def main():
    client = mqtt.Client()
    client.username_pw_set(MQTT_USER, MQTT_PASSWORD)
    client.tls_set()  # Uses system CAs
    client.on_connect = on_connect
    client.on_message = on_message
    client.connect(MQTT_BROKER, MQTT_PORT, keepalive=60)
    client.loop_start()

    log.info(f"WebSocket server listening on ws://{WS_HOST}:{WS_PORT}")
    async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())
