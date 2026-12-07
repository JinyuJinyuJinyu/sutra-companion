"""Live-session tap: sits between the audio source and the ASR engine of the server.

- measures the input level (for the /debug page and the terminal),
- records the session (when given a folder) so it can be replayed, re-run through other engines and
  scored afterwards (tools/mic_test.py compare / align):

    <dir>/mic.wav         16 kHz mono 16-bit, what the engine heard
    <dir>/asr.jsonl       ASR events, same format as tools/asr_run dumps (t_emit = live stream time)
    <dir>/display.jsonl   every change of what the viewers saw: {t, status, text_id, segment_index, lost}
    <dir>/marks.jsonl     notes typed on the /debug page ("start heart sutra", ...)
    <dir>/meta.json       engine, source, start time, git commit; a summary is added on close

- feeds the /debug page (messages documented in sutra_companion/web/debug.html).
"""
from __future__ import annotations

import json
import struct
import subprocess
import threading
import time
from collections import deque
from pathlib import Path
from typing import Callable, Iterator

import numpy as np

from .asr.base import SAMPLE_RATE

LEVEL_EVERY_S = 0.2


def db(x: float) -> float:
    return round(float(20 * np.log10(max(x, 1e-5))), 1)


class WavWriter:
    """16-bit mono PCM WAV whose header is rewritten every few seconds, so a killed session still
    leaves a playable file."""

    def __init__(self, path: Path, sr: int = SAMPLE_RATE):
        self.f = open(path, "wb")
        self.sr = sr
        self.n = 0
        self._patched = 0.0
        self.flush()

    def _header(self) -> None:
        nbytes = self.n * 2
        self.f.write(b"RIFF" + struct.pack("<I", 36 + nbytes) + b"WAVE" + b"fmt " +
                     struct.pack("<IHHIIHH", 16, 1, 1, self.sr, self.sr * 2, 2, 16) +
                     b"data" + struct.pack("<I", nbytes))

    def write(self, x: np.ndarray) -> None:
        self.f.write((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        self.n += len(x)
        if time.monotonic() - self._patched > 2.0:
            self.flush()

    def flush(self) -> None:
        self.f.seek(0)
        self._header()
        self.f.seek(0, 2)
        self.f.flush()
        self._patched = time.monotonic()

    def close(self) -> None:
        if not self.f.closed:
            self.flush()
            self.f.close()


class LiveTap:
    def __init__(self, out_dir: str | Path | None = None, meta: dict | None = None,
                 clock: Callable[[], float] = lambda: 0.0):
        self.dir = Path(out_dir) if out_dir else None
        self.meta = dict(meta or {})
        self.clock = clock                      # live stream time (Session.clock)
        self.listeners: list[Callable[[dict], None]] = []
        self.lock = threading.Lock()
        self.backlog: deque = deque(maxlen=400)     # asr / track / mark, for pages opened late
        self.levels: deque = deque(maxlen=int(30 / LEVEL_EVERY_S))
        self.audio_s = 0.0
        self.max_behind_s = 0.0
        self.n_final = 0
        self.clip_samples = 0
        self._acc: list[np.ndarray] = []
        self._acc_n = 0
        self._last_display: tuple | None = ()
        self._last_track: tuple | None = None
        self.started = time.time()
        self.closed = False
        self.wav = self.events = self.display = self.marks = None
        if self.dir:
            self.dir.mkdir(parents=True, exist_ok=True)
            self.wav = WavWriter(self.dir / "mic.wav")
            self.events = open(self.dir / "asr.jsonl", "w", encoding="utf-8")
            self.display = open(self.dir / "display.jsonl", "w", encoding="utf-8")
            self.marks = open(self.dir / "marks.jsonl", "w", encoding="utf-8")
            self.meta.setdefault("started", time.strftime("%Y-%m-%d %H:%M:%S"))
            self.meta.setdefault("git", _git_commit())
            self._write_meta()

    # ------------------------------------------------------------------ outputs
    def _emit(self, msg: dict, keep: bool = True) -> None:
        if keep:
            self.backlog.append(msg)
        for fn in list(self.listeners):
            try:
                fn(msg)
            except Exception:  # noqa: BLE001  a dead page must not stop the session
                pass

    def hello(self) -> dict:
        return {"type": "hello", "engine": self.meta.get("engine", ""), "source": self.meta.get("source", ""),
                "recording": str(self.dir) if self.dir else None, "started": self.started,
                "texts": self.meta.get("texts", [])}

    def history(self) -> list[dict]:
        return [self.hello(), *list(self.levels), *list(self.backlog)]

    # ------------------------------------------------------------------ audio
    def wrap(self, source: Iterator[np.ndarray]) -> Iterator[np.ndarray]:
        """Pass audio through to the engine, recording it and measuring its level."""
        per = int(LEVEL_EVERY_S * SAMPLE_RATE)
        for x in source:
            with self.lock:
                if self.wav and not self.closed:
                    self.wav.write(x)
                self.audio_s += len(x) / SAMPLE_RATE
                self._acc.append(x)
                self._acc_n += len(x)
                if self._acc_n >= per:
                    y = np.concatenate(self._acc)
                    self._acc, self._acc_n = [], 0
                    clipped = int((np.abs(y) >= 0.999).sum())
                    self.clip_samples += clipped
                    behind = max(0.0, self.clock() - self.audio_s)
                    self.max_behind_s = max(self.max_behind_s, behind)
                    msg = {"type": "level", "t": round(self.audio_s, 2),
                           "rms_db": db(float(np.sqrt(np.mean(y.astype(np.float64) ** 2)))),
                           "peak_db": db(float(np.abs(y).max())), "clip": round(clipped / len(y), 4),
                           "behind_s": round(behind, 2)}
                    self.levels.append(msg)
                else:
                    msg = None
            if msg:
                self._emit(msg, keep=False)
            yield x

    # ------------------------------------------------------------------ ASR / tracker
    def on_asr(self, ev) -> None:
        t = self.clock()
        if self.events and not self.closed:
            d = ev.to_dict()
            d["t_emit"] = round(t, 3)
            d["t_arrive"] = round(self.audio_s, 3)
            with self.lock:
                self.events.write(json.dumps(d, ensure_ascii=False) + "\n")
                self.events.flush()
        self.n_final += ev.is_final
        if ev.text.strip():
            self._emit({"type": "asr", "t": round(t, 2), "t0": round(ev.t_start, 2), "t1": round(ev.t_end, 2),
                        "final": bool(ev.is_final), "text": ev.text}, keep=ev.is_final)

    def on_track(self, status: str, raw: dict | None, shown: dict | None, force: bool = False) -> None:
        t = round(self.clock(), 2)
        skey = (status, shown and shown.get("text_id"), shown and shown.get("segment_index"),
                shown and shown.get("lost"))
        if self.display and not self.closed and skey != self._last_display:
            rec = {"t": t, "status": status,
                   "text_id": shown and shown.get("text_id"), "segment_index": shown and shown.get("segment_index"),
                   "lost": bool(shown and shown.get("lost"))}
            with self.lock:
                self.display.write(json.dumps(rec, ensure_ascii=False) + "\n")
                self.display.flush()
        self._last_display = skey
        tkey = (skey, raw and (raw.get("text_id"), raw.get("segment_index"), raw.get("char_offset"),
                               raw.get("lost")))
        if force or tkey != self._last_track:
            self._last_track = tkey
            self._emit({"type": "track", "t": t, "status": status, "tracker": raw, "shown": shown})

    def mark(self, note: str) -> float:
        t = round(self.clock(), 2)
        msg = {"type": "mark", "t": t, "note": note[:200]}
        if self.marks and not self.closed:
            with self.lock:
                self.marks.write(json.dumps({"t": t, "note": msg["note"]}, ensure_ascii=False) + "\n")
                self.marks.flush()
        self._emit(msg)
        return t

    # ------------------------------------------------------------------ end
    def summary(self) -> dict:
        n = max(1, int(self.audio_s * SAMPLE_RATE))
        return {"audio_s": round(self.audio_s, 2), "asr_finals": self.n_final,
                "clipped_share": round(self.clip_samples / n, 5), "max_behind_s": round(self.max_behind_s, 2)}

    def close(self) -> dict:
        s = self.summary()
        with self.lock:
            if self.closed:
                return s
            self.closed = True
            if self.wav:
                self.wav.close()
            for f in (self.events, self.display, self.marks):
                if f and not f.closed:
                    if f is self.events:
                        f.write(json.dumps({"_summary": s}) + "\n")
                    f.close()
            if self.dir:
                self.meta["summary"] = s
                self.meta["ended"] = time.strftime("%Y-%m-%d %H:%M:%S")
                self._write_meta()
        return s

    def _write_meta(self) -> None:
        (self.dir / "meta.json").write_text(json.dumps(self.meta, ensure_ascii=False, indent=1), encoding="utf-8")


def _git_commit() -> str | None:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True,
                              cwd=Path(__file__).parent, timeout=5).stdout.strip() or None
    except Exception:  # noqa: BLE001
        return None
