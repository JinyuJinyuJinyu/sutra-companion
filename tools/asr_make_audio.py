"""Build the derived test audio in data/audio/ from the downloaded originals in data/audio/orig/.

    PYTHONPATH=. python tools/asr_make_audio.py

Outputs (16 kHz mono wav; all labelled AUGMENTED/SYNTHETIC in data/audio/SOURCES.md):
  <src>_temple.wav (+ .gt.json), default src heart_sutra-lay1: the real solo voice of heart_sutra-lay1 made into a temple
      service: 3 extra unison voices (time-varying delays, different EQ), a real wooden fish 木魚 hit on
      every syllable onset, a rin/bell 磬 at each segment start, room reverb, room noise, a 15 s
      instruments-only intro, and a 12 s silence + 10 s accelerating wooden-fish roll between segments
      6 and 7. Ground truth = the forced alignment of heart_sutra-lay1, shifted.
  noise-drums_bells.wav: 60 s wooden fish rhythms (real samples, 1-3 Hz, accelerando), bells, room noise; NO voice.
  noise-silence.wav: 10 s digital silence + 25 s room noise (~-55 dBFS); NO voice.
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sutra_companion.asr.sources import load_audio  # noqa: E402

SR = 16000
D = os.path.join(os.path.dirname(__file__), "..", "data", "audio")
rng = np.random.default_rng(20261205)


def write_wav(name: str, x: np.ndarray) -> str:
    import soundfile as sf

    peak = np.abs(x).max()
    if peak > 0.98:
        x = x * (0.98 / peak)
    path = os.path.join(D, name)
    sf.write(path, x.astype(np.float32), SR, subtype="PCM_16")
    print("wrote", path, f"{len(x) / SR:.1f}s")
    return path


def hit(path: str, t0: float, dur: float, fade: float = 0.02) -> np.ndarray:
    x = load_audio(os.path.join(D, "orig", path))
    s = x[int(t0 * SR):int((t0 + dur) * SR)].copy()
    n = int(fade * SR)
    s[-n:] *= np.linspace(1, 0, n)
    return s / (np.abs(s).max() + 1e-9)


def wood_samples() -> list[np.ndarray]:
    hs = [hit("sfx-mokugyo_jono.mp3", 0.0, 0.35)]
    hs += [hit("sfx-mokugyo_george.mp3", t - 0.01, 0.28) for t in (0.53, 0.91, 1.23)]
    hs += [hit("sfx-muyu_horst.mp3", t - 0.01, 0.4) for t in (1.67, 2.77, 9.8)]
    return hs


def bell_sample() -> np.ndarray:
    return hit("sfx-rin_struck.ogg", 1.40, 6.0, fade=1.0)


def room_noise(n: int, db: float) -> np.ndarray:
    w = rng.standard_normal(n)
    # pinkish: cumulative-sum-ish lowpass, then normalise
    b = np.convolve(w, np.exp(-np.arange(64) / 12.0), mode="same")
    b /= np.sqrt(np.mean(b ** 2)) + 1e-9
    return b * 10 ** (db / 20)


def reverb(x: np.ndarray, rt60: float = 1.3, wet: float = 0.35) -> np.ndarray:
    n = int(rt60 * SR)
    t = np.arange(n) / SR
    ir = rng.standard_normal(n) * np.exp(-6.9 * t / rt60)
    ir[: int(0.01 * SR)] = 0
    ir /= np.sqrt(np.sum(ir ** 2))
    from scipy.signal import fftconvolve

    y = fftconvolve(x, ir)[: len(x)]
    return (1 - wet) * x + wet * y * (np.sqrt(np.mean(x ** 2)) / (np.sqrt(np.mean(y ** 2)) + 1e-9))


def place(buf: np.ndarray, s: np.ndarray, t: float, gain: float) -> None:
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(s))
    buf[i:j] += gain * s[: j - i]


def unison(v: np.ndarray, n_voices: int = 3) -> np.ndarray:
    """Add n extra voices as time-varying delayed and filtered copies (a group chanting in unison)."""
    from scipy.signal import butter, lfilter

    out = v.copy()
    idx = np.arange(len(v))
    for k in range(n_voices):
        d0 = rng.uniform(0.04, 0.18)
        depth = rng.uniform(0.02, 0.05)
        period = rng.uniform(5, 11)
        delay = (d0 + depth * np.sin(2 * np.pi * idx / SR / period + rng.uniform(0, 6))) * SR
        y = np.interp(idx - delay, idx, v, left=0.0)
        lo, hi = rng.uniform(150, 300), rng.uniform(2500, 5000)
        b, a = butter(2, [lo / (SR / 2), hi / (SR / 2)], btype="band")
        y = lfilter(b, a, y)
        out += rng.uniform(0.45, 0.8) * y / (np.sqrt(np.mean(y ** 2)) + 1e-9) * np.sqrt(np.mean(v ** 2))
    return out / (1 + 0.5 * n_voices)


def drum_pattern(dur: float, woods: list[np.ndarray], rate0: float, rate1: float, gain: float,
                 t_off: float = 0.0, buf: np.ndarray | None = None) -> np.ndarray:
    buf = np.zeros(int(dur * SR)) if buf is None else buf
    t = 0.0
    while t < dur:
        r = rate0 + (rate1 - rate0) * t / dur
        place(buf, woods[rng.integers(len(woods))], t_off + t, gain * rng.uniform(0.8, 1.1))
        t += 1.0 / r * rng.uniform(0.95, 1.05)
    return buf


def make_temple(src: str = "heart_sutra-lay1", cut_seg: int = 7) -> None:
    """<src>_temple.wav + gt: unison voices, wooden fish per syllable, bells, reverb, noise, intro,
    and a silence + wooden-fish roll gap inserted before segment `cut_seg`."""
    v = load_audio(os.path.join(D, f"{src}.wav")).astype(np.float64)
    gt = json.load(open(os.path.join(D, f"{src}.gt.json"), encoding="utf-8"))
    woods, bell = wood_samples(), bell_sample()
    vrms = np.sqrt(np.mean(v[v ** 2 > 1e-4] ** 2))
    intro, gap_sil, gap_roll = 15.0, 12.0, 10.0
    seg_ids = [s["segment_index"] for s in gt["segments"]]
    k = seg_ids.index(cut_seg)
    t_cut = (gt["segments"][k - 1]["t_end"] + gt["segments"][k]["t_start"]) / 2
    i_cut = int(t_cut * SR)
    gap = gap_sil + gap_roll
    voice = unison(v)
    total = intro + len(v) / SR + gap + 3.0
    out = np.zeros(int(total * SR))
    place(out, voice[:i_cut], intro, 1.0)
    place(out, voice[i_cut:], intro + t_cut + gap, 1.0)

    def shift(t: float) -> float:
        return t + intro + (gap if t >= t_cut else 0.0)

    wg = vrms * 3.0   # wooden fish peaks well above the voice rms, as in a hall
    # intro: bell, wooden fish at 1.2 Hz with accelerando, bell
    place(out, bell, 0.5, vrms * 2.5)
    drum_pattern(9.0, woods, 1.0, 2.5, wg, t_off=3.0, buf=out)
    place(out, bell, 12.5, vrms * 2.5)
    # a hit on every syllable onset
    for ch in gt["chars"]:
        place(out, woods[rng.integers(len(woods))], shift(ch["t_start"]) - 0.02, wg * rng.uniform(0.8, 1.1))
    for sg in gt["segments"]:
        place(out, bell, shift(sg["t_start"]) - 0.3, vrms * 1.5)
    # gap: silence then accelerating roll ending with a bell
    roll_t0 = intro + t_cut + gap_sil
    drum_pattern(gap_roll - 1.5, woods, 1.5, 6.0, wg, t_off=roll_t0, buf=out)
    place(out, bell, roll_t0 + gap_roll - 1.4, vrms * 2.5)
    out = reverb(out)
    out += room_noise(len(out), 20 * np.log10(vrms) - 30)
    write_wav(f"{src}_temple.wav", out)
    new = {"text_id": gt["text_id"],
           "segments": [{"segment_index": s["segment_index"], "t_start": round(shift(s["t_start"]), 3),
                         "t_end": round(shift(s["t_end"]), 3)} for s in gt["segments"]],
           "method": f"derived from {src}.gt.json: +{intro}s intro, +{gap}s gap before segment {cut_seg}",
           "nonspeech": [[0.0, intro], [round(intro + t_cut, 3), round(intro + t_cut + gap, 3)]],
           "chars": [{**c, "t_start": round(shift(c["t_start"]), 3), "t_end": round(shift(c["t_end"]), 3)}
                     for c in gt["chars"]]}
    with open(os.path.join(D, f"{src}_temple.gt.json"), "w", encoding="utf-8") as f:
        json.dump(new, f, ensure_ascii=False, indent=1)


def make_noise() -> None:
    woods, bell = wood_samples(), bell_sample()
    dur = 60.0
    out = np.zeros(int(dur * SR))
    place(out, bell, 0.5, 0.25)
    drum_pattern(18.0, woods, 1.2, 1.2, 0.35, t_off=3.0, buf=out)       # steady 72 bpm
    place(out, bell, 21.0, 0.25)
    drum_pattern(12.0, woods, 1.5, 6.0, 0.35, t_off=24.0, buf=out)      # accelerando roll
    place(out, bell, 37.0, 0.3)
    horst = load_audio(os.path.join(D, "orig", "sfx-muyu_horst.mp3"))
    place(out, horst[: int(20 * SR)] / (np.abs(horst).max() + 1e-9), 39.0, 0.3)   # real wooden fish playing
    out = reverb(out)
    out += room_noise(len(out), -50)
    write_wav("noise-drums_bells.wav", out)
    sil = np.concatenate([np.zeros(10 * SR), room_noise(25 * SR, -55)])
    write_wav("noise-silence.wav", sil)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser()
    ap.add_argument("--temple", nargs="*", default=None, help="SRC:CUTSEG ... (default heart_sutra-lay1:7)")
    ap.add_argument("--noise", action="store_true")
    a = ap.parse_args()
    if a.temple is None and not a.noise:
        a.temple, a.noise = ["heart_sutra-lay1:7"], True
    for spec in a.temple or []:
        src, cut = spec.split(":")
        make_temple(src, int(cut))
    if a.noise:
        make_noise()
