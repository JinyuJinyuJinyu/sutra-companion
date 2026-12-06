"""Chinese chanting ASR front-end (owner: st3). Contract: base.AsrEvent / base.AsrEngine.

    from sutra_trans.asr import get_engine
    from sutra_trans.asr.sources import mic_source
    for ev in get_engine("default").stream(mic_source()):
        if ev.is_final: tracker.feed(ev)

Final events are *incremental*: each final carries only newly committed text, finals never overlap
and are never retracted, so concatenating all finals gives the full transcript. Partials carry the
current uncommitted hypothesis (display/latency only) and are superseded by the next event.

Engine modules are imported lazily inside get_engine(), so `import sutra_trans.asr` needs only numpy.
"""
from __future__ import annotations

import importlib
from typing import Any

from .base import SAMPLE_RATE, AsrEngine, AsrEvent, read_jsonl, write_jsonl

# name -> (module, factory function, default kwargs). Factories take **kwargs and return an AsrEngine.
_REGISTRY: dict[str, tuple[str, str, dict[str, Any]]] = {
    # sherpa-onnx (onnxruntime, CPU; no torch): the deployable family
    "sensevoice": ("sutra_trans.asr.sherpa_engines", "sensevoice", {}),
    "paraformer-streaming": ("sutra_trans.asr.sherpa_engines", "paraformer_streaming", {}),
    "zipformer-streaming": ("sutra_trans.asr.sherpa_engines", "zipformer_streaming", {}),
    "zipformer-multi": ("sutra_trans.asr.sherpa_engines", "zipformer_streaming",
                        {"model_dir": "sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13"}),
    "zipformer-multi-hw": ("sutra_trans.asr.sherpa_engines", "zipformer_streaming",
                           {"model_dir": "sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13",
                            "hotwords": "corpus"}),
    # FunASR (torch) reference implementations of the same models
    "funasr-sensevoice": ("sutra_trans.asr.funasr_engines", "sensevoice", {}),
    "funasr-paraformer-streaming": ("sutra_trans.asr.funasr_engines", "paraformer_streaming", {}),
    # faster-whisper (CTranslate2; GPU if available)
    "whisper-large-v3": ("sutra_trans.asr.whisper_engine", "whisper", {"model": "large-v3"}),
    "whisper-small": ("sutra_trans.asr.whisper_engine", "whisper", {"model": "small"}),
    "whisper-tiny": ("sutra_trans.asr.whisper_engine", "whisper", {"model": "tiny"}),
    "whisper-large-v3-prompt": ("sutra_trans.asr.whisper_engine", "whisper",
                                {"model": "large-v3", "prompt": "heart_sutra"}),
}
DEFAULT_ENGINE = "sensevoice"  # provisional; see docs/ASR_EVAL.md for the evaluated recommendation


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
           "available_engines", "get_engine", "DEFAULT_ENGINE"]
