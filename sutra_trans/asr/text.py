"""Corpus text helpers for the ASR side: reference strings, hotword phrases, whisper prompts.

Reads corpus/<id>.json directly (format in docs/DESIGN.md section 1) so the ASR package does not depend
on the tracker's corpus module.
"""
from __future__ import annotations

import json
import os
import re
from functools import lru_cache

from .streaming import is_cjk

CORPUS_DIR = os.environ.get("SUTRA_CORPUS", os.path.join(os.path.dirname(__file__), "..", "..", "corpus"))
_PUNCT = re.compile(r"[，。、；：！？「」『』（）《》〈〉,.;:!?()\s]+")


@lru_cache(maxsize=None)
def load_text(text_id: str) -> dict:
    with open(os.path.join(CORPUS_DIR, f"{text_id}.json"), encoding="utf-8") as f:
        return json.load(f)


def segments_zh(text_id: str) -> list[str]:
    """Chanted zh of each segment, with `repeat` expanded (one entry per repetition)."""
    out = []
    for s in load_text(text_id)["segments"]:
        out.extend([s["zh"]] * int(s.get("repeat", 1)))
    return out


def ref_chars(text_id: str) -> str:
    """All chanted CJK characters of a text, in order (the ASR reference string)."""
    return "".join(c for z in segments_zh(text_id) for c in z if is_cjk(c))


@lru_cache(maxsize=1)
def _t2s():
    import opencc

    return opencc.OpenCC("t2s")


def to_simplified(s: str) -> str:
    try:
        return _t2s().convert(s)
    except Exception:  # opencc missing: models still accept many traditional chars
        return s


def _is_corpus_id(spec: str) -> bool:
    return re.fullmatch(r"[a-z0-9_]+", spec or "") is not None and os.path.exists(
        os.path.join(CORPUS_DIR, f"{spec}.json"))


def corpus_ids() -> list[str]:
    return sorted(f[:-5] for f in os.listdir(CORPUS_DIR) if f.endswith(".json"))


def hotword_phrases(spec: str, simplified: bool = True) -> list[str]:
    """Phrases for contextual biasing: punctuation-delimited clauses of corpus text(s) or of raw text.
    spec: a corpus id, several ids joined by '+', "corpus" (every text), or raw text."""
    ids = corpus_ids() if spec == "corpus" else spec.split("+")
    if all(_is_corpus_id(i) for i in ids):
        zs = [z for i in ids for z in segments_zh(i)]
    else:
        zs = [spec]
    seen, out = set(), []
    for z in zs:
        for ph in _PUNCT.split(z.replace("/", " ")):
            ph = "".join(c for c in ph if is_cjk(c))
            if simplified:
                ph = to_simplified(ph)
            if len(ph) >= 2 and ph not in seen:
                seen.add(ph)
                out.append(ph)
    return out


def prompt_text(spec: str, max_chars: int = 120, simplified: bool = True) -> str:
    """Whisper initial_prompt: the first `max_chars` chanted chars of a corpus text, clause-separated."""
    if not _is_corpus_id(spec):
        return spec
    out, n = [], 0
    for ph in hotword_phrases(spec, simplified=simplified):
        if n + len(ph) > max_chars:
            break
        out.append(ph)
        n += len(ph)
    return "，".join(out) + "。"
