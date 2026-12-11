"""SenseVoice-small CTC posteriors (onnxruntime, no torch): per-frame token probabilities instead of
just the best text. The acoustic tracker (sutra_companion/acoustic.py) uses these to follow the
chant even when the 1-best transcript is wrong (mantras, noisy group chanting).

Frames are 60 ms (10 ms fbank, low-frame-rate stacking 7/6). Feature pipeline = FunASR WavFrontend:
kaldi fbank (80 mel, 25/10 ms, hamming, no dither) on int16-scaled audio -> LFR(7, 6) -> CMVN.
"""
from __future__ import annotations

import os

import numpy as np

from .vad import MODELS_DIR

SV_DIR = os.path.join(MODELS_DIR, "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17")
SV_FP32_DIR = os.path.join(MODELS_DIR, "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-2024-07-17")  # same model, unquantized
FRAME_S = 0.06
SR = 16000


# ------------------------------------------------------------------ kaldi-compatible fbank (numpy)
def _mel_banks(n_mels=80, n_fft=512, sr=SR, low=20.0, high=0.0):
    high = high if high > 0 else sr / 2 + high
    mel = lambda f: 1127.0 * np.log(1.0 + f / 700.0)  # noqa: E731
    lo, hi = mel(low), mel(high)
    centers = lo + (hi - lo) * np.arange(n_mels + 2) / (n_mels + 1)
    fft_mel = mel(np.arange(n_fft // 2) * sr / n_fft)
    banks = np.zeros((n_mels, n_fft // 2 + 1), np.float32)
    for m in range(n_mels):
        l, c, r = centers[m], centers[m + 1], centers[m + 2]
        up = (fft_mel - l) / (c - l)
        down = (r - fft_mel) / (r - c)
        banks[m, : n_fft // 2] = np.maximum(0.0, np.minimum(up, down))
    return banks


_BANKS = _mel_banks()
_WIN = (0.54 - 0.46 * np.cos(2 * np.pi * np.arange(400) / 399)).astype(np.float32)  # hamming


def fbank(x: np.ndarray) -> np.ndarray:
    """Kaldi fbank (snip_edges, preemph 0.97, DC removal, hamming, power, log mel). x: float [-1,1]."""
    x = np.asarray(x, np.float32) * 32768.0
    if len(x) < 400:
        return np.zeros((0, 80), np.float32)
    n = 1 + (len(x) - 400) // 160
    idx = np.arange(400)[None, :] + 160 * np.arange(n)[:, None]
    fr = x[idx]
    fr = fr - fr.mean(axis=1, keepdims=True)
    fr = np.concatenate([fr[:, :1] - 0.97 * fr[:, :1], fr[:, 1:] - 0.97 * fr[:, :-1]], axis=1)
    fr = fr * _WIN
    spec = np.abs(np.fft.rfft(fr, n=512)) ** 2
    return np.log(np.maximum(spec @ _BANKS.T, np.finfo(np.float32).eps)).astype(np.float32)


def lfr(feat: np.ndarray, m: int = 7, n: int = 6) -> np.ndarray:
    T = feat.shape[0]
    if T == 0:
        return np.zeros((0, feat.shape[1] * m), np.float32)
    left = (m - 1) // 2
    feat = np.concatenate([np.repeat(feat[:1], left, 0), feat])
    T_lfr = int(np.ceil(T / n))
    out = np.empty((T_lfr, feat.shape[1] * m), np.float32)
    for i in range(T_lfr):
        s = i * n
        chunk = feat[s: s + m]
        if len(chunk) < m:
            chunk = np.concatenate([chunk, np.repeat(feat[-1:], m - len(chunk), 0)])
        out[i] = chunk.reshape(-1)
    return out


# ------------------------------------------------------------------ model
class SenseVoicePosteriors:
    """`log_probs(x)` -> (T, V) log-softmax over SenseVoice tokens, one row per 60 ms frame of x."""

    def __init__(self, model_dir: str = SV_DIR, num_threads: int = 2, provider: str = "cpu",
                 model_file: str = "model.int8.onnx"):
        import onnxruntime as ort

        if provider == "cuda" and hasattr(ort, "preload_dlls"):
            ort.preload_dlls()   # onnxruntime-gpu: load the pip-installed CUDA/cuDNN libraries
        so = ort.SessionOptions()
        so.intra_op_num_threads = num_threads
        so.inter_op_num_threads = 1
        prov = ["CUDAExecutionProvider", "CPUExecutionProvider"] if provider == "cuda" else ["CPUExecutionProvider"]
        self.sess = ort.InferenceSession(os.path.join(model_dir, model_file), sess_options=so, providers=prov)
        meta = self.sess.get_modelmeta().custom_metadata_map
        self.neg_mean = np.array([float(v) for v in meta["neg_mean"].split(",")], np.float32)
        self.inv_std = np.array([float(v) for v in meta["inv_stddev"].split(",")], np.float32)
        self.lang = int(meta["lang_zh"])
        self.norm = int(meta["without_itn"])
        self.tokens = []
        for line in open(os.path.join(model_dir, "tokens.txt"), encoding="utf-8"):
            line = line.rstrip("\n")
            tok, _, _ = line.rpartition(" ")
            self.tokens.append(tok)
        self.blank = 0

    def features(self, x: np.ndarray) -> np.ndarray:
        return (lfr(fbank(x)) + self.neg_mean) * self.inv_std

    def log_probs(self, x: np.ndarray) -> np.ndarray:
        f = self.features(x)
        if len(f) == 0:
            return np.zeros((0, len(self.tokens)), np.float32)
        logits = self.sess.run(["logits"], {
            "x": f[None], "x_length": np.array([len(f)], np.int32),
            "language": np.array([self.lang], np.int32), "text_norm": np.array([self.norm], np.int32)})[0][0]
        logits = logits[4:]  # first 4 frames answer the language/emotion/event/itn queries
        logits = logits - logits.max(axis=1, keepdims=True)
        return logits - np.log(np.exp(logits).sum(axis=1, keepdims=True))

    def greedy(self, lp: np.ndarray) -> str:
        ids = lp.argmax(axis=1)
        out, prev = [], -1
        for i in ids:
            if i != prev and i != self.blank:
                out.append(self.tokens[i])
            prev = i
        return "".join(out).replace("▁", " ").strip()


# ------------------------------------------------------------------ token -> syllable pooling
class SyllablePool:
    """Pools token posteriors into toneless-syllable posteriors (homophones share their mass:
    照 / 赵 / 兆 all count for "zhao"). Non-CJK tokens count as "other"."""

    def __init__(self, tokens: list[str], blank: int = 0):
        from ..phonetics import hyp_syllables, is_cjk

        syl_of = []
        for t in tokens:
            c = (t or "").replace("▁", "")
            # CJK tokens only (None = undecodable piece); a multi-char word piece counts as its first syllable
            s = hyp_syllables(c) if c and all(is_cjk(ch) for ch in c) else []
            syl_of.append(s[0] if s else None)
        self.names = sorted({s for s in syl_of if s})
        sid = {s: i for i, s in enumerate(self.names)}
        tok_syl = np.array([sid[s] if s else -1 for s in syl_of])
        tok_syl[blank] = -1
        keep = np.flatnonzero(tok_syl >= 0)
        order = keep[np.argsort(tok_syl[keep], kind="stable")]
        self.order = order
        self.starts = np.flatnonzero(np.r_[True, np.diff(tok_syl[order]) != 0])
        self.blank = blank

    def __call__(self, lp: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """log-probs (T, V) -> (blank prob (T,), syllable probs (T, S))."""
        p = np.exp(lp)
        return p[:, self.blank], np.add.reduceat(p[:, self.order], self.starts, axis=1)


def frame_records(pb: np.ndarray, ps: np.ndarray, names: list[str], k: int = 8, min_p: float = 0.003) -> list:
    """Compact per-frame records [blank, [[syl, p], ...]] (top-k syllables, p >= min_p)."""
    out = []
    k = min(k, ps.shape[1])
    top = np.argpartition(-ps, k - 1, axis=1)[:, :k]
    for t in range(len(pb)):
        cand = sorted(((float(ps[t, i]), names[i]) for i in top[t]), reverse=True)
        out.append([round(float(pb[t]), 3), [[s, round(p, 3)] for p, s in cand if p >= min_p]])
    return out


# ------------------------------------------------------------------ streaming engine
class SvPostEngine:
    """AsrEngine emitting SenseVoice frame posteriors (AsrEvent.post) besides the 1-best text.

    No VAD: every `hop_s` the last `win_s` of audio is decoded and the frames between the previous
    emit point and `now - right_s` are emitted (each frame gets >= right_s of right context and
    win_s - hop_s - right_s of left context). Silence simply comes out as blank frames.
    """

    def __init__(self, num_threads: int = 2, provider: str = "cpu", win_s: float = 4.0, hop_s: float = 1.0,
                 right_s: float = 0.5, topk: int = 8, name: str = "sensevoice-post", precision: str = "int8"):
        # precision "fp32" = the unquantized model (895 MB): the one to use with provider "cuda", where
        # the int8 model is no faster than the CPU (many quantized ops fall back to the CPU: 845 copies)
        mdir, mfile = {"int8": (SV_DIR, "model.int8.onnx"), "fp32": (SV_FP32_DIR, "model.onnx")}[precision]
        self.model = SenseVoicePosteriors(model_dir=mdir, num_threads=num_threads, provider=provider,
                                          model_file=mfile)
        self.pool = SyllablePool(self.model.tokens, self.model.blank)
        self.win_s, self.hop_s, self.right_s, self.topk, self.name = win_s, hop_s, right_s, topk, name

    def _emit(self, buf: np.ndarray, buf_t0: float, from_t: float, to_t: float):
        from .base import AsrEvent

        lp = self.model.log_probs(buf)
        if len(lp) == 0:
            return None, from_t
        times = buf_t0 + FRAME_S * np.arange(len(lp))
        sel = np.flatnonzero((times >= from_t - 1e-6) & (times < to_t - 1e-6))
        if sel.size == 0:
            return None, from_t
        lp = lp[sel]
        pb, ps = self.pool(lp)
        recs = frame_records(pb, ps, self.pool.names, self.topk)
        t0 = float(times[sel[0]])
        t1 = float(times[sel[-1]] + FRAME_S)
        ev = AsrEvent(self.model.greedy(lp), t0, t1, True, None,
                      post={"t0": round(t0, 3), "dt": FRAME_S, "f": recs})
        return ev, t1

    def stream(self, audio):
        win = int(self.win_s * SR)
        hop = int(self.hop_s * SR)
        buf = np.zeros(0, np.float32)
        buf_t0 = 0.0             # stream time of buf[0]
        n_total = 0              # samples received
        next_at = hop
        emitted = 0.0            # frames before this time were emitted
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
                now = n_total / SR
                ev, emitted = self._emit(buf, buf_t0, emitted, now - self.right_s)
                if ev is not None:
                    yield ev
        if len(buf):
            ev, emitted = self._emit(buf, buf_t0, emitted, n_total / SR + 1.0)
            if ev is not None:
                yield ev
