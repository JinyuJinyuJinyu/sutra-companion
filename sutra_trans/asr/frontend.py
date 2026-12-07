"""Audio clean-up front-ends applied to each VAD segment before decoding (SegmenterConfig.frontend).

Chanting in a hall comes with wooden fish 木魚 on every syllable, bells, reverb and many voices. These
front-ends try to hand the recogniser something closer to clean speech:

  hpss      harmonic/percussive separation (median filtering, librosa, CPU, ~free): drops drum hits
  demucs    Demucs v4 htdemucs "vocals" stem (torch, GPU if available; 44.1 kHz stereo internally)
  gtcrn     GTCRN speech denoiser (sherpa-onnx, CPU, 48 k params)
  zipenh    ZipEnhancer speech enhancement (ModelScope, torch)

Names can be chained with "+", e.g. "demucs+gtcrn". All take and return 16 kHz mono float32.
A segment is processed on its own (no extra context), so the front-end adds compute but no buffering.
"""
from __future__ import annotations

import os
from typing import Callable

import numpy as np

from .base import SAMPLE_RATE
from .vad import MODELS_DIR

Frontend = Callable[[np.ndarray], np.ndarray]


def _match_level(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """Keep the output at the input's level (recognisers and the gate are level-sensitive)."""
    rx, ry = float(np.sqrt(np.mean(x ** 2)) + 1e-9), float(np.sqrt(np.mean(y ** 2)) + 1e-9)
    g = min(rx / ry, 10.0)
    return (y * g).astype(np.float32)


def torch_device(device: str = "auto") -> str:
    import torch

    if device == "auto":
        return "cuda:0" if torch.cuda.is_available() else "cpu"
    return device


class Hpss:
    def __init__(self, margin: float = 2.0, kernel: int = 31):
        self.margin, self.kernel = margin, kernel

    def __call__(self, x: np.ndarray) -> np.ndarray:
        import librosa

        S = librosa.stft(x, n_fft=1024, hop_length=256)
        H, _ = librosa.decompose.hpss(S, kernel_size=self.kernel, margin=self.margin)
        y = librosa.istft(H, hop_length=256, length=len(x))
        return _match_level(y, x)


class Demucs:
    def __init__(self, model: str = "htdemucs", device: str = "auto", shifts: int = 0):
        import torch
        from demucs.pretrained import get_model

        self.torch = torch
        self.dev = torch_device(device)
        self.m = get_model(model).eval().to(self.dev)
        self.sr = self.m.samplerate
        self.vi = self.m.sources.index("vocals")
        self.shifts = shifts

    def __call__(self, x: np.ndarray) -> np.ndarray:
        import torchaudio.functional as AF
        from demucs.apply import apply_model

        t = self.torch
        with t.no_grad():
            w = AF.resample(t.from_numpy(np.ascontiguousarray(x)).float().to(self.dev), SAMPLE_RATE, self.sr)
            mu, sd = w.mean(), w.std() + 1e-8
            w = ((w - mu) / sd)[None].repeat(self.m.audio_channels, 1)
            out = apply_model(self.m, w[None], device=self.dev, shifts=self.shifts, split=True, overlap=0.25,
                              progress=False)[0, self.vi].mean(0)
            y = AF.resample(out * sd + mu, self.sr, SAMPLE_RATE)[: len(x)].cpu().numpy()
        if len(y) < len(x):
            y = np.pad(y, (0, len(x) - len(y)))
        return _match_level(y, x)


GTCRN_MODEL = "gtcrn_simple.onnx"


class Gtcrn:
    def __init__(self, num_threads: int = 2):
        import sherpa_onnx

        path = os.path.join(MODELS_DIR, GTCRN_MODEL)
        if not os.path.exists(path):
            raise FileNotFoundError(f"{path} missing: run tools/asr_fetch_models.sh frontends")
        cfg = sherpa_onnx.OfflineSpeechDenoiserConfig(
            model=sherpa_onnx.OfflineSpeechDenoiserModelConfig(
                gtcrn=sherpa_onnx.OfflineSpeechDenoiserGtcrnModelConfig(model=path), num_threads=num_threads))
        self.d = sherpa_onnx.OfflineSpeechDenoiser(cfg)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        r = self.d(x, SAMPLE_RATE)
        y = np.asarray(r.samples, np.float32)
        if r.sample_rate != SAMPLE_RATE:
            y = np.interp(np.arange(len(x)) * r.sample_rate / SAMPLE_RATE, np.arange(len(y)), y).astype(np.float32)
        return _match_level(y[: len(x)], x)


class ZipEnhancer:
    def __init__(self, model: str = "iic/speech_zipenhancer_ans_multiloss_16k_base"):
        from modelscope.pipelines import pipeline
        from modelscope.utils.constant import Tasks

        self.p = pipeline(Tasks.acoustic_noise_suppression, model=model)

    def __call__(self, x: np.ndarray) -> np.ndarray:
        import io

        import soundfile as sf

        buf = io.BytesIO()
        sf.write(buf, np.clip(x, -1, 1), SAMPLE_RATE, format="WAV", subtype="PCM_16")
        r = self.p(buf.getvalue())
        y = np.frombuffer(r["output_pcm"], np.int16).astype(np.float32) / 32768
        y = np.pad(y, (0, max(0, len(x) - len(y))))[: len(x)]
        return _match_level(y, x)


_FRONTENDS: dict[str, Callable[[], Frontend]] = {
    "hpss": Hpss, "demucs": Demucs, "demucs_ft": lambda: Demucs("htdemucs_ft"), "gtcrn": Gtcrn,
    "zipenh": ZipEnhancer,
}


def get_frontend(spec: str) -> Frontend:
    stages = [_FRONTENDS[n]() for n in spec.split("+")]
    if len(stages) == 1:
        return stages[0]

    def chain(x: np.ndarray) -> np.ndarray:
        for f in stages:
            x = f(x)
        return x

    return chain
