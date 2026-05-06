"""
MedSense DSP filters — prototyped in MATLAB, implemented with scipy.signal.

Pipeline:
  Raw ADC (12-bit, 500 Hz)
    → Bandpass filter  (0.5–40 Hz)  removes baseline wander + HF noise
    → Notch filter     (60 Hz)      removes power line interference
    → Pan-Tompkins QRS detector     extracts R-peaks → instantaneous BPM
"""

import numpy as np
from scipy import signal
from collections import deque


class ECGProcessor:
    """
    Stateful ECG signal processor.
    Designed to process one sample at a time (streaming mode) or in batches.
    """

    def __init__(self, sample_rate: float = 500.0):
        self.fs = sample_rate
        self._build_filters()
        self._zi_bp  = signal.sosfilt_zi(self.sos_bp)
        self._zi_notch = signal.sosfilt_zi(self.sos_notch)

        # Pan-Tompkins state
        self._derivative_buf = deque([0.0] * 5, maxlen=5)
        self._integration_buf = deque([0.0] * int(0.150 * sample_rate),
                                      maxlen=int(0.150 * sample_rate))
        self._threshold = 0.0
        self._last_r_sample = 0
        self._sample_count  = 0
        self._bpm_history   = deque(maxlen=10)

    def _build_filters(self):
        """Design filters as second-order sections (SOS) for numerical stability."""
        # Bandpass: 0.5–40 Hz, order 4 Butterworth
        self.sos_bp = signal.butter(
            N=4,
            Wn=[0.5, 40.0],
            btype="bandpass",
            fs=self.fs,
            output="sos",
        )
        # Notch: 60 Hz (50 Hz in MX → change to 50.0 if needed)
        b_notch, a_notch = signal.iirnotch(w0=60.0, Q=30.0, fs=self.fs)
        self.sos_notch = signal.tf2sos(b_notch, a_notch)

    def process_sample(self, raw: float) -> dict:
        """
        Process a single ADC sample. Returns filtered value and, when a
        beat is detected, the instantaneous BPM.
        """
        self._sample_count += 1

        # 1. Bandpass
        bp, self._zi_bp = signal.sosfilt(
            self.sos_bp, [raw], zi=self._zi_bp)
        x = float(bp[0])

        # 2. Notch
        nt, self._zi_notch = signal.sosfilt(
            self.sos_notch, [x], zi=self._zi_notch)
        x = float(nt[0])

        # 3. Pan-Tompkins derivative + squaring + integration
        self._derivative_buf.append(x)
        d = list(self._derivative_buf)
        diff = (2*d[4] + d[3] - d[1] - 2*d[0]) / (8.0 / self.fs)
        squared = diff ** 2
        self._integration_buf.append(squared)
        integrated = float(np.mean(self._integration_buf))

        # 4. Adaptive threshold — first 2s is learning
        if self._sample_count < 2 * self.fs:
            self._threshold = max(self._threshold, integrated * 0.6)
            return {"filtered": x, "beat": False, "bpm": None}

        beat_detected = False
        bpm = None

        if integrated > self._threshold:
            refractory = int(0.2 * self.fs)   # 200 ms minimum RR
            if (self._sample_count - self._last_r_sample) > refractory:
                rr_samples = self._sample_count - self._last_r_sample
                inst_bpm = 60.0 * self.fs / rr_samples
                if 25.0 < inst_bpm < 220.0:
                    self._bpm_history.append(inst_bpm)
                    bpm = float(np.mean(self._bpm_history))
                    beat_detected = True
                self._last_r_sample = self._sample_count
            # Adaptive threshold update
            self._threshold = 0.875 * self._threshold + 0.125 * integrated

        return {"filtered": x, "beat": beat_detected, "bpm": bpm}

    def process_batch(self, raw_signal: np.ndarray) -> np.ndarray:
        """Filter an entire signal batch. Returns filtered array (no beat detection)."""
        bp = signal.sosfilt(self.sos_bp, raw_signal)
        nt = signal.sosfilt(self.sos_notch, bp)
        return nt


def demo():
    """Quick sanity check: inject a synthetic 1 Hz sine + 60 Hz noise."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fs = 500
    t  = np.linspace(0, 5, 5 * fs)
    ecg_clean = np.sin(2 * np.pi * 1.2 * t)          # 1.2 Hz "heartbeat"
    noise     = 0.3 * np.sin(2 * np.pi * 60 * t)     # 60 Hz power line
    raw       = ecg_clean + noise + 0.05 * np.random.randn(len(t))

    proc = ECGProcessor(fs)
    filtered = proc.process_batch(raw)

    fig, axes = plt.subplots(2, 1, figsize=(10, 5), sharex=True)
    axes[0].plot(t, raw,      lw=0.6, label="Raw ADC")
    axes[1].plot(t, filtered, lw=0.6, color="tab:orange", label="Filtered")
    for ax in axes:
        ax.legend(fontsize=8)
        ax.grid(True, alpha=0.3)
    axes[0].set_title("ECG DSP filter demo")
    plt.tight_layout()
    plt.savefig("filter_demo.png", dpi=120)
    print("Saved filter_demo.png")


if __name__ == "__main__":
    demo()
