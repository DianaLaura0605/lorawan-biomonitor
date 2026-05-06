"""
MedSense DB writer — persists sensor readings to SQLite (dev) or InfluxDB (prod).
"""

import sqlite3
import json
import logging
from pathlib import Path

log = logging.getLogger("medsense.db")

DB_PATH = Path(__file__).parent / "medsense.db"

class DBWriter:
    def __init__(self):
        self._conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        self._create_table()
        log.info(f"SQLite DB at {DB_PATH}")

    def _create_table(self):
        self._conn.execute("""
            CREATE TABLE IF NOT EXISTS readings (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ts          INTEGER NOT NULL,
                datetime    TEXT,
                heart_rate  INTEGER,
                spo2        REAL,
                temp_c      REAL,
                rssi        INTEGER,
                flags       INTEGER,
                alerts      TEXT
            )
        """)
        self._conn.commit()

    def write(self, data: dict):
        try:
            self._conn.execute("""
                INSERT INTO readings (ts, datetime, heart_rate, spo2, temp_c, rssi, flags, alerts)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """, (
                data.get("timestamp"),
                data.get("datetime"),
                data.get("heart_rate"),
                data.get("spo2"),
                data.get("temp_c"),
                data.get("rssi"),
                data.get("flags"),
                json.dumps(data.get("alerts", [])),
            ))
            self._conn.commit()
        except Exception as e:
            log.error(f"DB write error: {e}")

    def export_csv(self, path: str = "export.csv"):
        """Export all readings to CSV."""
        import csv
        cursor = self._conn.execute(
            "SELECT datetime, heart_rate, spo2, temp_c, rssi, alerts FROM readings ORDER BY ts")
        with open(path, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(["datetime", "heart_rate_bpm", "spo2_pct", "temp_c", "rssi_dbm", "alerts"])
            writer.writerows(cursor.fetchall())
        log.info(f"Exported to {path}")
