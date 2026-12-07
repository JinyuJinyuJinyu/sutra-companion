"""Forced-align a recording to a corpus text -> data/audio/<rec>.gt.json (segment + per-char times).

Uses the CTC head of FunASR SenseVoiceSmall (torch) with the *reference* characters, so the
timings don't depend on any engine's hypothesis. Frame resolution: 60 ms.

    PYTHONPATH=. python tools/asr_align.py data/audio/heart_sutra-lay1.wav heart_sutra
    PYTHONPATH=. python tools/asr_align.py data/audio/heart_sutra-twread.wav heart_sutra \
        --start 119.0 --end 197.0 --insert 0:唐三藏法師玄奘譯

--insert SEG:TEXT adds chanted text that is not in the corpus (e.g. a translator line) after segment SEG.
The aligner absorbs it, and it is not counted in any segment.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sutra_companion.asr.sources import load_audio  # noqa: E402
from sutra_companion.asr.streaming import is_cjk  # noqa: E402
from sutra_companion.asr.text import load_text, to_simplified  # noqa: E402

FRAME_S = 0.06


def ctc_logprobs(model, x: np.ndarray, device: str) -> np.ndarray:
    """(T, V) CTC log-probs for the speech frames (the 4 SenseVoice query frames removed)."""
    import torch
    from funasr.utils.load_utils import extract_fbank

    m, kw = model.model, model.kwargs
    speech, lens = extract_fbank([torch.from_numpy(x)], data_type="sound", frontend=kw["frontend"])
    speech, lens = speech.to(device), lens.to(device)
    with torch.no_grad():
        lq = m.embed(torch.LongTensor([[m.lid_dict["zh"]]]).to(device))
        tq = m.embed(torch.LongTensor([[m.textnorm_dict["woitn"]]]).to(device))
        eq = m.embed(torch.LongTensor([[1, 2]]).to(device))
        sp = torch.cat((lq, eq, tq, speech), dim=1)
        enc, enc_lens = m.encoder(sp, lens + 4)
        if isinstance(enc, tuple):
            enc = enc[0]
        lp = m.ctc.log_softmax(enc)[0, 4:enc_lens[0].item(), :]
    return lp.float().cpu().numpy()


_COMMON = ("的一是不了人我在有他这中大来上国个到说们为子和你地出道也时年得就那要下以生会自着去之过家学对可"
           "里后小么心多天而能好都然没日于起还发成事只作当想看文无开手十用主行方又如前所本见经头面公同三已老从"
           "动两长知民样现分将外但身些与高意进把法此实回二理美点月明其种声全工己话儿者向情部正名定女问力机给等"
           "几很业最间新什打便位因重被走电四第门相次东政海口使教西再平真听世气信北少关并内加化由却代军产入先山"
           "五太水万市眼体别处总才场师书比住员九笑性通目华报立马命张活难神数件安表原车白应路期叫死常提感金何更"
           "反合放做系计或司利受光王果亲界及今京务制解各任至清物台象记边共风战干接它许八特觉望直服毛林题建南度"
           "统色字请交爱让认算论百吃义科怎元社术结六功指思非流每青管夫连远资队跟带花快条院变联言权往展该领传近"
           "留红治决周保达办运武半候七必城父强步完革深区即求品士转量空甚众技轻程告江语英基派满式李息写呢识极令"
           "黄德收脸钱党倒未持取设始版双历越史商千片容研像找友孩站广改议形委早房音火际则首单据导影失拿网香似斯"
           "专石若兵弟谁校读志飞观争究包组造落视济喜离虽坏兴尔切类挂卦瓜寡刮")


def _char_id(tok, c: str) -> int | None:
    for cc in (to_simplified(c), c):  # the model mostly emits simplified chars
        ids = [t for t in tok.encode(cc) if t != 0 and tok.decode([t]).strip() == cc]
        if ids:
            return ids[-1]
    return None


def _homophone_id(tok, c: str) -> int:
    """Out-of-vocabulary char (e.g. 罣): use a common in-vocabulary char with the same toneless pinyin."""
    from pypinyin import lazy_pinyin

    py = lazy_pinyin(c)[0]
    for h in _COMMON:
        if lazy_pinyin(h)[0] == py:
            t = _char_id(tok, h)
            if t is not None:
                return t
    return 0


def viterbi_align(lp: np.ndarray, targets: list[int], blank: int = 0) -> list[tuple[int, int]]:
    """CTC forced alignment. Returns (first_frame, last_frame) for each target token."""
    T, L = lp.shape[0], len(targets)
    S = 2 * L + 1
    ext = np.full(S, blank, np.int64)
    ext[1::2] = targets
    NEG = -1e30
    dp = np.full((T, S), NEG, np.float32)
    bp = np.zeros((T, S), np.int8)  # 0: stay, 1: from s-1, 2: from s-2
    dp[0, 0] = lp[0, ext[0]]
    if S > 1:
        dp[0, 1] = lp[0, ext[1]]
    skip_ok = np.zeros(S, bool)
    skip_ok[3::2] = ext[3::2] != ext[1:-2:2]
    for t in range(1, T):
        prev = dp[t - 1]
        c0 = prev
        c1 = np.concatenate([[NEG], prev[:-1]])
        c2 = np.where(skip_ok, np.concatenate([[NEG, NEG], prev[:-2]]), NEG)
        stack = np.stack([c0, c1, c2])
        bp[t] = np.argmax(stack, axis=0)
        dp[t] = stack[bp[t], np.arange(S)] + lp[t, ext]
    s = S - 1 if dp[T - 1, S - 1] >= dp[T - 1, S - 2] else S - 2
    path = np.empty(T, np.int64)
    for t in range(T - 1, -1, -1):
        path[t] = s
        s -= int(bp[t, s])
    spans: list[list[int]] = [[-1, -1] for _ in range(L)]
    for t, s in enumerate(path):
        if s % 2 == 1:
            k = s // 2
            if spans[k][0] < 0:
                spans[k][0] = t
            spans[k][1] = t
    return [tuple(sp) for sp in spans]  # type: ignore[misc]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio")
    ap.add_argument("text_id")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float, default=None)
    ap.add_argument("--insert", action="append", default=[], help="SEG:TEXT extra chanted text after segment SEG")
    ap.add_argument("--segments", default=None, help="only align segments a-b (inclusive), e.g. 0-12")
    ap.add_argument("--out", default=None)
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()

    from funasr import AutoModel

    model = AutoModel(model="iic/SenseVoiceSmall", device=a.device, disable_update=True, disable_pbar=True,
                      log_level="ERROR")
    tok = model.kwargs["tokenizer"]
    text = load_text(a.text_id)
    segs = text["segments"]
    lo, hi = (map(int, a.segments.split("-")) if a.segments else (0, len(segs) - 1))
    inserts = {}
    for spec in a.insert:
        k, v = spec.split(":", 1)
        inserts[int(k)] = v
    # reference char list: (char, segment_index or None for inserted text)
    ref: list[tuple[str, int | None]] = []
    for i in range(lo, hi + 1):
        for _ in range(int(segs[i].get("repeat", 1))):
            ref += [(c, i) for c in segs[i]["zh"] if is_cjk(c)]
        if i in inserts:
            ref += [(c, None) for c in inserts[i] if is_cjk(c)]
    ids, oov = [], []
    for c, _ in ref:
        t = _char_id(tok, c)
        if t is None:
            t = _homophone_id(tok, c)
            oov.append(c)
        ids.append(t)
    unk = len(oov)

    x = load_audio(a.audio)
    s0 = int(a.start * 16000)
    s1 = int(a.end * 16000) if a.end else len(x)
    lp = ctc_logprobs(model, x[s0:s1], a.device)
    spans = viterbi_align(lp, ids, blank=0)
    chars = []
    for (c, si), (f0, f1) in zip(ref, spans):
        chars.append({"char": c, "segment_index": si, "t_start": round(a.start + f0 * FRAME_S, 3),
                      "t_end": round(a.start + (f1 + 1) * FRAME_S, 3)})
    out_segs = []
    for i in range(lo, hi + 1):
        cs = [ch for ch in chars if ch["segment_index"] == i]
        out_segs.append({"segment_index": i, "t_start": cs[0]["t_start"], "t_end": cs[-1]["t_end"]})
    rec = os.path.basename(a.audio).rsplit(".", 1)[0]
    out = a.out or os.path.join(os.path.dirname(a.audio), f"{rec}.gt.json")
    gt = {"text_id": a.text_id, "segments": out_segs,
          "method": "CTC forced alignment of the reference text (FunASR SenseVoiceSmall, 60 ms frames)",
          "chars": chars}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(gt, f, ensure_ascii=False, indent=1)
    # mean per-char posterior of the aligned token: a confidence check for the alignment
    conf = [float(np.exp(lp[f0:f1 + 1, t].max())) for t, (f0, f1) in zip(ids, spans) if f0 >= 0]
    print(f"{out}: {len(out_segs)} segments, {len(chars)} chars ({unk} OOV->homophone {''.join(sorted(set(oov)))}), "
          f"median char posterior {np.median(conf):.2f}, low(<0.1) {sum(c < 0.1 for c in conf)}")
    for sg in out_segs:
        print(f"  seg {sg['segment_index']:3d} {sg['t_start']:7.2f}-{sg['t_end']:7.2f}  {segs[sg['segment_index']]['zh'][:24]}")


if __name__ == "__main__":
    main()
