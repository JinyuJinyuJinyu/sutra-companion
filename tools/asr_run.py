"""Run ASR engines over recordings and dump event streams to data/asr_out/<rec>.<engine>.jsonl.

    PYTHONPATH=. python tools/asr_run.py --engines sensevoice paraformer-streaming --recs heart_sutra-lay1
    PYTHONPATH=. python tools/asr_run.py --engines all --recs all

Each line is one AsrEvent (base.AsrEvent.to_dict) plus:
  t_emit  simulated stream time (s) at which the event would be available if audio arrived in real time
          and this machine ran the engine single-threaded: clock = max(clock, chunk arrival) on every
          chunk pull, + measured compute between pulls/yields.
  wall    cumulative engine compute (s) so far.
  t_arrive  stream time of the newest audio the engine had been given when it emitted the event (the
          emit time on an infinitely fast machine). With --clock arrival, t_emit = t_arrive: tracker
          metrics then measure transcript content + segmentation latency only, independent of machine
          load (compute cost is still reported as RTF). Use --out to keep such dumps apart.
A trailing {"_summary": {...}} line holds audio duration, total compute, RTF, and the process's peak RSS
and peak GPU memory so far (nvidia-smi per-process figure, CUDA context included). Run one engine per
process when the memory numbers matter.

Engine variants: NAME[@key=value,...], e.g. sensevoice@max_seg_s=2.0 or whisper-large-v3@gate=none.
The variant string is used verbatim in the output file name.
"""
from __future__ import annotations

import argparse
import glob
import json
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from sutra_companion.asr import available_engines, get_engine  # noqa: E402
from sutra_companion.asr.base import SAMPLE_RATE  # noqa: E402
from sutra_companion.asr.sources import array_source, load_audio  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), "..")
AUDIO = os.path.join(ROOT, "data", "audio")
OUT = os.path.join(ROOT, "data", "asr_out")
BLOCK_S = 0.1


class MemWatch:
    """Peak RSS (ru_maxrss) and peak per-process GPU memory (NVML, includes the CUDA context)."""

    def __init__(self, every_s: float = 0.2):
        import threading

        self.peak_vram_mb = 0.0
        self._stop = False
        try:
            import pynvml

            pynvml.nvmlInit()
            self._nv = pynvml
            self._h = [pynvml.nvmlDeviceGetHandleByIndex(i) for i in range(pynvml.nvmlDeviceGetCount())]
        except Exception:
            self._nv = None
        self._t = threading.Thread(target=self._run, args=(every_s,), daemon=True)
        self._t.start()

    def vram_mb(self) -> float:
        if not self._nv:
            return 0.0
        pid, tot = os.getpid(), 0
        for h in self._h:
            try:
                procs = self._nv.nvmlDeviceGetComputeRunningProcesses(h)
            except Exception:
                continue
            tot += sum((p.usedGpuMemory or 0) for p in procs if p.pid == pid)
        return tot / 2**20

    def _run(self, every_s: float) -> None:
        while not self._stop:
            self.peak_vram_mb = max(self.peak_vram_mb, self.vram_mb())
            time.sleep(every_s)

    @staticmethod
    def peak_rss_mb() -> float:
        import resource

        return resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024


MEM: MemWatch | None = None


def parse_variant(spec: str) -> tuple[str, dict]:
    name, _, rest = spec.partition("@")
    kw: dict = {}
    for item in filter(None, rest.split(",")):
        k, v = item.split("=", 1)
        for conv in (int, float):
            try:
                v = conv(v)
                break
            except ValueError:
                pass
        if v in ("None", "none") and k != "gate":
            v = None
        elif v in ("True", "False"):
            v = v == "True"
        kw[k] = v
    return name, kw


def run_one(engine, x, out_path: str, clock_mode: str = "wall") -> dict:
    clock = 0.0          # simulated stream time
    wall = 0.0           # engine compute
    pos = [0]            # samples handed to the engine
    arrive = [0.0]       # arrival time of the newest chunk handed to the engine
    last = [time.perf_counter()]

    def src():
        nonlocal clock, wall
        for i, chunk in enumerate(array_source(x, block_s=BLOCK_S)):
            now = time.perf_counter()
            dt = now - last[0]
            wall += dt
            clock += dt
            clock = max(clock, (i + 1) * BLOCK_S)   # chunk i is available at its end time
            pos[0] += len(chunk)
            arrive[0] = (i + 1) * BLOCK_S
            last[0] = time.perf_counter()
            yield chunk

    n_final = n_partial = 0
    with open(out_path, "w", encoding="utf-8") as f:
        last[0] = time.perf_counter()
        for ev in engine.stream(src()):
            now = time.perf_counter()
            dt = now - last[0]
            wall += dt
            clock += dt
            d = ev.to_dict()
            d["t_emit"] = round(clock if clock_mode == "wall" else arrive[0], 3)
            d["t_arrive"] = round(arrive[0], 3)
            d["wall"] = round(wall, 3)
            f.write(json.dumps(d, ensure_ascii=False) + "\n")
            n_final += ev.is_final
            n_partial += not ev.is_final
            last[0] = time.perf_counter()
        wall += time.perf_counter() - last[0]
        dur = len(x) / SAMPLE_RATE
        summ = {"audio_s": round(dur, 3), "compute_s": round(wall, 3), "rtf": round(wall / dur, 4),
                "finals": n_final, "partials": n_partial}
        if MEM:
            summ.update(peak_rss_mb=round(MEM.peak_rss_mb()), peak_vram_mb=round(max(MEM.peak_vram_mb, MEM.vram_mb())))
        f.write(json.dumps({"_summary": summ}) + "\n")
    return summ


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engines", nargs="+", required=True, help=f"names/variants; 'all' = {available_engines()[1:]}")
    ap.add_argument("--recs", nargs="+", default=["all"], help="recording stems in data/audio (or 'all')")
    ap.add_argument("--pad", type=float, default=1.5, help="seconds of trailing silence to flush engines")
    ap.add_argument("--clock", default="wall", choices=["wall", "arrival"], help="t_emit: simulated live time "
                    "incl. measured compute (wall) or audio arrival time only (arrival)")
    ap.add_argument("--out", default=OUT, help="output directory")
    a = ap.parse_args()
    global MEM
    MEM = MemWatch()
    os.makedirs(a.out, exist_ok=True)
    recs = a.recs
    if recs == ["all"]:
        recs = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(AUDIO, "*.wav")))
    engines = available_engines()[1:] if a.engines == ["all"] else a.engines
    for spec in engines:
        name, kw = parse_variant(spec)
        t = time.perf_counter()
        eng = get_engine(name, **kw)
        print(f"[{spec}] loaded in {time.perf_counter() - t:.1f}s  rss={MEM.peak_rss_mb():.0f}MB "
              f"vram={MEM.vram_mb():.0f}MB", flush=True)
        for rec in recs:
            x = load_audio(os.path.join(AUDIO, rec + ".wav"))
            if a.pad:
                import numpy as np

                x = np.concatenate([x, np.zeros(int(a.pad * SAMPLE_RATE), np.float32)])
            out = os.path.join(a.out, f"{rec}.{spec}.jsonl")
            s = run_one(eng, x, out, a.clock)
            print(f"  {rec:34s} rtf={s['rtf']:.3f} finals={s['finals']} partials={s['partials']} "
                  f"rss={s.get('peak_rss_mb')}MB vram={s.get('peak_vram_mb')}MB", flush=True)
        del eng
        if "torch" in sys.modules:
            import torch

            if torch.cuda.is_available():
                torch.cuda.empty_cache()


if __name__ == "__main__":
    main()
