"""sherpa-onnx engines (onnxruntime, CPU, no torch): the deployable family (also on Android/iOS/WASM).

Models are looked up in $SUTRA_ASR_MODELS (default ~/.cache/sutra-companion/models); see
tools/asr_fetch_models.sh for the download commands.
"""
from __future__ import annotations

import os

import numpy as np

from .base import SAMPLE_RATE
from .streaming import (Decoded, SegmenterConfig, VadGatedStreamingEngine, VadSegmentEngine, cjk_tokens,
                        is_cjk)
from .vad import MODELS_DIR

SENSEVOICE_DIR = "sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17"
PARAFORMER_STREAMING_DIR = "sherpa-onnx-streaming-paraformer-bilingual-zh-en"
ZIPFORMER_STREAMING_DIR = "sherpa-onnx-streaming-zipformer-zh-int8-2025-06-30"
ZIPFORMER_MULTI_DIR = "sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13"  # has bpe.model
ZIPFORMER_CTC_SMALL_DIR = "sherpa-onnx-zipformer-ctc-small-zh-int8-2025-07-16"           # 60 MB, offline CTC


def _m(*p: str) -> str:
    path = os.path.join(MODELS_DIR, *p)
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} missing: run tools/asr_fetch_models.sh")
    return path


class SherpaSenseVoiceDecoder:
    def __init__(self, num_threads: int = 2, language: str = "zh"):
        import sherpa_onnx

        self.rec = sherpa_onnx.OfflineRecognizer.from_sense_voice(
            model=_m(SENSEVOICE_DIR, "model.int8.onnx"), tokens=_m(SENSEVOICE_DIR, "tokens.txt"),
            num_threads=num_threads, use_itn=False, language=language)

    def decode(self, x: np.ndarray) -> Decoded:
        s = self.rec.create_stream()
        s.accept_waveform(SAMPLE_RATE, x)
        self.rec.decode_stream(s)
        r = s.result
        ts = list(r.timestamps) if len(r.timestamps) == len(r.tokens) else [None] * len(r.tokens)
        return Decoded(list(zip(r.tokens, ts)), {"lang": r.lang, "event": r.event, "emotion": r.emotion})


class SherpaZipformerCtcDecoder:
    """Offline (non-streaming) zipformer CTC on gate segments: the smallest Chinese model here."""

    def __init__(self, model_dir: str = ZIPFORMER_CTC_SMALL_DIR, num_threads: int = 2):
        import sherpa_onnx

        self.rec = sherpa_onnx.OfflineRecognizer.from_zipformer_ctc(
            model=_m(model_dir, "model.int8.onnx"), tokens=_m(model_dir, "tokens.txt"), num_threads=num_threads)

    def decode(self, x: np.ndarray) -> Decoded:
        s = self.rec.create_stream()
        s.accept_waveform(SAMPLE_RATE, x)
        self.rec.decode_stream(s)
        r = s.result
        toks = list(r.tokens)
        ts = list(r.timestamps) if len(r.timestamps) == len(toks) else [None] * len(toks)
        chars = cjk_tokens(list(zip(toks, ts)))
        text_chars = [c for c in r.text if is_cjk(c)]
        if len(text_chars) != len(chars):  # byte-level BPE pieces: fall back to untimed chars
            chars = [(c, None) for c in text_chars]
        return Decoded(chars, {"raw": r.text})


class SherpaOnlineDecoder:
    """Wraps a sherpa-onnx OnlineRecognizer; commits every new CJK char as soon as it is decoded."""

    def __init__(self, rec, tail_pad_s: float = 0.6, hotwords: str | None = None):
        self.rec = rec
        self.tail_pad = np.zeros(int(tail_pad_s * SAMPLE_RATE), np.float32)
        self.hotwords = hotwords
        self.reset()

    def reset(self) -> None:
        self.st = self.rec.create_stream(self.hotwords) if self.hotwords else self.rec.create_stream()
        self.n_done = 0

    def _new(self) -> list[tuple[str, float | None]]:
        while self.rec.is_ready(self.st):
            self.rec.decode_stream(self.st)
        r = self.rec.get_result_all(self.st)
        toks = list(r.tokens)
        ts = list(r.timestamps) if len(r.timestamps) == len(toks) else [None] * len(toks)
        chars = cjk_tokens(list(zip(toks, ts)))
        text_chars = [c for c in r.text if is_cjk(c)]
        if len(text_chars) != len(chars):  # byte-level BPE: rare chars arrive as <0xE8><0x8F><0xA9>
            chars = [(c, None) for c in text_chars]
        new = chars[self.n_done:]
        self.n_done = len(chars)
        return new

    def accept(self, x: np.ndarray):
        self.st.accept_waveform(SAMPLE_RATE, x)
        return self._new(), ""

    def finish(self):
        self.st.accept_waveform(SAMPLE_RATE, self.tail_pad)
        self.st.input_finished()
        return self._new()


def sensevoice(num_threads: int = 2, **seg_kw) -> VadSegmentEngine:
    """SenseVoiceSmall (int8) + silero VAD segmentation. seg_kw -> SegmenterConfig (e.g. max_seg_s=2.5)."""
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": 0.5, "commit": "segment", **seg_kw})
    return VadSegmentEngine(SherpaSenseVoiceDecoder(num_threads=num_threads), cfg, name="sensevoice")


def zipformer_ctc(num_threads: int = 2, model_dir: str = ZIPFORMER_CTC_SMALL_DIR, **seg_kw) -> VadSegmentEngine:
    """Small offline zipformer CTC (int8, 48 M params, 60 MB) on the same gate segments as sensevoice
    (finals only by default, like the GPU engines)."""
    cfg = SegmenterConfig(**{"max_seg_s": 3.0, "partial_every_s": None, "commit": "segment", **seg_kw})
    return VadSegmentEngine(SherpaZipformerCtcDecoder(model_dir, num_threads), cfg, name="zipformer-ctc-small")


def paraformer_streaming(num_threads: int = 2, int8: bool = True, **seg_kw) -> VadGatedStreamingEngine:
    import sherpa_onnx

    q = ".int8" if int8 else ""
    rec = sherpa_onnx.OnlineRecognizer.from_paraformer(
        tokens=_m(PARAFORMER_STREAMING_DIR, "tokens.txt"),
        encoder=_m(PARAFORMER_STREAMING_DIR, f"encoder{q}.onnx"),
        decoder=_m(PARAFORMER_STREAMING_DIR, f"decoder{q}.onnx"),
        num_threads=num_threads, sample_rate=SAMPLE_RATE, feature_dim=80, enable_endpoint_detection=False)
    cfg = SegmenterConfig(**{"max_seg_s": 1e9, "min_silence_s": 0.5, **seg_kw})
    return VadGatedStreamingEngine(SherpaOnlineDecoder(rec), cfg, name="paraformer-streaming", token_delay_s=0.6)


def zipformer_streaming(num_threads: int = 2, hotwords: str | None = None, hotwords_score: float = 2.0,
                        model_dir: str = ZIPFORMER_STREAMING_DIR, **seg_kw) -> VadGatedStreamingEngine:
    """Streaming zipformer transducer (zh, int8). `hotwords`: corpus id(s)/"corpus"/raw text for contextual
    biasing via modified beam search. Both zh zipformers use byte-level BPE, so hotwords need the model's
    bpe.model (ZIPFORMER_MULTI_DIR has it; bpe.vocab is generated from it on first use)."""
    import sherpa_onnx

    d = model_dir
    kw = dict(tokens=_m(d, "tokens.txt"), encoder=_m(d, _find(d, "encoder")), decoder=_m(d, _find(d, "decoder")),
              joiner=_m(d, _find(d, "joiner")), num_threads=num_threads, sample_rate=SAMPLE_RATE, feature_dim=80,
              enable_endpoint_detection=False)
    hw_text = None
    if hotwords:
        from .text import hotword_phrases

        hw_text = "/".join(hotword_phrases(hotwords))
        kw.update(decoding_method="modified_beam_search", max_active_paths=4, hotwords_score=hotwords_score,
                  modeling_unit="bpe", bpe_vocab=_bpe_vocab(d))
    rec = sherpa_onnx.OnlineRecognizer.from_transducer(**kw)
    cfg = SegmenterConfig(**{"max_seg_s": 1e9, "min_silence_s": 0.5, **seg_kw})
    return VadGatedStreamingEngine(SherpaOnlineDecoder(rec, hotwords=hw_text), cfg,
                                   name="zipformer-streaming" + ("-hw" if hotwords else ""), token_delay_s=0.4)


def _bpe_vocab(d: str) -> str:
    out = os.path.join(MODELS_DIR, d, "bpe.vocab")
    if not os.path.exists(out):
        import sentencepiece as spm

        sp = spm.SentencePieceProcessor(model_file=_m(d, "bpe.model"))
        with open(out, "w", encoding="utf-8") as f:
            for i in range(sp.vocab_size()):
                f.write(f"{sp.id_to_piece(i)}\t{sp.get_score(i)}\n")
    return out


def _find(d: str, stem: str) -> str:
    files = sorted(f for f in os.listdir(_m(d)) if f.startswith(stem) and f.endswith(".onnx"))
    int8 = [f for f in files if "int8" in f]
    return (int8 or files)[0]
