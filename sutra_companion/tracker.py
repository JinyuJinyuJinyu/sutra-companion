"""Online tracker: follows chanting through a known text with a left-to-right HMM.

Two states per reference position j:
  match  m(j): the last observed syllable was the reference syllable at flat position j
  paused q(j): position j is remembered, but recent observations are noise (talk, drums,
               ASR hallucination). Sticky, so a burst of noise neither moves nor destroys the position.
Per observed syllable o:
    src(j)   = (1-pause) * m(j) + resume * q(j)
    pred(j)  = sum_d a_d * src(j-d)            d=0..D  (d=0 repeat, 1 advance, >1 ASR deletions)
             + leak * start_prior(j)            (finished a text -> a text start)
             + jump * jump_prior(j)             (restart / skip / switch text, favours segment starts)
    m'(j) = pred(j) * P(o | R_j)
    q'(j) = (pause * m(j) + (1-resume) * q(j)) * P(o | background)
The forward algorithm uses sums, normalised each step. Mass in q = probability that we are not
hearing the text right now ("lost").
"""
from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from .corpus import RefIndex
from .phonetics import hyp_syllables


@dataclass
class TrackerParams:
    shift: tuple[float, ...] = (0.04, 0.80, 0.09, 0.04, 0.02, 0.01)  # a_0..a_5
    pause: float = 0.03        # match -> paused (noise / ASR insertion starts)
    resume: float = 0.30       # paused -> match
    jump: float = 2e-3         # global jump probability per syllable
    rep_exit: float = 0.25     # repeated line: leave before the written count is reached
    rep_loop: float = 0.4      # repeated line: chant more repetitions than written
    seg_start_boost: float = 20.0   # jump prior weight of segment starts vs other chars
    text_start_boost: float = 200.0
    beta: float = 6.0          # emission sharpness: P(o|r) ∝ exp(beta * sim)
    bg_sim: float = 0.45       # background emission = exp(beta * (bg_sim - 1))
    lost_mass: float = 0.6     # paused mass above this -> "lost"
    lost_quality: float = 0.25  # recent match quality below this -> "lost" (e.g. chanting of a
                                # text that is not in the corpus, conversation, instruments)
    quality_decay: float = 0.9
    # acoustic (frame-posterior) mode, per 60 ms frame; see Tracker._step_frame
    f_adv: float = 1.0         # weight of "a new syllable starts in this frame" (staying through
                               # blank frames costs nothing, as in CTC)
    f_respike: float = 0.1     # weight of a further spike on the syllable we are already at: in
                               # chanting ~85% of spikes are new syllables. Without this a path can
                               # linger and absorb the next lines' syllables (mantras repeat la/ye/mo)
    f_pause: float = 0.004
    f_resume: float = 0.06
    f_jump: float = 5e-4
    f_spike: float = 0.3       # frames with non-blank mass >= this update the match quality
    f_unheard: float = 0.01    # match -> unheard: chanting goes on under noise / ASR garbage
    f_resume_u: float = 0.06   # unheard -> match
    f_tempo: float = 3.5       # syllables/s at which the unheard position drifts forward
    f_lock_progress: float = 0.4   # frame mode: (re)lock on once progress reaches this ...
    f_lost_progress: float = 0.15  # ... and count as lost below this (hysteresis). Progress = share
                                   # of recent syllables that moved the best position forward.
                                   # Chanting a known text marches through it (0.5-1.0); other
                                   # chants / talk only match here and there (< 0.2)
    f_progress_decay: float = 0.9
    f_match: float = 0.4       # a forward move counts as progress only if the spike's expected
                               # similarity to the syllable it moved to is >= this


@dataclass
class Position:
    text_id: str
    segment_index: int
    repeat_index: int
    char_offset: int
    flat: int
    confidence: float
    quality: float           # running match quality (≈ phonetic similarity of recent syllables)
    text_mass: float         # posterior mass on the winning text
    t: float = 0.0
    lost: bool = False

    def to_dict(self) -> dict:
        return self.__dict__.copy()


@dataclass
class Tracker:
    index: RefIndex
    params: TrackerParams = field(default_factory=TrackerParams)

    def __post_init__(self) -> None:
        idx, p = self.index, self.params
        n = idx.N
        if n == 0:
            raise ValueError("empty reference index")
        jp = np.ones(n, dtype=np.float64)
        jp[idx.seg_start] *= p.seg_start_boost
        jp[idx.text_start] *= p.text_start_boost / p.seg_start_boost
        self.jump_prior = jp / jp.sum()
        sp = idx.text_start.astype(np.float64)
        self.start_prior = sp / sp.sum()
        # shift masks: may position j receive mass from j-d without crossing a text boundary?
        self.shift_ok = []
        for d in range(len(p.shift)):
            if d == 0:
                self.shift_ok.append(np.ones(n, dtype=bool))
                continue
            ok = np.zeros(n, dtype=bool)
            if d < n:
                ok[d:] = idx.text_idx[d:] == idx.text_idx[:-d]
                if idx.sequential:
                    ok[d:] = True
            self.shift_ok.append(ok)
        w = np.array(p.shift, dtype=np.float64)
        w[0] = 0.0
        self._adv_w = tuple(w / w.sum())                 # frame mode: where a new syllable lands
        self._drift_stuck = np.r_[~self.shift_ok[1][1:], True]   # unheard mass can't drift past here
        self._row_cache: dict[str, tuple[np.ndarray, np.ndarray]] = {}
        self.reset()

    # ------------------------------------------------------------------ core
    def reset(self) -> None:
        self.alpha = self.jump_prior.copy()   # unknown start: anywhere, favouring starts
        self.paused = np.zeros_like(self.alpha)
        self.unheard = np.zeros_like(self.alpha)   # frame mode only
        self.progress = 0.0                          # frame mode: EMA of "spike moved MAP forward"
        self._prev_j: int | None = None
        self.frame_mode = False
        self._locked = False
        self._entry: np.ndarray | None = None
        self.started = False
        self.quality = 0.0
        self.n_obs = 0
        self.last: Position | None = None

    def _propagate(self, a: np.ndarray, weights) -> np.ndarray:
        """Move mass forward: weights[d] of it advances d positions (d=0 stays). Repeated lines
        exit early / loop, mass leaving a text restarts at a text start, plus the operator entry."""
        p, idx = self.params, self.index
        n = idx.N
        pred = np.zeros(n)
        leak = 0.0
        # repeated lines: part of the mass at the end of a repetition leaves early (exit) or
        # loops for an extra repetition. It is moved out of the normal shifts, not added.
        a_shift = a
        if idx.rep_exit_src.size or idx.rep_loop_src.size:
            a_shift = a.copy()
            if idx.rep_exit_src.size:
                ex = p.rep_exit * a[idx.rep_exit_src]
                np.subtract.at(a_shift, idx.rep_exit_src, ex)   # a position may have several arcs
                inside = idx.rep_exit_dst >= 0
                np.add.at(pred, idx.rep_exit_dst[inside], ex[inside])
                leak += float(ex[~inside].sum())      # leaving the text: next text start
            if idx.rep_loop_src.size:
                lp = p.rep_loop * a[idx.rep_loop_src]
                np.subtract.at(a_shift, idx.rep_loop_src, lp)
                np.add.at(pred, idx.rep_loop_dst, lp)
        if self._entry is not None:                    # operator anchor: next syllable lands here
            pred += self._entry
            self._entry = None
        for d, w in enumerate(weights):
            if w == 0:
                continue
            if d == 0:
                pred += w * a_shift
                continue
            if d >= n:
                leak += w * a_shift.sum()
                continue
            moved = np.zeros(n)
            moved[d:] = a_shift[:-d]
            ok = self.shift_ok[d]
            # mass that would cross a text boundary (or run off the end) restarts at a text start
            leak += w * (moved[~ok].sum() + a_shift[n - d:].sum())
            pred += w * np.where(ok, moved, 0.0)
        pred += leak * self.start_prior
        return pred

    def _step(self, syl: str) -> None:
        p, idx = self.params, self.index
        sid = idx.vocab.id(syl)
        sim = idx.emission_sim(sid).astype(np.float64)
        m, q = self.alpha, self.paused
        a = (1 - p.pause) * m + p.resume * q
        n = idx.N
        pred = self._propagate(a, p.shift)
        pred = (1 - p.jump) * pred + p.jump * a.sum() * self.jump_prior
        emit = np.exp(p.beta * (sim - 1.0))           # in (0, 1]
        bg = np.exp(p.beta * (p.bg_sim - 1.0))
        new_m = pred * emit
        new_q = (p.pause * m + (1 - p.resume) * q) * bg
        z = new_m.sum() + new_q.sum()
        # match quality: expected similarity under the predicted distribution (diagnostic)
        qual = float((pred * sim).sum() / max(pred.sum(), 1e-300))
        self.quality = qual if self.n_obs == 0 else p.quality_decay * self.quality + (1 - p.quality_decay) * qual
        if z > 0 and np.isfinite(z):
            self.alpha, self.paused = new_m / z, new_q / z
        else:
            self.alpha, self.paused = self.jump_prior.copy(), np.zeros(n)
        self.n_obs += 1

    # ------------------------------------------------------------------ acoustic (frame) mode
    def _rows(self, syl: str) -> tuple[np.ndarray, np.ndarray]:
        """(similarity, emission) of syllable `syl` against every reference position, cached."""
        r = self._row_cache.get(syl)
        if r is None:
            sim = self.index.emission_sim(self.index.vocab.id(syl)).astype(np.float64)
            r = self._row_cache[syl] = (sim, np.exp(self.params.beta * (sim - 1.0)))
        return r

    def _drift(self, u: np.ndarray, v: float) -> np.ndarray:
        """Unheard chanting moves on: each frame a fraction v of the mass advances one syllable
        (not past the end of its text)."""
        out = (1 - v) * u + v * u * self._drift_stuck
        out[1:] += v * (u[:-1] * ~self._drift_stuck[:-1])
        return out

    def _step_frame(self, p_blank: float, cands, dt: float = 0.06) -> None:
        """One 60 ms frame of CTC posteriors: p_blank + [(syllable, prob), ...].

        CTC emits a syllable's label for ~1 frame and blank elsewhere. Per position j:
          K(j)    = sum_s P(s) e(s, R_j) + P(other) e_bg         how well this frame starts R_j
          match   : stay (no new syllable) emission p_blank + K(j); advance emission K(j)
          paused  : not hearing our text, position held          emission p_blank + (1-p_blank) e_bg
          unheard : not hearing it, but the chant goes on: the position drifts at f_tempo
        Blank frames are neutral (staying costs nothing, as in CTC), so only spikes move or
        confirm the position; after noise, paused vs unheard is decided by where it resumes."""
        p, idx = self.params, self.index
        n = idx.N
        nb = max(0.0, 1.0 - p_blank)
        bg = np.exp(p.beta * (p.bg_sim - 1.0))
        m, q, u = self.alpha, self.paused, self.unheard
        e_noise = p_blank + nb * bg
        a = (1 - p.f_pause - p.f_unheard) * m + p.f_resume * q + p.f_resume_u * u
        new_q = (p.f_pause * m + (1 - p.f_resume) * q) * e_noise
        new_u = (p.f_unheard * m + self._drift((1 - p.f_resume_u) * u, min(1.0, p.f_tempo * dt))) * e_noise
        if nb < 0.02 and self._entry is None:
            new_m = a * e_noise          # (near-)blank frame: nothing starts (fast path)
        else:
            K = np.zeros(n)
            E = np.zeros(n)
            tot = 0.0
            for syl, pr in cands:
                sim, e = self._rows(syl)
                K += pr * e
                E += pr * sim
                tot += pr
            K += max(0.0, nb - tot) * bg
            stay = a
            if self._entry is not None and nb < p.f_spike:
                entry, self._entry = self._entry, None      # operator anchor: wait for a real syllable
                adv = self._propagate(p.f_adv * a, self._adv_w)
                self._entry = entry
            else:
                adv = self._propagate(p.f_adv * a, self._adv_w)
            adv = (1 - p.f_jump) * adv + p.f_jump * (m.sum() + q.sum() + u.sum()) * self.jump_prior
            new_m = stay * (p_blank + p.f_respike * K) + adv * K
            if nb >= p.f_spike:
                # expected similarity if this spike starts the next syllable, or continues the current one
                q_adv = float((adv * E).sum() / max(adv.sum(), 1e-300))
                q_stay = float((stay * E).sum() / max(stay.sum(), 1e-300))
                qual = max(q_adv, q_stay) / max(nb, 1e-9)
                self.quality = qual if self.n_obs == 0 else p.quality_decay * self.quality + (1 - p.quality_decay) * qual
                self.n_obs += 1
        z = new_m.sum() + new_q.sum() + new_u.sum()
        if z > 0 and np.isfinite(z):
            self.alpha, self.paused, self.unheard = new_m / z, new_q / z, new_u / z
        else:
            self.alpha, self.paused, self.unheard = self.jump_prior.copy(), np.zeros(n), np.zeros(n)
        if nb >= p.f_spike:
            j = int(np.argmax(self.alpha))
            pj = self._prev_j
            fwd = (pj is not None and 0 < idx.canon[j] - idx.canon[pj] <= 3 and idx.text_key[j] == idx.text_key[pj]
                   and E[j] / nb >= p.f_match)
            self.progress = p.f_progress_decay * self.progress + (1 - p.f_progress_decay) * float(fwd)
            self._prev_j = j

    def feed_frames(self, post: dict, t: float) -> Position | None:
        """Consume AsrEvent.post. Returns None when the frames held no syllable (silence)."""
        frames = post.get("f") or []
        if not frames:
            return None
        self.frame_mode = True
        spiked = False
        dt = float(post.get("dt", 0.06))
        for p_blank, cands in frames:
            self._step_frame(float(p_blank), cands, dt)
            spiked |= (1.0 - p_blank) >= self.params.f_spike
        if not spiked:
            return None
        self.last = self._position(t)
        return self.last

    def _position(self, t: float) -> Position:
        """Segment-level MAP: pick the (text, segment) with most mass summed over its
        repetitions (and over the copies of a text a program lists several times), then the best
        position inside it, in its most likely copy. Confidence = that segment's mass."""
        idx, p = self.index, self.params
        a = self.alpha + self.paused + self.unheard
        seg_mass = np.bincount(idx.seg_uid, weights=a, minlength=idx.n_seg)
        key_mass = np.bincount(idx.seg_key, weights=seg_mass, minlength=idx.n_key)
        bk = int(np.argmax(key_mass))
        copies = np.flatnonzero(idx.seg_key == bk)
        best = int(copies[np.argmax(seg_mass[copies])])
        cand = np.flatnonzero(idx.seg_uid == best)
        j = int(cand[np.argmax(a[cand])])
        conf = float(key_mass[bk])
        tm = float(a[idx.text_key == idx.text_key[j]].sum())
        rp = idx.pos[j]
        held = float(self.paused.sum() + self.unheard.sum()) > p.lost_mass
        if self.frame_mode:      # quality := sequential progress, with lock/lost hysteresis
            if self._locked and (held or self.progress < p.f_lost_progress):
                self._locked = False
            elif not self._locked and not held and self.progress >= p.f_lock_progress:
                self._locked = True
            return Position(rp.text_id, rp.segment_index, rp.repeat_index, rp.char_offset, j, conf,
                            self.progress, tm, t, lost=not self._locked)
        return Position(rp.text_id, rp.segment_index, rp.repeat_index, rp.char_offset, j, conf,
                        self.quality, tm, t, lost=held or self.quality < p.lost_quality)

    # ------------------------------------------------------------------ API
    def feed_syllables(self, syls: list[str], t: float = 0.0) -> Position | None:
        if not syls:
            return None          # nothing heard: no new evidence (never re-report a stale position)
        for s in syls:
            self._step(s)
        self.last = self._position(t)
        return self.last

    def feed_text(self, text: str, t: float = 0.0) -> Position | None:
        return self.feed_syllables(hyp_syllables(text), t)

    def feed(self, event) -> Position | None:
        """Consume an AsrEvent (only finals are used)."""
        if not getattr(event, "is_final", True):
            return None
        post = getattr(event, "post", None)
        if post is not None:
            return self.feed_frames(post, getattr(event, "t_end", 0.0))
        return self.feed_text(event.text, getattr(event, "t_end", 0.0))

    def peek_text(self, text: str, t: float = 0.0) -> Position | None:
        """Position if `text` (an uncommitted ASR partial) were appended, without committing it."""
        syls = hyp_syllables(text)
        if not syls:
            return None
        saved = (self.alpha, self.paused, self.unheard, self.quality, self.n_obs, self.last, self._entry,
                 self.progress, self._prev_j, self._locked)
        try:
            for sy in syls:
                self._step(sy)
            return self._position(t)
        finally:
            (self.alpha, self.paused, self.unheard, self.quality, self.n_obs, self.last, self._entry,
             self.progress, self._prev_j, self._locked) = saved

    def anchor(self, flat: int) -> None:
        """Operator override: the next syllable heard is expected at flat position `flat`
        (a little slack forward for missed syllables). It never leaks into another text."""
        idx = self.index
        n = idx.N
        self.alpha = self.jump_prior * 1e-6
        self.paused = np.zeros(n)
        self.unheard = np.zeros(n)
        entry = np.zeros(n)
        for k, w in enumerate((1.0, 0.25, 0.1, 0.05)):
            j = flat + k
            if j < n and idx.text_idx[j] == idx.text_idx[flat]:
                entry[j] = w
        self._entry = entry
        # make the anchored position the current MAP too (alpha is what _position reads)
        self.alpha = self.alpha + 1e-3 * entry
        z = self.alpha.sum()
        self.alpha /= z
        self._entry = entry / z
        self.quality = max(self.quality, 0.5)
        self.progress = max(self.progress, 0.6)
        self._prev_j = None
        self._locked = True
        self.last = None

    def top_texts(self, k: int = 3) -> list[tuple[str, float]]:
        idx = self.index
        mass = np.bincount(idx.text_idx, weights=self.alpha + self.paused + self.unheard, minlength=len(idx.texts))
        order = np.argsort(-mass)[:k]
        return [(idx.texts[i].id, float(mass[i])) for i in order]


@dataclass
class DisplayState:
    """Hysteresis on top of the tracker so the viewer's screen doesn't flicker.

    Natural moves are accepted readily: forward within a text, or from the last segment of a
    text to the first segment of another. Other moves (backward, mid-text switch) need
    confidence on two consecutive updates that agree.
    """
    index: "RefIndex | None" = None
    min_conf_fwd: float = 0.25
    min_conf_first: float = 0.5      # first lock-on (nothing shown yet)
    min_quality_first: float = 0.35
    min_conf_other: float = 0.45
    min_conf_immediate: float = 0.9   # any move this confident is shown at once
    max_fwd_jump: int = 80          # syllables; larger forward leaps are treated as "other"
    shown: Position | None = None
    _pending: int | None = None

    def _natural(self, cur: Position, pos: Position) -> bool:
        step = (pos.flat - cur.flat if self.index is None
                else int(self.index.canon[pos.flat] - self.index.canon[cur.flat]))   # copies of a text alike
        if pos.text_id == cur.text_id and 0 <= step <= self.max_fwd_jump:
            return True
        # leaving the tail of a text into the head of another (or of the same text chanted again);
        # optional segments (a title that is often not chanted) may be skipped at either end
        if self.index is None:
            return pos.text_id != cur.text_id and pos.segment_index == 0
        cs = self.index.text_by_id[cur.text_id].segments
        ps = self.index.text_by_id[pos.text_id].segments
        return (all(s.optional for s in cs[cur.segment_index + 1:])
                and all(s.optional for s in ps[:pos.segment_index]))

    def update(self, pos: Position | None, speculative: bool = False) -> tuple[Position | None, bool]:
        """speculative=True for positions from ASR partials: only small, confident forward
        moves inside the current text are shown (they can't be taken back cheaply)."""
        if pos is None or pos.lost:
            return self.shown, False
        cur = self.shown
        if speculative:
            if (cur is None or pos.text_id != cur.text_id or not (0 <= pos.flat - cur.flat <= 30)
                    or pos.confidence < 0.6):
                return cur, False
            changed = (pos.segment_index, pos.repeat_index) != (cur.segment_index, cur.repeat_index)
            self.shown = pos
            return pos, changed
        if cur is None:
            if pos.confidence >= self.min_conf_first and pos.quality >= self.min_quality_first:
                self.shown = pos
                return pos, True
            return cur, False
        key = lambda p: (p.text_id, p.segment_index, p.repeat_index)
        if (pos.text_id, pos.segment_index) == (cur.text_id, cur.segment_index):
            # same passage (possibly another repetition / progress within it): always follow
            self.shown, self._pending = pos, None
            return pos, key(pos) != key(cur)
        if self._natural(cur, pos) and pos.confidence >= self.min_conf_fwd:
            self.shown, self._pending = pos, None
            return pos, key(pos) != key(cur)
        if pos.confidence >= self.min_conf_immediate:
            self.shown, self._pending = pos, None
            return pos, True
        if pos.confidence >= self.min_conf_other:
            if self._pending is not None and abs(self._pending - pos.flat) <= 20:
                self.shown, self._pending = pos, None
                return pos, True
            self._pending = pos.flat
        else:
            self._pending = None   # "two consecutive agreeing updates": anything else resets
        return cur, False


@dataclass
class Predictor:
    """Chanting has a steady tempo, so between ASR updates we extrapolate.

    ASR results arrive seconds after the syllables were chanted. We estimate the tempo
    (syllables per second of audio) from successive accepted positions and move the
    displayed position forward, within the current text and for at most `max_ahead_s`.
    """
    index: RefIndex
    tempo: float = 2.0
    min_tempo: float = 0.8
    max_tempo: float = 7.0
    max_ahead_s: float = 4.0
    _obs: tuple[int, float] | None = None   # (flat, audio time)
    _frozen: bool = False

    def __post_init__(self) -> None:
        idx = self.index
        ends = np.flatnonzero(idx.text_end)
        self._text_last = ends[np.searchsorted(ends, np.arange(idx.N))]

    def observe(self, pos: Position, t_audio: float) -> None:
        if self._obs is not None and not self._frozen:
            flat0, t0 = self._obs
            dt, df = t_audio - t0, pos.flat - flat0
            if dt >= 1.0 and 0 < df < 80 and self.index.text_idx[flat0] == self.index.text_idx[pos.flat]:
                inst = min(max(df / dt, self.min_tempo), self.max_tempo)
                self.tempo = 0.7 * self.tempo + 0.3 * inst
        self._obs = (pos.flat, t_audio)
        self._frozen = False

    def freeze(self) -> None:
        """Noise/silence: stop extrapolating (we don't know whether chanting continues)."""
        if self._obs is not None and not self._frozen:
            self._frozen = True

    def predict(self, t_audio_now: float) -> int | None:
        if self._obs is None:
            return None
        flat, t = self._obs
        if self._frozen:
            return flat
        ahead = int(self.tempo * min(max(0.0, t_audio_now - t), self.max_ahead_s))
        return int(min(flat + ahead, self._text_last[flat]))


@dataclass
class Follower:
    """Tracker + display hysteresis + tempo extrapolation: what a viewer should see now.

    on_final(event, t_audio_now) after each final ASR event; view(t_audio_now) at any time
    (e.g. every 250 ms) returns the Position to display, or None before lock-on.
    """
    index: RefIndex
    params: TrackerParams = field(default_factory=TrackerParams)
    tolerance: int = 10      # predicted view never moves back by <= this many syllables

    def __post_init__(self) -> None:
        self.tracker = Tracker(self.index, self.params)
        self.display = DisplayState(self.index)
        self.predictor = Predictor(self.index)
        self._view: Position | None = None
        self.lost = False

    def on_position(self, pos: Position | None, t_audio: float) -> None:
        if pos is None:          # final without syllables: no evidence either way
            return
        self.lost = pos.lost
        shown, _ = self.display.update(pos)
        if pos is not None and shown is pos:
            self.predictor.observe(pos, t_audio)
        elif pos is None or pos.lost:
            self.predictor.freeze()

    def on_final(self, ev) -> None:
        self.on_position(self.tracker.feed(ev), ev.t_end)

    def on_partial(self, ev) -> None:
        pos = self.tracker.peek_text(ev.text, ev.t_end)
        shown, changed = self.display.update(pos, speculative=True)
        if changed and shown is pos:
            self.predictor.observe(pos, ev.t_end)

    def anchor(self, flat: int, t_audio: float) -> Position:
        p = self.index.pos[flat]
        pos = Position(p.text_id, p.segment_index, p.repeat_index, 0, flat, 1.0, 1.0, 1.0, t_audio)
        self.tracker.anchor(flat)
        self.display.shown = pos
        self.display._pending = None
        self.lost = False
        self.predictor = Predictor(self.index, tempo=self.predictor.tempo)
        self.predictor.observe(pos, t_audio)
        self._view = pos
        return pos

    def view(self, t_audio_now: float, predict: bool = True) -> Position | None:
        shown = self.display.shown
        if shown is None:
            return None
        flat = shown.flat
        if predict:
            pf = self.predictor.predict(t_audio_now)
            if pf is not None and self.index.text_idx[pf] == self.index.text_idx[flat]:
                flat = max(flat, pf)
        v = self._view
        if (v is not None and self.index.text_idx[v.flat] == self.index.text_idx[flat]
                and 0 < v.flat - flat <= self.tolerance):
            flat = v.flat   # don't step back for small disagreements with the extrapolation
        p = self.index.pos[flat]
        self._view = Position(p.text_id, p.segment_index, p.repeat_index, p.char_offset, flat,
                              shown.confidence, shown.quality, shown.text_mass, t_audio_now,
                              self.lost)
        return self._view
