"""Chinese chanting ASR front-end (owner: st3). Contract: base.AsrEvent / base.AsrEngine.

    from sutra_companion.asr import get_engine
    from sutra_companion.asr.sources import mic_source
    for ev in get_engine("default").stream(mic_source()):
        if ev.is_final: tracker.feed(ev)

Final events are *incremental*: each final carries only newly committed text, finals never overlap
and are never retracted, so concatenating all finals gives the full transcript. Partials carry the
current uncommitted hypothesis (display/latency only) and are superseded by the next event.

Engine modules are imported lazily inside get_engine(), so `import sutra_companion.asr` needs only numpy.
"""
from __future__ import annotations

import importlib
from typing import Any

from .base import SAMPLE_RATE, AsrEngine, AsrEvent, read_jsonl, write_jsonl

# name -> (module, factory function, default kwargs). Factories take **kwargs and return an AsrEngine.
_REGISTRY: dict[str, tuple[str, str, dict[str, Any]]] = {
    # sherpa-onnx (onnxruntime, CPU; no torch): the deployable family
    "sensevoice": ("sutra_companion.asr.sherpa_engines", "sensevoice", {}),
    # same model, frame posteriors for the acoustic tracker (AsrEvent.post)
    "sensevoice-post": ("sutra_companion.asr.sv_post", "SvPostEngine", {}),
    # model-size ladder of CTC posterior front-ends (sutra_companion/asr/ctc_post.py), smallest first
    "zipformer-ctc-small-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "zipformer-ctc-small"}),
    "dolphin-base-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "dolphin-base"}),
    "dolphin-small-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "dolphin-small"}),
    "zipformer-ctc-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "zipformer-ctc"}),
    "sensevoice-fp32-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "sensevoice-fp32"}),
    "firered-ctc-post": ("sutra_companion.asr.ctc_post", "ctc_post_engine", {"model": "firered-ctc"}),
    "paraformer-streaming": ("sutra_companion.asr.sherpa_engines", "paraformer_streaming", {}),
    "zipformer-streaming": ("sutra_companion.asr.sherpa_engines", "zipformer_streaming", {}),
    "zipformer-ctc-small": ("sutra_companion.asr.sherpa_engines", "zipformer_ctc", {}),
    "zipformer-multi": ("sutra_companion.asr.sherpa_engines", "zipformer_streaming",
                        {"model_dir": "sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13"}),
    "zipformer-multi-hw": ("sutra_companion.asr.sherpa_engines", "zipformer_streaming",
                           {"model_dir": "sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13",
                            "hotwords": "corpus"}),
    # FunASR (torch) reference implementations of the same models
    "funasr-sensevoice": ("sutra_companion.asr.funasr_engines", "sensevoice", {}),
    "funasr-paraformer-streaming": ("sutra_companion.asr.funasr_engines", "paraformer_streaming", {}),
    # faster-whisper (CTranslate2; GPU if available)
    "whisper-large-v3": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "large-v3"}),
    "whisper-medium": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "medium"}),
    "whisper-small": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "small"}),
    "whisper-base": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "base"}),
    "whisper-tiny": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "tiny"}),
    "whisper-large-v3-prompt": ("sutra_companion.asr.whisper_engine", "whisper",
                                {"model": "large-v3", "prompt": "heart_sutra"}),
    "whisper-large-v3-turbo": ("sutra_companion.asr.whisper_engine", "whisper", {"model": "large-v3-turbo"}),
    # GPU candidates (torch; docs/ASR_EVAL.md section 9)
    "paraformer-large": ("sutra_companion.asr.funasr_engines", "paraformer_large", {}),
    "qwen3-asr-0.6b": ("sutra_companion.asr.hf_engines", "llm_asr", {"model": "qwen3-asr-0.6b"}),
    "qwen3-asr-1.7b": ("sutra_companion.asr.hf_engines", "llm_asr", {"model": "qwen3-asr-1.7b"}),
    "fun-asr-nano": ("sutra_companion.asr.hf_engines", "llm_asr", {"model": "fun-asr-nano"}),
    "firered-aed": ("sutra_companion.asr.firered_engine", "firered_aed", {}),
    "firered-ctc": ("sutra_companion.asr.firered_engine", "firered_aed", {"mode": "ctc"}),
    "dolphin-small": ("sutra_companion.asr.hf_engines", "dolphin_asr", {"model": "small"}),
}
# SenseVoice frame posteriors -> the frame-synchronous tracker: best on the held-out FGS test set
# (recitation acc 0.876 vs 0.810 for SenseVoice text, docs/TRACKER_EVAL.md); user's decision 2026-12-07.
DEFAULT_ENGINE = "sensevoice-post"
TEXT_ENGINE = "sensevoice"       # text path (syllable tracker): the low-power fallback


def available_engines() -> list[str]:
    """Engine names accepted by get_engine() ('default' is an alias for DEFAULT_ENGINE)."""
    return ["default", *_REGISTRY]


def get_engine(name: str = "default", **kwargs: Any) -> AsrEngine:
    """Build an engine by name; kwargs override the registry defaults (e.g. device="cpu")."""
    if name == "default":
        name = DEFAULT_ENGINE
    try:
        mod_name, fn_name, defaults = _REGISTRY[name]
    except KeyError:
        raise ValueError(f"unknown ASR engine {name!r}; choose from {available_engines()}") from None
    factory = getattr(importlib.import_module(mod_name), fn_name)
    return factory(**{**defaults, **kwargs})


__all__ = ["SAMPLE_RATE", "AsrEngine", "AsrEvent", "read_jsonl", "write_jsonl",
           "available_engines", "get_engine", "DEFAULT_ENGINE", "TEXT_ENGINE"]
