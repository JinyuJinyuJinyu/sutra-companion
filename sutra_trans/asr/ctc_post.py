"""CTC posterior front-ends of different sizes for the acoustic tracker (model-size ladder).

Every model exposes the same interface as sv_post.SenseVoicePosteriors:
    log_probs(x) -> (T, V) log-softmax, one row per `frame_s` seconds of x (16 kHz float32 mono)
    tokens: list[str] (V), blank: int, frame_s: float, name: str
and CtcPostEngine turns any of them into an AsrEngine emitting AsrEvent.post (syllable posteriors).

Models (sherpa-onnx exports, onnxruntime, CPU; FireRed via torch, GPU or CPU):
    zipformer-ctc-small  ~30 MB int8   byte-level BPE (1000)   40 ms frames
    zipformer-ctc        ~300 MB int8  byte-level BPE (1000)   40 ms
    dolphin-base / small ~80 / 190 MB  BPE incl. CJK words (40k)  40 ms
    sensevoice           ~230 MB int8 / 900 MB fp32  chars    60 ms     (sv_post.py)
    firered-ctc          ~720 M params (st3's firered_engine)  40 ms
"""
from __future__ import annotations

import os

import numpy as np

from .vad import MODELS_DIR

SR = 16000


# ------------------------------------------------------------------ kaldi-compatible fbank (numpy)
def _mel_banks(n_mels: int, n_fft: int, low: float, high: float) -> np.ndarray:
    high = high if high > 0 else SR / 2 + high
    mel = lambda f: 1127.0 * np.log(1.0 + f / 700.0)  # noqa: E731
    lo, hi = mel(low), mel(high)
    centers = lo + (hi - lo) * np.arange(n_mels + 2) / (n_mels + 1)
    fft_mel = mel(np.arange(n_fft // 2) * SR / n_fft)
    banks = np.zeros((n_mels, n_fft // 2 + 1), np.float32)
    for m in range(n_mels):
        l, c, r = centers[m], centers[m + 1], centers[m + 2]
        banks[m, : n_fft // 2] = np.maximum(0.0, np.minimum((fft_mel - l) / (c - l), (r - fft_mel) / (r - c)))
    return banks


_BANK_CACHE: dict = {}


def kaldi_fbank(x: np.ndarray, *, scale: float = 32768.0, window: str = "povey", snip_edges: bool = True,
                low: float = 20.0, high: float = 0.0, n_mels: int = 80) -> np.ndarray:
    """Kaldi/torchaudio-compatible log mel fbank (25 ms / 10 ms, preemph 0.97, DC removal, no dither)."""
    x = np.asarray(x, np.float32) * scale
    N, L, S = len(x), 400, 160
    if snip_edges:
        if N < L:
            return np.zeros((0, n_mels), np.float32)
        n = 1 + (N - L) // S
        idx = np.arange(L)[None, :] + S * np.arange(n)[:, None]
    else:
        n = (N + S // 2) // S
        if n == 0:
            return np.zeros((0, n_mels), np.float32)
        idx = np.arange(L)[None, :] + S * np.arange(n)[:, None] + S // 2 - L // 2
        idx = np.where(idx < 0, -idx - 1, idx)
        idx = np.where(idx >= N, 2 * N - 1 - idx, idx)
        idx = np.clip(idx, 0, N - 1)
    fr = x[idx]
    fr = fr - fr.mean(axis=1, keepdims=True)
    fr = np.concatenate([fr[:, :1] - 0.97 * fr[:, :1], fr[:, 1:] - 0.97 * fr[:, :-1]], axis=1)
    k = (window, low, high, n_mels)
    if k not in _BANK_CACHE:
        a = 2 * np.pi * np.arange(L) / (L - 1)
        w = (0.5 - 0.5 * np.cos(a)) ** 0.85 if window == "povey" else 0.54 - 0.46 * np.cos(a)
        _BANK_CACHE[k] = (w.astype(np.float32), _mel_banks(n_mels, 512, low, high))
    w, banks = _BANK_CACHE[k]
    spec = np.abs(np.fft.rfft(fr * w, n=512)) ** 2
    return np.log(np.maximum(spec @ banks.T, np.finfo(np.float32).eps)).astype(np.float32)


# ------------------------------------------------------------------ token text
def _bbpe_table() -> dict[str, int]:
    """icefall byte_utils: every byte is written as one printable char inside BBPE tokens."""
    base = (list(range(256, 288)) + list(range(32, 127)) + list(range(288, 306)) + list(range(308, 319))
            + list(range(321, 329)) + list(range(330, 383)) + list(range(384, 423)))
    assert len(base) == 256
    return {chr(c): b for b, c in enumerate(base)}


def bbpe_decode(tok: str, table: dict[str, int] | None = None) -> str | None:
    """Byte-level BPE token -> text, or None if it isn't whole UTF-8 characters."""
    table = table or _bbpe_table()
    try:
        return bytes(table[c] for c in tok.replace("▁", "")).decode("utf-8")
    except (KeyError, UnicodeDecodeError):
        return None


def _read_tokens(path: str) -> list[str]:
    toks = []
    for line in open(path, encoding="utf-8"):
        line = line.rstrip("\n")
        tok, _, idx = line.rpartition(" ")
        toks.append(tok if idx.isdigit() else line)
    return toks


class _Onnx:
    name = "onnx-ctc"
    frame_s = 0.04
    blank = 0

    def _session(self, path: str, num_threads: int):
        import onnxruntime as ort

        so = ort.SessionOptions()
        so.intra_op_num_threads = num_threads
        so.inter_op_num_threads = 1
        so.log_severity_level = 3
        return ort.InferenceSession(path, sess_options=so, providers=["CPUExecutionProvider"])

    def greedy(self, lp: np.ndarray) -> str:
        ids = lp.argmax(axis=1)
        out, prev = [], -1
        for i in ids:
            if i != prev and i != self.blank:
                out.append(self.text_of[i] or "")
            prev = i
        return "".join(out).replace("▁", "")


class ZipformerCtc(_Onnx):
    """icefall non-streaming zipformer2 CTC (multi-zh, byte-level BPE)."""

    DIRS = {"zipformer-ctc-small": "sherpa-onnx-zipformer-ctc-small-zh-int8-2025-07-16",
            "zipformer-ctc": "sherpa-onnx-zipformer-ctc-zh-int8-2025-07-03"}

    def __init__(self, size: str = "zipformer-ctc-small", num_threads: int = 2):
        d = os.path.join(MODELS_DIR, self.DIRS[size])
        self.name = size
        self.sess = self._session(os.path.join(d, "model.int8.onnx"), num_threads)
        self.tokens = _read_tokens(os.path.join(d, "tokens.txt"))
        tab = _bbpe_table()
        self.text_of = [None if t.startswith("<") else bbpe_decode(t, tab) for t in self.tokens]

    def log_probs(self, x: np.ndarray) -> np.ndarray:
        f = kaldi_fbank(x, scale=1.0, window="povey", snip_edges=False, high=-400.0)
        if len(f) < 10:
            return np.zeros((0, len(self.tokens)), np.float32)
        lp = self.sess.run(["log_probs"], {"x": f[None], "x_lens": np.array([len(f)], np.int64)})[0][0]
        return lp


class DolphinCtc(_Onnx):
    """DataoceanAI Dolphin (CTC branch), multilingual incl. Mandarin."""

    DIRS = {"dolphin-base": "sherpa-onnx-dolphin-base-ctc-multi-lang-int8-2025-04-02",
            "dolphin-small": "sherpa-onnx-dolphin-small-ctc-multi-lang-int8-2025-04-02"}

    def __init__(self, size: str = "dolphin-small", num_threads: int = 2):
        d = os.path.join(MODELS_DIR, self.DIRS[size])
        self.name = size
        self.sess = self._session(os.path.join(d, "model.int8.onnx"), num_threads)
        meta = self.sess.get_modelmeta().custom_metadata_map
        self.mean = np.array([float(v) for v in meta["mean"].split(",")], np.float32)
        self.invstd = np.array([float(v) for v in meta["invstd"].split(",")], np.float32)
        self.tokens = _read_tokens(os.path.join(d, "tokens.txt"))
        self.text_of = [None if t.startswith("<") else t for t in self.tokens]
        self.out_name = self.sess.get_outputs()[0].name

    def log_probs(self, x: np.ndarray) -> np.ndarray:
        f = (kaldi_fbank(x, scale=1.0, window="povey", snip_edges=False, high=-400.0) - self.mean) * self.invstd
        if len(f) < 10:
            return np.zeros((0, len(self.tokens)), np.float32)
        return self.sess.run([self.out_name], {"x": f[None], "x_len": np.array([len(f)], np.int64)})[0][0]


class FireRedCtc:
    """FireRedASR2-AED encoder + CTC head (st3's firered_engine), ~720 M params, torch."""

    name = "firered-ctc"

    def __init__(self, device: str | None = None, vram_gb: float = 7.0):
        from .firered_engine import FireRedAedDecoder

        kw = {"mode": "ctc", "vram_gb": vram_gb}
        if device:
            kw["device"] = device
        self.dec = FireRedAedDecoder(**kw)
        self.tokens = list(self.dec.tokens)
        self.text_of = [None if t.startswith("<") else t for t in self.tokens]
        self.blank = int(self.dec.blank)
        self.frame_s = float(self.dec.FRAME_S)

    def log_probs(self, x: np.ndarray) -> np.ndarray:
        return np.asarray(self.dec.log_probs(np.asarray(x, np.float32)), np.float32)

    def greedy(self, lp: np.ndarray) -> str:
        return _Onnx.greedy(self, lp)


class SenseVoiceCtc:
    """sv_post.SenseVoicePosteriors with the common interface (int8 or fp32 export)."""

    def __init__(self, precision: str = "int8", num_threads: int = 2):
        from .sv_post import SV_DIR, SenseVoicePosteriors

        d = SV_DIR if precision == "int8" else os.path.join(MODELS_DIR, "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")
        self.m = SenseVoicePosteriors(model_dir=d, num_threads=num_threads,
                                      model_file="model.int8.onnx" if precision == "int8" else "model.onnx")
        self.name = "sensevoice" if precision == "int8" else "sensevoice-fp32"
        self.tokens, self.blank, self.frame_s = self.m.tokens, self.m.blank, 0.06
        self.text_of = [None if t.startswith("<") else t for t in self.tokens]

    def log_probs(self, x):
        return self.m.log_probs(x)

    def greedy(self, lp):
        return self.m.greedy(lp)


# ------------------------------------------------------------------ streaming engine
class CtcPostEngine:
    """AsrEngine: frame posteriors (AsrEvent.post) from any CTC model above.

    No VAD: every `hop_s` the last `win_s` of audio is decoded and the frames between the previous
    emit point and `now - right_s` are emitted (each gets >= right_s of right context and
    win_s - hop_s - right_s of left context). Silence comes out as blank frames."""

    def __init__(self, model, win_s: float = 4.0, hop_s: float = 1.0, right_s: float = 0.5, topk: int = 8):
        from .sv_post import SyllablePool

        self.model = model
        self.pool = SyllablePool(model.text_of, model.blank)
        self.win_s, self.hop_s, self.right_s, self.topk = win_s, hop_s, right_s, topk
        self.name = f"{model.name}-post"

    def _emit(self, buf: np.ndarray, buf_t0: float, from_t: float, to_t: float):
        from .base import AsrEvent
        from .sv_post import frame_records

        lp = self.model.log_probs(buf)
        if len(lp) == 0:
            return None, from_t
        fs = self.model.frame_s
        times = buf_t0 + fs * np.arange(len(lp))
        sel = np.flatnonzero((times >= from_t - 1e-6) & (times < to_t - 1e-6))
        if sel.size == 0:
            return None, from_t
        lp = lp[sel]
        pb, ps = self.pool(lp)
        recs = frame_records(pb, ps, self.pool.names, self.topk)
        t0 = float(times[sel[0]])
        t1 = float(times[sel[-1]] + fs)
        return AsrEvent(self.model.greedy(lp), t0, t1, True, None,
                        post={"t0": round(t0, 3), "dt": fs, "f": recs}), t1

    def stream(self, audio):
        win, hop = int(self.win_s * SR), int(self.hop_s * SR)
        buf = np.zeros(0, np.float32)
        buf_t0, n_total, next_at, emitted = 0.0, 0, hop, 0.0
        for chunk in audio:
            chunk = np.asarray(chunk, np.float32)
            buf = np.concatenate([buf, chunk])
            n_total += len(chunk)
            if len(buf) > win:
                drop = len(buf) - win
                buf = buf[drop:]
                buf_t0 += drop / SR
            if n_total >= next_at:
                next_at += hop
                ev, emitted = self._emit(buf, buf_t0, emitted, n_total / SR - self.right_s)
                if ev is not None:
                    yield ev
        if len(buf):
            ev, emitted = self._emit(buf, buf_t0, emitted, n_total / SR + 1.0)
            if ev is not None:
                yield ev


def ctc_post_engine(model: str = "sensevoice", num_threads: int = 2, device: str | None = None, **kw) -> CtcPostEngine:
    """Factory for the registry: model in zipformer-ctc-small | zipformer-ctc | dolphin-base |
    dolphin-small | sensevoice | sensevoice-fp32 | firered-ctc."""
    if model.startswith("zipformer"):
        m = ZipformerCtc(model, num_threads)
    elif model.startswith("dolphin"):
        m = DolphinCtc(model, num_threads)
    elif model.startswith("sensevoice"):
        m = SenseVoiceCtc("fp32" if model.endswith("fp32") else "int8", num_threads)
    elif model == "firered-ctc":
        m = FireRedCtc(device=device)
    else:
        raise ValueError(model)
    return CtcPostEngine(m, **kw)
