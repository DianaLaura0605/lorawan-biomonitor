"""
MedSense anomaly detector.

Three independent strategies run in parallel:
  1. Hard thresholds — immediate clinical alerts
  2. Z-score on rolling window — statistical outliers
  3. Trend detection — gradual desaturation or temperature rise
"""

import math
from collections import deque


class AnomalyDetector:

    WINDOW = 60   # samples in rolling window

    def __init__(self):
        self._hr_window   = deque(maxlen=self.WINDOW)
        self._spo2_window = deque(maxlen=self.WINDOW)
        self._temp_window = deque(maxlen=self.WINDOW)

        # For trend detection
        self._spo2_trend_buf = deque(maxlen=12)   # ~2 min at 10s intervals
        self._temp_trend_buf = deque(maxlen=12)

    # ── Public API ─────────────────────────────────────────────────────────
    def check(self, data: dict) -> list[str]:
        """
        Evaluate a new data point. Returns a list of alert strings.
        Never raises — returns [] on bad input.
        """
        alerts = []
        hr   = data.get("heart_rate", 0)
        spo2 = data.get("spo2", 100.0)
        temp = data.get("temp_c", 37.0)

        self._hr_window.append(hr)
        self._spo2_window.append(spo2)
        self._temp_window.append(temp)
        self._spo2_trend_buf.append(spo2)
        self._temp_trend_buf.append(temp)

        alerts += self._threshold_check(hr, spo2, temp)
        alerts += self._zscore_check()
        alerts += self._trend_check()

        return list(set(alerts))

    # ── Strategy 1: hard thresholds ────────────────────────────────────────
    def _threshold_check(self, hr: float, spo2: float, temp: float) -> list[str]:
        alerts = []
        if hr > 0 and (hr < 40 or hr > 180):
            alerts.append("THRESHOLD_HR")
        if spo2 < 90.0:
            alerts.append("THRESHOLD_SPO2_CRITICAL")
        elif spo2 < 94.0:
            alerts.append("THRESHOLD_SPO2_LOW")
        if temp > 38.5:
            alerts.append("THRESHOLD_FEVER")
        elif temp > 37.5:
            alerts.append("THRESHOLD_TEMP_ELEVATED")
        return alerts

    # ── Strategy 2: Z-score outlier detection ─────────────────────────────
    def _zscore_check(self) -> list[str]:
        alerts = []
        for name, window, z_thresh in [
            ("HR_ZSCORE",   self._hr_window,   3.0),
            ("SPO2_ZSCORE", self._spo2_window, 2.5),
            ("TEMP_ZSCORE", self._temp_window, 3.0),
        ]:
            if len(window) < 10:
                continue
            vals = list(window)
            mean = sum(vals) / len(vals)
            std  = math.sqrt(sum((v - mean) ** 2 for v in vals) / len(vals))
            if std < 1e-6:
                continue
            z = abs((vals[-1] - mean) / std)
            if z > z_thresh:
                alerts.append(name)
        return alerts

    # ── Strategy 3: trend detection ────────────────────────────────────────
    def _trend_check(self) -> list[str]:
        alerts = []

        # SpO2 drop > 5% over the buffer window
        if len(self._spo2_trend_buf) >= 6:
            start = sum(list(self._spo2_trend_buf)[:3]) / 3
            end   = sum(list(self._spo2_trend_buf)[-3:]) / 3
            if start - end > 5.0:
                alerts.append("TREND_SPO2_DECLINING")

        # Temperature rise > 1.5°C over the buffer window
        if len(self._temp_trend_buf) >= 6:
            start = sum(list(self._temp_trend_buf)[:3]) / 3
            end   = sum(list(self._temp_trend_buf)[-3:]) / 3
            if end - start > 1.5:
                alerts.append("TREND_TEMP_RISING")

        return alerts
