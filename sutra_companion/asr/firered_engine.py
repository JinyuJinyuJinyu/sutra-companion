"""FireRedASR2-AED (Xiaohongshu, Apache-2.0, 2026): ~1B attention encoder-decoder Mandarin ASR with a
CTC head (used for char timestamps), run on gate segments.

The model code is not on PyPI. Clone it once (outside this repo):
    git clone --depth 1 https://github.com/FireRedTeam/FireRedASR2S ~/.cache/sutra-companion/src/FireRedASR2S
    pip install kaldiio kaldi-native-fbank sentencepiece
Weights: Hugging Face FireRedTeam/FireRedASR2-AED (downloaded on first use).
"""
from __future__ import annotations

import os
import sys

import numpy as np

from .base import SAMPLE_RATE
from .streaming import Decoded, SegmenterConfig, VadSegmentEngine, is_cjk

FIRERED_SRC = os.environ.get("SUTRA_FIRERED_SRC",
                             os.path.expanduser("~/.cache/sutra-companion/src/FireRedASR2S/fireredasr2s"))


class FireRedAedDecoder:
    """mode "aed": attention-decoder beam search; "ctc": greedy CTC on the encoder only (the attention
    decoder is then not loaded at all: ~half the weights).

    Posterior API (e.g. for an acoustic tracker), any mode:
        d = FireRedAedDecoder(mode="ctc")
        lp = d.log_probs(x)    # x: 16 kHz float32 mono in [-1, 1] -> (T, V) float32 CTC log-softmax
        d.tokens               # V sentencepiece pieces (CJK chars; latin pieces carry the "▁" word marker)
        d.blank                # 0
        d.FRAME_S              # 0.04 s per row (10 ms fbank, 4x subsampling); row f is centred at (f + 0.5) * FRAME_S
    """
    FRAME_S = 0.04   # encoder frame period (10 ms fbank, 4x subsampling)

    def __init__(self, device: str = "auto", half: bool = True, beam_size: int = 3, vram_gb: float | None = None,
                 model_dir: str | None = None, mode: str = "aed"):
        import torch

        from .hf_engines import cap_vram, reject_reason

        if not os.path.isdir(FIRERED_SRC):
            raise FileNotFoundError(f"{FIRERED_SRC} missing: see sutra_companion/asr/firered_engine.py")
        if FIRERED_SRC not in sys.path:
            sys.path.insert(0, FIRERED_SRC)
        import fireredasr2.asr as fa
        from fireredasr2.asr import FireRedAsr2, FireRedAsr2Config

        if model_dir is None:
            from huggingface_hub import snapshot_download

            model_dir = snapshot_download("FireRedTeam/FireRedASR2-AED")
        gpu = torch.cuda.is_available() and device != "cpu"
        if gpu:
            cap_vram("cuda:0", vram_gb)
        cfg = FireRedAsr2Config(use_gpu=gpu, use_half=half and gpu, beam_size=beam_size, return_timestamp=True)
        dtype = (torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16) if (half and gpu) else None
        fa.load_fireredasr_aed_model = lambda path: _load_lowmem(path, "cuda" if gpu else "cpu", dtype,
                                                                 keep_decoder=(mode == "aed"))
        self.m = FireRedAsr2.from_pretrained("aed", model_dir, cfg)
        ctc = self.m.model.ctc            # torchaudio's forced_align (timestamps) needs fp32 log-probs
        ctc_forward = ctc.forward
        ctc.forward = lambda *a, **k: ctc_forward(*a, **k).float()
        self.reject_reason = reject_reason
        self.mode, self.torch, self.gpu, self.dtype = mode, torch, gpu, dtype
        tk = self.m.tokenizer
        self.tokens = [tk.detokenize([i], "", False) for i in range(self.m.model.ctc.ctc_lo.out_features)]
        self.blank = 0

    def log_probs(self, x: np.ndarray) -> np.ndarray:
        """(T, V) CTC log-probs, one row per 40 ms encoder frame of x."""
        t = self.torch
        pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
        feats, lengths, _, _, _ = self.m.feat_extractor([(SAMPLE_RATE, pcm)], ["seg"])
        if feats is None:
            return np.zeros((0, len(self.tokens)), np.float32)
        with t.no_grad():
            if self.gpu:
                feats, lengths = feats.cuda(), lengths.cuda()
                if self.dtype is not None:
                    feats = feats.to(self.dtype)
            enc, enc_len, _ = self.m.model.encoder(feats, lengths)
            lp = self.m.model.ctc(enc)[0, : int(enc_len[0])].float().cpu().numpy()
        return lp

    def greedy_tokens(self, lp: np.ndarray) -> list[tuple[str, float]]:
        ids = lp.argmax(axis=1)
        out, prev = [], -1
        for f, i in enumerate(ids):
            if i != prev and i != self.blank:
                tok = self.tokens[i]
                if tok not in ("<sil>", "<blank>", "<unk>"):
                    out.append((tok, (f + 0.5) * self.FRAME_S))
            prev = i
        return out

    def decode(self, x: np.ndarray) -> Decoded:
        if self.mode == "ctc":
            toks = [(c, tt) for tok, tt in self.greedy_tokens(self.log_probs(x)) for c in tok if is_cjk(c)]
            text = "".join(c for c, _ in toks)
            why = self.reject_reason(text, len(x) / SAMPLE_RATE)
            if why:
                return Decoded([], {"rejected": [(why, text)]})
            return Decoded(toks, {"raw": text})
        pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
        r = self.m.transcribe(["seg"], [(SAMPLE_RATE, pcm)])[0]
        text = r.get("text", "")
        why = self.reject_reason(text, len(x) / SAMPLE_RATE)
        if why:
            return Decoded([], {"rejected": [(why, text)]})
        toks: list[tuple[str, float | None]] = []
        for tok, a, b in r.get("timestamp") or []:
            cs = [c for c in tok if is_cjk(c)]
            for i, c in enumerate(cs):
                toks.append((c, a + (b - a) * (i + 0.5) / len(cs)))
        if not toks:
            toks = [(c, None) for c in text if is_cjk(c)]
        return Decoded(toks, {"raw": text, "confidence": r.get("confidence")})


def _load_lowmem(path: str, device: str, dtype, keep_decoder: bool = True):
    """The upstream loader holds the fp32 checkpoint and a fp32 model in RAM at once (~10 GB peak RSS).
    Here the checkpoint is memory-mapped, the model's parameters created empty, and each tensor moved
    straight to the target device/dtype."""
    import torch
    from fireredasr2.models.fireredasr_aed import FireRedAsrAed

    from accelerate import init_empty_weights

    pkg = torch.load(path, map_location="cpu", mmap=True, weights_only=False)
    with init_empty_weights():     # parameters on meta, buffers real
        model = FireRedAsrAed.from_args(pkg["args"])
    if not keep_decoder:           # CTC-only use: never materialise the attention decoder
        model.decoder = None
        state = {k: v for k, v in pkg["model_state_dict"].items() if not k.startswith("decoder.")}
    else:
        state = pkg["model_state_dict"]
    missing, _ = model.load_state_dict(state, strict=False, assign=True)
    meta = [n for n, t in list(model.named_parameters()) + list(model.named_buffers()) if t.is_meta]
    if missing or meta:
        raise RuntimeError(f"FireRed low-memory load: missing {missing[:5]}, meta {meta[:5]}")
    model.to(device=device, dtype=dtype) if dtype is not None else model.to(device)
    del pkg
    return model


def firered_aed(device: str = "auto", half: bool = True, beam_size: int = 3, vram_gb: float | None = None, mode: str = "aed",
                **seg_kw) -> VadSegmentEngine:
    """mode "aed": attention decoder beam search (+ CTC timestamps); "ctc": greedy CTC on the encoder only
    (no language model in the loop: more phonetic, much faster; decoder weights not loaded)."""
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, **seg_kw})
    return VadSegmentEngine(FireRedAedDecoder(device, half, beam_size, vram_gb, mode=mode), cfg,
                            name=f"firered-{mode}")
