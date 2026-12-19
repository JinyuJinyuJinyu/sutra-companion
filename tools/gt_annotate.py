"""Ground truth for long recorded sessions (data/live/<session>/), and scoring the follower against it.

    PYTHONPATH=. python tools/gt_annotate.py prep [SESSION]     once: transcript, posteriors, loudness, draft
    PYTHONPATH=. python tools/gt_annotate.py serve [SESSION]    annotation page (http://127.0.0.1:8010/)
    PYTHONPATH=. python tools/gt_annotate.py status [SESSION]   annotation progress
    PYTHONPATH=. python tools/gt_annotate.py score [SESSION]    follower vs. the annotation

SESSION defaults to the latest session in data/live. Everything is written into the session folder
(git-ignored: it holds the recording):

  post.npz         SenseVoice syllable posteriors over the whole recording, decoded offline in 30 s
                   windows (much more context than the live 4 s window): used to time lines
  transcript.json  the 1-best text of the same pass, with times: shown under the waveform
  env.json         loudness, 0.1 s steps
  annot.json       THE GROUND TRUTH. The page saves it as you work (backups in annot.bak/).
                   `prep` writes a draft (every section unverified) from matching the transcript
                   against the corpus; the draft is only a starting point.

annot.json: the recording is cut into consecutive sections covering it end to end. Each has a kind:
  text        a corpus text: text_id and the lines seg_from..seg_to chanted, optionally `lines`
              ([{seg, rep, t_start, t_end, src}]: when each line was chanted; src align|tap|drag)
  unscripted  chanting with no corpus text: `label`, and `transcript` if you type what is chanted
  speech      talking (announcements, dharma talk, the leader's instructions)
  instrument  bells, drums, wooden fish without chanting
  silence     nothing (or room noise)
  unknown     not looked at yet (not scored)
`sung` marks slow hymn singing (梵唄), scored apart. `verified` = you listened and the section is right.

Scoring (`score`): the follower runs again over the live ASR stream (asr.jsonl: the posteriors the
app used live) or, with --source live, what the app really showed (display.jsonl). On a 0.25 s grid:
  text acc   share of time inside text sections that the right text is shown (any line)
  line acc   share of time inside text sections with lines that the right line is shown (between two
             lines either one counts; a line chanted again later counts while it is being chanted)
  lock-on    seconds from a text section's start until its text is first shown
  false disp share of time inside unscripted/speech/instrument/silence sections that something is
             shown as followed (dimmed "lost" display does not count)
  wrong      display changes to a line that is neither being chanted nor next to it
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LIVE = ROOT / "data" / "live"
FRAME_S = 0.06
ENV_DT = 0.1
KINDS = ("text", "unscripted", "speech", "instrument", "silence", "unknown")
NEGATIVE = ("unscripted", "speech", "instrument", "silence")   # nothing should be shown as followed


# ---------------------------------------------------------------------------------------- session files
def session_dir(name: str | None) -> Path:
    if name:
        p = Path(name)
        if not p.exists():
            p = LIVE / name
        if not (p / "mic.wav").exists():
            raise SystemExit(f"no session {name} (a folder in data/live with mic.wav)")
        return p
    runs = sorted(p for p in LIVE.glob("*") if (p / "mic.wav").exists())
    if not runs:
        raise SystemExit("no recorded sessions in data/live")
    return runs[-1]


def load_annot(sd: Path) -> dict:
    return json.loads((sd / "annot.json").read_text(encoding="utf-8"))


def save_annot(sd: Path, annot: dict) -> None:
    """Atomic write; a copy in annot.bak/ at most every 5 minutes (the last 50 are kept)."""
    annot["updated"] = time.strftime("%Y-%m-%d %H:%M:%S")
    tmp = sd / "annot.json.tmp"
    tmp.write_text(json.dumps(annot, ensure_ascii=False, indent=1), encoding="utf-8")
    bak = sd / "annot.bak"
    bak.mkdir(exist_ok=True)
    olds = sorted(bak.glob("annot-*.json"))
    if (sd / "annot.json").exists() and (not olds or time.time() - olds[-1].stat().st_mtime > 300):
        shutil.copy2(sd / "annot.json", bak / f"annot-{time.strftime('%Y%m%d-%H%M%S')}.json")
        for o in olds[:-49]:
            o.unlink()
    os.replace(tmp, sd / "annot.json")


def load_texts():
    from sutra_companion.corpus import load_texts as lt
    return lt()


def line_seq(text, seg_from: int, seg_to: int) -> list[tuple[int, int]]:
    """(segment index, repetition) of every line chanted in seg_from..seg_to, in order."""
    return [(i, r) for i in range(seg_from, seg_to + 1) for r in range(max(1, text.segments[i].repeat))]


# ---------------------------------------------------------------------------------------- prep
@dataclass
class Post:
    pb: np.ndarray          # (T,) blank probability per 60 ms frame
    ps: np.ndarray          # (T, S) toneless-syllable probabilities
    names: list[str]
    dt: float = FRAME_S

    @classmethod
    def load(cls, sd: Path) -> "Post":
        z = np.load(sd / "post.npz")
        return cls(z["pb"], z["ps"], [str(n) for n in z["names"]], float(z["dt"]))


def _has_user_work(annot: dict) -> bool:
    return any(s.get("verified") or s.get("lines") or s.get("label") or s.get("transcript") or s.get("note")
               for s in annot.get("sections", []))


def prep(sd: Path, threads: int = 4, win_s: float = 30.0, margin_s: float = 5.0, force: bool = False,
         redraft: bool = False) -> None:
    from sutra_companion.asr.sources import load_audio
    from sutra_companion.asr.sv_post import SR, SenseVoicePosteriors, SyllablePool

    x = load_audio(str(sd / "mic.wav"))
    dur = len(x) / SR
    print(f"  {sd.name}: {dur / 60:.1f} min of audio")
    if force or not (sd / "env.json").exists():
        w = int(ENV_DT * SR)
        n = len(x) // w
        rms = np.sqrt(np.mean(x[:n * w].astype(np.float64).reshape(n, w) ** 2, axis=1))
        db = np.clip(np.round(20 * np.log10(rms + 1e-9)), -90, 0).astype(int)
        (sd / "env.json").write_text(json.dumps({"dt": ENV_DT, "db": db.tolist()}), encoding="utf-8")
        print("  env.json written")
    if force or not (sd / "post.npz").exists():
        m = SenseVoicePosteriors(num_threads=threads)
        pool = SyllablePool(m.tokens, m.blank)
        T = int(np.ceil(dur / FRAME_S))
        pb = np.ones(T, np.float32)
        ps = np.zeros((T, len(pool.names)), np.float32)
        best = np.zeros(T, np.int32)            # greedy token per frame (0 = blank)
        filled = np.zeros(T, bool)
        step = win_s - 2 * margin_s
        t_start = time.time()
        starts = np.arange(0.0, dur, step)
        for k, s in enumerate(starts):
            a = max(0.0, s - margin_s)
            b = min(dur, s + step + margin_s)
            lp = m.log_probs(x[int(a * SR):int(b * SR)])
            if not len(lp):
                continue
            g = np.round((a + FRAME_S * np.arange(len(lp))) / FRAME_S).astype(int)
            keep = (g >= int(round(s / FRAME_S))) & (g < min(T, int(round((s + step) / FRAME_S))))
            if s == starts[-1]:
                keep = g < T
            gi = g[keep]
            bb, ss = pool(lp[keep])
            pb[gi], ps[gi], best[gi], filled[gi] = bb, ss, lp[keep].argmax(axis=1), True
            if k % 20 == 0 or k == len(starts) - 1:
                el = time.time() - t_start
                print(f"\r  posteriors {k + 1}/{len(starts)} windows, {el:.0f} s "
                      f"(~{el / (k + 1) * (len(starts) - k - 1):.0f} s left)   ", end="", flush=True)
        print()
        miss = np.flatnonzero(~filled)
        if len(miss):
            print(f"  {len(miss)} frames without a window (left blank)")
        np.savez_compressed(sd / "post.npz", pb=pb.astype(np.float16), ps=ps.astype(np.float16),
                            names=np.array(pool.names), dt=FRAME_S)
        toks, prev = [], 0
        for t, i in enumerate(best):
            if i != prev and i != m.blank:
                tok = m.tokens[i].replace("▁", " ")
                if tok.strip() and not tok.startswith("<|"):
                    toks.append([round(t * FRAME_S, 2), tok])
            prev = i
        (sd / "transcript.json").write_text(json.dumps({"dt": FRAME_S, "tokens": toks}, ensure_ascii=False),
                                            encoding="utf-8")
        print(f"  post.npz, transcript.json written ({len(toks)} tokens)")
    if redraft and (sd / "annot.json").exists():
        if _has_user_work(load_annot(sd)):
            raise SystemExit("  annot.json has your work in it (verified sections, line times, labels or notes): "
                             "not replaced. Move it away first if you really want a new draft.")
        (sd / "annot.json").rename(sd / "annot.bak" / f"annot-draft-{time.strftime('%Y%m%d-%H%M%S')}.json")
    if not (sd / "annot.json").exists():
        tr = json.loads((sd / "transcript.json").read_text(encoding="utf-8"))["tokens"]
        env = json.loads((sd / "env.json").read_text(encoding="utf-8"))
        annot = {"version": 1, "session": sd.name, "duration": round(dur, 2),
                 "sections": draft_sections(tr, env, dur, load_texts())}
        save_annot(sd, annot)
        n_text = sum(s["kind"] == "text" for s in annot["sections"])
        print(f"  annot.json: draft with {len(annot['sections'])} sections ({n_text} matched to a corpus text), "
              "all unverified")
    else:
        print("  annot.json exists: left as it is")


# ---------------------------------------------------------------------------------------- draft
def _fz(s: str) -> str:
    """Fold the confusions chanting and the ASR make anyway (zh/z ch/c sh/s n/l -ng/-n)."""
    for a, b in (("zh", "z"), ("ch", "c"), ("sh", "s")):
        if s.startswith(a):
            s = b + s[2:]
            break
    if s.startswith("n") and not s.startswith("ng"):
        s = "l" + s[1:]
    if s.endswith("ng"):
        s = s[:-1]
    return s


def draft_sections(tokens: list, env: dict, dur: float, texts: dict, win_s: float = 12.0,
                   step_s: float = 3.0, switch: float = 10.0, none_bonus: float = 0.05,
                   unmatched_cost: float = 0.1, unmatched_free: int = 6) -> list[dict]:
    """A first guess of the sections: transcript syllable trigrams voted against the corpus.

    Trigram hits are weighted by 1 / (number of texts with that trigram), so phrases every text shares
    (南無, 觀世音菩薩) count little. A Viterbi pass over 12 s windows picks a text or "none" per window.
    A text loses only to evidence: syllables the ASR heard that match nothing (talk: more than
    `unmatched_free` per window) cost it, while windows where the ASR hears little (slow singing,
    pauses) keep the current state, and changing state costs `switch`. Inside a run, a jump back of the position (a mantra chanted again) starts a
    new section. Section edges are put at the first and last matching syllable. The rest is
    "unknown", with a hint from the loudness and how much the ASR heard.
    """
    from itertools import product

    from sutra_companion.phonetics import char_readings, hyp_syllables, is_cjk

    idx: dict[tuple, dict[str, list[int]]] = {}
    flat_seg: dict[str, list[int]] = {}
    for tid, t in texts.items():
        rd, segs = [], []
        for si, s in enumerate(t.segments):
            for _ in range(max(1, s.repeat)):
                r = char_readings(s.zh, t.readings)
                rd += [{_fz(x) for x in rs} for _, rs in r]
                segs += [si] * len(r)
        flat_seg[tid] = segs
        for p in range(len(rd) - 2):
            for key in product(*rd[p:p + 3]):
                idx.setdefault(key, {}).setdefault(tid, []).append(p)
    weight = {k: 1.0 / len(v) for k, v in idx.items()}
    syl_t: list[tuple[float, str]] = []
    for t, tok in tokens:
        cs = [c for c in tok if is_cjk(c)]
        for c, sy in zip(cs, hyp_syllables("".join(cs))):
            syl_t.append((t, _fz(sy)))
    ts = np.array([t for t, _ in syl_t])
    sy = [s for _, s in syl_t]
    tids = list(texts)
    tix = {t: i for i, t in enumerate(tids)}
    nw = max(1, int(np.ceil(dur / step_s)))
    em = np.zeros((nw, len(tids) + 1))
    em[:, -1] = none_bonus
    # per window and text: (estimated flat position, first hit time, last hit time)
    est: list[dict[str, tuple[float, float, float]]] = [dict() for _ in range(nw)]
    n_syl = np.zeros(nw, int)
    for w in range(nw):
        a, b = np.searchsorted(ts, [w * step_s, w * step_s + win_s])
        n_syl[w] = b - a
        score: dict[str, float] = {}
        covered: dict[str, set] = {}
        hits: dict[str, list[tuple[float, list[int]]]] = {}
        seen: dict[str, set] = {}
        for p in range(a, b - 2):
            key = tuple(sy[p:p + 3])
            for tid, poss in idx.get(key, {}).items():
                covered.setdefault(tid, set()).update((p, p + 1, p + 2))
                hits.setdefault(tid, []).append((ts[p], poss))
                if key not in seen.setdefault(tid, set()):
                    seen[tid].add(key)
                    score[tid] = score.get(tid, 0.0) + weight[key]
        for tid, sc in score.items():
            em[w, tix[tid]] = min(sc, 8.0)
        for tid in tids:
            em[w, tix[tid]] -= unmatched_cost * max(0, n_syl[w] - len(covered.get(tid, ())) - unmatched_free)
        for tid, hs in hits.items():
            allp = np.array([p for _, ps in hs for p in ps])
            hist = np.bincount(allp // 15)
            c = int(np.argmax(hist))
            near = allp[(allp >= c * 15 - 15) & (allp < c * 15 + 30)]
            est[w][tid] = (float(np.median(near)), float(hs[0][0]), float(hs[-1][0]))
    S = len(tids) + 1
    dp = em[0].copy()
    bp = np.zeros((nw, S), int)
    for w in range(1, nw):
        best = int(np.argmax(dp))
        move = dp[best] - switch
        bp[w] = np.where(dp >= move, np.arange(S), best)
        dp = np.maximum(dp, move) + em[w]
    st = np.zeros(nw, int)
    st[-1] = int(np.argmax(dp))
    for w in range(nw - 1, 0, -1):
        st[w - 1] = bp[w, st[w]]
    # runs of one text -> sections (split where the position jumps back)
    texts_secs: list[dict] = []
    w = 0
    while w < nw:
        e = w
        while e + 1 < nw and st[e + 1] == st[w]:
            e += 1
        if st[w] < len(tids):
            tid = tids[st[w]]
            n_flat = len(flat_seg[tid])
            thr = max(20, n_flat // 3)
            ws = [q for q in range(w, e + 1) if tid in est[q]]
            groups: list[list[int]] = []
            cur: list[int] = []
            top = None
            for k, q in enumerate(ws):
                pos = est[q][tid][0]
                back = top is not None and pos < top - thr
                if back and k + 1 < len(ws) and est[ws[k + 1]][tid][0] >= top - thr:
                    back = False                                  # one stray window
                if back and cur:
                    groups.append(cur)
                    cur, top = [], None
                cur.append(q)
                top = pos if top is None else max(top, pos)
            if cur:
                groups.append(cur)
            for g in groups:
                if len(g) < 2:
                    continue
                poss = sorted(est[q][tid][0] for q in g)
                lo, hi = poss[len(poss) // 10], poss[-1 - len(poss) // 10]
                seg_lo = 0 if lo < 12 else flat_seg[tid][int(lo)]
                seg_hi = len(texts[tid].segments) - 1 if hi > n_flat - 15 else flat_seg[tid][min(int(hi) + 8, n_flat - 1)]
                texts_secs.append({"t_start": max(0.0, min(est[q][tid][1] for q in g) - 1.0),
                                   "t_end": min(dur, max(est[q][tid][2] for q in g) + 1.5),
                                   "kind": "text", "text_id": tid, "seg_from": int(seg_lo),
                                   "seg_to": int(max(seg_lo, seg_hi)), "verified": False,
                                   "draft": f"auto: {len(g)} windows matched"})
        w = e + 1
    # consecutive text sections meet halfway if close; otherwise "unknown" in between
    out: list[dict] = []
    t_prev = 0.0
    for s in texts_secs:
        if out and out[-1]["kind"] == "text" and s["t_start"] - out[-1]["t_end"] < 6.0:
            mid = (s["t_start"] + out[-1]["t_end"]) / 2
            out[-1]["t_end"] = s["t_start"] = mid
        elif s["t_start"] > t_prev:
            out.append({"t_start": t_prev, "t_end": s["t_start"], "kind": "unknown", "verified": False})
        s["t_start"] = max(s["t_start"], out[-1]["t_end"] if out else 0.0)
        if s["t_end"] - s["t_start"] < 1.0:
            continue
        out.append(s)
        t_prev = s["t_end"]
    if t_prev < dur:
        out.append({"t_start": t_prev, "t_end": dur, "kind": "unknown", "verified": False})
    for s in out:
        s["t_start"], s["t_end"] = round(s["t_start"], 2), round(s["t_end"], 2)
    out = [s for s in out if s["t_end"] > s["t_start"]]
    for a, b in zip(out, out[1:]):
        b["t_start"] = a["t_end"]
    out[0]["t_start"], out[-1]["t_end"] = 0.0, round(dur, 2)
    db = np.array(env["db"])
    for s in out:
        if s["kind"] != "unknown":
            continue
        a, b = int(s["t_start"] / env["dt"]), int(s["t_end"] / env["dt"])
        loud = float(np.percentile(db[a:b], 80)) if b > a else -90
        n = int(np.sum((ts >= s["t_start"]) & (ts < s["t_end"])))
        cpm = 60 * n / max(1e-6, s["t_end"] - s["t_start"])
        s["draft"] = (f"auto: no corpus match; ASR hears {cpm:.0f} chars/min, loudness {loud:.0f} dB"
                      + (" (quiet)" if loud < -45 else " (slow singing or instruments?)" if cpm < 30
                         else " (talk, or a text not in the corpus?)"))
    for i, s in enumerate(out):
        s["id"] = f"s{i:03d}"
    return out


# ---------------------------------------------------------------------------------------- forced alignment
def align_lines(post: Post, text, seg_from: int, seg_to: int, t0: float, t1: float) -> dict:
    """CTC forced alignment of lines seg_from..seg_to (with their repetitions) to [t0, t1) of the
    offline syllable posteriors. A character may be read any way char_readings allows (阿 a/o, ...).
    Returns {"lines": [{seg, rep, t_start, t_end, conf, flag}], "conf": median char confidence,
    "low": lines flagged}. `flag` = worth a listen: squeezed (< 0.15 s per char) or confidence < 0.05."""
    from sutra_companion.phonetics import char_readings

    seq = line_seq(text, seg_from, seg_to)
    col = {n: i for i, n in enumerate(post.names)}
    cols: list[list[int]] = []
    owner: list[int] = []                     # line number of every reference char
    for li, (si, _r) in enumerate(seq):
        for _c, rs in char_readings(text.segments[si].zh, text.readings):
            c = [col[r] for r in rs if r in col]
            cols.append(c or [0])
            owner.append(li)
    L = len(cols)
    f0, f1 = int(round(t0 / post.dt)), int(round(t1 / post.dt))
    T = f1 - f0
    if L == 0 or T < L:
        raise ValueError(f"{L} characters do not fit in {T * post.dt:.1f} s")
    if T * (2 * L + 1) > 4e8:
        raise ValueError("section too long to align in one piece: split it")
    M = np.zeros((len(post.names), L), np.float32)
    for j, c in enumerate(cols):
        M[c, j] = 1.0
    eps = 1e-5
    ps = post.ps[f0:f1].astype(np.float32)
    E = np.log(ps @ M + eps)                                    # (T, L)
    EB = np.log(post.pb[f0:f1].astype(np.float32) + eps)        # (T,)
    S = 2 * L + 1
    NEG = -1e30
    # skipping the blank between two chars is not allowed when they can be the same syllable
    same = np.array([bool(set(cols[j]) & set(cols[j - 1])) for j in range(1, L)])
    skip_ok = np.zeros(S, bool)
    skip_ok[3::2] = ~same
    dp = np.full(S, NEG)
    dp[0] = EB[0]
    dp[1] = E[0, 0]
    bp = np.zeros((T, S), np.int8)
    em = np.empty(S)
    for t in range(1, T):
        c1 = np.concatenate([[NEG], dp[:-1]])
        c2 = np.where(skip_ok, np.concatenate([[NEG, NEG], dp[:-2]]), NEG)
        stack = np.stack([dp, c1, c2])
        b = np.argmax(stack, axis=0)
        bp[t] = b
        em[0::2] = EB[t]
        em[1::2] = E[t]
        dp = stack[b, np.arange(S)] + em
    s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    first = np.full(L, -1)
    last = np.full(L, -1)
    for t in range(T - 1, -1, -1):
        if s % 2 == 1:
            k = s // 2
            if last[k] < 0:
                last[k] = t
            first[k] = t
        s -= int(bp[t, s])
    conf = np.array([float(np.exp(E[first[j]:last[j] + 1, j].max())) if first[j] >= 0 else 0.0
                     for j in range(L)])
    owner_a = np.array(owner)
    lines = []
    for li, (si, r) in enumerate(seq):
        js = np.flatnonzero(owner_a == li)
        js = js[first[js] >= 0]
        if not len(js):
            continue
        ln = {"seg": si, "rep": r, "t_start": round(float(t0 + first[js[0]] * post.dt), 2),
              "t_end": round(float(t0 + (last[js[-1]] + 1) * post.dt), 2),
              "conf": round(float(np.median(conf[js])), 2), "src": "align"}
        # worth a listen: squeezed (the text is not really there) or hardly heard at all
        if ln["conf"] < 0.05 or ln["t_end"] - ln["t_start"] < 0.15 * len(js):
            ln["flag"] = True
        lines.append(ln)
    return {"lines": lines, "conf": round(float(np.median(conf)), 2),
            "low": sum(bool(ln.get("flag")) for ln in lines), "chars": L}


# ---------------------------------------------------------------------------------------- scoring
def _timeline_replay(sd: Path, index, end: float, step: float = 0.25):
    from sutra_companion.tracker import Follower
    from tools.eval_tracker import load_events

    events = load_events(sd / "asr.jsonl")
    fol = Follower(index)
    out, ei = [], 0
    for now in np.arange(0.0, end, step):
        while ei < len(events) and events[ei][0] <= now:
            if events[ei][1].is_final:
                fol.on_final(events[ei][1])
            ei += 1
        v = fol.view(now)
        out.append((v.text_id, v.segment_index) if v and not v.lost else None)
    return out


def _timeline_live(sd: Path, end: float, step: float = 0.25):
    rows = [json.loads(ln) for ln in (sd / "display.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    out, ri, cur = [], 0, None
    for now in np.arange(0.0, end, step):
        while ri < len(rows) and rows[ri]["t"] <= now:
            r = rows[ri]
            cur = (r["text_id"], r["segment_index"]) if r.get("text_id") and not r.get("lost") \
                and r.get("status") not in ("lost", "listening") else None
            ri += 1
        out.append(cur)
    return out


def score(sd: Path, annot: dict, source: str = "replay", program: str | None = None,
          verified_only: bool = False, t_range: tuple[float, float] | None = None, step: float = 0.25) -> dict:
    from sutra_companion.corpus import RefIndex, load_program

    texts = load_texts()
    if program:
        prog = load_program(program)
        index = RefIndex([texts[t] for t in prog["texts"] if t in texts], sequential=True)
    else:
        index = RefIndex(list(texts.values()))
    end = annot["duration"]
    tl = _timeline_live(sd, end, step) if source == "live" else _timeline_replay(sd, index, end, step)
    secs = [s for s in annot["sections"] if not verified_only or s.get("verified")]
    if t_range:
        secs = [s for s in secs if s["t_start"] >= t_range[0] and s["t_end"] <= t_range[1]]
    rows = []
    tot = {"text_n": 0, "text_ok": 0, "line_n": 0, "line_ok": 0, "neg_n": {}, "neg_shown": {},
           "sung_n": 0, "sung_ok": 0, "lock": [], "never": 0, "wrong": 0}
    for s in secs:
        i0, i1 = int(np.ceil(s["t_start"] / step)), int(s["t_end"] / step)
        if i1 <= i0 or s["kind"] == "unknown":
            continue
        shown = tl[i0:i1]
        r = {"t_start": s["t_start"], "t_end": s["t_end"], "kind": s["kind"], "text_id": s.get("text_id"),
             "sung": bool(s.get("sung")), "verified": bool(s.get("verified"))}
        if s["kind"] in NEGATIVE:
            n_sh = sum(k is not None for k in shown)
            r["false_disp"] = n_sh / len(shown)
            tot["neg_n"][s["kind"]] = tot["neg_n"].get(s["kind"], 0) + len(shown)
            tot["neg_shown"][s["kind"]] = tot["neg_shown"].get(s["kind"], 0) + n_sh
            r["wrong"] = sum(1 for a, b in zip([None] + shown[:-1], shown) if b is not None and b != a)
        elif s["kind"] == "text":
            tid = s["text_id"]
            ok_text = [k is not None and k[0] == tid for k in shown]
            r["text_acc"] = sum(ok_text) / len(shown)
            hit = next((j for j, o in enumerate(ok_text) if o), None)
            r["lock_on"] = None if hit is None else hit * step
            if s.get("sung"):
                tot["sung_n"] += len(shown)
                tot["sung_ok"] += sum(ok_text)
            else:
                tot["text_n"] += len(shown)
                tot["text_ok"] += sum(ok_text)
                if hit is None:
                    tot["never"] += 1
                else:
                    tot["lock"].append(hit * step)
            lines = sorted(s.get("lines") or [], key=lambda x: x["t_start"])
            wrong = 0
            if lines:
                starts = np.array([ln["t_start"] for ln in lines])
                ok_line = 0
                for j, k in enumerate(shown):
                    t = (i0 + j) * step
                    cur = {(tid, ln["seg"]) for ln in lines if ln["t_start"] <= t < ln["t_end"]}
                    if not cur:
                        p = int(np.searchsorted(starts, t, side="right")) - 1
                        if p >= 0:
                            cur.add((tid, lines[p]["seg"]))
                        if p + 1 < len(lines):
                            cur.add((tid, lines[p + 1]["seg"]))
                    ok_line += k in cur
                r["line_acc"] = ok_line / len(shown)
                if not s.get("sung"):
                    tot["line_n"] += len(shown)
                    tot["line_ok"] += ok_line
                for j in range(1, len(shown)):
                    k = shown[j]
                    if k is None or k == shown[j - 1]:
                        continue
                    t = (i0 + j) * step
                    p = max(0, int(np.searchsorted(starts, t, side="right")) - 1)
                    near = {lines[q]["seg"] for q in range(max(0, p - 1), min(len(lines), p + 2))}
                    wrong += k[0] != tid or k[1] not in near
            else:
                for j in range(1, len(shown)):
                    k = shown[j]
                    if k is not None and k != shown[j - 1] and k[0] != tid:
                        wrong += 1
            r["wrong"] = wrong
        tot["wrong"] += r.get("wrong", 0)
        rows.append(r)
    neg_n = sum(tot["neg_n"].values())
    summary = {
        "source": source, "program": program,
        "text_acc": tot["text_ok"] / tot["text_n"] if tot["text_n"] else None,
        "line_acc": tot["line_ok"] / tot["line_n"] if tot["line_n"] else None,
        "sung_text_acc": tot["sung_ok"] / tot["sung_n"] if tot["sung_n"] else None,
        "lock_on_med": float(np.median(tot["lock"])) if tot["lock"] else None,
        "never_locked": tot["never"],
        "false_disp": sum(tot["neg_shown"].values()) / neg_n if neg_n else None,
        "false_disp_by": {k: tot["neg_shown"][k] / tot["neg_n"][k] for k in tot["neg_n"]},
        "wrong": tot["wrong"],
        "minutes": {"text": tot["text_n"] * step / 60, "text_with_lines": tot["line_n"] * step / 60,
                    "sung": tot["sung_n"] * step / 60, "negative": neg_n * step / 60},
    }
    return {"summary": summary, "sections": rows}


# ---------------------------------------------------------------------------------------- CLI
def _fmt_t(t: float) -> str:
    return f"{int(t // 3600)}:{int(t % 3600 // 60):02d}:{t % 60:04.1f}"


def cmd_prep(a) -> None:
    os.nice(10)
    prep(session_dir(a.session), threads=a.threads, force=a.force, redraft=a.redraft)
    print(f"  Next: PYTHONPATH=. python tools/gt_annotate.py serve {session_dir(a.session).name}")


def cmd_status(a) -> None:
    sd = session_dir(a.session)
    an = load_annot(sd)
    by: dict[str, list] = {}
    for s in an["sections"]:
        by.setdefault(s["kind"], []).append(s)
    print(f"  {sd.name}  ({an['duration'] / 60:.1f} min, saved {an.get('updated', '?')})")
    for k in KINDS:
        ss = by.get(k, [])
        if not ss:
            continue
        mins = sum(s["t_end"] - s["t_start"] for s in ss) / 60
        ver = sum(bool(s.get("verified")) for s in ss)
        extra = ""
        if k == "text":
            extra = f", {sum(bool(s.get('lines')) for s in ss)} with line times"
        print(f"  {k:<11} {len(ss):4d} sections {mins:6.1f} min, {ver} verified{extra}")


def cmd_score(a) -> None:
    sd = session_dir(a.session)
    an = load_annot(sd)
    rng = None
    if a.range:
        lo, hi = a.range.split("-")
        rng = (float(lo or 0) * 60, float(hi) * 60 if hi else 1e9)
    res = score(sd, an, a.source, a.program, a.verified_only, rng)
    sm = res["summary"]
    f = lambda v, p=True: "-" if v is None else (f"{v * 100:.1f}%" if p else f"{v:.1f}")  # noqa: E731
    print(f"  {sd.name}: {'live display' if a.source == 'live' else 'replay of asr.jsonl'}"
          f"{', program ' + a.program if a.program else ', whole corpus'}"
          f"{', verified sections only' if a.verified_only else ''}")
    mn = sm["minutes"]
    print(f"  text acc {f(sm['text_acc'])} ({mn['text']:.1f} min)   line acc {f(sm['line_acc'])} "
          f"({mn['text_with_lines']:.1f} min with line times)   sung text acc {f(sm['sung_text_acc'])} "
          f"({mn['sung']:.1f} min)")
    print(f"  lock-on median {f(sm['lock_on_med'], False)} s, never locked {sm['never_locked']}   "
          f"false display {f(sm['false_disp'])} ({mn['negative']:.1f} min: "
          + ", ".join(f"{k} {v * 100:.0f}%" for k, v in sm["false_disp_by"].items()) + f")   wrong {sm['wrong']}")
    if a.sections:
        texts = load_texts()
        print()
        for r in res["sections"]:
            what = r["kind"]
            if r["kind"] == "text":
                t = texts.get(r["text_id"])
                what = (t.title.get("zh", r["text_id"]) if t else r["text_id"]) + (" (sung)" if r["sung"] else "")
                vals = (f"text {r['text_acc'] * 100:5.1f}%  line "
                        + (f"{r['line_acc'] * 100:5.1f}%" if "line_acc" in r else "   - ")
                        + f"  lock-on {'never' if r['lock_on'] is None else '%.1f s' % r['lock_on']}")
            else:
                vals = f"false display {r['false_disp'] * 100:5.1f}%"
            print(f"  {_fmt_t(r['t_start'])} {(r['t_end'] - r['t_start']) / 60:5.1f} min  "
                  f"{'✓' if r['verified'] else ' '} {what[:22]:<22}  {vals}  wrong {r['wrong']}")
    if a.json:
        Path(a.json).write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float), encoding="utf-8")


def cmd_serve(a) -> None:
    from tools import gt_server
    sd = session_dir(a.session)
    if not (sd / "annot.json").exists():
        raise SystemExit(f"run first: PYTHONPATH=. python tools/gt_annotate.py prep {sd.name}")
    gt_server.serve(sd, a.host, a.port, a.open)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("prep", help="offline transcript, posteriors, loudness and a draft annotation")
    s.add_argument("session", nargs="?")
    s.add_argument("--threads", type=int, default=4)
    s.add_argument("--force", action="store_true", help="recompute post.npz/transcript/env (annot.json is kept)")
    s.add_argument("--redraft", action="store_true",
                   help="replace annot.json with a new draft (refused once it holds your work)")
    s.set_defaults(fn=cmd_prep)
    s = sub.add_parser("serve", help="the annotation page")
    s.add_argument("session", nargs="?")
    s.add_argument("--host", default="127.0.0.1",
                   help="127.0.0.1 (default, this computer only) or 0.0.0.0 for the LAN (needs the printed key)")
    s.add_argument("--port", type=int, default=8010)
    s.add_argument("--open", action="store_true", help="open the page in the browser")
    s.set_defaults(fn=cmd_serve)
    s = sub.add_parser("status", help="annotation progress")
    s.add_argument("session", nargs="?")
    s.set_defaults(fn=cmd_status)
    s = sub.add_parser("score", help="score the follower against the annotation")
    s.add_argument("session", nargs="?")
    s.add_argument("--source", default="replay", choices=["replay", "live"])
    s.add_argument("--program", default=None, help="replay as a service program instead of the whole corpus")
    s.add_argument("--verified-only", action="store_true")
    s.add_argument("--range", default=None, help="only sections inside minutes A-B, e.g. 0-70 or 70-")
    s.add_argument("--sections", action="store_true", help="one line per section")
    s.add_argument("--json", default=None)
    s.set_defaults(fn=cmd_score)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
