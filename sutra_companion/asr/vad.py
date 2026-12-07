"""Silero VAD (v5, ONNX via onnxruntime): frame-level speech probabilities for streaming audio."""
from __future__ import annotations

import os

import numpy as np

from .base import SAMPLE_RATE

MODELS_DIR = os.environ.get("SUTRA_ASR_MODELS", os.path.expanduser("~/.cache/sutra-companion/models"))
FRAME = 512                       # samples per VAD frame (32 ms at 16 kHz)
FRAME_S = FRAME / SAMPLE_RATE
_CONTEXT = 64                     # silero v5 expects the last 64 samples of the previous frame prepended


class SileroVad:
    """Streaming silero-vad v5. `probs(chunk)` returns one probability per complete 32 ms frame;
    leftover samples are kept for the next call."""

    def __init__(self, model_path: str | None = None):
        import onnxruntime as ort

        path = model_path or os.path.join(MODELS_DIR, "silero_vad_v5.onnx")
        so = ort.SessionOptions()
        so.intra_op_num_threads = 1
        so.inter_op_num_threads = 1
        self.sess = ort.InferenceSession(path, sess_options=so, providers=["CPUExecutionProvider"])
        self.reset()

    def reset(self) -> None:
        self._state = np.zeros((2, 1, 128), np.float32)
        self._ctx = np.zeros(_CONTEXT, np.float32)
        self._rest = np.zeros(0, np.float32)

    def probs(self, x: np.ndarray) -> np.ndarray:
        x = np.concatenate([self._rest, np.asarray(x, np.float32)])
        n = len(x) // FRAME
        out = np.empty(n, np.float32)
        sr = np.array(SAMPLE_RATE, np.int64)
        for i in range(n):
            fr = x[i * FRAME:(i + 1) * FRAME]
            inp = np.concatenate([self._ctx, fr])[None, :]
            p, self._state = self.sess.run(None, {"input": inp, "state": self._state, "sr": sr})
            self._ctx = fr[-_CONTEXT:]
            out[i] = p[0, 0]
        self._rest = x[n * FRAME:]
        return out


class EnergyGate:
    """Energy gate with the same `probs()` interface as SileroVad.

    Measured on real recordings (docs/ASR_EVAL.md): silero scores melodic chanting and group chanting
    with instruments at ~0, and continuous group chanting is so steady (p10..p90 within ~6 dB) that a
    floor-relative gate also stays shut. So the default ("abs") only removes near-silence: score 0.5 at
    `abs_on_db` dBFS. With adaptive=True, the score is relative to a noise floor (`pct` percentile of
    the frame level over the last `history_s`), with 0.5 at `on_db` above it. That suits solo chanting
    in a quiet room. Hallucination on drums/bells is then left to the decoder (measured per engine).
    """

    def __init__(self, adaptive: bool = False, abs_on_db: float = -50.0, on_db: float = 10.0,
                 ramp_db: float = 6.0, history_s: float = 60.0, pct: float = 10.0, abs_floor_db: float = -55.0):
        self.adaptive, self.abs_on_db, self.on_db, self.ramp_db = adaptive, abs_on_db, on_db, ramp_db
        self.abs_floor_db, self.pct = abs_floor_db, pct
        self.hist = np.full(max(8, int(history_s / FRAME_S)), -60.0, np.float32)
        self.n = 0
        self.rest = np.zeros(0, np.float32)

    def probs(self, x: np.ndarray) -> np.ndarray:
        x = np.concatenate([self.rest, np.asarray(x, np.float32)])
        n = len(x) // FRAME
        self.rest = x[n * FRAME:]
        if n == 0:
            return np.zeros(0, np.float32)
        fr = x[:n * FRAME].reshape(n, FRAME)
        db = 10 * np.log10(np.mean(fr * fr, axis=1) + 1e-12)
        if not self.adaptive:
            return np.clip(0.5 + (db - self.abs_on_db) / self.ramp_db, 0.0, 1.0).astype(np.float32)
        out = np.empty(n, np.float32)
        for i, d in enumerate(db):
            self.hist[self.n % len(self.hist)] = max(d, -90.0)
            self.n += 1
            filled = self.hist if self.n >= len(self.hist) else self.hist[:self.n]
            floor = float(np.percentile(filled, self.pct)) if self.n > 30 else -60.0
            out[i] = 0.0 if d < self.abs_floor_db else np.clip(0.5 + (d - floor - self.on_db) / self.ramp_db, 0, 1)
        return out
