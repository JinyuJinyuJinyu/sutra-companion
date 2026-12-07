"""Chunked SenseVoice CTC log-probs for long recordings, plus a rough timestamped greedy transcript.

tools/asr_align.py encodes a whole file in one pass, which does not fit memory for 20-60 min tracks.
Here the file is encoded in 30 s chunks with 3 s of context on each side (context frames dropped).
align_long.py imports long_logprobs(); this script only writes the greedy transcript, used to find
where each text starts and ends and how often repeated lines are actually chanted.

    PYTHONPATH=. python tools/testset_fgs/ctc_long.py data/audio/orig/fgs/fgs-zwk_amitabha.m4a [...]
    -> data/asr_out/ctc/<stem>.txt (greedy transcript, one line per 10 s; data/asr_out is git-ignored)
"""
from __future__ import annotations

import argparse
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "tools"))
from asr_align import FRAME_S, ctc_logprobs  # noqa: E402
from sutra_companion.asr.sources import load_audio  # noqa: E402

SR = 16000
HOP = int(round(FRAME_S * SR))  # 960 samples per output frame
CHUNK_F, CTX_F = 500, 50  # 30 s kept per chunk, 3 s context each side
CACHE = os.path.join(ROOT, "data", "asr_out", "ctc")


def load_model(device: str):
    from funasr import AutoModel

    return AutoModel(model="iic/SenseVoiceSmall", device=device, disable_update=True, disable_pbar=True,
                     log_level="ERROR")


def long_logprobs(model, x: np.ndarray, device: str, cols: np.ndarray | None = None,
                  with_argmax: bool = False):
    """(T, V) log-probs, or (T, len(cols)) if cols (token ids) is given: a 45 min file x full vocab is ~4 GB.
    with_argmax: also return the full-vocabulary argmax token per frame (for a greedy transcript)."""
    n_frames = int(np.ceil(len(x) / HOP))
    out, amax = [], []
    for f0 in range(0, n_frames, CHUNK_F):
        f1 = min(f0 + CHUNK_F, n_frames)
        a = max(0, f0 - CTX_F)
        b = min(n_frames, f1 + CTX_F)
        lp = ctc_logprobs(model, x[a * HOP:b * HOP], device)
        keep = lp[f0 - a:f0 - a + (f1 - f0)]
        if len(keep) < f1 - f0:  # last chunk may come out a frame short: pad with blank-only frames
            pad = np.full((f1 - f0 - len(keep), lp.shape[1]), -30.0, np.float32)
            pad[:, 0] = 0.0
            keep = np.concatenate([keep, pad])
        amax.append(keep.argmax(1))
        if cols is not None:
            keep = keep[:, cols]
        out.append(keep)
    lp = np.concatenate(out)
    return (lp, np.concatenate(amax)) if with_argmax else lp


def collapse(tok, ids: np.ndarray) -> str:
    """CTC greedy decode of per-frame token ids."""
    out, prev = [], 0
    for t in ids:
        if t != 0 and t != prev:
            out.append(int(t))
        prev = t
    return tok.decode(out) if out else ""


def greedy(tok, lp: np.ndarray, t0: float = 0.0, step_s: float = 10.0) -> list[str]:
    ids = lp.argmax(1)
    lines, cur, prev, line_t = [], [], 0, t0
    for i, t in enumerate(ids):
        ts = t0 + i * FRAME_S
        if ts - line_t >= step_s:
            lines.append(f"{line_t:7.1f} {tok.decode(cur) if cur else ''}")
            cur, line_t = [], line_t + step_s
        if t != 0 and t != prev:
            cur.append(int(t))
        prev = t
    lines.append(f"{line_t:7.1f} {tok.decode(cur) if cur else ''}")
    return lines


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("audio", nargs="+")
    ap.add_argument("--device", default="cuda:0")
    a = ap.parse_args()
    os.makedirs(CACHE, exist_ok=True)
    model = load_model(a.device)
    tok = model.kwargs["tokenizer"]
    for path in a.audio:
        stem = os.path.basename(path).rsplit(".", 1)[0]
        lp = long_logprobs(model, load_audio(path), a.device)
        with open(os.path.join(CACHE, f"{stem}.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(greedy(tok, lp)) + "\n")
        print(f"{stem}: {lp.shape[0]} frames ({lp.shape[0] * FRAME_S:.1f} s)", flush=True)


if __name__ == "__main__":
    main()
