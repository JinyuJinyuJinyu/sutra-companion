"""Test the follower live on this computer's microphone, then look at what happened.

    PYTHONPATH=. python tools/mic_test.py devices             list microphones (and speaker monitors)
    PYTHONPATH=. python tools/mic_test.py check               10 s level check: too quiet / clipping?
    PYTHONPATH=. python tools/mic_test.py live                run the app on the mic, record the session
    PYTHONPATH=. python tools/mic_test.py sessions            list recorded sessions
    PYTHONPATH=. python tools/mic_test.py timeline [SESSION]  what viewers saw, with the ASR text
    PYTHONPATH=. python tools/mic_test.py compare [SESSION]   re-run the recording through other
                                                              engines/trackers, side by side
    PYTHONPATH=. python tools/mic_test.py align SESSION heart_sutra [--start S --end S]
                                                              forced-align the chanted text -> gt.json,
                                                              after which compare also scores accuracy

`live` starts the normal server (viewers http://<ip>:8000/, operator page) plus the /debug page, which it
opens in the browser: mic level, what ASR hears, the tracker's estimate, what viewers see, and a note
box ("start heart sutra", "now talking") whose notes are saved with the session.
Sessions are saved in data/live/<date-time>[-label]/ (git-ignored: they hold your voice). SESSION
defaults to the latest one.

Things to try: chant or read a text aloud; play a recording from data/audio through the speakers
(acoustic path); `live --device monitor` takes what the speakers play directly (no room acoustics),
e.g. a chant video in the browser.
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

LIVE = ROOT / "data" / "live"


def _gpu_env() -> tuple[dict, str]:
    """(env, torch device) for compare/align subprocesses. The GPU is the one named by its NVML UUID in
    $SUTRA_ASR_GPU (as in tools/asr_ladder.py); unset, every GPU is hidden and the work runs on the CPU.
    Never the default CUDA device: on the user's machine that could be the GTX 1060, which is not used."""
    u = os.environ.get("SUTRA_ASR_GPU", "").strip()
    gpu = u if u.startswith(("GPU-", "MIG-")) else ""
    env = dict(os.environ, PYTHONPATH=str(ROOT), CUDA_VISIBLE_DEVICES=gpu)
    env.pop("CUDA_DEVICE_ORDER", None)
    return env, ("cuda:0" if gpu else "cpu")
ENGINES = {
    "acoustic": "sensevoice-post",    # SenseVoice posteriors -> frame-synchronous tracker (the app default)
    "text": "sensevoice",             # SenseVoice text -> syllable tracker (low-power fallback)
}


# ---------------------------------------------------------------------------------------- devices
def cmd_devices(a) -> None:
    from sutra_companion.asr.sources import list_mic_devices, mic_backend
    backend = mic_backend(a.backend)
    print(f"backend: {backend}\n")
    for d in list_mic_devices(backend):
        kind = "speaker monitor" if d.get("monitor") else "microphone"
        print(f"  {'*' if d['default'] else ' '} {d['name']:<55} {kind:<16} {d['label']}")
    print("\n  * = default.  Use --device NAME, or --device monitor for what the speakers play.")
    vol = _source_volume()
    if vol is not None:
        print(f"  System input volume: {vol:.2f}")


def _source_volume() -> float | None:
    try:
        out = subprocess.run(["wpctl", "get-volume", "@DEFAULT_AUDIO_SOURCE@"], capture_output=True,
                             text=True, timeout=5).stdout
        return float(out.split()[1])
    except Exception:  # noqa: BLE001  not PipeWire
        return None


# ---------------------------------------------------------------------------------------- check
def _bar(rms: float, peak: float, width: int = 50) -> str:
    def col(v):
        return int(np.clip((v + 60) / 60, 0, 1) * width)
    r, p = col(rms), col(peak)
    s = ["#" if i < r else " " for i in range(width)]
    if p < width:
        s[p] = "|"
    return "".join(s)


def level_check(seconds: float, device=None, backend="auto", channel=None, quiet=False) -> dict:
    from sutra_companion.asr.sources import mic_source
    blocks = []
    t_end = None
    for x in mic_source(device=device, backend=backend, channel=channel, block_s=0.1):
        if t_end is None:
            t_end = time.monotonic() + seconds
        blocks.append(x)
        if not quiet and len(blocks) % 2 == 0:
            y = np.concatenate(blocks[-2:])
            rms = 20 * np.log10(np.sqrt(np.mean(y.astype(np.float64) ** 2)) + 1e-9)
            peak = 20 * np.log10(np.abs(y).max() + 1e-9)
            clip = " CLIP" if np.abs(y).max() >= 0.999 else "     "
            sys.stdout.write(f"\r  {rms:6.1f} dB [{_bar(rms, peak)}] peak {peak:6.1f}{clip}")
            sys.stdout.flush()
        if time.monotonic() >= t_end:
            break
    if not quiet:
        print()
    x = np.concatenate(blocks[10:] or blocks)         # skip the device's start-up transient (~1 s)
    w = 1600
    rms = np.array([np.sqrt(np.mean(x[i:i + w].astype(np.float64) ** 2)) for i in range(0, len(x) - w + 1, w)])
    rdb = 20 * np.log10(rms + 1e-9)
    return {"seconds": round(len(x) / 16000, 1), "floor_db": round(float(np.percentile(rdb, 10)), 1),
            "loud_db": round(float(np.percentile(rdb, 95)), 1),
            "peak_db": round(float(20 * np.log10(np.abs(x).max() + 1e-9)), 1),
            "clip_pct": round(float((np.abs(x) >= 0.999).mean() * 100), 3),
            "dc": round(float(x.mean()), 4)}


def verdict(r: dict) -> tuple[bool, list[str]]:
    msgs, ok = [], True
    if r["clip_pct"] > 0.05 or r["floor_db"] > -12:
        ok = False
        msgs.append(f"CLIPPING ({r['clip_pct']:.2f}% of samples at full scale): the input gain is far too "
                    "high and the ASR will hear distortion.")
    elif r["floor_db"] > -28:
        msgs.append(f"Background is loud ({r['floor_db']} dBFS): too much gain, or a noisy room "
                    "(fans?). Lower the input volume a bit.")
    if r["loud_db"] < -45:
        ok = False
        msgs.append(f"Very quiet (loudest {r['loud_db']} dBFS): speak/chant during the check, move closer, "
                    "or raise the input volume.")
    if ok and not msgs:
        msgs.append(f"Looks good: background {r['floor_db']} dBFS, loud parts {r['loud_db']} dBFS, "
                    f"peak {r['peak_db']} dBFS, no clipping.")
    if not ok or r["floor_db"] > -28:
        vol = _source_volume()
        if vol is not None:
            target = 0.5 if r["clip_pct"] > 0.05 or r["floor_db"] > -12 else max(0.3, round(vol * 0.8, 2))
            if r["loud_db"] < -45:
                target = min(1.0, round(vol * 1.25, 2))
            msgs.append(f"System input volume is {vol:.2f}. Try:  wpctl set-volume @DEFAULT_AUDIO_SOURCE@ {target}"
                        f"   (or Settings > Sound > Input), or run:  tools/mic_test.py check --set-volume {target}")
    return ok, msgs


def cmd_check(a) -> None:
    if a.set_volume is not None:
        subprocess.run(["wpctl", "set-volume", "@DEFAULT_AUDIO_SOURCE@", str(a.set_volume)], check=True)
        print(f"  input volume set to {a.set_volume}")
        time.sleep(0.3)
    print(f"  Listening {a.seconds:.0f} s. Be quiet for a few seconds, then speak or chant at your normal "
          "distance.  (Ctrl-C to stop)")
    r = level_check(a.seconds, _dev(a.device), a.backend, a.channel)
    ok, msgs = verdict(r)
    print(f"\n  background {r['floor_db']} dBFS | loud {r['loud_db']} dBFS | peak {r['peak_db']} dBFS | "
          f"clipped {r['clip_pct']}% | DC {r['dc']:+.3f}")
    for m in msgs:
        print("  " + m)


def _dev(d):
    return int(d) if d and d.isdigit() else d


# ---------------------------------------------------------------------------------------- live
def cmd_live(a) -> None:
    engine = ENGINES.get(a.tracker, a.tracker) if not a.engine else a.engine
    if not a.skip_check:
        print("  Mic check (3 s, stay quiet or keep chanting) ...")
        r = level_check(3.0, _dev(a.device), a.backend, a.channel, quiet=True)
        ok, msgs = verdict(r)
        for m in msgs:
            print(("  " if ok else "  !! ") + m)
        if not ok and r["clip_pct"] > 0.05:
            print("  !! Continuing anyway; the recording will show the problem. Ctrl-C and fix the gain to retest.")
    argv = ["--mic", "--engine", engine, "--record", *([a.out] if a.out else []),
            "--port", str(a.port), "--low-power", a.low_power, "--mic-backend", a.backend]
    if a.label:
        argv += ["--label", a.label]
    if a.device:
        argv += ["--device", a.device]
    if a.channel is not None:
        argv += ["--channel", str(a.channel)]
    if a.texts:
        argv += ["--texts", a.texts]
    if a.program:
        argv += ["--program", a.program]
    if a.tr_overlay:
        argv += ["--tr-overlay", a.tr_overlay]
    if a.key:
        argv += ["--key", a.key]
    if not a.no_open:
        argv.append("--open")
    print(f"  Engine {engine}. Loading the model takes a few seconds; Ctrl-C ends and saves the session.")
    from sutra_companion import server
    server.main(argv)
    print("  Next:  tools/mic_test.py timeline   |   tools/mic_test.py compare   (latest session)")
    sys.stdout.flush()
    os._exit(0)     # the ASR thread may still be in native code; normal teardown would abort


# ---------------------------------------------------------------------------------------- sessions
def _session(name: str | None) -> Path:
    if name:
        p = Path(name)
        if not p.exists():
            p = LIVE / name
        if not p.exists():
            raise SystemExit(f"no session {name} (see tools/mic_test.py sessions)")
        return p
    runs = sorted(p for p in LIVE.glob("*") if (p / "mic.wav").exists())
    if not runs:
        raise SystemExit("no recorded sessions yet: run tools/mic_test.py live")
    return runs[-1]


def cmd_sessions(a) -> None:
    for p in sorted(LIVE.glob("*")):
        try:
            m = json.loads((p / "meta.json").read_text(encoding="utf-8"))
        except Exception:  # noqa: BLE001
            continue
        s = m.get("summary", {})
        marks = (p / "marks.jsonl").read_text(encoding="utf-8").count("\n") if (p / "marks.jsonl").exists() else 0
        extra = sorted(q.name.split(".")[0] for q in p.glob("*.arrival.jsonl"))
        print(f"  {p.name:<28} {m.get('engine', ''):<18} {s.get('audio_s', 0):6.0f} s  "
              f"{marks} notes  gt={'yes' if (p / 'gt.json').exists() else 'no '}  "
              f"compared: {','.join(extra) or '-'}")


def _index():
    from sutra_companion.corpus import RefIndex, load_texts
    return RefIndex(list(load_texts().values()))


def _label(index, key) -> str:
    if key is None:
        return "-"
    tid, si = key[0], key[1]
    t = index.text_by_id[tid]
    short = t.title.get("en", tid) if isinstance(t.title, dict) else str(t.title)
    zh = t.segments[si].zh[:10] if si < len(t.segments) else ""
    return f"{short[:14]} #{si + 1} {zh}"


def _timeline(events, index, end: float, step: float = 0.25) -> list[tuple[float, tuple | None, bool]]:
    """What viewers would see, sampled like the live UI: [(t, (text_id, seg) | None, lost)]."""
    from sutra_companion.tracker import Follower
    fol = Follower(index)
    out, ei = [], 0
    for now in np.arange(0.0, end + step, step):
        while ei < len(events) and events[ei][0] <= now:
            if events[ei][1].is_final:
                fol.on_final(events[ei][1])
            ei += 1
        v = fol.view(now)
        out.append((float(now), (v.text_id, v.segment_index) if v else None, bool(v and v.lost)))
    return out


def _at(tl, t):
    i = min(len(tl) - 1, max(0, int(round(t / 0.25))))
    return tl[i]


def _pad(s: str, w: int) -> str:
    """Cut/pad to `w` terminal columns (CJK characters take two)."""
    import unicodedata
    out, n = "", 0
    for ch in s:
        cw = 2 if unicodedata.east_asian_width(ch) in "WF" else 1
        if n + cw > w - 1:
            break
        out, n = out + ch, n + cw
    return out + " " * (w - n)


def _fmt_t(t: float) -> str:
    return f"{int(t // 60):02d}:{t % 60:04.1f}"


def cmd_timeline(a) -> None:
    from tools.eval_tracker import load_events
    p = _session(a.session)
    index = _index()
    print(f"  session {p.name}")
    shown = [json.loads(ln) for ln in (p / "display.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()]
    marks = [json.loads(ln) for ln in (p / "marks.jsonl").read_text(encoding="utf-8").splitlines() if ln.strip()] \
        if (p / "marks.jsonl").exists() else []
    events = load_events(p / "asr.jsonl")
    rows = [(d["t"], "show", d) for d in shown] + [(m["t"], "note", m) for m in marks] + \
           [(t, "asr", ev) for t, ev in events if ev.is_final and ev.text.strip()]
    for t, kind, d in sorted(rows, key=lambda r: r[0]):
        if kind == "show":
            what = _label(index, (d["text_id"], d["segment_index"])) if d.get("text_id") else "(nothing)"
            print(f"  {_fmt_t(t)}  SHOW  {what}{'  (dimmed: lost)' if d.get('lost') else ''}  [{d['status']}]")
        elif kind == "note":
            print(f"  {_fmt_t(t)}  NOTE  {d['note']}")
        elif a.asr:
            print(f"  {_fmt_t(t)}        asr: {d.text[:70]}")


# ---------------------------------------------------------------------------------------- compare
def _run_engine(spec: str, wav: Path, out: Path) -> None:
    """One engine over the session audio, arrival clock (tools/asr_run), in its own process."""
    env, _ = _gpu_env()
    code = ("import sys; sys.path.insert(0, 'tools'); import asr_run as r; from sutra_companion.asr import get_engine;"
            "from sutra_companion.asr.sources import load_audio; import numpy as np;"
            f"name, kw = r.parse_variant({spec!r}); x = load_audio({str(wav)!r});"
            "x = np.concatenate([x, np.zeros(int(1.5 * 16000), np.float32)]); r.MEM = r.MemWatch();"
            f"print(r.run_one(get_engine(name, **kw), x, {str(out)!r}, clock_mode='arrival'))")
    subprocess.run(["nice", "-n", "10", sys.executable, "-c", code], cwd=ROOT, env=env, check=True)


def cmd_compare(a) -> None:
    from tools.eval_tracker import evaluate, load_events
    p = _session(a.session)
    meta = json.loads((p / "meta.json").read_text(encoding="utf-8"))
    index = _index()
    live_engine = meta.get("engine", "?")
    specs = a.engines or [e for e in ENGINES.values() if e != live_engine]
    runs = {f"live:{live_engine}": load_events(p / "asr.jsonl")}
    for spec in specs:
        out = p / f"{spec}.arrival.jsonl"
        if not out.exists() or a.rerun:
            print(f"  running {spec} on {p.name}/mic.wav ...")
            _run_engine(spec, p / "mic.wav", out)
        runs[spec] = load_events(out)
    end = max((ev[-1][0] for ev in runs.values() if ev), default=0.0)
    tls = {k: _timeline(ev, index, end) for k, ev in runs.items()}
    gt = json.loads((p / "gt.json").read_text(encoding="utf-8")) if (p / "gt.json").exists() else None
    if gt:
        print(f"\n  accuracy vs gt.json ({gt['text_id']}, {len(gt['segments'])} segments):")
        for k, ev in runs.items():
            r = evaluate(ev, gt, index)
            print(f"    {k:<28} acc {r['acc']:.2f}  latency(med) {r['lat_med']:.1f} s  "
                  f"missed {r['missed']}/{r['n_segs']}  wrong jumps {r['wrong']}")
    names = list(tls)
    w = 34
    print("\n  " + "time".ljust(8) + "".join(_pad(n, w) for n in names) + ("truth" if gt else ""))
    segs = sorted(gt["segments"], key=lambda s: s["t_start"]) if gt else []
    prev = None
    for t in np.arange(0.0, end + a.step, a.step):
        cells = []
        for n in names:
            _, key, lost = _at(tls[n], t)
            cells.append((_label(index, key) + (" (dim)" if lost else "")) if key else "-")
        truth = ""
        if gt:
            cur = [s for s in segs if s["t_start"] <= t < s["t_end"]]
            truth = _label(index, (gt["text_id"], cur[0]["segment_index"])) if cur else ""
        row = (tuple(cells), truth)
        if a.all or row != prev:
            print("  " + _fmt_t(t).ljust(8) + "".join(_pad(c, w) for c in cells) + truth)
        prev = row


# ---------------------------------------------------------------------------------------- align
def cmd_align(a) -> None:
    p = _session(a.session)
    env, device = _gpu_env()
    cmd = [sys.executable, "tools/asr_align.py", str(p / "mic.wav"), a.text_id, "--out", str(p / "gt.json"),
           "--device", device, "--start", str(a.start)]
    if a.end is not None:
        cmd += ["--end", str(a.end)]
    if a.segments:
        cmd += ["--segments", a.segments]
    subprocess.run(cmd, cwd=ROOT, env=env, check=True)
    print(f"  wrote {p / 'gt.json'}. Check a few segment times by ear before trusting the scores.\n"
          f"  Then: tools/mic_test.py compare {p.name}")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def mic_opts(s):
        s.add_argument("--device", default=None, help="see `devices`; 'monitor' = what the speakers play")
        s.add_argument("--backend", default="auto", choices=["auto", "sounddevice", "pulse", "alsa"])
        s.add_argument("--channel", type=int, default=None, help="one input channel (0 = left)")

    s = sub.add_parser("devices")
    s.add_argument("--backend", default="auto", choices=["auto", "sounddevice", "pulse", "alsa"])
    s.set_defaults(fn=cmd_devices)

    s = sub.add_parser("check", help="mic level check")
    mic_opts(s)
    s.add_argument("--seconds", type=float, default=10.0)
    s.add_argument("--set-volume", type=float, default=None, help="set the system input volume first (PipeWire)")
    s.set_defaults(fn=cmd_check)

    s = sub.add_parser("live", help="run the app on the mic and record the session")
    mic_opts(s)
    s.add_argument("--tracker", default="acoustic", help="acoustic (sensevoice-post, the app default) | text "
                   "(sensevoice, the low-power fallback)")
    s.add_argument("--engine", default=None, help="any engine name instead of --tracker")
    s.add_argument("--texts", default=None, help="limit to these text ids (comma separated)")
    s.add_argument("--program", default=None)
    s.add_argument("--label", default="", help="added to the session folder name")
    s.add_argument("--tr-overlay", default=None, metavar="PATH", help="local translation overlay (server --tr-overlay)")
    s.add_argument("--out", default=None, help="session folder (default data/live/<date-time>[-label])")
    s.add_argument("--port", type=int, default=8000)
    s.add_argument("--key", default=None, help="operator/debug key (default random)")
    s.add_argument("--low-power", default="auto", choices=["auto", "on", "off"])
    s.add_argument("--skip-check", action="store_true")
    s.add_argument("--no-open", action="store_true", help="don't open the debug page")
    s.set_defaults(fn=cmd_live)

    s = sub.add_parser("sessions")
    s.set_defaults(fn=cmd_sessions)

    s = sub.add_parser("timeline", help="what viewers saw")
    s.add_argument("session", nargs="?")
    s.add_argument("--asr", action="store_true", help="also print every ASR result")
    s.set_defaults(fn=cmd_timeline)

    s = sub.add_parser("compare", help="re-run the session audio through other engines, side by side")
    s.add_argument("session", nargs="?")
    s.add_argument("--engines", nargs="+", default=None,
                   help="engine specs (default: the other tracker), e.g. sensevoice qwen3-asr-0.6b")
    s.add_argument("--step", type=float, default=1.0)
    s.add_argument("--all", action="store_true", help="print every step, not only changes")
    s.add_argument("--rerun", action="store_true")
    s.set_defaults(fn=cmd_compare)

    s = sub.add_parser("align", help="forced alignment of the chanted text -> gt.json (GPU named by $SUTRA_ASR_GPU, else CPU)")
    s.add_argument("session")
    s.add_argument("text_id")
    s.add_argument("--start", type=float, default=0.0)
    s.add_argument("--end", type=float, default=None)
    s.add_argument("--segments", default=None, help="only segments a-b, e.g. 0-12")
    s.set_defaults(fn=cmd_align)

    a = ap.parse_args()
    try:
        a.fn(a)
    except KeyboardInterrupt:
        print()


if __name__ == "__main__":
    main()
