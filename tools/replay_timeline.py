"""Print what viewers would see over time for an ASR dump (no ground truth needed).

usage: python -m tools.replay_timeline data/asr_out/<rec>.<engine>.jsonl [--partials]
"""
from __future__ import annotations

import argparse
from pathlib import Path

from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.tracker import Follower
from tools.eval_tracker import load_events


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("jsonl")
    ap.add_argument("--partials", action="store_true")
    a = ap.parse_args()
    index = RefIndex(list(load_texts().values()))
    fol = Follower(index)
    events = load_events(Path(a.jsonl))
    last = None
    heard: list[str] = []
    end = events[-1][0] if events else 0
    t, ei = 0.0, 0
    while t <= end + 2:
        while ei < len(events) and events[ei][0] <= t:
            _, ev = events[ei]
            ei += 1
            if ev.is_final:
                fol.on_final(ev)
                heard.append(ev.text)
            elif a.partials:
                fol.on_partial(ev)
        v = fol.view(t)
        key = (v.text_id, v.segment_index, v.repeat_index) if v else None
        if key != last:
            lost = " (lost)" if v and v.lost else ""
            seg = index.text_by_id[v.text_id].segments[v.segment_index].zh[:24] if v else ""
            print(f"{t:7.1f}s  {str(key):42s} conf={v.confidence if v else 0:.2f}{lost}  {seg}   heard: {''.join(heard)[-24:]}")
            heard.clear()
            last = key
        t += 0.25
    tt = fol.tracker.top_texts(3)
    print("final top texts:", [(k, round(m, 2)) for k, m in tt], "status lost" if fol.tracker.paused.sum() > 0.6 else "")


if __name__ == "__main__":
    main()
