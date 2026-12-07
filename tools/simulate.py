"""Simulate noisy ASR streams over corpus texts and measure tracker accuracy.

usage: python -m tools.simulate [--corpus DIR] [--level easy|medium|hard|brutal] [--seed N]
"""
from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

import numpy as np

from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.phonetics import chant_reading, syllable_similarity
from sutra_companion.tracker import DisplayState, Tracker, TrackerParams

COMMON = ("a ai an ang ao ba bai ban bang bao bei ben bi bian bo bu ca cai can cao ce cha chan chang "
          "chao che chen cheng chi chu chuan chun ci cong cun da dai dan dang dao de deng di dian die "
          "ding dong du duan dui duo e en er fa fan fang fei fen feng fo fu gai gan gang gao ge gen geng "
          "gong gou gu guan guang gui guo hai han hao he hei hen heng hong hou hu hua huai huan huang hui "
          "hun huo ji jia jian jiang jiao jie jin jing jiu ju jue kai kan kang ke kong ku kuai la lai lan "
          "lang lao le li lian liang liao lin ling liu long lu luo ma man mao mei men meng mi mian miao "
          "mie min ming mo mu na nan nei neng ni nian nie nu nuo pan pei pen pi pin ping po pu qi qian "
          "qiang qie qin qing qiu qu quan que ran re ren ri rong ru ruo sa san se sen seng sha shan shang "
          "shao she shen sheng shi shou shu shuo si song su sui sun suo ta tai tan tang ti tian tiao tie "
          "ting tong tu tuo wa wai wan wang wei wen wo wu xi xia xian xiang xiao xie xin xing xiu xu xuan "
          "xue ya yan yang yao ye yi yin ying yong you yu yuan yue yun za zai zan zao ze zeng zha zhan "
          "zhang zhao zhe zhen zheng zhi zhong zhou zhu zhuan zi zong zu zui zun zuo").split()

LEVELS = {  # p_sub_confusable, p_sub_random, p_del, p_ins, p_drop_chunk, p_garbage_chunk
    "clean": (0.00, 0.00, 0.00, 0.00, 0.00, 0.00),
    "easy": (0.05, 0.02, 0.03, 0.02, 0.00, 0.00),
    "medium": (0.12, 0.06, 0.10, 0.05, 0.05, 0.03),
    "hard": (0.20, 0.12, 0.15, 0.08, 0.10, 0.06),
    "brutal": (0.25, 0.20, 0.20, 0.10, 0.15, 0.10),
}


def confusable(s: str, rng: random.Random) -> str:
    cands = [c for c in COMMON if c != s and syllable_similarity(s, c) >= 0.5]
    return rng.choice(cands) if cands else rng.choice(COMMON)


@dataclass
class TruthSyl:
    syl: str
    key: tuple  # (text_id, segment_index, repeat_index)


def truth_stream(texts, order: list[tuple[str, int | None, int | None]]) -> list[TruthSyl]:
    """order: list of (text_id, first_segment, last_segment_inclusive) to chant in sequence."""
    out = []
    for tid, a, b in order:
        t = texts[tid]
        a = 0 if a is None else a
        b = len(t.segments) - 1 if b is None else b
        for si in range(a, b + 1):
            seg = t.segments[si]
            syls = chant_reading(seg.zh, t.readings)
            for r in range(max(1, seg.repeat)):
                out += [TruthSyl(s, (tid, si, r)) for s in syls]
    return out


def corrupt(truth: list[TruthSyl], level: str, rng: random.Random, chunk=(4, 14)):
    """-> list of events: (hyp syllables, truth key at end of chunk or None for garbage)."""
    psc, psr, pdel, pins, pdrop, pgarb = LEVELS[level]
    events = []
    i = 0
    while i < len(truth):
        if rng.random() < pgarb:
            events.append(([rng.choice(COMMON) for _ in range(rng.randint(2, 8))], None))
        n = rng.randint(*chunk)
        part = truth[i:i + n]
        i += n
        if rng.random() < pdrop:
            continue
        hyp = []
        for ts in part:
            r = rng.random()
            if r < pdel:
                continue
            r = rng.random()
            if r < psc:
                hyp.append(confusable(ts.syl, rng))
            elif r < psc + psr:
                hyp.append(rng.choice(COMMON))
            else:
                hyp.append(ts.syl)
            if rng.random() < pins:
                hyp.append(rng.choice(COMMON))
        events.append((hyp, part[-1].key))
    return events


def run(index: RefIndex, events, params: TrackerParams | None = None):
    tr = Tracker(index, params or TrackerParams())
    ds = DisplayState(index)
    n_eval = correct = 0
    first_correct = None
    raw_correct = 0
    last_key = None
    for k, (hyp, key) in enumerate(events):
        pos = tr.feed_syllables(hyp)
        shown, _ = ds.update(pos)
        if key is None:
            key = last_key
        else:
            last_key = key
        if key is None:
            continue
        n_eval += 1
        if pos is not None and (pos.text_id, pos.segment_index) == key[:2]:
            raw_correct += 1
        if shown is not None and (shown.text_id, shown.segment_index) == key[:2]:
            correct += 1
            if first_correct is None:
                first_correct = k
    return dict(acc=correct / max(n_eval, 1), raw_acc=raw_correct / max(n_eval, 1),
                lock_event=first_correct, n=n_eval)


def scenarios(texts):
    s = {}
    if "heart_sutra" in texts:
        s["heart_full"] = [("heart_sutra", None, None)]
        s["heart_late_join"] = [("heart_sutra", 5, None)]
        s["heart_repeat_line"] = [("heart_sutra", 0, 3), ("heart_sutra", 3, 6), ("heart_sutra", 9, None)]
    chain = [t for t in ("sutra_opening_verse", "heart_sutra", "dedication_verse") if t in texts]
    if len(chain) > 1:
        s["service_chain"] = [(t, None, None) for t in chain]
    if "nianfo" in texts:
        s["nianfo_x10"] = [("nianfo", None, None)]
    if "praise_amitabha" in texts and "nianfo" in texts:
        s["praise_then_nianfo"] = [("praise_amitabha", None, None), ("nianfo", None, None)]
    if "great_compassion_mantra" in texts:
        s["great_compassion"] = [("great_compassion_mantra", None, None)]
        s["gcm_late_join"] = [("great_compassion_mantra", 40, None)]
    if not s:
        tid = next(iter(texts))
        s[f"{tid}_full"] = [(tid, None, None)]
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--corpus", default=None)
    ap.add_argument("--level", default=None)
    ap.add_argument("--seeds", type=int, default=5)
    a = ap.parse_args()
    texts = load_texts(a.corpus) if a.corpus else load_texts()
    index = RefIndex(list(texts.values()))
    print(f"index: {len(texts)} texts, {index.N} syllables")
    levels = [a.level] if a.level else list(LEVELS)
    for name, order in scenarios(texts).items():
        truth = truth_stream(texts, order)
        row = []
        for lv in levels:
            accs, raws, locks = [], [], []
            for seed in range(a.seeds):
                ev = corrupt(truth, lv, random.Random(seed))
                r = run(index, ev)
                accs.append(r["acc"]); raws.append(r["raw_acc"]); locks.append(r["lock_event"] if r["lock_event"] is not None else 99)
            row.append(f"{lv}:{np.mean(accs):.2f}/{np.mean(raws):.2f}/L{np.median(locks):.0f}")
        print(f"{name:20s} ({len(truth):4d} syl)  " + "  ".join(row))


if __name__ == "__main__":
    main()
