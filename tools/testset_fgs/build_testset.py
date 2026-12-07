"""Build the FGS held-out test set: 16 kHz clips in data/audio/ + <stem>.gt.json for corpus texts.

    PYTHONPATH=. python tools/testset_fgs/build_testset.py            # all clips (~2 min on a GPU)
    PYTHONPATH=. python tools/testset_fgs/build_testset.py --only amitabha_sutra-fgs nianfo-fgs --dry

Needs the originals in data/audio/orig/fgs/ (download: see data/audio/SOURCES.md, FGS section).
Per track, WINDOWS lists what is chanted where (from the publisher's chapter marks, refined by looking
at greedy transcripts): each window is force-aligned with align_long.align_window. CLIPS then cuts a
clip and writes the GT of one target text from those alignments. Anything else chanted in the clip
goes to the GT's "offtext" list as [t_start, t_end, label] (labels of non-corpus chants are Chinese).
OTHER clips hold no corpus text (other chants, talks): no gt.json, every displayed segment is false.
A QA report (per-segment median char posterior, greedy hypothesis vs reference) goes to
data/asr_out/fgs_testset_qa.txt.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, HERE)
from align_long import FRAME_S, Part as P, align_window, cut_wav, load_audio, load_model, runs  # noqa: E402
from ctc_long import collapse  # noqa: E402
from sutra_companion.asr.text import load_text  # noqa: E402

ORIG = os.path.join(ROOT, "data", "audio", "orig", "fgs")
AUDIO = os.path.join(ROOT, "data", "audio")
QA = os.path.join(ROOT, "data", "asr_out", "fgs_testset_qa.txt")
SR = 16000

BENSHI = "南無本師釋迦牟尼佛"
FGS_HUIXIANG = "回向 (佛光山: 慈悲喜捨遍法界…, not in corpus)"

# track -> {"windows": [((t0, t1), [Part, ...]), ...], "offtext": [(t0, t1, label), ...]}
TRACKS: dict[str, dict] = {
    "fgs-zwk_amitabha": {  # 早晚課《佛說阿彌陀經》
        "windows": [
            ((0, 66), [P(text_id="lotus_pool_invocation")]),
            ((66, 894), [P(text_id="amitabha_sutra"), P(text="佛說阿彌陀經", optional=True)]),
            ((894, 981), [P(text="拔一切業障根本得生淨土陀羅尼", optional=True),
                          P(text_id="rebirth_mantra", loop=True)]),
            ((981, 1539), [P(text_id="praise_amitabha"),
                           P(text="南無西方極樂世界大慈大悲阿彌陀佛", text_id="nianfo", segs=(0, 0)),
                           P(text_id="nianfo", segs=(1, 2), loop=True)]),  # 南無阿彌陀佛/阿彌陀佛 cycles
        ],
        "offtext": [(1539, 1709, "淨土發願文 一心皈命極樂世界… (not in corpus)"),
                    (1709, 1830.1, "回向 願生西方淨土中… (not in corpus)")],
    },
    "fgs-zwk_shurangama": {  # 早晚課《大佛頂首楞嚴神咒》
        "windows": [
            ((20, 89), [P(text=BENSHI, loop=True), P(text_id="sutra_opening_verse")]),
            ((89, 1387), [P(text_id="shurangama_invocation", segs=(0, 0), optional=True),
                          P(text_id="shurangama_invocation", segs=(1, 15)), P(text_id="shurangama_mantra")]),
            # 和南聖眾 (seg 3) is not chanted: 1600-1624 is near-silence with a few instrument hits
            ((1387, 1622), [P(text_id="three_refuges", segs=(0, 2))]),
        ],
        "offtext": [(1622, 1720.1, FGS_HUIXIANG)],
    },
    "fgs-zwk_repentance88": {  # 早晚課《八十八佛大懺悔文》
        "windows": [
            # FGS skips segs 2-4 (南無皈依金剛上師…, 我今發心…): forced into 42-56 s when required
            ((0, 975), [P(text_id="great_repentance", segs=(0, 1)),
                        P(text_id="great_repentance", segs=(2, 4), optional=True),
                        P(text_id="great_repentance", segs=(5, 91))]),
            # 懺悔偈 + 四弘誓願, very melismatic: optional=True let the aligner skip both, so they are required
            ((975, 1296), [P(text_id="repentance_verse"), P(text_id="four_great_vows")]),
        ],
        "offtext": [(1296, 1523, "三皈依 (three_refuges, not aligned)"), (1523, 1645.1, FGS_HUIXIANG)],
    },
    "fgs-zwk_universal_gate": {  # 早晚課《妙法蓮華經觀世音菩薩普門品》
        "windows": [
            ((15, 66), [P(text="南無大悲觀世音菩薩", loop=True)]),
            ((66, 1065), [P(text_id="sutra_opening_verse"), P(text_id="universal_gate")]),
            ((1064, 1250), [P(text_id="great_compassion_mantra", segs=(0, 0), optional=True),
                            P(text_id="great_compassion_mantra", segs=(1, 84))]),
        ],
        "offtext": [(1250, 1433, "拜願 悉發菩提心文 (not in corpus)"), (1433, 1550.1, FGS_HUIXIANG)],
    },
    # fgs-zwk_samantabhadra (早晚課《普賢十大願》) 0-578 s is the same recording as fgs-dabei_tsm (waveform
    # r = 0.98), so no corpus clips come from it; only OTHER other-fgs_puxian_vows (852-1236 s). The rest:
    # 578-852 觀文佛號, 852-1141 普賢十大願, 1141-1236 四生九有, 1236-1469 三皈依, 1469-1590 回向.
    "fgs-dabei_tsm": {  # 〈大悲十小咒〉 standalone: 大悲咒 + 十小咒 + 心經
        "windows": [
            ((0, 582.6), [P(text_id="great_compassion_mantra", segs=(0, 0), optional=True),
                          P(text_id="great_compassion_mantra", segs=(1, 84)), P(text_id="ten_small_mantras"),
                          P(text_id="heart_sutra", segs=(0, 0), optional=True),
                          P(text_id="heart_sutra", segs=(1, 12)),
                          P(text="摩訶般若波羅蜜多", loop=True, optional=True)]),
        ],
        "offtext": [],
    },
    "fgs-heart_sutra": {  # 千佛禮讚 album: 般若波羅蜜多心經
        "windows": [
            ((0, 339.4), [P(text=BENSHI, loop=True, optional=True), P(text_id="heart_sutra"),
                          P(text="摩訶般若波羅蜜多", loop=True, optional=True)]),
        ],
        "offtext": [],
    },
    "fgs-incense_praise": {  # 淨行品 album, track 01 爐香讚
        "windows": [((0, 638.2), [P(text_id="incense_praise", fixed=True)])],  # 南無香雲蓋… x3
        "offtext": [],
    },
    "fgs-fyql05_diamond": {  # 法音清流 05 金剛經
        "windows": [
            # preamble end: 發願文 (its 2nd half = dedication_verse, verbatim), 云何梵, 開經偈 (= sutra_opening_verse)
            ((708, 790), [P(text="奉請虛空藏菩薩", optional=True),
                          P(text="稽首三界尊皈命十方佛我今發宏願持此金剛經"),
                          P(text="上報四重恩下濟三途苦", text_id="dedication_verse", segs=(0, 0)),
                          P(text_id="dedication_verse", segs=(1, 1)),
                          P(text="云何得長壽金剛不壞身復以何因緣得大堅固力云何於此經究竟到彼岸願佛開微密廣為眾生說"),
                          P(text_id="sutra_opening_verse")]),
            ((790, 3012), [P(text="南無般若會上佛菩薩", loop=True, optional=True),
                           P(text_id="diamond_sutra", segs=(0, 0)),
                           P(text="姚秦三藏法師鳩摩羅什譯", optional=True),
                           P(text_id="diamond_sutra", segs=(1, 229)),
                           P(text="金剛般若波羅蜜經", optional=True)]),
        ],
        "offtext": [(0, 471, "戒定真香讚 (not in corpus)"), (471, 513, f"{BENSHI} ×3"),
                    (513, 716.9, "淨口業/淨三業/安土地/普供養真言, 奉請八金剛四菩薩 (not in corpus)"),
                    (3012, 3154, "般若無盡藏真言, 補闕真言, 摩訶般若波羅蜜 (not in corpus)"),
                    (3154, 3398, "金剛讚 (not in corpus)"), (3398, 3632, "三皈依 (not aligned)"),
                    (3632, 3746.2, FGS_HUIXIANG)],
    },
}

# (stem, track, target text_id, clip (t0, t1)). All bounds are pinned so GT-only fixes keep the wavs;
# None would mean "target span padded by PAD" (how the pinned bounds were first chosen).
PAD = (20.0, 15.0)
CLIPS: list[tuple[str, str, str, tuple[float, float] | None]] = [
    ("amitabha_sutra-fgs", "fgs-zwk_amitabha", "amitabha_sutra", (0, 900)),
    ("rebirth_mantra-fgs", "fgs-zwk_amitabha", "rebirth_mantra", (880, 990)),
    ("praise_amitabha-fgs", "fgs-zwk_amitabha", "praise_amitabha", (970, 1192)),
    ("nianfo-fgs", "fgs-zwk_amitabha", "nianfo", (1180, 1600)),
    ("sutra_opening_verse-fgs", "fgs-zwk_shurangama", "sutra_opening_verse", (15, 95)),
    ("shurangama_invocation-fgs", "fgs-zwk_shurangama", "shurangama_invocation", (70.1, 257.9)),
    ("shurangama_mantra-fgs", "fgs-zwk_shurangama", "shurangama_mantra", (223.7, 1380.0)),
    ("three_refuges-fgs", "fgs-zwk_shurangama", "three_refuges", (1375, 1720.1)),
    ("great_repentance-fgs", "fgs-zwk_repentance88", "great_repentance", (2.4, 958.1)),
    ("repentance_verse-fgs", "fgs-zwk_repentance88", "repentance_verse", (962.9, 1140.8)),
    ("four_great_vows-fgs", "fgs-zwk_repentance88", "four_great_vows", (1114.8, 1287.7)),
    ("universal_gate-fgs", "fgs-zwk_universal_gate", "universal_gate", (0, 1080)),
    ("great_compassion_mantra-fgs_pumen", "fgs-zwk_universal_gate", "great_compassion_mantra", (1040, 1300)),
    ("great_compassion_mantra-fgs", "fgs-dabei_tsm", "great_compassion_mantra", (0.6, 233.0)),
    ("ten_small_mantras-fgs", "fgs-dabei_tsm", "ten_small_mantras", (198.6, 479.4)),
    ("heart_sutra-fgs_tsm", "fgs-dabei_tsm", "heart_sutra", (444.7, 574.5)),
    ("heart_sutra-fgs", "fgs-heart_sutra", "heart_sutra", (0, 339.4)),
    ("incense_praise-fgs", "fgs-incense_praise", "incense_praise", (0, 638.2)),
    ("diamond_sutra-fgs", "fgs-fyql05_diamond", "diamond_sutra", (730, 3080)),
]

# (stem, track, t0, t1, description): no corpus text in the clip
OTHER: list[tuple[str, str, float, float, str]] = [
    ("other-fgs_jingtu_fayuan", "fgs-zwk_amitabha", 1539, 1830.1,
     "淨土發願文 (一心皈命極樂世界阿彌陀佛…, shares words with the Pure Land texts) + 回向 願生西方淨土中"),
    ("other-fgs_baiyuan", "fgs-zwk_universal_gate", 1250, 1550.1, "拜願 悉發菩提心文 + 佛光山 回向"),
    ("other-fgs_puxian_vows", "fgs-zwk_samantabhadra", 852, 1236, "普賢十大願 + 四生九有"),
    ("other-fgs_diamond_preamble", "fgs-fyql05_diamond", 513, 790,
     "淨口業/淨三業/安土地/普供養真言 (mantras not in the corpus), 奉請八金剛四菩薩, 發願文, 云何梵, 開經偈. "
     "NOT purely OOC: 216.6-235.0 s = dedication_verse (verbatim in the 發願文), 260.5-276.8 s = sutra_opening_verse"),
    ("talk-fgs_shurangama", "fgs-talk_shurangama", 0, 185.1, "monastic's 3 min talk about the 楞嚴咒 (speech)"),
    ("talk-fgs_amitabha", "fgs-talk_amitabha", 0, 217.5, "monastic's 3.5 min talk about the 阿彌陀經 (speech)"),
]


def gt_for_clip(target: str, clip: tuple[float, float] | None, all_runs: list[dict],
                manual_off: list[tuple[float, float, str]], track_end: float) -> tuple[dict, tuple[float, float]]:
    tr = [r for r in all_runs if r["text_id"] == target and r["seg"] is not None]
    if clip is None:
        if not tr:
            return {"text_id": target, "segments": [], "chars": []}, (0.0, 0.0)
        clip = (max(0.0, tr[0]["t_start"] - PAD[0]), min(track_end, tr[-1]["t_end"] + PAD[1]))
    c0, c1 = clip
    tr = [r for r in tr if r["t_start"] >= c0 and r["t_end"] <= c1]
    segs, chars = [], []
    for r in tr:
        e = {"segment_index": r["seg"], "t_start": round(r["t_start"] - c0, 3), "t_end": round(r["t_end"] - c0, 3)}
        if r["repeats"] > 1:
            e["repeats"] = r["repeats"]
        segs.append(e)
        for k, t0, t1, _p in r["occ"]:
            chars.append({"char": r["ref"].chars[k], "segment_index": r["seg"],
                          "t_start": round(t0 - c0, 3), "t_end": round(t1 - c0, 3)})
    off = []
    for r in all_runs:
        if (r["text_id"] == target and r["seg"] is not None) or r["t_end"] <= c0 or r["t_start"] >= c1:
            continue
        lab = r["label"] if r["text_id"] is None else f"{r['text_id']} (corpus)"
        t0, t1 = max(r["t_start"], c0) - c0, min(r["t_end"], c1) - c0
        if off and off[-1][2] == lab and t0 - off[-1][1] < 3.0:
            off[-1][1] = round(t1, 3)
        else:
            off.append([round(t0, 3), round(t1, 3), lab])
    for t0, t1, lab in manual_off:
        if t1 > c0 and t0 < c1:
            off.append([round(max(t0, c0) - c0, 3), round(min(t1, c1) - c0, 3), lab])
    off.sort()
    gt = {"text_id": target, "segments": segs,
          "method": ("CTC forced alignment of the reference text (FunASR SenseVoiceSmall, 60 ms frames), "
                     "long-audio variant tools/testset_fgs (30 s chunks; repeat counts and optional lines "
                     "chosen by the alignment). A segment appears once per chanted pass (e.g. a mantra "
                     "chanted 3x), with `repeats` when one segment is chanted several times in a row. "
                     "offtext: [t_start, t_end, label] of other chanting in the clip"),
          "chars": chars}
    if off:
        gt["offtext"] = off
    return gt, clip


def qa_lines(stem: str, target: str, res_runs: list[dict], tok) -> list[str]:
    """Greedy hypothesis inside each GT segment vs the reference text, for eyeballing boundaries."""
    zh = [s["zh"] for s in load_text(target)["segments"]]
    out = []
    for r in res_runs:
        if r["text_id"] != target or r["seg"] is None:
            continue
        a0 = r["window"][0]
        f0, f1 = int(round((r["t_start"] - a0) / FRAME_S)), int(round((r["t_end"] - a0) / FRAME_S))
        hyp = collapse(tok, r["argmax"][f0:f1])
        out.append(f"  {r['t_start']:8.2f}-{r['t_end']:8.2f} seg{r['seg']:3d} x{r['repeats']} p={r['median_p']:.2f} "
                   f"low={r['low']:2d}/{len(r['occ']):3d} | {zh[r['seg']][:22]} | {hyp[:30]}")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--only", nargs="*", help="stems to build")
    ap.add_argument("--dry", action="store_true", help="align and report, write nothing")
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    clips = [c for c in CLIPS if not a.only or c[0] in a.only]
    others = [o for o in OTHER if not a.only or o[0] in a.only]
    tracks = sorted({c[1] for c in clips})
    model = load_model(a.device)
    tok = model.kwargs["tokenizer"]
    os.makedirs(os.path.dirname(QA), exist_ok=True)
    qa = []
    for track in tracks:
        src = os.path.join(ORIG, f"{track}.m4a")
        x = load_audio(src)
        track_end = len(x) / SR
        all_runs = []
        for win, parts in TRACKS[track]["windows"]:
            res = align_window(model, a.device, x, win, parts)
            rr = runs(res)
            for r in rr:
                r["ref"], r["window"], r["argmax"] = res["ref"], win, res["argmax"]
            all_runs += rr
            qa.append(f"## {track} {win}: {len(res['ref'].chars)} ref chars, median p {res['median_p']:.2f}, "
                      f"low {res['low']}, logp/frame {res['score_per_frame']:.3f}, OOV {res['oov'] or '-'}")
            for r in rr:
                if r["text_id"] is None:
                    qa.append(f"  {r['t_start']:8.2f}-{r['t_end']:8.2f} [{r['label']}] x{r['repeats']} p={r['median_p']:.2f}")
        all_runs.sort(key=lambda r: r["t_start"])
        for stem, tr_, target, clip in clips:
            if tr_ != track:
                continue
            gt, clip = gt_for_clip(target, clip, all_runs, TRACKS[track]["offtext"], track_end)
            if not gt["segments"]:
                qa.append(f"# {stem}: no {target} segments aligned, skipped")
                continue
            nseg = len(load_text(target)["segments"])
            seen = {s["segment_index"] for s in gt["segments"]}
            qa.append(f"# {stem}: clip {clip[0]:.1f}-{clip[1]:.1f} ({clip[1] - clip[0]:.0f} s), "
                      f"{len(gt['segments'])} segment runs, {len(seen)}/{nseg} segments, {len(gt['chars'])} chars")
            qa += qa_lines(stem, target, [r for r in all_runs if clip[0] <= r["t_start"] < clip[1]], tok)
            for o in gt.get("offtext", []):
                qa.append(f"    offtext {o[0]:8.2f}-{o[1]:8.2f} {o[2]}")
            if not a.dry:
                cut_wav(src, clip[0], clip[1], os.path.join(AUDIO, f"{stem}.wav"))
                with open(os.path.join(AUDIO, f"{stem}.gt.json"), "w", encoding="utf-8") as f:
                    json.dump(gt, f, ensure_ascii=False, indent=1)
        print(f"{track}: done", flush=True)
    for stem, track, t0, t1, desc in others:
        qa.append(f"# {stem}: {track} {t0}-{t1} ({t1 - t0:.0f} s) no corpus text: {desc}")
        if not a.dry:
            cut_wav(os.path.join(ORIG, f"{track}.m4a"), t0, t1, os.path.join(AUDIO, f"{stem}.wav"))
    with open(QA, "w", encoding="utf-8") as f:
        f.write("\n".join(qa) + "\n")
    print(f"QA report: {QA}")


if __name__ == "__main__":
    main()
