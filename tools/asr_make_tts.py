"""SYNTHETIC chanting test audio: Kokoro-82M v1.1-zh (sherpa-onnx int8) TTS of a corpus text.

    PYTHONPATH=. python tools/asr_make_tts.py great_compassion_mantra --sid 60 --speed 0.75
    PYTHONPATH=. python tools/asr_make_tts.py amitabha_sutra --segments 0-12

This writes data/audio/<text_id>-tts.wav. Ground truth comes from tools/asr_align.py, and the temple
mix from tools/asr_make_audio.py --temple <rec>. Chant readings from the corpus `readings` field
(e.g. 南無 = na mo) are applied by substituting a common homophone character before synthesis.
Kokoro reads in a speaking style, not a monotone chant, so this is a stand-in for real recordings.
"""
from __future__ import annotations

import argparse
import os
import re
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sutra_companion.asr.streaming import is_cjk  # noqa: E402
from sutra_companion.asr.text import load_text, to_simplified  # noqa: E402
from sutra_companion.asr.vad import MODELS_DIR  # noqa: E402

D = os.path.join(os.path.dirname(__file__), "..", "data", "audio")
KOKORO = os.path.join(MODELS_DIR, "kokoro-int8-multi-lang-v1_1")
SR = 16000


def homophone_table() -> dict[str, str]:
    from pypinyin import lazy_pinyin

    from asr_align import _COMMON  # type: ignore

    table: dict[str, str] = {}
    for c in _COMMON + "那摩么喝啰哆夜耶唎婆卢罗萨埵诃迦伽阿穆佉悉殿都参舍佛室瑟尼谨墀闍罚姪他":
        table.setdefault(lazy_pinyin(c)[0], c)
    return table


def tts_lexicon() -> set[str]:
    with open(os.path.join(KOKORO, "lexicon-zh.txt"), encoding="utf-8") as f:
        return {ln.split(" ", 1)[0] for ln in f if ln.strip()}


def chant_text(text: dict, zh: str, table: dict[str, str], lex: set[str]) -> str:
    """Apply `readings` (phrase -> toneless pinyin) by replacing chars whose reading differs, and
    replace chars the TTS lexicon lacks with a homophone (so every chanted syllable is voiced)."""
    from pypinyin import lazy_pinyin

    s = to_simplified(zh)
    s = "".join(c if (not is_cjk(c) or c in lex) else table.get(lazy_pinyin(c)[0], c) for c in s)
    for phrase, reading in (text.get("readings") or {}).items():
        ph = to_simplified(phrase)
        syl = reading.split()
        if len(syl) != len(ph) or ph not in s:
            continue
        new = "".join(table.get(py, c) if lazy_pinyin(c)[0] != py else c for c, py in zip(ph, syl))
        s = s.replace(ph, new)
    return re.sub(r"[．・·]", "，", s)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("text_id")
    ap.add_argument("--sid", type=int, default=60)
    ap.add_argument("--speed", type=float, default=0.75)
    ap.add_argument("--segments", default=None, help="a-b (inclusive)")
    ap.add_argument("--gap", type=float, default=0.5, help="pause between segments (s)")
    a = ap.parse_args()
    import sherpa_onnx
    import soundfile as sf

    k = KOKORO
    cfg = sherpa_onnx.OfflineTtsConfig(
        model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(
                model=f"{k}/model.int8.onnx", voices=f"{k}/voices.bin", tokens=f"{k}/tokens.txt",
                data_dir=f"{k}/espeak-ng-data", dict_dir=f"{k}/dict",
                lexicon=f"{k}/lexicon-us-en.txt,{k}/lexicon-zh.txt"),
            num_threads=4),
        rule_fsts=f"{k}/date-zh.fst,{k}/phone-zh.fst,{k}/number-zh.fst")
    tts = sherpa_onnx.OfflineTts(cfg)
    text = load_text(a.text_id)
    segs = text["segments"]
    lo, hi = (map(int, a.segments.split("-")) if a.segments else (0, len(segs) - 1))
    table = homophone_table()
    lex = tts_lexicon()
    parts = [np.zeros(int(0.8 * SR), np.float32)]
    for i in range(lo, hi + 1):
        for _ in range(int(segs[i].get("repeat", 1))):
            t = chant_text(text, segs[i]["zh"], table, lex)
            n_cjk = sum(is_cjk(c) for c in t)
            au = tts.generate(t, sid=a.sid, speed=a.speed)
            y = np.asarray(au.samples, np.float32)
            y = np.interp(np.arange(0, len(y) * SR / au.sample_rate) * au.sample_rate / SR,
                          np.arange(len(y)), y).astype(np.float32)
            parts += [y, np.zeros(int(a.gap * SR), np.float32)]
            print(f"seg {i:3d} {len(y) / SR:5.1f}s {n_cjk:3d} syl  {t}")
    x = np.concatenate(parts)
    x = 0.5 * x / (np.abs(x).max() + 1e-9)
    out = os.path.join(D, f"{a.text_id}-tts.wav")
    sf.write(out, x, SR, subtype="PCM_16")
    print("wrote", out, f"{len(x) / SR:.1f}s")


if __name__ == "__main__":
    main()
