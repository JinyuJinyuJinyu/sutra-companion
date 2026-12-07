"""One-line-per-engine scoreboard: st1's tracker metrics + ASR metrics + compute, dev and test kept apart.

    PYTHONPATH=. python tools/asr_score.py sensevoice qwen3-asr-0.6b "sensevoice@frontend=demucs" ...
    PYTHONPATH=. python tools/asr_score.py --split test sensevoice ...

Splits (recording stems in data/audio):
  dev   the recordings used while building/tuning (DEV_GT with ground truth; DEV_NOISE without voice and
        DEV_OOC out-of-corpus chanting, both scored as false display; DEV_PARTIAL: chanting of a corpus
        text without GT, scored as the share of time the right text is shown)
  test  every other recording with a .gt.json (held out: st2's new real recordings); out-of-corpus test
        stems can be listed in data/audio/TEST_OOC.txt

Per engine: tracker acc per GT recording, mean acc, total wrong jumps, median display latency
(tools/eval_tracker), mean SERf and median ASR char latency lat50 (tools/asr_eval), out-of-corpus
false-display share and noise chars/min, partly-in-corpus "right/any" display shares, median RTF, peak RSS / VRAM (from the dump summaries;
only meaningful when the engine ran alone in its process).
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

AUDIO, OUT = ROOT / "data" / "audio", ROOT / "data" / "asr_out"
DEV_GT = ["heart_sutra-lay1", "heart_sutra-lay2", "heart_sutra-twread", "heart_sutra-lay1_temple",
          "great_compassion_mantra-tts", "great_compassion_mantra-tts_temple", "amitabha_sutra-tts"]
DEV_NOISE = ["noise-drums_bells", "noise-silence"]
DEV_OOC = ["lingyin-group", "temple-jadebuddha_group", "names-mycompass_monk", "congregation-bodawei_420s"]
# no GT, but (partly) a corpus text: showing these texts is right (st1, 2026-12-06)
DEV_PARTIAL = {"nianfo-chilin_group": {"nianfo"},                    # group 南無阿彌陀佛, likely Cantonese
               "shurangama-hsuanhua": {"shurangama_invocation", "shurangama_mantra"}}  # talk + chanting
SHORT = {"heart_sutra-": "HS ", "great_compassion_mantra-": "GCM ", "amitabha_sutra-": "AMI "}


# GT chant rate (chars per minute of annotated chanting) below which a recording is slow hymn chanting
# (梵唄: several seconds per syllable). TEST rates fall in two groups: <= 27 and >= 63; DEV is all >= 135.
SLOW_CPM = 40.0


def chant_rate(rec: str) -> float:
    g = json.loads((AUDIO / f"{rec}.gt.json").read_text(encoding="utf-8"))
    sung = sum(s["t_end"] - s["t_start"] for s in g["segments"])
    return 60.0 * len(g["chars"]) / max(sung, 1e-6)


def short(rec: str) -> str:
    for k, v in SHORT.items():
        rec = rec.replace(k, v)
    return rec


def partial_recs(split: str) -> dict[str, set[str]]:
    return DEV_PARTIAL if split == "dev" else {}


def display_share(events, index, ok_texts: set[str]) -> tuple[float, float]:
    """(share of time any passage is shown as followed, share of time one of ok_texts is shown)."""
    from eval_tracker import _follower

    fol = _follower(index, None, None)
    end = events[-1][0] if events else 0.0
    any_n = ok_n = total = 0
    ei = 0
    for now in np.arange(0.0, end + 0.25, 0.25):
        while ei < len(events) and events[ei][0] <= now:
            if events[ei][1].is_final:
                fol.on_final(events[ei][1])
            ei += 1
        v = fol.view(now, predict=True)
        total += 1
        if v and not v.lost:
            any_n += 1
            ok_n += v.text_id in ok_texts
    return any_n / max(total, 1), ok_n / max(total, 1)


def split_recs(split: str) -> tuple[list[str], list[str]]:
    if split == "dev":
        return DEV_GT, DEV_NOISE + DEV_OOC
    gt = sorted(Path(p).name[:-8] for p in glob.glob(str(AUDIO / "*.gt.json")))
    gt = [r for r in gt if r not in DEV_GT]
    ooc_file = AUDIO / "TEST_OOC.txt"
    ooc = ooc_file.read_text().split() if ooc_file.exists() else []
    return gt, ooc


def summary(path: Path) -> dict:
    for ln in reversed(path.read_text(encoding="utf-8").splitlines()):
        if ln.startswith('{"_summary"'):
            return json.loads(ln)["_summary"]
    return {}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("engines", nargs="+")
    ap.add_argument("--split", default="dev", choices=["dev", "test"])
    ap.add_argument("--json")
    ap.add_argument("--out", default=str(OUT), help="dump directory (e.g. data/asr_out/arrival)")
    a = ap.parse_args()
    out_dir = Path(a.out)
    import asr_eval
    from eval_tracker import evaluate, false_display, load_events, ooc_mask_for

    from sutra_companion.corpus import RefIndex, load_texts

    index = RefIndex(list(load_texts().values()))
    gt_recs, neg_recs = split_recs(a.split)
    rows = []
    for eng in a.engines:
        row: dict = {"engine": eng, "acc": {}, "wrong": 0, "lat_med": [], "serf": [], "lat50": [], "rtf": [],
                     "rss": 0, "vram": 0, "fd": [], "noise_cpm": [], "partial": {},
                     "wrong_by": {}, "lat_by": {}, "fd_by": {}}
        for rec in gt_recs:
            p = out_dir / f"{rec}.{eng}.jsonl"
            if not p.exists() or not summary(p):      # missing, or still being written
                continue
            gt = json.loads((AUDIO / f"{rec}.gt.json").read_text(encoding="utf-8"))
            r = evaluate(load_events(p), gt, index)
            row["acc"][rec] = r["acc"]
            row["wrong"] += r["wrong"]
            row["wrong_by"][rec] = r["wrong"]
            row["lat_by"][rec] = r["lat_med"]
            if r["lat_med"] == r["lat_med"]:
                row["lat_med"].append(r["lat_med"])
            s = asr_eval.score(str(p))
            if s.get("serf") is not None:
                row["serf"].append(s["serf"])
            if s.get("lat50") is not None:
                row["lat50"].append(s["lat50"])
        for rec in gt_recs + neg_recs:
            p = out_dir / f"{rec}.{eng}.jsonl"
            if not p.exists() or not summary(p):
                continue
            sm = summary(p)
            if sm.get("audio_s", 0) > 20:
                row["rtf"].append(sm.get("rtf", 0))
            row["rss"] = max(row["rss"], sm.get("peak_rss_mb", 0) or 0)
            row["vram"] = max(row["vram"], sm.get("peak_vram_mb", 0) or 0)
            if rec in neg_recs:
                ev = load_events(p)
                if rec.startswith("noise-"):
                    n = sum(len(e.text) for _, e in ev if e.is_final)
                    row["noise_cpm"].append(60 * n / max(sm.get("audio_s", 1), 1))
                else:
                    row["fd"].append(false_display(ev, index, mask=ooc_mask_for(rec)))
                    row["fd_by"][rec] = row["fd"][-1]
        for rec, ok in partial_recs(a.split).items():
            p = out_dir / f"{rec}.{eng}.jsonl"
            if p.exists() and summary(p):
                row["partial"][rec] = display_share(load_events(p), index, ok)
        rows.append(row)

    med = lambda v: float(np.median(v)) if v else float("nan")  # noqa: E731
    mean = lambda v: float(np.mean(v)) if v else float("nan")  # noqa: E731
    print(f"\n{a.split.upper()}: tracker acc per recording (st1 eval_tracker, whole corpus)\n")
    print("| engine | " + " | ".join(short(r) for r in gt_recs) + " | **mean acc** | wrong | lat_med | SERf | lat50 "
          "| OOC false-disp | noise ch/min | " + "".join(f"{short(r)} right/any | " for r in partial_recs(a.split))
          + "RTF | peak RSS GB | peak VRAM GB |")
    print("|---|" + "---|" * (len(gt_recs) + 11 + len(partial_recs(a.split))))
    for r in rows:
        accs = [f"{r['acc'][g]:.2f}" if g in r["acc"] else "·" for g in gt_recs]
        complete = len(r["acc"]) == len(gt_recs)
        m = mean(list(r["acc"].values()))
        print(f"| {r['engine']} | " + " | ".join(accs) +
              f" | {'**%.3f**' % m if complete else '(%.3f)' % m} | {r['wrong']} | {med(r['lat_med']):.1f} "
              f"| {mean(r['serf']):.2f} | {med(r['lat50']):.1f} | {mean(r['fd']):.2f} | {mean(r['noise_cpm']):.1f} | "
              + "".join("%.2f/%.2f | " % (r["partial"][p][1], r["partial"][p][0]) if p in r["partial"] else "· | "
                        for p in partial_recs(a.split))
              + f"{med(r['rtf']):.2f} | {r['rss'] / 1024:.1f} | {r['vram'] / 1024:.2f} |")
    if a.json:
        Path(a.json).write_text(json.dumps(rows, indent=1, default=float))


if __name__ == "__main__":
    main()
