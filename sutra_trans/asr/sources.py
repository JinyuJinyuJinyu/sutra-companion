"""Audio sources: generators of 16 kHz mono float32 chunks (values in [-1, 1]).

    for chunk in file_source("data/audio/heart_sutra.solo.wav", realtime=False): ...
    for chunk in mic_source(device=None, block_s=0.1): ...

Decoding uses ffmpeg (any format/sample rate/channel count -> 16 kHz mono), so mp3/ogg/flac/opus work.
"""
from __future__ import annotations

import queue
import shutil
import subprocess
import time
from typing import Iterator

import numpy as np

from .base import SAMPLE_RATE


def load_audio(path: str, sr: int = SAMPLE_RATE) -> np.ndarray:
    """Decode a whole file to mono float32 at `sr` Hz."""
    if shutil.which("ffmpeg") is None:  # pragma: no cover
        import soundfile as sf  # fallback: wav/flac/ogg only, must already be at `sr`

        x, fsr = sf.read(path, dtype="float32", always_2d=True)
        if fsr != sr:
            raise RuntimeError(f"{path}: {fsr} Hz and no ffmpeg to resample")
        return x.mean(axis=1)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1",
           "-ar", str(sr), "-"]
    raw = subprocess.run(cmd, check=True, capture_output=True).stdout
    return np.frombuffer(raw, dtype=np.float32).copy()


def array_source(x: np.ndarray, block_s: float = 0.1, realtime: bool = False,
                 sr: int = SAMPLE_RATE) -> Iterator[np.ndarray]:
    """Yield `x` in blocks of `block_s` seconds; if realtime, pace them at wall-clock speed."""
    n = max(1, int(round(block_s * sr)))
    t0 = time.monotonic()
    for i in range(0, len(x), n):
        if realtime:
            # a chunk "arrives" once its last sample would have been captured live
            dt = t0 + (i + n) / sr - time.monotonic()
            if dt > 0:
                time.sleep(dt)
        yield x[i:i + n]


def file_source(path: str, realtime: bool = True, block_s: float = 0.1,
                pad_silence_s: float = 0.0) -> Iterator[np.ndarray]:
    """Stream a file as 16 kHz mono float32 chunks.

    realtime=True sleeps so chunks arrive at the speed of live capture (for demos / latency tests);
    realtime=False yields as fast as the consumer pulls (for batch evaluation).
    pad_silence_s appends digital silence so engines flush their last utterance.
    """
    x = load_audio(path)
    if pad_silence_s > 0:
        x = np.concatenate([x, np.zeros(int(pad_silence_s * SAMPLE_RATE), np.float32)])
    yield from array_source(x, block_s=block_s, realtime=realtime)


def mic_source(device: int | str | None = None, block_s: float = 0.1,
               max_queue_s: float = 30.0) -> Iterator[np.ndarray]:
    """Capture from a microphone (sounddevice/PortAudio) at 16 kHz mono.

    If the device can't open at 16 kHz natively, opens at its default rate and resamples.
    Chunks are dropped (oldest first) if the consumer falls more than `max_queue_s` behind.
    """
    import sounddevice as sd

    try:
        sd.check_input_settings(device=device, channels=1, samplerate=SAMPLE_RATE, dtype="float32")
        dev_sr = SAMPLE_RATE
    except Exception:
        dev_sr = int(sd.query_devices(device, "input")["default_samplerate"])
    blocksize = max(1, int(round(block_s * dev_sr)))
    q: queue.Queue[np.ndarray] = queue.Queue(maxsize=max(1, int(max_queue_s / block_s)))

    def cb(indata, frames, t, status):  # PortAudio thread
        try:
            q.put_nowait(indata[:, 0].copy())
        except queue.Full:
            try:
                q.get_nowait()
                q.put_nowait(indata[:, 0].copy())
            except queue.Empty:
                pass

    with sd.InputStream(device=device, channels=1, samplerate=dev_sr, dtype="float32",
                        blocksize=blocksize, callback=cb):
        while True:
            x = q.get()
            if dev_sr != SAMPLE_RATE:
                x = _resample_linear(x, dev_sr, SAMPLE_RATE)
            yield x


def _resample_linear(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    """Cheap per-block resampler for mic input (speech band is far below Nyquist at 16 kHz)."""
    n_out = int(round(len(x) * sr_out / sr_in))
    if n_out <= 0:
        return np.zeros(0, np.float32)
    return np.interp(np.linspace(0, len(x) - 1, n_out), np.arange(len(x)), x).astype(np.float32)
