"""Evaluate the tracker on real ASR event streams against ground-truth segment timings.

usage: python -m tools.eval_tracker data/asr_out/<rec>.<engine>.jsonl [...] [--gt data/audio/<rec>.gt.json]
                                    [--texts all|gt] [--partials] [-v]
GT is found automatically as data/audio/<rec>.gt.json (the recording name is the jsonl stem
before the last '.<engine>').

Metrics (time-based, on a 0.25 s grid between first GT start and last GT end):
  acc      share of time the displayed passage == the passage being chanted
           (in gaps between GT segments, either neighbour counts as correct)
  lat_med  median delay from a segment's GT start until it is first displayed
  missed   segments never displayed while they were (or within 3 s after) being chanted
  wrong    number of display changes to a passage that isn't current or adjacent
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from sutra_companion.asr.base import AsrEvent
from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.tracker import Follower, TrackerParams

ROOT = Path(__file__).resolve().parent.parent


def load_events(path: Path) -> list[tuple[float, AsrEvent]]:
    out = []
    for ln in path.read_text(encoding="utf-8").splitlines():
        if ln.strip():
            d = json.loads(ln)
            if "text" not in d:      # header / summary lines
                continue
            ev = AsrEvent.from_dict(d)
            out.append((float(d.get("t_emit", ev.t_end)), ev))
    out.sort(key=lambda x: x[0])
    return out


def gt_for(path: Path) -> Path | None:
    rec = path.name.split(".")[0]
    p = ROOT / "data" / "audio" / f"{rec}.gt.json"
    return p if p.exists() else None


def _follower(index: RefIndex, params: TrackerParams | None, display: dict | None) -> Follower:
    fol = Follower(index, params or TrackerParams())
    for k, v in (display or {}).items():   # DisplayState overrides (parameter sweeps)
        setattr(fol.display, k, v)
    return fol


def evaluate(events, gt: dict, index: RefIndex, params: TrackerParams | None = None,
             partials: bool = False, predict: bool = True, verbose: bool = False,
             display: dict | None = None) -> dict:
    fol = _follower(index, params, display)
    segs0 = sorted(gt["segments"], key=lambda s: s["t_start"])
    t_first, t_last = segs0[0]["t_start"], segs0[-1]["t_end"]
    # merge event times with a 0.25 s clock so the extrapolated view is sampled like the live UI
    clock = list(np.arange(min([t_first] + [e[0] for e in events]), t_last + 0.25, 0.25))
    timeline: list[tuple[float, tuple | None]] = []
    ei = 0
    for now in clock:
        while ei < len(events) and events[ei][0] <= now:
            t_emit, ev = events[ei]
            ei += 1
            if ev.is_final:
                fol.on_final(ev)
            elif partials:
                fol.on_partial(ev)
        v = fol.view(now, predict=predict)
        key = (v.text_id, v.segment_index) if v and not v.lost else None   # lost = shown dimmed
        if not timeline or timeline[-1][1] != key:
            timeline.append((now, key))
            if verbose:
                print(f"  {now:7.2f}s  show {key}  tempo={fol.predictor.tempo:.2f}")
    tid = gt["text_id"]
    segs = sorted(gt["segments"], key=lambda s: s["t_start"])
    t0, t1 = segs[0]["t_start"], segs[-1]["t_end"]
    grid = np.arange(t0, t1, 0.25)
    times = [t for t, _ in timeline]

    def shown_at(t):
        i = np.searchsorted(times, t, side="right") - 1
        return timeline[i][1] if i >= 0 else None

    def truth_at(t):
        cur = [s for s in segs if s["t_start"] <= t < s["t_end"]]
        if cur:
            return {(s.get("text_id", tid), s["segment_index"]) for s in cur}
        prev = [s for s in segs if s["t_end"] <= t]
        nxt = [s for s in segs if s["t_start"] > t]
        ok = set()
        if prev:
            ok.add((prev[-1].get("text_id", tid), prev[-1]["segment_index"]))
        if nxt:
            ok.add((nxt[0].get("text_id", tid), nxt[0]["segment_index"]))
        return ok

    correct = sum(shown_at(t) in truth_at(t) for t in grid)
    lats, missed = [], 0
    for s in segs:
        key = (s.get("text_id", tid), s["segment_index"])
        hits = [t for t, k in timeline if k == key and s["t_start"] - 1.0 <= t <= s["t_end"] + 3.0]
        if hits:
            lats.append(max(0.0, hits[0] - s["t_start"]))
        elif not (shown_at(s["t_start"]) == key):
            missed += 1
            if verbose:
                print(f"  missed segment {key} [{s['t_start']:.1f}-{s['t_end']:.1f}s]")
    gt_keys = [(s.get("text_id", tid), s["segment_index"]) for s in segs]
    wrong = 0
    for t, k in timeline:
        if k is None or not (t0 - 5.0 <= t <= t1 + 5.0):   # only judge inside the annotated span
            continue
        near = truth_at(t)
        idxs = [i for i, g in enumerate(gt_keys) if g in near]
        neighbours = {gt_keys[j] for i in idxs for j in range(max(0, i - 1), min(len(gt_keys), i + 2))}
        if k not in neighbours:
            wrong += 1
    return {"acc": correct / max(len(grid), 1), "lat_med": float(np.median(lats)) if lats else float("nan"),
            "missed": missed, "n_segs": len(segs), "wrong": wrong, "n_events": len(events)}


def ooc_mask_for(path) -> list[tuple[float, float]]:
    """Corpus spans inside an out-of-corpus clip: data/audio/<rec>.ooc.json
    {"corpus_spans": [[t0, t1, text_id], ...]}. A corpus text really is chanted there, so showing it is
    not a false display."""
    rec = Path(path).name.split(".")[0]
    p = ROOT / "data" / "audio" / f"{rec}.ooc.json"
    if not p.exists():
        return []
    return [(float(s[0]), float(s[1])) for s in json.loads(p.read_text(encoding="utf-8"))["corpus_spans"]]


MASK_GRACE_S = 5.0   # after a masked corpus span ends, the display may lag behind for this long


def false_display(events, index: RefIndex, predict: bool = True, params: TrackerParams | None = None,
                  display: dict | None = None, mask=()) -> float:
    """Out-of-corpus audio: share of time a passage is shown as if being followed (not lost).
    `mask` = [(t0, t1), ...] corpus spans (ooc_mask_for): [t0, t1 + MASK_GRACE_S) is not scored."""
    fol = _follower(index, params, display)
    end = events[-1][0] if events else 0.0
    shown = total = 0
    ei = 0
    for now in np.arange(0.0, end + 0.25, 0.25):
        while ei < len(events) and events[ei][0] <= now:
            if events[ei][1].is_final:
                fol.on_final(events[ei][1])
            ei += 1
        v = fol.view(now, predict=predict)
        if any(t0 <= now < t1 + MASK_GRACE_S for t0, t1 in mask):
            continue
        total += 1
        shown += bool(v and not v.lost)
    return shown / max(total, 1)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl", nargs="+")
    ap.add_argument("--gt")
    ap.add_argument("--texts", default="all", help="'all' = whole corpus (realistic), 'gt' = only the GT text")
    ap.add_argument("--partials", action="store_true", help="also use ASR partials (speculative display)")
    ap.add_argument("--no-predict", action="store_true", help="disable tempo extrapolation")
    ap.add_argument("-v", "--verbose", action="store_true")
    ap.add_argument("--ooc", action="store_true",
                    help="streams are out-of-corpus audio: report false-display time instead")
    a = ap.parse_args()
    texts = load_texts()
    full = RefIndex(list(texts.values()))
    if a.ooc:
        print(f"{'out-of-corpus stream':55s} false-display")
        for f in a.jsonl:
            fd = false_display(load_events(Path(f)), full, mask=ooc_mask_for(f))
            print(f"{Path(f).name:55s} {fd:.2f}")
        return
    print(f"{'stream':55s} {'acc':>5s} {'lat_med':>7s} {'missed':>7s} {'wrong':>5s}")
    for f in a.jsonl:
        p = Path(f)
        gp = Path(a.gt) if a.gt else gt_for(p)
        if gp is None:
            print(f"{p.name:55s} (no ground truth)")
            continue
        gt = json.loads(gp.read_text(encoding="utf-8"))
        index = full if a.texts == "all" else RefIndex([texts[gt["text_id"]]])
        r = evaluate(load_events(p), gt, index, partials=a.partials, predict=not a.no_predict, verbose=a.verbose)
        print(f"{p.name:55s} {r['acc']:5.2f} {r['lat_med']:6.1f}s {r['missed']:3d}/{r['n_segs']:<3d} {r['wrong']:5d}")


if __name__ == "__main__":
    main()
