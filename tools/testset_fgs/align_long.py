"""Forced alignment of long liturgy recordings (one window = several texts, unknown repeat counts).

Library used by build_testset.py, plus a CLI to look at a stretch of a recording:

    PYTHONPATH=. python tools/testset_fgs/align_long.py peek data/audio/orig/fgs/fgs-zwk_amitabha.m4a 60 100 [--step 2]

Same model, frames and output format as tools/asr_align.py (SenseVoiceSmall CTC head, reference text
only, 60 ms frames). Differences:
- log-probs come from ctc_long.long_logprobs (30 s chunks), restricted to the reference tokens, so a
  45 min window fits in memory; the Viterbi keeps one dp row (back-pointers only);
- a window's reference is a list of parts: corpus texts (Part.text_id, optional segment range) and
  literal chanted text that is not a corpus text (Part.text, e.g. 南無本師釋迦牟尼佛 or a title line);
- repeat counts are found by the alignment instead of being fixed: every corpus segment whose
  nominal `repeat` is > 1, any Part with loop=True (e.g. a mantra chanted 3 times) and any segment
  listed in Part.loops get a back arc in the CTC graph, so the block can be chanted 1..n times;
- a Part with optional=True gets a skip arc (chanted 0 or 1 times), for lines a recording may omit;
- a Part with both text and text_id/segs=(i, i) is a variant wording of corpus segment i (e.g. the
  short form 南無西方極樂世界大慈大悲阿彌陀佛 of nianfo.001): its chars count for that segment.
"""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from dataclasses import dataclass, field

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
sys.path.insert(0, HERE)
from asr_align import FRAME_S, _char_id, _homophone_id  # noqa: E402
from ctc_long import greedy, load_model, long_logprobs  # noqa: E402
from sutra_companion.asr.sources import load_audio  # noqa: E402
from sutra_companion.asr.streaming import is_cjk  # noqa: E402
from sutra_companion.asr.text import load_text  # noqa: E402

SR = 16000


@dataclass
class Part:
    text_id: str | None = None          # corpus text ...
    segs: tuple[int, int] | None = None  # ... optionally only segments a..b (inclusive)
    text: str | None = None              # or literal chanted text that is not a corpus text
    loop: bool = False                   # the whole part may be chanted n >= 1 times in a row
    loops: tuple[int, ...] = ()          # extra corpus segments that may repeat (besides repeat > 1)
    fixed: bool = False                  # chant each segment exactly its nominal `repeat` times (no loop)
    optional: bool = False               # the part may be skipped

    @property
    def label(self) -> str:
        return self.text_id or self.text or "?"


@dataclass
class Ref:
    chars: list[str] = field(default_factory=list)
    text_id: list[str | None] = field(default_factory=list)
    seg: list[int | None] = field(default_factory=list)
    label: list[str] = field(default_factory=list)
    blocks: list[tuple[int, int]] = field(default_factory=list)  # (first_k, last_k) loopable blocks
    skips: list[tuple[int, int]] = field(default_factory=list)   # (first_k, last_k) skippable blocks
    starts: set[int] = field(default_factory=set)                # first k of each written pass of a text


def build_ref(parts: list[Part]) -> Ref:
    r = Ref()

    def add(chars: str, tid, seg, label) -> tuple[int, int]:
        k0 = len(r.chars)
        r.starts.add(k0)
        for c in chars:
            if is_cjk(c):
                r.chars.append(c)
                r.text_id.append(tid)
                r.seg.append(seg)
                r.label.append(label)
        return k0, len(r.chars) - 1

    for p in parts:
        p0 = len(r.chars)
        if p.text and p.text_id:  # variant wording of one corpus segment
            add(p.text, p.text_id, p.segs[0] if p.segs else None, p.text_id)
        elif p.text_id:
            segs = load_text(p.text_id)["segments"]
            lo, hi = p.segs or (0, len(segs) - 1)
            for i in range(lo, hi + 1):
                n = int(segs[i].get("repeat", 1))
                for _ in range(n if p.fixed else 1):
                    b = add(segs[i]["zh"], p.text_id, i, p.text_id)
                if (n > 1 and not p.fixed) or i in p.loops:
                    r.blocks.append(b)
        else:
            add(p.text or "", None, None, p.label)
        if p.loop:
            r.blocks.append((p0, len(r.chars) - 1))
        if p.optional:
            r.skips.append((p0, len(r.chars) - 1))
    return r


def token_ids(tok, chars: list[str]) -> tuple[list[int], str]:
    ids, oov = [], []
    for c in chars:
        t = _char_id(tok, c)
        if t is None:
            t = _homophone_id(tok, c)
            oov.append(c)
        ids.append(t)
    return ids, "".join(sorted(set(oov)))


def viterbi_loops(lpc: np.ndarray, ext_col: np.ndarray, ext_tok: np.ndarray,
                  extra: list[tuple[int, int]]) -> tuple[np.ndarray, float]:
    """CTC Viterbi over the extended (blank-interleaved) state sequence plus extra arcs (src -> dst)
    taken between frames. lpc: (T, C) log-probs of the used columns; ext_col: column of each state.
    Returns the state path (T,) and its log-prob."""
    T, S = lpc.shape[0], len(ext_col)
    NEG = np.float32(-1e30)
    skip_ok = np.zeros(S, bool)
    skip_ok[3::2] = ext_tok[3::2] != ext_tok[1:-2:2]
    # extra arcs grouped by rank so each dst occurs at most once per rank
    by_dst: dict[int, list[int]] = {}
    for src, dst in extra:
        by_dst.setdefault(dst, []).append(src)
    ranks = []
    for j in range(max((len(v) for v in by_dst.values()), default=0)):
        d = np.array([k for k, v in by_dst.items() if len(v) > j], np.int64)
        s_ = np.array([by_dst[k][j] for k in d], np.int64)
        ranks.append((d, s_))
    bp = np.zeros((T, S), np.int8)
    prev = np.full(S, NEG, np.float32)
    prev[0] = lpc[0, ext_col[0]]
    if S > 1:
        prev[1] = lpc[0, ext_col[1]]
    c1 = np.empty(S, np.float32)
    c2 = np.empty(S, np.float32)
    ar = np.arange(S)
    for t in range(1, T):
        c1[0] = NEG
        c1[1:] = prev[:-1]
        c2[:2] = NEG
        c2[2:] = prev[:-2]
        c2[~skip_ok] = NEG
        stack = np.stack([prev, c1, c2])
        b = np.argmax(stack, axis=0).astype(np.int8)
        best = stack[b, ar]
        for j, (d, s_) in enumerate(ranks):
            cand = prev[s_]
            m = cand > best[d]
            best[d[m]] = cand[m]
            b[d[m]] = 3 + j
        bp[t] = b
        prev = best + lpc[t, ext_col]
    s = S - 1 if prev[S - 1] >= prev[S - 2] else S - 2
    score = float(prev[s])
    path = np.empty(T, np.int64)
    for t in range(T - 1, -1, -1):
        path[t] = s
        code = int(bp[t, s])
        s = s - code if code < 3 else by_dst[s][code - 3]
    return path, score


def align_window(model, device: str, x: np.ndarray, window: tuple[float, float], parts: list[Part]) -> dict:
    """Align `parts` to x[window]. Returns {"ref": Ref, "occ": [(k, t_start, t_end, p)], stats...}
    with absolute times; one occ per chanted occurrence of reference char k, in time order."""
    tok = model.kwargs["tokenizer"]
    r = build_ref(parts)
    ids, oov = token_ids(tok, r.chars)
    L = len(ids)
    S = 2 * L + 1
    ext_tok = np.zeros(S, np.int64)
    ext_tok[1::2] = ids
    cols, ext_col = np.unique(ext_tok, return_inverse=True)
    extra = []
    for k0, k1 in r.blocks:
        dst, last_lab, last_blank = 2 * k0 + 1, 2 * k1 + 1, 2 * k1 + 2
        extra.append((last_blank, dst))
        if last_lab != dst and ids[k1] != ids[k0]:
            extra.append((last_lab, dst))
    for k0, k1 in r.skips:  # blank before the block (or the label before it) -> blank after it
        extra.append((2 * k0, 2 * k1 + 2))
        if k0 > 0:
            extra.append((2 * k0 - 1, 2 * k1 + 2))
    a0, a1 = window
    lpc, amax = long_logprobs(model, x[int(a0 * SR):int(a1 * SR)], device, cols=cols, with_argmax=True)
    path, score = viterbi_loops(lpc, ext_col, ext_tok, extra)
    occ = []
    t = 0
    T = len(path)
    while t < T:
        s = path[t]
        if s % 2 == 1:
            t1 = t
            while t1 + 1 < T and path[t1 + 1] == s:
                t1 += 1
            p = float(np.exp(lpc[t:t1 + 1, ext_col[s]].max()))
            occ.append((int(s // 2), round(a0 + t * FRAME_S, 3), round(a0 + (t1 + 1) * FRAME_S, 3), p))
            t = t1 + 1
        else:
            t += 1
    ps = [o[3] for o in occ]
    return {"ref": r, "occ": occ, "oov": oov, "argmax": amax, "median_p": float(np.median(ps)) if ps else 0.0,
            "low": int(sum(p < 0.1 for p in ps)), "score_per_frame": score / max(1, T), "window": window}


def runs(res: dict) -> list[dict]:
    """Group occurrences into time-ordered runs of (label, segment): one run per chanted stretch of a
    segment (repetitions in a row stay in one run, with `repeats` = how many passes were chanted)."""
    r, out = res["ref"], []
    for k, t0, t1, p in res["occ"]:
        key = (r.label[k], r.seg[k])
        if out and out[-1]["key"] == key:
            cur = out[-1]
            cur["t_end"] = t1
            cur["occ"].append((k, t0, t1, p))
        else:
            out.append({"key": key, "label": r.label[k], "text_id": r.text_id[k], "seg": r.seg[k],
                        "t_start": t0, "t_end": t1, "occ": [(k, t0, t1, p)]})
    for ru in out:
        # passes = occurrences of a pass's first char (looped passes reuse k, fixed ones get new k)
        first = min(o[0] for o in ru["occ"])
        ru["repeats"] = int(sum(o[0] == first or (o[0] in r.starts and o[0] > first) for o in ru["occ"]))
        ps = [o[3] for o in ru["occ"]]
        ru["median_p"] = float(np.median(ps))
        ru["low"] = int(sum(p < 0.1 for p in ps))
    return out


def cut_wav(src: str, t0: float, t1: float, out: str) -> None:
    """src[t0:t1] -> 16 kHz mono 16-bit wav (the format of the other test files)."""
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-t", f"{t1 - t0:.3f}",
                    "-i", src, "-ac", "1", "-ar", str(SR), "-c:a", "pcm_s16le", out], check=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    pk = sub.add_parser("peek", help="greedy transcript of SRC between START and END")
    pk.add_argument("src")
    pk.add_argument("start", type=float)
    pk.add_argument("end", type=float)
    pk.add_argument("--step", type=float, default=2.0)
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    model = load_model(a.device)
    x = load_audio(a.src)
    lp = long_logprobs(model, x[int(a.start * SR):int(a.end * SR)], a.device)
    print("\n".join(greedy(model.kwargs["tokenizer"], lp, t0=a.start, step_s=a.step)))


if __name__ == "__main__":
    main()
