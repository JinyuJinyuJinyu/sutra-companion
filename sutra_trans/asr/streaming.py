"""Generic streaming wrappers that turn recognisers into AsrEngines.

* VadSegmentEngine wraps an *offline* recogniser (SenseVoice, Whisper, ...). Silero VAD opens and
  closes speech segments. A segment is decoded when the VAD sees `min_silence_s` of silence, or
  forcibly once it reaches `max_seg_s` (chanting often has no pauses), cutting at the quietest
  frame of the last `cut_search_s`. Optional partials re-decode the open segment every
  `partial_every_s`.
* VadGatedStreamingEngine wraps an *online* recogniser (streaming paraformer / zipformer). Audio is
  fed only while VAD says speech. New tokens are committed as finals as soon as the model emits them,
  and the model is flushed and reset at each VAD segment end.

Anti-hallucination: nothing is decoded outside VAD speech; segments with < min_speech_s of
speech are dropped; tokens timed where VAD was quiet are dropped (token_vad_filter); decoders
may also reject outputs themselves (e.g. whisper blacklist / no-speech checks).
"""
from __future__ import annotations

import re
from collections import deque
from dataclasses import dataclass, field
from typing import Any, Iterator, Protocol

import numpy as np

from .base import SAMPLE_RATE, AsrEvent
from .vad import FRAME, FRAME_S, EnergyGate, SileroVad

Tok = tuple[str, float]
_CJK = re.compile(r"[㐀-䶿一-鿿豈-﫿\U00020000-\U0002ffff]")


def is_cjk(c: str) -> bool:
    return bool(_CJK.fullmatch(c))


def cjk_tokens(tokens: list[tuple[str, float | None]]) -> list[tuple[str, float | None]]:
    """Split multi-char tokens into chars and keep only CJK ideographs (the tracker ignores the rest)."""
    out = []
    for tok, t in tokens:
        for c in tok:
            if is_cjk(c):
                out.append((c, t))
    return out


@dataclass
class Decoded:
    tokens: list[tuple[str, float | None]]   # (char, seconds from start of the decoded audio; None if unknown)
    info: dict[str, Any] = field(default_factory=dict)


class OfflineDecoder(Protocol):
    def decode(self, x: np.ndarray) -> Decoded: ...


class OnlineDecoder(Protocol):
    def reset(self) -> None: ...
    def accept(self, x: np.ndarray) -> tuple[list[tuple[str, float | None]], str]:
        """Feed audio; return (newly committed tokens with time from stream start or None, partial text)."""
    def finish(self) -> list[tuple[str, float | None]]: ...


def _spread(toks: list[tuple[str, float | None]], t0: float, t1: float) -> list[Tok]:
    """Fill missing token times by spreading the tokens uniformly over [t0, t1]."""
    if not toks:
        return []
    if all(t is not None for _, t in toks):
        return [(c, float(t)) for c, t in toks]  # type: ignore[arg-type]
    n = len(toks)
    step = (t1 - t0) / n
    return [(c, t0 + step * (i + 0.5)) for i, (c, _) in enumerate(toks)]


class _VadFrames:
    """Re-blocks incoming chunks into 32 ms frames with a gate score each (1.0 when gate="none").

    gate: "abs" (default: only near-silence below -50 dBFS is gated; works for group/melodic chanting),
    "energy" (relative to an adaptive noise floor; solo chanting in a quiet room), "silero" (speech VAD:
    misses melodic and group chanting), combinations like "silero|energy" (max of the scores), or "none".
    """

    def __init__(self, gate: str):
        self.gates = []
        for g in gate.split("|"):
            if g == "silero":
                self.gates.append(SileroVad())
            elif g == "energy":
                self.gates.append(EnergyGate(adaptive=True))
            elif g == "abs":
                self.gates.append(EnergyGate(adaptive=False))
            elif g != "none":
                raise ValueError(f"unknown gate {g!r}")
        self.rest = np.zeros(0, np.float32)

    def __call__(self, chunk: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        x = np.concatenate([self.rest, np.asarray(chunk, np.float32).ravel()])
        n = len(x) // FRAME
        frames = x[:n * FRAME].reshape(n, FRAME)
        self.rest = x[n * FRAME:]
        if not self.gates:
            return frames, np.ones(n, np.float32)
        probs = np.max([g.probs(frames.ravel()) for g in self.gates], axis=0)
        return frames, probs


FILLERS = set("我啊嗯哦呃嘛吧呢哈呀嘿哎唉喔噢呵嗨")


def only_fillers(toks: list[Tok]) -> bool:
    """SenseVoice's typical output on a drum hit or bell is a lone '我'/'啊'. Drop such events."""
    return bool(toks) and all(ch in FILLERS for ch, _ in toks)


@dataclass
class SegmenterConfig:
    gate: str = "abs"             # "abs" | "energy" | "silero" | "silero|energy" | "none" (see _VadFrames)
    on_thr: float = 0.5           # gate score to open a segment / count a frame as active
    off_thr: float = 0.35         # gate score below which a frame counts as silence
    min_silence_s: float = 0.35   # silence that closes a segment
    pre_roll_s: float = 0.25
    post_roll_s: float = 0.15
    max_seg_s: float = 3.0        # force a cut (and a final) at this segment length
    cut_search_s: float = 1.0     # look for the quietest frame in the last cut_search_s before max_seg_s
    min_speech_s: float = 0.25    # drop segments with less active audio than this
    token_vad_filter: bool = True  # drop tokens timed where the gate stayed < off_thr (±0.25 s)
    filler_filter: bool = True    # drop events made only of filler chars (FILLERS)
    partial_every_s: float | None = None  # re-decode the open segment this often (partials / agree-commit)
    commit: str = "segment"       # "segment": finals only at segment end/cut; "agree": also commit chars
    #                               that two consecutive partial decodes agree on and that are older than
    #                               commit_lag_s (lower latency, needs partial_every_s)
    commit_lag_s: float = 0.6
    agree_tol_s: float = 0.2      # max time difference for two decodes to "agree" on a char
    left_context_s: float = 0.0   # also decode this much audio before the segment (already committed;
    #                               its tokens are dropped): more context, no extra latency. Needs a
    #                               decoder with timestamps.
    frontend: str | None = None   # audio clean-up run on each segment before decoding, e.g. "demucs",
    #                               "hpss", "gtcrn", "demucs+gtcrn" (see frontend.py)


class VadSegmentEngine:
    """Pseudo-streaming AsrEngine around an offline decoder (see module docstring)."""

    def __init__(self, decoder: OfflineDecoder, cfg: SegmenterConfig | None = None, name: str = "offline"):
        self.decoder = decoder
        self.cfg = cfg or SegmenterConfig()
        self.name = name
        self.frontend = None
        if self.cfg.frontend:
            from .frontend import get_frontend

            self.frontend = get_frontend(self.cfg.frontend)

    # -- helpers ---------------------------------------------------------------------------------
    def _decode_tokens(self, frames: list[np.ndarray], probs: list[float], start_frame: int,
                       ctx: list[tuple[np.ndarray, float]] | None = None) -> list[Tok]:
        c = self.cfg
        if ctx:
            frames = [f for f, _ in ctx] + list(frames)
            probs = [q for _, q in ctx] + list(probs)
        seg_t0 = start_frame * FRAME_S
        start_frame -= len(ctx or [])
        x = np.concatenate(frames)
        t0 = start_frame * FRAME_S
        if self.frontend is not None:
            x = self.frontend(x)
        dec = self.decoder.decode(x)
        toks = cjk_tokens(dec.tokens)
        toks = [(ch, None if t is None else t0 + t) for ch, t in toks]
        toks = _spread(toks, t0, t0 + len(x) / SAMPLE_RATE)
        if c.gate != "none" and c.token_vad_filter and toks:
            p = np.asarray(probs)
            w = int(round(0.25 / FRAME_S))
            keep = []
            for ch, t in toks:
                i = int((t - t0) / FRAME_S)
                lo, hi = max(0, i - w), min(len(p), i + w + 1)
                if hi > lo and p[lo:hi].max() >= c.off_thr:
                    keep.append((ch, t))
            toks = keep
        if ctx:
            toks = [tk for tk in toks if tk[1] >= seg_t0 - 0.1]
        if c.filler_filter and only_fillers(toks):
            return []
        return toks

    def _cut_index(self, frames: list[np.ndarray]) -> int:
        c = self.cfg
        n = len(frames)
        k = max(1, int(round(c.cut_search_s / FRAME_S)))
        lo = max(1, n - k)
        e = np.array([float(np.mean(f * f)) for f in frames[lo - 1:n]])
        e = np.convolve(e, np.ones(3) / 3, mode="same")[1:]  # smooth, align with frames[lo:n]
        return lo + int(np.argmin(e))

    # -- AsrEngine -------------------------------------------------------------------------------
    def stream(self, audio: Iterator[np.ndarray]) -> Iterator[AsrEvent]:
        c = self.cfg
        vf = _VadFrames(c.gate)
        n_pre = max(1, int(round(c.pre_roll_s / FRAME_S)))
        n_post = int(round(c.post_roll_s / FRAME_S))
        n_sil = max(1, int(round(c.min_silence_s / FRAME_S)))
        n_max = max(2, int(round(c.max_seg_s / FRAME_S)))
        n_part = int(round(c.partial_every_s / FRAME_S)) if c.partial_every_s else 0
        agree = c.commit == "agree" and n_part > 0
        pre: deque[tuple[np.ndarray, float]] = deque(maxlen=n_pre)
        seg: list[np.ndarray] = []
        segp: list[float] = []
        seg_start = 0
        in_speech = False
        sil_run = 0
        fidx = 0                 # absolute index of the next frame
        last_part = 0
        committed_t = -1.0       # time of the last token emitted in a final
        prev: list[Tok] = []     # previous partial decode (for agree-commit)
        n_ctx = int(round(c.left_context_s / FRAME_S))
        hist: deque[tuple[int, np.ndarray, float]] = deque(maxlen=n_ctx + n_max + n_pre + 64)

        def context(start_frame: int) -> list[tuple[np.ndarray, float]] | None:
            if not n_ctx:
                return None
            return [(f, q) for i, f, q in hist if start_frame - n_ctx <= i < start_frame]

        last_ch = ""

        def fresh(toks: list[Tok]) -> list[Tok]:
            toks = [tk for tk in toks if tk[1] > committed_t + 0.05]
            # the same char re-decoded across a cut with jittered timing (chant rarely repeats a
            # syllable within 0.25 s)
            if toks and toks[0][0] == last_ch and toks[0][1] - committed_t < 0.25:
                toks = toks[1:]
            return toks

        def final(frames, probs, start_frame) -> Iterator[AsrEvent]:
            nonlocal committed_t, prev, last_ch
            prev = []
            if not frames:
                return
            if c.gate != "none" and sum(q >= c.on_thr for q in probs) * FRAME_S < c.min_speech_s:
                return
            toks = fresh(self._decode_tokens(frames, probs, start_frame, context(start_frame)))
            if toks:
                committed_t, last_ch = toks[-1][1], toks[-1][0]
                yield AsrEvent("".join(ch for ch, _ in toks), max(start_frame * FRAME_S, toks[0][1] - 0.3),
                               (start_frame + len(frames)) * FRAME_S, True, toks)

        for chunk in audio:
            frames, probs = vf(chunk)
            for fr, p in zip(frames, probs):
                p = float(p)
                if n_ctx:
                    hist.append((fidx, fr, p))
                if not in_speech:
                    pre.append((fr, p))
                    if p >= c.on_thr or c.gate == "none":
                        in_speech, sil_run = True, 0
                        seg = [f for f, _ in pre]
                        segp = [q for _, q in pre]
                        seg_start = fidx - len(pre) + 1
                        pre.clear()
                        last_part = fidx
                else:
                    seg.append(fr)
                    segp.append(p)
                    sil_run = sil_run + 1 if (c.gate != "none" and p < c.off_thr) else 0
                    if sil_run >= n_sil:
                        keep = len(seg) - sil_run + n_post
                        yield from final(seg[:keep], segp[:keep], seg_start)
                        in_speech = False
                        pre.extend(zip(seg[-n_pre:], segp[-n_pre:]))
                        seg, segp = [], []
                    elif len(seg) >= n_max:
                        cut = self._cut_index(seg)
                        yield from final(seg[:cut], segp[:cut], seg_start)
                        seg, segp = seg[cut:], segp[cut:]
                        seg_start += cut
                        last_part = fidx
                fidx += 1
            if n_part and in_speech and fidx - last_part >= n_part and len(seg) * FRAME_S >= 0.5:
                last_part = fidx
                now = fidx * FRAME_S
                toks = fresh(self._decode_tokens(seg, segp, seg_start))
                if agree:
                    ok = []
                    for ch, t in toks:     # longest agreeing prefix older than commit_lag_s
                        if t > now - c.commit_lag_s or not any(
                                ch == pc and abs(t - pt) <= c.agree_tol_s for pc, pt in prev):
                            break
                        ok.append((ch, t))
                    prev = toks
                    if ok:
                        committed_t, last_ch = ok[-1][1], ok[-1][0]
                        yield AsrEvent("".join(ch for ch, _ in ok), max(seg_start * FRAME_S, ok[0][1] - 0.3),
                                       now, True, ok)
                        toks = toks[len(ok):]
                if toks:
                    yield AsrEvent("".join(ch for ch, _ in toks), toks[0][1], now, False, toks)
        if in_speech and seg:
            yield from final(seg, segp, seg_start)


class VadGatedStreamingEngine:
    """AsrEngine around an online decoder: feed only VAD speech, commit tokens as they appear."""

    def __init__(self, decoder: OnlineDecoder, cfg: SegmenterConfig | None = None, name: str = "online",
                 token_delay_s: float = 0.3):
        self.decoder = decoder
        self.cfg = cfg or SegmenterConfig(max_seg_s=1e9)
        self.name = name
        self.token_delay_s = token_delay_s   # assumed emission lag when the model gives no timestamps

    def stream(self, audio: Iterator[np.ndarray]) -> Iterator[AsrEvent]:
        c = self.cfg
        vf = _VadFrames(c.gate)
        n_pre = max(1, int(round(c.pre_roll_s / FRAME_S)))
        n_sil = max(1, int(round(c.min_silence_s / FRAME_S)))
        pre: deque[np.ndarray] = deque(maxlen=n_pre)
        in_speech = False
        sil_run = 0
        fidx = 0
        seg_start = 0       # abs frame where the current decoder stream started
        last_t = 0.0        # end time of the last committed token (for time spreading)
        dec = self.decoder

        def commit(toks, now_s: float) -> Iterator[AsrEvent]:
            nonlocal last_t
            toks = cjk_tokens(toks)
            if not toks:
                return
            t0s = seg_start * FRAME_S
            toks = [(ch, None if t is None else t0s + t) for ch, t in toks]
            lo = max(last_t, t0s)
            toks = _spread(toks, lo, max(lo + 0.05, now_s - self.token_delay_s))
            last_t = toks[-1][1]
            yield AsrEvent("".join(ch for ch, _ in toks), toks[0][1], now_s, True, toks)

        for chunk in audio:
            frames, probs = vf(chunk)
            feed: list[np.ndarray] = []
            for fr, p in zip(frames, probs):
                p = float(p)
                fidx += 1
                if not in_speech:
                    pre.append(fr)
                    if p >= c.on_thr or c.gate == "none":
                        in_speech, sil_run = True, 0
                        dec.reset()
                        seg_start = fidx - len(pre)
                        feed = list(pre)
                        pre.clear()
                else:
                    feed.append(fr)
                    sil_run = sil_run + 1 if (c.gate != "none" and p < c.off_thr) else 0
                    if sil_run >= n_sil:
                        # segment ended inside this chunk: feed what we have, then flush
                        toks, _ = dec.accept(np.concatenate(feed))
                        yield from commit(toks, fidx * FRAME_S)
                        yield from commit(dec.finish(), fidx * FRAME_S)
                        in_speech, feed = False, []
            if in_speech and feed:
                toks, partial = dec.accept(np.concatenate(feed))
                now = fidx * FRAME_S
                yield from commit(toks, now)
                if partial:
                    yield AsrEvent(partial, last_t, now, False, None)
        if in_speech:
            yield from commit(dec.finish(), fidx * FRAME_S)
