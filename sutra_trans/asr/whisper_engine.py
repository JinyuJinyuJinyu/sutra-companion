"""faster-whisper (CTranslate2) wrapped as a pseudo-streaming AsrEngine (VAD/energy segments).

Whisper hallucinates on non-speech (e.g. "中文字幕志愿者 杨茜茜" on temple chanting). Outputs are
rejected by: compression ratio (repetition loops), a blacklist of known zh subtitle and YouTube
phrases, an implausible character rate, and, if `prompt` is set, any output that copies a long
stretch of the prompt verbatim while the audio was quiet.
"""
from __future__ import annotations

import re

import numpy as np

from .streaming import Decoded, SegmenterConfig, VadSegmentEngine, is_cjk

HALLUCINATION_RE = re.compile(
    r"字幕|订阅|訂閱|点赞|點贊|打赏|打賞|转发|轉發|谢谢观看|謝謝觀看|感谢观看|感謝觀看|明镜|明鏡|栏目|欄目|"
    r"Amara|志愿者|志願者|不吝|视频|視頻|频道|頻道|节目|節目|关注|關注|收看|李宗盛|优优独播|by\s*Amara")


def _pick_device(device: str) -> tuple[str, str]:
    if device != "auto":
        return device, ("float16" if device == "cuda" else "int8")
    try:
        import ctranslate2

        if ctranslate2.get_cuda_device_count() > 0:
            return "cuda", "float16"
    except Exception:
        pass
    return "cpu", "int8"


class WhisperDecoder:
    def __init__(self, model: str = "large-v3", device: str = "auto", device_index: int = 0,
                 compute_type: str | None = None, prompt: str | None = None, beam_size: int = 1,
                 reject: bool = True, max_cps: float = 8.0, cpu_threads: int = 4):
        from faster_whisper import WhisperModel

        from .text import prompt_text

        dev, ct = _pick_device(device)
        self.model = WhisperModel(model, device=dev, device_index=device_index,
                                  compute_type=compute_type or ct, cpu_threads=cpu_threads)
        self.prompt = prompt_text(prompt) if prompt else None
        self.beam_size, self.reject, self.max_cps = beam_size, reject, max_cps

    def decode(self, x: np.ndarray) -> Decoded:
        segs, _ = self.model.transcribe(
            x, language="zh", task="transcribe", beam_size=self.beam_size, temperature=0.0,
            condition_on_previous_text=False, initial_prompt=self.prompt, word_timestamps=True,
            vad_filter=False, no_speech_threshold=None, log_prob_threshold=None,
            compression_ratio_threshold=None)
        toks: list[tuple[str, float | None]] = []
        rejected = []
        dur = len(x) / 16000
        for s in segs:
            text = "".join(c for c in s.text if is_cjk(c))
            why = None
            if self.reject:
                if s.compression_ratio > 2.4:
                    why = "compression"
                elif HALLUCINATION_RE.search(s.text):
                    why = "blacklist"
                elif len(text) > self.max_cps * max(dur, s.end - s.start, 0.5):
                    why = "rate"
                elif self.prompt and len(text) >= 8 and text in "".join(c for c in self.prompt if is_cjk(c)) \
                        and s.no_speech_prob > 0.6:
                    why = "prompt-copy"
            if why:
                rejected.append((why, s.text))
                continue
            for w in s.words or []:
                cs = [c for c in w.word if is_cjk(c)]
                for i, c in enumerate(cs):
                    toks.append((c, w.start + (w.end - w.start) * i / max(1, len(cs))))
        return Decoded(toks, {"rejected": rejected} if rejected else {})


def whisper(model: str = "large-v3", device: str = "auto", prompt: str | None = None, beam_size: int = 1,
            reject: bool = True, compute_type: str | None = None, device_index: int = 0, cpu_threads: int = 4,
            **seg_kw) -> VadSegmentEngine:
    """faster-whisper + gate segmentation. prompt: corpus text id (e.g. "heart_sutra") or raw text."""
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    dec = WhisperDecoder(model=model, device=device, prompt=prompt, beam_size=beam_size, reject=reject,
                         compute_type=compute_type, device_index=device_index, cpu_threads=cpu_threads)
    return VadSegmentEngine(dec, cfg, name=f"whisper-{model}" + ("-prompt" if prompt else ""))
