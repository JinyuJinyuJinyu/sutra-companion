"""Random search over tracker/display parameters on dev recordings (never on the test set).

usage: python -m tools.sweep_tracker --engine sensevoice-post [--n 150] [--workers 8] [--seed 0]
Scores every config on the dev recordings that have ground truth (mean time-accuracy) and on the
out-of-corpus clips (max false-display), and prints the best configs whose false display <= --ooc-max.
"""
from __future__ import annotations

import argparse
import itertools
import json
import multiprocessing as mp
import random
from dataclasses import replace
from pathlib import Path

from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.tracker import TrackerParams
from tools.eval_tracker import evaluate, false_display, gt_for, load_events

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "asr_out"
DEV = ["heart_sutra-lay1", "heart_sutra-lay2", "heart_sutra-twread", "heart_sutra-lay1_temple",
       "great_compassion_mantra-tts", "great_compassion_mantra-tts_temple", "amitabha_sutra-tts"]
OOC = ["lingyin-group", "temple-jadebuddha_group", "names-mycompass_monk", "noise-drums_bells", "noise-silence"]

SPACE = {
    "f_adv": [0.1, 0.2, 0.5, 1.0],
    "beta": [3.0, 4.0, 6.0, 8.0],
    "bg_sim": [0.3, 0.4, 0.45, 0.5, 0.6],
    "f_pause": [0.001, 0.004, 0.01],
    "f_resume": [0.02, 0.06, 0.15],
    "f_jump": [1e-4, 5e-4, 2e-3],
    "lost_quality": [0.1, 0.15, 0.2, 0.25],
    "quality_decay": [0.8, 0.9, 0.95],
    "lost_mass": [0.6, 0.8],
    "f_lost_progress": [0.15, 0.2, 0.25, 0.3, 0.35],
    "f_progress_decay": [0.9, 0.95],
    "f_unheard": [0.001, 0.004, 0.01],
    "f_tempo": [2.0, 2.5, 3.5],
    "d.min_quality_first": [0.2, 0.25, 0.3, 0.35],
    "d.min_conf_first": [0.4, 0.5, 0.6],
}

_W: dict = {}


def _init(engine: str, dev: list[str], ooc: list[str]) -> None:
    _W["index"] = RefIndex(list(load_texts().values()))
    _W["dev"] = []
    for r in dev:
        p = OUT / f"{r}.{engine}.jsonl"
        if p.exists():
            _W["dev"].append((r, load_events(p), json.loads(gt_for(p).read_text())))
    _W["ooc"] = [(r, load_events(OUT / f"{r}.{engine}.jsonl")) for r in ooc if (OUT / f"{r}.{engine}.jsonl").exists()]


def score(cfg: dict) -> dict:
    tp = replace(TrackerParams(), **{k: v for k, v in cfg.items() if not k.startswith("d.")})
    disp = {k[2:]: v for k, v in cfg.items() if k.startswith("d.")}
    accs = {r: evaluate(ev, gt, _W["index"], tp, display=disp)["acc"] for r, ev, gt in _W["dev"]}
    fds = {r: false_display(ev, _W["index"], params=tp, display=disp) for r, ev in _W["ooc"]}
    return {"cfg": cfg, "acc": sum(accs.values()) / max(len(accs), 1), "accs": accs,
            "ooc_max": max(fds.values(), default=0.0), "fds": fds}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="sensevoice-post")
    ap.add_argument("--n", type=int, default=150)
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--ooc-max", type=float, default=0.02)
    ap.add_argument("--fix", default="{}", help="JSON dict of params to hold fixed")
    ap.add_argument("--space", default=None, help="JSON dict name -> list of values (replaces SPACE)")
    ap.add_argument("--grid", action="store_true", help="full grid over --space instead of random")
    ap.add_argument("--out", default=None, help="write all results as JSON lines")
    a = ap.parse_args()
    fixed = json.loads(a.fix)
    space = json.loads(a.space) if a.space else SPACE
    rng = random.Random(a.seed)
    cfgs = [dict(fixed)]
    if a.grid:
        keys = [k for k in space if k not in fixed]
        for vals in itertools.product(*(space[k] for k in keys)):
            cfgs.append({**dict(zip(keys, vals)), **fixed})
    else:
        for _ in range(a.n):
            c = {k: rng.choice(v) for k, v in space.items() if k not in fixed}
            cfgs.append({**c, **fixed})
    with mp.Pool(a.workers, _init, (a.engine, DEV, OOC)) as pool:
        res = pool.map(score, cfgs, chunksize=1)
    if a.out:
        with open(a.out, "w") as f:
            for r in res:
                f.write(json.dumps(r) + "\n")
    ok = sorted((r for r in res if r["ooc_max"] <= a.ooc_max), key=lambda r: -r["acc"])
    print(f"default/fixed: acc={res[0]['acc']:.3f} ooc_max={res[0]['ooc_max']:.2f}")
    print(f"{len(ok)}/{len(res)} configs with false display <= {a.ooc_max}")
    for r in itertools.islice(ok, 8):
        print(f"acc={r['acc']:.3f} " + " ".join(f"{k.split('-')[-1][:10]}={v:.2f}" for k, v in r["accs"].items())
              + f" ooc={r['ooc_max']:.2f}\n    {r['cfg']}")


if __name__ == "__main__":
    main()
