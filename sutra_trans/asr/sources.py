"""Audio sources: generators of 16 kHz mono float32 chunks (values in [-1, 1]).

    for chunk in file_source("data/audio/heart_sutra.solo.wav", realtime=False): ...
    for chunk in mic_source(device=None, block_s=0.1): ...

Decoding uses ffmpeg (any format/sample rate/channel count -> 16 kHz mono), so mp3/ogg/flac/opus work.
Microphones: sounddevice/PortAudio when its library is installed, otherwise ffmpeg reading from the
PulseAudio/PipeWire server (or ALSA). `list_mic_devices()` shows what `device=` accepts.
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


def mic_backend(backend: str = "auto") -> str:
    """'sounddevice' if PortAudio loads, else 'pulse' (ffmpeg + PulseAudio/PipeWire), else 'alsa'."""
    if backend != "auto":
        return backend
    try:
        import sounddevice  # noqa: F401  raises OSError when the PortAudio library is missing
        return "sounddevice"
    except (ImportError, OSError):
        pass
    if shutil.which("ffmpeg") is None:
        raise RuntimeError("no microphone backend: install PortAudio (conda install -c conda-forge "
                           "portaudio) or ffmpeg")
    return "pulse" if _pulse_running() else "alsa"


def _pulse_running() -> bool:
    import os
    rt = os.environ.get("XDG_RUNTIME_DIR", f"/run/user/{os.getuid()}")
    return os.path.exists(os.path.join(rt, "pulse", "native")) or bool(os.environ.get("PULSE_SERVER"))


def list_mic_devices(backend: str = "auto") -> list[dict]:
    """Capture devices as [{"name", "label", "default"}]; pass `name` as mic_source(device=...)."""
    backend = mic_backend(backend)
    if backend == "sounddevice":
        import sounddevice as sd
        default_in = sd.default.device[0]
        return [{"name": str(i), "label": d["name"], "default": i == default_in}
                for i, d in enumerate(sd.query_devices()) if d["max_input_channels"] > 0]
    out = subprocess.run(["ffmpeg", "-hide_banner", "-sources", backend], capture_output=True, text=True).stdout
    devs = []
    for ln in out.splitlines():
        ln = ln.rstrip()
        if not ln or ln.startswith("Auto-detected"):
            continue
        default = ln.startswith("*")
        name, _, label = ln.lstrip("* ").partition(" ")
        label = label.strip().removeprefix("[").split("] (")[0].rstrip("]")
        devs.append({"name": name, "label": label, "default": default,
                     "monitor": name.endswith(".monitor")})
    return devs


def mic_source(device: int | str | None = None, block_s: float = 0.1,
               max_queue_s: float = 30.0, backend: str = "auto",
               channel: int | None = None) -> Iterator[np.ndarray]:
    """Capture from a microphone at 16 kHz mono.

    backend: 'sounddevice' (PortAudio), 'pulse' / 'alsa' (an ffmpeg subprocess), or 'auto'.
    device: sounddevice index/name, or a pulse source name ('monitor' = what the speakers play,
    e.g. a chant video on the same laptop) / ALSA device. None = the system default.
    channel: take one input channel (0 = left) instead of averaging them all.
    If the device can't open at 16 kHz natively, opens at its default rate and resamples.
    Chunks are dropped (oldest first) if the consumer falls more than `max_queue_s` behind.
    """
    backend = mic_backend(backend)
    if backend != "sounddevice":
        yield from _ffmpeg_mic(backend, device, block_s, max_queue_s, channel)
        return
    import sounddevice as sd

    try:
        sd.check_input_settings(device=device, channels=1, samplerate=SAMPLE_RATE, dtype="float32")
        dev_sr = SAMPLE_RATE
    except Exception:
        dev_sr = int(sd.query_devices(device, "input")["default_samplerate"])
    blocksize = max(1, int(round(block_s * dev_sr)))
    q: queue.Queue[np.ndarray] = queue.Queue(maxsize=max(1, int(max_queue_s / block_s)))

    n_ch = 1 if channel is None else channel + 1

    def cb(indata, frames, t, status):  # PortAudio thread
        _put_drop_oldest(q, indata[:, n_ch - 1].copy())

    with sd.InputStream(device=device, channels=n_ch, samplerate=dev_sr, dtype="float32",
                        blocksize=blocksize, callback=cb):
        while True:
            x = q.get()
            if dev_sr != SAMPLE_RATE:
                x = _resample_linear(x, dev_sr, SAMPLE_RATE)
            yield x


def _put_drop_oldest(q: queue.Queue, x) -> None:
    try:
        q.put_nowait(x)
    except queue.Full:
        try:
            q.get_nowait()
            q.put_nowait(x)
        except (queue.Empty, queue.Full):
            pass


def _ffmpeg_mic(backend: str, device, block_s: float, max_queue_s: float,
                channel: int | None) -> Iterator[np.ndarray]:
    """Mic via an ffmpeg subprocess (PulseAudio/PipeWire or ALSA), read by a thread so a slow
    consumer drops the oldest audio instead of stalling the capture."""
    import threading

    if device in (None, "", "default"):
        dev = "default"
    elif device == "monitor":
        dev = "@DEFAULT_MONITOR@" if backend == "pulse" else "default"
    else:
        dev = str(device)
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-f", backend]
    if backend == "pulse":
        cmd += ["-fragment_size", str(int(SAMPLE_RATE * 4 * block_s))]   # ~block_s of buffering
    cmd += ["-i", dev]
    if channel is not None:     # one channel: some laptop mic pairs are out of phase
        cmd += ["-af", f"pan=mono|c0=c{channel}"]
    cmd += ["-ac", "1", "-ar", str(SAMPLE_RATE), "-f", "f32le", "-"]
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    n_bytes = int(round(block_s * SAMPLE_RATE)) * 4
    q: queue.Queue = queue.Queue(maxsize=max(1, int(max_queue_s / block_s)))

    def reader() -> None:
        buf = b""
        while True:
            data = proc.stdout.read(n_bytes - len(buf))
            if not data:
                _put_drop_oldest(q, None)
                return
            buf += data
            if len(buf) == n_bytes:
                _put_drop_oldest(q, np.clip(np.frombuffer(buf, np.float32), -1.0, 1.0))
                buf = b""

    threading.Thread(target=reader, daemon=True).start()
    try:
        while True:
            x = q.get()
            if x is None:
                err = proc.stderr.read().decode(errors="replace").strip()
                raise RuntimeError(f"microphone capture stopped ({' '.join(cmd[:6])} ...): {err or 'no data'}")
            yield x
    finally:
        proc.kill()
        proc.wait()


def _resample_linear(x: np.ndarray, sr_in: int, sr_out: int) -> np.ndarray:
    """Cheap per-block resampler for mic input (speech band is far below Nyquist at 16 kHz)."""
    n_out = int(round(len(x) * sr_out / sr_in))
    if n_out <= 0:
        return np.zeros(0, np.float32)
    return np.interp(np.linspace(0, len(x) - 1, n_out), np.arange(len(x)), x).astype(np.float32)
