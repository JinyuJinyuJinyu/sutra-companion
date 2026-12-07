"""FunASR (torch) engines: reference implementations of SenseVoiceSmall and streaming Paraformer.

They are heavier than the sherpa-onnx versions (torch, ~1 GB models from ModelScope) but run on GPU.
They're kept for comparison; the sherpa-onnx family is what we deploy.
"""
from __future__ import annotations

import re

import numpy as np

from .streaming import Decoded, SegmenterConfig, VadGatedStreamingEngine, VadSegmentEngine, cjk_tokens

_TAG = re.compile(r"<\|[^|]*\|>")


def _device(device: str) -> str:
    if device != "auto":
        return device
    try:
        import torch

        return "cuda:0" if torch.cuda.is_available() else "cpu"
    except Exception:
        return "cpu"


def _automodel(**kw):
    from funasr import AutoModel

    return AutoModel(disable_update=True, disable_pbar=True, log_level="ERROR", **kw)


class FunasrSenseVoiceDecoder:
    def __init__(self, device: str = "auto"):
        self.m = _automodel(model="iic/SenseVoiceSmall", device=_device(device))

    def decode(self, x: np.ndarray) -> Decoded:
        r = self.m.generate(input=x, cache={}, language="zh", use_itn=False, output_timestamp=True)[0]
        text = _TAG.sub("", r.get("text", ""))
        ts = r.get("timestamp")
        words = r.get("words")
        if ts and words and len(ts) == len(words):
            toks = []  # timestamps are [start_ms, end_ms]; words may be multi-char: spread over the span
            for w, (a, b) in zip(words, ts):
                a, b = a / 1000.0, b / 1000.0
                cs = list(w)
                for i, c in enumerate(cs):
                    toks.append((c, float(a) + (float(b) - float(a)) * i / max(1, len(cs))))
        else:
            toks = [(c, None) for c in text]
        return Decoded(toks, {"raw": r.get("text", "")[:40]})


class FunasrParaformerOnlineDecoder:
    """paraformer-zh-streaming with 600 ms chunks ([0, 10, 5]); each chunk's new text is committed."""

    def __init__(self, device: str = "auto", chunk_size=(0, 10, 5)):
        self.m = _automodel(model="paraformer-zh-streaming", device=_device(device))
        self.cs = list(chunk_size)
        self.step = self.cs[1] * 960
        self.reset()

    def reset(self) -> None:
        self.cache: dict = {}
        self.buf = np.zeros(0, np.float32)

    def _run(self, x: np.ndarray, final: bool) -> list:
        r = self.m.generate(input=x, cache=self.cache, is_final=final, chunk_size=self.cs,
                            encoder_chunk_look_back=4, decoder_chunk_look_back=1)
        return cjk_tokens([(r[0]["text"], None)]) if r else []

    def accept(self, x: np.ndarray):
        self.buf = np.concatenate([self.buf, x])
        out = []
        while len(self.buf) >= self.step:
            out += self._run(self.buf[: self.step], False)
            self.buf = self.buf[self.step:]
        return out, ""

    def finish(self):
        out = self._run(self.buf if len(self.buf) else np.zeros(1600, np.float32), True)
        self.reset()
        return out


class FunasrParaformerLargeDecoder:
    """Offline Paraformer-large (SeACo, 220M, char timestamps, optional hotwords)."""

    def __init__(self, device: str = "auto", hotwords: str | None = None,
                 model: str = "iic/speech_seaco_paraformer_large_asr_nat-zh-cn-16k-common-vocab8404-pytorch"):
        from .text import hotword_phrases

        self.m = _automodel(model=model, device=_device(device))
        self.hotword = " ".join(hotword_phrases(hotwords)[:200]) if hotwords else None

    def decode(self, x: np.ndarray) -> Decoded:
        kw = {"hotword": self.hotword} if self.hotword else {}
        r = self.m.generate(input=x, cache={}, **kw)[0]
        chars = [c for c in r.get("text", "").replace(" ", "")]
        ts = r.get("timestamp") or []
        if len(ts) == len(chars):
            toks = [(c, (a + b) / 2000.0) for c, (a, b) in zip(chars, ts)]
        else:
            toks = [(c, None) for c in chars]
        return Decoded(cjk_tokens(toks), {"raw": r.get("text", "")})


def paraformer_large(device: str = "auto", hotwords: str | None = None, **seg_kw) -> VadSegmentEngine:
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    return VadSegmentEngine(FunasrParaformerLargeDecoder(device, hotwords), cfg, name="paraformer-large")


def sensevoice(device: str = "auto", **seg_kw) -> VadSegmentEngine:
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    return VadSegmentEngine(FunasrSenseVoiceDecoder(device), cfg, name="funasr-sensevoice")


def paraformer_streaming(device: str = "auto", **seg_kw) -> VadGatedStreamingEngine:
    cfg = SegmenterConfig(**{"max_seg_s": 1e9, "min_silence_s": 0.5, **seg_kw})
    return VadGatedStreamingEngine(FunasrParaformerOnlineDecoder(device), cfg, name="funasr-paraformer-streaming",
                                   token_delay_s=0.6)
