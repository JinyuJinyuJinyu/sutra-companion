"""Score ASR event dumps (data/asr_out/<rec>.<engine>.jsonl) against ground truth.

    PYTHONPATH=. python tools/asr_eval.py                      # every dump, markdown tables
    PYTHONPATH=. python tools/asr_eval.py --engines sensevoice paraformer-streaming --json out.json

Per recording with data/audio/<rec>.gt.json (finals only, restricted to the GT time span ±1 s):
  CER       char edit distance / ref chars (both converted to simplified script)
  SER       toneless-pinyin syllable error rate (pypinyin lazy_pinyin on hyp and ref)
  SERf      SER after fuzzy-accent folding (zh/z ch/c sh/s n/l f/h, -ng/-n), what the tracker forgives
  lat50/90  per-char latency: t_emit of the final carrying a hyp char minus the GT end time of the
            ref char it aligns to (pinyin edit-distance alignment; matches and substitutions)
  proc      median t_emit - t_end of finals (processing delay after the audio a final covers)
  halluc    final chars timed inside GT "nonspeech" spans (drum/bell intro, silence, roll)
Per recording without GT: chars/min of finals (on noise-* files every char is a hallucination).
RTF = engine compute / audio duration (from the dump's _summary line).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import re
import sys
from collections import defaultdict

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sutra_companion.asr.streaming import is_cjk  # noqa: E402
from sutra_companion.asr.text import to_simplified  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(ROOT, "data", "audio")
OUT = os.path.join(ROOT, "data", "asr_out")


def lazy_py(chars: str) -> list[str]:
    from pypinyin import lazy_pinyin

    out = lazy_pinyin(chars, errors=lambda s: ["?"] * len(s))
    return out if len(out) == len(chars) else [lazy_pinyin(c)[0] for c in chars]


_FUZZ = [(r"^zh", "z"), (r"^ch", "c"), (r"^sh", "s"), (r"^n", "l"), (r"^f", "h"), (r"ng$", "n")]


def fuzzy(p: str) -> str:
    for a, b in _FUZZ:
        p = re.sub(a, b, p)
    return p


def align(h: list, r: list) -> tuple[int, list[tuple[int | None, int | None]]]:
    """Levenshtein distance and alignment pairs (hyp index, ref index); None = insertion/deletion."""
    n, m = len(h), len(r)
    d = np.zeros((n + 1, m + 1), np.int32)
    d[:, 0] = np.arange(n + 1)
    d[0, :] = np.arange(m + 1)
    for i in range(1, n + 1):
        hi = h[i - 1]
        row, prev = d[i], d[i - 1]
        for j in range(1, m + 1):
            row[j] = min(prev[j] + 1, row[j - 1] + 1, prev[j - 1] + (hi != r[j - 1]))
    pairs = []
    i, j = n, m
    while i > 0 or j > 0:
        if i > 0 and j > 0 and d[i, j] == d[i - 1, j - 1] + (h[i - 1] != r[j - 1]):
            pairs.append((i - 1, j - 1)); i -= 1; j -= 1
        elif i > 0 and d[i, j] == d[i - 1, j] + 1:
            pairs.append((i - 1, None)); i -= 1
        else:
            pairs.append((None, j - 1)); j -= 1
    return int(d[n, m]), pairs[::-1]


def load_dump(path: str) -> tuple[list[dict], dict]:
    evs, summ = [], {}
    with open(path, encoding="utf-8") as f:
        for ln in f:
            d = json.loads(ln)
            if "_summary" in d:
                summ = d["_summary"]
            else:
                evs.append(d)
    return evs, summ


def final_tokens(evs: list[dict]) -> list[tuple[str, float, float]]:
    """(char, token time, t_emit) for every CJK char of every final event."""
    out = []
    for e in evs:
        if not e["is_final"]:
            continue
        toks = e.get("tokens")
        if not toks:
            cs = [c for c in e["text"] if is_cjk(c)]
            step = (e["t_end"] - e["t_start"]) / max(1, len(cs))
            toks = [[c, e["t_start"] + step * (i + 0.5)] for i, c in enumerate(cs)]
        for c, t in toks:
            if is_cjk(c):
                out.append((c, float(t), float(e.get("t_emit", e["t_end"]))))
    return out


def score(path: str) -> dict:
    base = os.path.basename(path)[: -len(".jsonl")]
    rec, engine = base.split(".", 1)
    evs, summ = load_dump(path)
    toks = final_tokens(evs)
    finals = [e for e in evs if e["is_final"]]
    res: dict = {"rec": rec, "engine": engine, "rtf": summ.get("rtf"), "finals": len(finals),
                 "partials": sum(not e["is_final"] for e in evs)}
    procs = [e["t_emit"] - e["t_end"] for e in finals if "t_emit" in e]
    res["proc50"] = float(np.median(procs)) if procs else None
    res["final_gap50"] = float(np.median(np.diff([e["t_emit"] for e in finals]))) if len(finals) > 2 else None
    gtp = os.path.join(AUDIO, rec + ".gt.json")
    dur = summ.get("audio_s") or (max([t for _, t, _ in toks], default=0) + 1)
    if not os.path.exists(gtp):
        res["chars"] = len(toks)
        res["chars_per_min"] = len(toks) / dur * 60
        res["sample"] = "".join(c for c, _, _ in toks)[:40]
        return res
    gt = json.load(open(gtp, encoding="utf-8"))
    ref = gt["chars"]
    lo, hi = ref[0]["t_start"] - 1.0, ref[-1]["t_end"] + 1.0
    non = gt.get("nonspeech", [])
    in_non = [tk for tk in toks if any(a <= tk[1] <= b for a, b in non)]
    span = [tk for tk in toks if lo <= tk[1] <= hi and tk not in in_non]
    hs = to_simplified("".join(c for c, _, _ in span))
    rs = to_simplified("".join(c["char"] for c in ref))
    cer, _ = align(list(hs), list(rs))
    hp, rp = lazy_py(hs), lazy_py(rs)
    ser, pairs = align(hp, rp)
    serf, _ = align([fuzzy(p) for p in hp], [fuzzy(p) for p in rp])
    lats = [span[i][2] - ref[j]["t_end"] for i, j in pairs if i is not None and j is not None]
    res.update(ref_chars=len(rs), hyp_chars=len(hs), cer=cer / len(rs), ser=ser / len(rp), serf=serf / len(rp),
               lat50=float(np.median(lats)) if lats else None,
               lat90=float(np.percentile(lats, 90)) if lats else None,
               halluc=len(in_non), halluc_text="".join(c for c, _, _ in in_non)[:30])
    return res


def fmt(v, nd=2):
    if v is None:
        return "-"
    if isinstance(v, float):
        return f"{v:.{nd}f}"
    return str(v)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("files", nargs="*")
    ap.add_argument("--engines", nargs="*")
    ap.add_argument("--json", default=None)
    a = ap.parse_args()
    files = a.files or sorted(glob.glob(os.path.join(OUT, "*.jsonl")))
    rows = []
    for p in files:
        r = score(p)
        if a.engines and r["engine"] not in a.engines:
            continue
        rows.append(r)
    with_gt = [r for r in rows if "cer" in r]
    no_gt = [r for r in rows if "cer" not in r]
    if with_gt:
        print("| recording | engine | CER | SER | SERf | lat50 | lat90 | proc50 | halluc | RTF | finals |")
        print("|---|---|---|---|---|---|---|---|---|---|---|")
        for r in sorted(with_gt, key=lambda r: (r["rec"], r["engine"])):
            print(f"| {r['rec']} | {r['engine']} | {fmt(r['cer'])} | {fmt(r['ser'])} | {fmt(r['serf'])} | "
                  f"{fmt(r['lat50'], 1)} | {fmt(r['lat90'], 1)} | {fmt(r['proc50'])} | {r['halluc']} {r['halluc_text']} | "
                  f"{fmt(r['rtf'], 3)} | {r['finals']} |")
        agg = defaultdict(list)
        for r in with_gt:
            agg[r["engine"]].append(r)
        print("\n| engine (mean over GT recordings) | CER | SER | SERf | lat50 | lat90 | halluc | RTF |")
        print("|---|---|---|---|---|---|---|---|")
        for eng, rs in sorted(agg.items(), key=lambda kv: np.mean([r["serf"] for r in kv[1]])):
            m = lambda k: float(np.mean([r[k] for r in rs if r[k] is not None])) if any(r[k] is not None for r in rs) else None  # noqa: E731
            print(f"| {eng} | {fmt(m('cer'))} | {fmt(m('ser'))} | {fmt(m('serf'))} | {fmt(m('lat50'), 1)} | "
                  f"{fmt(m('lat90'), 1)} | {sum(r['halluc'] for r in rs)} | {fmt(m('rtf'), 3)} |")
    if no_gt:
        print("\n| recording (no GT) | engine | chars/min | sample of output |")
        print("|---|---|---|---|")
        for r in sorted(no_gt, key=lambda r: (r["rec"], r["engine"])):
            print(f"| {r['rec']} | {r['engine']} | {r['chars_per_min']:.0f} | {r['sample']} |")
    if a.json:
        with open(a.json, "w", encoding="utf-8") as f:
            json.dump(rows, f, ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
