"""Hanzi -> toneless pinyin syllables, plus a fuzzy syllable-similarity matrix.

Every CJK character is one chanted syllable. A reference position may allow several readings
(dictionary heteronyms + liturgical overrides). ASR output is converted the same way, so
script (traditional/simplified) and homophone errors don't matter.
"""
from __future__ import annotations

import re
from functools import lru_cache

import numpy as np
from pypinyin import Style, lazy_pinyin, pinyin
from pypinyin.contrib.tone_convert import to_normal

_CJK = re.compile(r"[\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff\U00020000-\U0002ffff]")
_PINYIN_TOKEN = re.compile(r"^[a-zü:v]+[1-5]?$")

# Readings used in Chinese liturgical chanting that differ from (or are missing in) the dictionary.
# These are added as *extra* allowed readings; dictionary readings remain allowed.
GLOBAL_CHANT_READINGS: dict[str, str] = {
    "南無": "na mo",
    "南无": "na mo",
    "佛": "fo",
    "阿彌陀": "e mi tuo",
    "阿弥陀": "e mi tuo",
    "般若": "bo re",
    "那": "nuo",
    "囉": "la",
    "啰": "la",
    "哆": "duo",
    "婆": "po",
    "訶": "he",
    "诃": "he",
    "伽": "qie",
    "薩": "sa",
    "萨": "sa",
    "埵": "duo",
    "迦": "jia",
    "唵": "weng",      # om: ASR writes 嗡 (weng); dictionary reading "an" stays allowed
    "吽": "hong",
    "嚩": "wa",
    "曳": "yi",
    "怛": "da",
    "缽": "bo",
    "钵": "bo",
    "揭": "jie",
    "諦": "di",
    "谛": "di",
}

INITIALS = [
    "zh", "ch", "sh", "b", "p", "m", "f", "d", "t", "n", "l", "g", "k", "h",
    "j", "q", "x", "r", "z", "c", "s", "y", "w",
]
# accent / ASR confusable groups (southern Mandarin, Cantonese/Hokkien-accented chanting)
_INITIAL_GROUPS = [
    {"zh", "z"}, {"ch", "c"}, {"sh", "s"}, {"n", "l"}, {"f", "h"}, {"r", "l", "y"},
    {"b", "p"}, {"d", "t"}, {"g", "k"}, {"j", "q", "x"}, {"z", "c", "s"}, {"zh", "ch", "sh"},
    {"j", "z"}, {"q", "c"}, {"x", "s"}, {"y", "w", ""},
]
_FINAL_GROUPS = [
    {"an", "ang"}, {"en", "eng"}, {"in", "ing"}, {"ian", "iang"}, {"uan", "uang"},
    {"e", "o", "uo"}, {"eng", "ong"}, {"i", "ü", "u"}, {"ie", "ue", "üe"}, {"ou", "u", "o"},
    {"ei", "ui", "i"}, {"un", "ün", "en"}, {"ao", "ou"}, {"ai", "ei"}, {"an", "en"},
    {"a", "ia", "ua"}, {"o", "uo"}, {"e", "ie"},
]


def is_cjk(ch: str) -> bool:
    return bool(_CJK.match(ch))


def split_syllable(s: str) -> tuple[str, str]:
    s = s.replace("v", "ü").replace("u:", "ü")
    for ini in INITIALS:
        if s.startswith(ini) and len(s) > len(ini):
            fin = s[len(ini):]
            # j/q/x/y + u means ü
            if ini in ("j", "q", "x", "y") and fin.startswith("u"):
                fin = "ü" + fin[1:]
            return ini, fin
    return "", s


@lru_cache(maxsize=None)
def syllable_similarity(a: str, b: str) -> float:
    """1.0 identical, ~0.5-0.8 confusable, 0 unrelated."""
    if a == b:
        return 1.0
    ia, fa = split_syllable(a)
    ib, fb = split_syllable(b)
    if ia == ib:
        si = 1.0
    elif any(ia in g and ib in g for g in _INITIAL_GROUPS):
        si = 0.7
    else:
        si = 0.0
    if fa == fb:
        sf = 1.0
    elif any(fa in g and fb in g for g in _FINAL_GROUPS):
        sf = 0.6
    else:
        sf = 0.0
    # final (vowel) carries more weight in sung/chanted syllables than the initial
    return round(0.35 * si + 0.65 * sf, 3) if sf > 0 else 0.15 * si


class SyllableVocab:
    """Interns syllables to ints and caches a similarity matrix."""

    def __init__(self) -> None:
        self.ids: dict[str, int] = {}
        self.names: list[str] = []
        self._sim: np.ndarray | None = None

    def id(self, syl: str) -> int:
        i = self.ids.get(syl)
        if i is None:
            i = self.ids[syl] = len(self.names)
            self.names.append(syl)
        return i

    @property
    def sim(self) -> np.ndarray:
        n = len(self.names)
        if self._sim is None or self._sim.shape[0] != n:
            # extend the existing matrix rather than rebuilding it (new syllables are rare)
            m = np.zeros((n, n), dtype=np.float32)
            k = 0 if self._sim is None else self._sim.shape[0]
            if k:
                m[:k, :k] = self._sim
            for i in range(k, n):
                a = self.names[i]
                for j in range(n):
                    m[i, j] = m[j, i] = syllable_similarity(a, self.names[j])
            self._sim = m
        return self._sim


def _norm(p: str) -> str:
    p = to_normal(p).lower().replace("v", "ü")
    return re.sub(r"[^a-zü]", "", p)


def char_readings(text: str, overrides: dict[str, str] | None = None) -> list[tuple[str, set[str]]]:
    """For each CJK char in text: (char, set of allowed toneless readings).

    Readings = context reading from pypinyin + all heteronyms + liturgical overrides
    (global and per-text, multi-char keys matched greedily, longest first).
    """
    chars = [c for c in text if is_cjk(c)]
    s = "".join(chars)
    if not s:
        return []
    ctx = lazy_pinyin(s, style=Style.NORMAL, errors=lambda x: ["?"] * len(x))
    het = pinyin(s, style=Style.NORMAL, heteronym=True, errors=lambda x: [["?"]] * len(x))
    out = [(c, {_norm(ctx[i])} | {_norm(h) for h in het[i]}) for i, c in enumerate(chars)]
    table = dict(GLOBAL_CHANT_READINGS)
    if overrides:
        table.update(overrides)
    keys = sorted(table, key=len, reverse=True)
    i = 0
    while i < len(s):
        for k in keys:
            if s.startswith(k, i):
                syls = table[k].split()
                if len(syls) == len(k):
                    for j, sy in enumerate(syls):
                        out[i + j][1].add(_norm(sy))
                    i += len(k) - 1
                break
        i += 1
    for _, rs in out:
        rs.discard("")
        rs.discard("?")
    return out


def chant_reading(text: str, overrides: dict[str, str] | None = None) -> list[str]:
    """Single most likely chanted reading per CJK char (context pinyin, then liturgical overrides)."""
    chars = [c for c in text if is_cjk(c)]
    s = "".join(chars)
    out = [_norm(x) for x in lazy_pinyin(s, style=Style.NORMAL, errors=lambda x: ["?"] * len(x))] if s else []
    table = dict(GLOBAL_CHANT_READINGS)
    if overrides:
        table.update(overrides)
    keys = sorted(table, key=len, reverse=True)
    i = 0
    while i < len(s):
        step = 1
        for k in keys:
            if s.startswith(k, i):
                syls = table[k].split()
                if len(syls) == len(k):
                    out[i:i + len(k)] = [_norm(x) for x in syls]
                    step = len(k)
                break
        i += step
    return out


@lru_cache(maxsize=1)
def valid_syllables() -> frozenset[str]:
    """All toneless Mandarin syllables known to pypinyin (plus chanting readings)."""
    from pypinyin.pinyin_dict import pinyin_dict
    out = set()
    for v in pinyin_dict.values():
        for p in v.split(","):
            n = _norm(p)
            if n:
                out.add(n)
    for v in GLOBAL_CHANT_READINGS.values():
        out.update(v.split())
    return frozenset(out)


# Drawn-out vowels in melodic chanting come out of ASR as interjections. They are not text,
# so drop them. If one really was 阿 (a), the tracker treats it as a deleted syllable.
# 啦/咧/哈 are kept on purpose: ASR uses them for mantra syllables (囉 la, 唎 li, 訶 ha).
FILLERS = set("啊嗯呃哦噢唉哎欸诶誒唔喔呀哇")

_TAG = re.compile(r"<\|[^|>]*\|>|\[[^\]]*\]")   # engine tags like <|zh|><|NEUTRAL|>, [music]


def hyp_syllables(text: str) -> list[str]:
    """ASR hypothesis -> list of toneless syllables (one per CJK char).

    Engine tags (<|zh|>, [music]) are removed. Latin tokens count as pinyin only when the whole
    hypothesis is pinyin. Mixed with hanzi they are English hallucinations ("thank you") and
    are dropped.
    """
    out: list[str] = []
    buf: list[str] = []

    def flush() -> None:
        if buf:
            out.extend(_norm(p) for p in lazy_pinyin("".join(buf), style=Style.NORMAL))
            buf.clear()

    text = "".join(c for c in _TAG.sub(" ", text) if c not in FILLERS)
    toks = re.findall(r"[\u3400-\u9fff\uf900-\ufaff\U00020000-\U0002ffff]|[A-Za-z\u00fc:]+[1-5]?", text)
    latin = [t for t in toks if not is_cjk(t)]
    pinyin_mode = bool(latin) and len(latin) == len(toks) and all(
        _PINYIN_TOKEN.match(t.lower()) and _norm(t) in valid_syllables() for t in latin)
    for tok in toks:
        if is_cjk(tok):
            buf.append(tok)
        elif pinyin_mode:
            flush()
            out.append(_norm(tok))
    flush()
    return [s for s in out if s]


if __name__ == "__main__":
    import sys

    for arg in sys.argv[1:] or ["南無阿彌陀佛", "般若波羅蜜多"]:
        print(arg, [(c, sorted(r)) for c, r in char_readings(arg)])
