"""LLM-decoder ASR models through Hugging Face transformers (torch, GPU), run on gate segments.

  qwen3-asr-0.6b / qwen3-asr-1.7b   Qwen3-ASR (Apache-2.0, Jan 2026): AuT encoder + Qwen3 LLM decoder
  fun-asr-nano                      Fun-ASR-Nano-2512 (Apache-2.0, Dec 2025): 0.8B, Tongyi Lab

Both take optional biasing text: `prompt` = a corpus text id / "corpus" / raw text, given to the
model as context. These decoders give no timestamps, so the segmenter spreads chars evenly over the
segment. LLM decoders can invent fluent text on noise, so every output goes through the same rejection
rules as whisper (zh subtitle blacklist, character rate, repetition) and the filler filter.

VRAM: `vram_gb` caps the whole process (torch allocator cap = vram_gb - CUDA context estimate); None = no cap.
"""
from __future__ import annotations

import re
import zlib

import numpy as np

from .base import SAMPLE_RATE
from .streaming import Decoded, SegmenterConfig, VadSegmentEngine, is_cjk

CUDA_CONTEXT_GB = 0.45   # CUDA context + cuBLAS workspace, measured on the RTX 3060 with torch 2.15

MODELS = {
    "qwen3-asr-0.6b": ("Qwen/Qwen3-ASR-0.6B-hf", "Qwen3ASRForConditionalGeneration"),
    "qwen3-asr-1.7b": ("Qwen/Qwen3-ASR-1.7B-hf", "Qwen3ASRForConditionalGeneration"),
    "fun-asr-nano": ("FunAudioLLM/Fun-ASR-Nano-2512-hf", "FunAsrNanoForConditionalGeneration"),
}


def cap_vram(device: str, vram_gb: float | None) -> None:
    """Cap this process's torch allocator so the whole process (incl. CUDA context) stays within vram_gb.
    None = no cap."""
    import torch

    if vram_gb is None or not device.startswith("cuda"):
        return
    idx = int(device.split(":")[1]) if ":" in device else 0
    total = torch.cuda.get_device_properties(idx).total_memory / 2**30
    frac = max(0.05, min(1.0, (vram_gb - CUDA_CONTEXT_GB) / total))
    torch.cuda.set_per_process_memory_fraction(frac, idx)


def reject_reason(text: str, dur: float, max_cps: float = 8.0) -> str | None:
    """Why a decoded segment text looks like a hallucination (None = keep)."""
    from .whisper_engine import HALLUCINATION_RE

    cjk = "".join(c for c in text if is_cjk(c))
    if HALLUCINATION_RE.search(text):
        return "blacklist"
    if len(cjk) > max_cps * max(dur, 0.5):
        return "rate"
    if len(cjk) >= 12 and len(zlib.compress(cjk.encode())) / len(cjk.encode()) < 1 / 2.4:
        return "repetition"
    return None


class HfLlmAsrDecoder:
    def __init__(self, model: str = "qwen3-asr-0.6b", device: str = "auto", dtype: str = "auto",
                 prompt: str | None = None, keywords: str | None = None, vram_gb: float | None = None,
                 max_new_tokens: int = 64, reject: bool = True, max_cps: float = 8.0, quant: str | None = None):
        import torch
        import transformers

        from .frontend import torch_device
        from .text import hotword_phrases, prompt_text

        repo, cls = MODELS[model]
        self.dev = torch_device(device)
        if dtype == "auto":   # bf16 on Ampere+, fp32 on Pascal (no fast fp16/bf16 there)
            ok = self.dev.startswith("cuda") and torch.cuda.get_device_capability(self.dev)[0] >= 8
            dtype = "bfloat16" if ok else "float32"
        self.dtype = getattr(torch, dtype)
        cap_vram(self.dev, vram_gb)
        self.torch = torch
        self.kind = model.split("-")[0]
        self.proc = transformers.AutoProcessor.from_pretrained(repo)
        if quant in ("int8", "int4"):   # bitsandbytes weight quantisation (to fit the 1.7B model in 4 GB)
            qc = transformers.BitsAndBytesConfig(load_in_8bit=quant == "int8", load_in_4bit=quant == "int4",
                                                 bnb_4bit_compute_dtype=self.dtype,
                                                 llm_int8_skip_modules=["audio_tower", "lm_head"])
            self.m = getattr(transformers, cls).from_pretrained(repo, dtype=self.dtype, quantization_config=qc,
                                                                device_map={"": self.dev}).eval()
        else:
            self.m = getattr(transformers, cls).from_pretrained(repo, dtype=self.dtype).to(self.dev).eval()
        self.prompt = prompt_text(prompt, max_chars=300) if prompt else None
        self.keywords = hotword_phrases(keywords)[:200] if keywords else None
        self.max_new_tokens, self.reject, self.max_cps = max_new_tokens, reject, max_cps

    def _inputs(self, x: np.ndarray):
        kw = {"language": "zh"}     # audio is 16 kHz, the processors' native rate
        if self.prompt:
            kw["prompt"] = self.prompt
        if self.keywords and self.kind == "fun":
            kw["keywords"] = self.keywords
        return self.proc.apply_transcription_request(x, **kw)

    def decode(self, x: np.ndarray) -> Decoded:
        t = self.torch
        inp = self._inputs(x).to(self.dev)
        for k, v in inp.items():
            if t.is_tensor(v) and v.is_floating_point():
                inp[k] = v.to(self.dtype)
        with t.inference_mode():
            out = self.m.generate(**inp, max_new_tokens=self.max_new_tokens, do_sample=False)
        gen = out[:, inp["input_ids"].shape[1]:]
        text = self.proc.batch_decode(gen, skip_special_tokens=True)[0]
        text = re.sub(r"^language\s+\w+", "", text).replace("<asr_text>", "")
        if self.reject:
            why = reject_reason(text, len(x) / SAMPLE_RATE, self.max_cps)
            if why:
                return Decoded([], {"rejected": [(why, text)]})
        return Decoded([(c, None) for c in text if is_cjk(c)], {"raw": text})


def llm_asr(model: str = "qwen3-asr-0.6b", device: str = "auto", dtype: str = "auto", prompt: str | None = None,
            keywords: str | None = None, vram_gb: float | None = None, reject: bool = True, quant: str | None = None,
            **seg_kw) -> VadSegmentEngine:
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    dec = HfLlmAsrDecoder(model=model, device=device, dtype=dtype, prompt=prompt, keywords=keywords,
                          vram_gb=vram_gb, reject=reject, quant=quant)
    return VadSegmentEngine(dec, cfg, name=model)


class DolphinDecoder:
    """Dolphin (DataoceanAI, Apache-2.0): CTC-attention ASR for Eastern languages incl. Chinese dialects."""

    def __init__(self, model: str = "small", device: str = "auto", vram_gb: float | None = None, beam_size: int = 5):
        import dolphin
        import torch

        from .frontend import torch_device

        self.dev = torch_device(device)
        cap_vram(self.dev, vram_gb)
        self.torch, self.dolphin = torch, dolphin
        self.m = dolphin.load_model(model, None, self.dev)
        self.beam_size = beam_size

    def decode(self, x: np.ndarray) -> Decoded:
        r = self.dolphin.transcribe(self.m, self.torch.from_numpy(np.ascontiguousarray(x, np.float32))[None], lang_sym="zh",
                                    region_sym="CN", beam_size=self.beam_size)
        text = getattr(r, "text_nospecial", None) or re.sub(r"<[^>]*>", "", r.text)
        why = reject_reason(text, len(x) / SAMPLE_RATE)
        if why:
            return Decoded([], {"rejected": [(why, text)]})
        return Decoded([(c, None) for c in text if is_cjk(c)], {"raw": text})


def dolphin_asr(model: str = "small", device: str = "auto", vram_gb: float | None = None, **seg_kw) -> VadSegmentEngine:
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    return VadSegmentEngine(DolphinDecoder(model, device, vram_gb), cfg, name=f"dolphin-{model}")
