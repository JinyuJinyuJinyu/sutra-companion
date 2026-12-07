"""Model size ladder: how small can the ASR model get before the tracker suffers (docs/ASR_EVAL.md §10).

  dumps   Run every rung over dev and/or test recordings with the arrival clock (asr_run --clock arrival:
          tracker metrics independent of machine load), one engine per process, skipping complete dumps.
          GPU jobs are started only while the sum of their VRAM estimates fits the budget of each GPU, any job
          only while >= --ram-reserve GB (default 8) of MemAvailable would remain, and at most --max-big
          (default 2) large-RSS models run at once (the box is shared).
  bench   Resource bench, one engine per process on a fixed clip (default 2 min of temple chanting):
          CPU-only (all GPUs hidden, 4 threads) and GPU. Appends to data/asr_out/ladder_bench.jsonl:
          load time, RTF, final-lag (compute added to each final, p50/p95), peak RSS, peak VRAM, load avg.
  table   Markdown ladder table: params/disk (LADDER), bench numbers, tracker scores (tools/asr_score.py)
          on dev and test.

  PYTHONPATH=. python tools/asr_ladder.py dumps --split dev test
  PYTHONPATH=. python tools/asr_ladder.py bench --device cpu gpu
  PYTHONPATH=. python tools/asr_ladder.py table

GPU rungs run on exactly one GPU, named by its NVML UUID in $SUTRA_ASR_GPU (`nvidia-smi -L` lists them;
a UUID, not an index, because CUDA and nvidia-smi number devices differently). With it unset, GPU rungs
refuse to run (dumps skips them, bench reports them) and CPU rungs still run; jobs never fall back to the
default CUDA device. On the user's machine it is set to the RTX 3060 12 GB (shared with the system ollama
service, which loads ~5.1 GB on demand); the machine's GTX 1060 is never used, not even for speed tests
(user's instruction, 2026-12-06: slow and hot). GPU speed numbers in docs/ASR_EVAL.md are RTX 3060 numbers;
CPU RTF is measured with all GPUs hidden.

  SUTRA_ASR_GPU=GPU-xxxxxxxx-... PYTHONPATH=. python tools/asr_ladder.py dumps --split dev
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))
OUT = ROOT / "data" / "asr_out"
ARRIVAL = OUT / "arrival"
BENCH = OUT / "ladder_bench.jsonl"
PY = sys.executable
GPU = "gpu"            # Rung.gpu marker: needs the GPU named by $SUTRA_ASR_GPU (see the module docstring)


def gpu_uuid() -> str | None:
    """NVML UUID of the one GPU ladder jobs may use, or None (then GPU rungs do not run)."""
    u = os.environ.get("SUTRA_ASR_GPU", "").strip()
    return u if u.startswith(("GPU-", "MIG-")) else None


@dataclass
class Rung:
    spec: str             # asr_run engine spec used for the tracker dumps
    model: str            # what it is
    params_m: float       # parameters (millions), counted from the weight files (whisper: model card)
    disk_mb: int          # weight files as loaded
    runtime: str          # runtime + precision as run on the GPU (or CPU for sherpa)
    gpu: str | None       # GPU UUID for the dumps (always the 3060); None = CPU only
    vram_gb: float = 0.0  # scheduling estimate (whole process, incl. CUDA context)
    rss_gb: float = 0.5   # scheduling estimate: peak RSS (observed)
    cpu_kw: str = ""      # extra spec kwargs for the CPU bench (threads)
    note: str = ""


# Ordered small -> large. Params/disk from the files in ~/.cache (tools/asr_ladder.py docstring); sherpa
# int8 ONNX: initializer element count.
LADDER: list[Rung] = [
    Rung("zipformer-ctc-small", "Zipformer CTC small zh (2025-07)", 48.5, 60, "sherpa-onnx int8 CPU", None,
         cpu_kw="num_threads={threads}"),
    Rung("zipformer-multi", "Zipformer transducer streaming multi-zh-hans (2023-12)", 67.1, 73,
         "sherpa-onnx int8 CPU, streaming", None, cpu_kw="num_threads={threads}"),
    Rung("zipformer-streaming", "Zipformer transducer streaming zh (2025-06)", 156.1, 160,
         "sherpa-onnx int8 CPU, streaming", None, cpu_kw="num_threads={threads}"),
    Rung("paraformer-streaming", "Paraformer streaming zh-en", 216.4, 226, "sherpa-onnx int8 CPU, streaming", None,
         cpu_kw="num_threads={threads}"),
    Rung("sensevoice@partial_every_s=None", "SenseVoiceSmall (default engine)", 234.0, 228, "sherpa-onnx int8 CPU",
         None, cpu_kw="num_threads={threads}"),
    Rung("sensevoice@left_context_s=1.5,partial_every_s=None", "SenseVoiceSmall + 1.5 s left context", 234.0, 228,
         "sherpa-onnx int8 CPU", None, cpu_kw="num_threads={threads}", note="same model, ~1.5x compute"),
    Rung("funasr-sensevoice", "SenseVoiceSmall fp32", 234.0, 893, "FunASR torch fp32", GPU, 1.3, rss_gb=2.5),
    Rung("whisper-tiny@compute_type=float32", "Whisper tiny", 39, 72, "faster-whisper fp32", GPU, 0.6, rss_gb=0.7),
    Rung("whisper-base@compute_type=float32", "Whisper base", 74, 138, "faster-whisper fp32", GPU, 0.8, rss_gb=0.9),
    Rung("whisper-small@compute_type=float32", "Whisper small", 244, 461, "faster-whisper fp32", GPU, 1.6, rss_gb=1.6),
    Rung("paraformer-large", "SeACo-Paraformer-large", 247.3, 944, "FunASR torch fp32", GPU, 1.3, rss_gb=3.7),
    Rung("dolphin-small", "Dolphin small (zh-CN)", 372.3, 1421, "dolphin torch fp32", GPU, 2.3, rss_gb=3.8),
    Rung("firered-ctc", "FireRedASR2-AED encoder + CTC head (no decoder)", 721.6, 4512, "torch bf16", GPU, 2.1,
         note="greedy CTC; the attention decoder is not loaded", rss_gb=4.2),
    Rung("whisper-medium@compute_type=float32", "Whisper medium", 769, 1457, "faster-whisper fp32", GPU, 3.6, rss_gb=4.0),
    Rung("qwen3-asr-0.6b", "Qwen3-ASR-0.6B", 782.4, 1492, "transformers bf16", GPU, 1.9, rss_gb=3.0),
    Rung("whisper-large-v3-turbo", "Whisper large-v3-turbo", 809, 1542, "faster-whisper fp16", GPU, 2.4, rss_gb=2.0),
    Rung("fun-asr-nano", "Fun-ASR-Nano-2512", 829.8, 1583, "transformers bf16", GPU, 2.7, rss_gb=3.1),
    Rung("firered-aed", "FireRedASR2-AED", 1182.8, 4512, "torch bf16, beam 3", GPU, 2.9, rss_gb=5.9),
    Rung("whisper-large-v3", "Whisper large-v3", 1550, 2944, "faster-whisper fp16", GPU, 3.9, rss_gb=3.5),
    Rung("qwen3-asr-1.7b", "Qwen3-ASR-1.7B", 2038.1, 3887, "transformers bf16", GPU, 5.3, rss_gb=5.8),
]
# not size rungs: other trackers on a ladder model, scored and shown in the table only (dumps made by their owner)
TRACKER_ROWS: list[Rung] = [
    Rung("sensevoice-post", "SenseVoiceSmall posteriors + st1's acoustic tracker (4 s window / 1 s hop)", 234.0, 228,
         "onnxruntime int8 CPU", None, cpu_kw="num_threads={threads}", note="st1"),
]
BY_SPEC = {r.spec: r for r in LADDER + TRACKER_ROWS}
GPU_BUDGET_GB = 6.5      # sum of VRAM estimates of concurrent GPU jobs
CPU_JOBS = 3
RAM_RESERVE_GB = 8.0   # keep this much MemAvailable for everyone else on the box
MAX_BIG = 2            # at most this many jobs with rss_gb >= 2 at once


def recs_for(split: str) -> list[str]:
    from asr_score import partial_recs, split_recs

    gt, neg = split_recs(split)
    return gt + neg + list(partial_recs(split))


def complete(rec: str, spec: str) -> bool:
    """Dump finished (has its _summary line) and newer than the audio (test clips may be re-cut)."""
    p = ARRIVAL / f"{rec}.{spec}.jsonl"
    wav = ROOT / "data" / "audio" / f"{rec}.wav"
    if not p.exists() or (wav.exists() and p.stat().st_mtime < wav.stat().st_mtime):
        return False
    with open(p, "rb") as f:
        f.seek(max(0, p.stat().st_size - 4096))
        return b'{"_summary"' in f.read()


def running_specs() -> set[str]:
    """Engine specs of asr_run processes alive right now (any session), from /proc."""
    out = set()
    for pid in os.listdir("/proc"):
        if not pid.isdigit():
            continue
        try:
            argv = open(f"/proc/{pid}/cmdline", "rb").read().split(b"\0")
        except OSError:
            continue
        if not any(a.endswith(b"asr_run.py") or a == b"tools.asr_run" for a in argv) or b"--engines" not in argv:
            continue
        i = argv.index(b"--engines") + 1
        while i < len(argv) and argv[i] and not argv[i].startswith(b"--"):
            out.add(argv[i].decode())
            i += 1
    return out


def gpu_free_mb(idx: str) -> int:
    q = subprocess.run(["nvidia-smi", "-i", str(idx), "--query-gpu=memory.free", "--format=csv,noheader,nounits"],
                       capture_output=True, text=True, env={**os.environ, "CUDA_DEVICE_ORDER": "PCI_BUS_ID"})
    try:
        return int(q.stdout.strip().splitlines()[0])
    except (ValueError, IndexError):
        return 0


def asr_vram_gb(idx: str) -> float:
    """GPU memory held right now by asr_run processes (any session) on GPU idx, from NVML via nvidia-smi."""
    q = subprocess.run(["nvidia-smi", "-i", str(idx), "--query-compute-apps=pid,used_memory",
                        "--format=csv,noheader,nounits"], capture_output=True, text=True)
    tot = 0
    for ln in q.stdout.strip().splitlines():
        try:
            pid, mb = (int(v) for v in ln.split(","))
            argv = open(f"/proc/{pid}/cmdline", "rb").read()
        except (ValueError, OSError):
            continue
        if b"asr_run" in argv or b"asr_ladder" in argv:
            tot += mb
    return tot / 1024


def mem_available_gb() -> float:
    for ln in open("/proc/meminfo"):
        if ln.startswith("MemAvailable:"):
            return int(ln.split()[1]) / 2**20
    return 0.0


def job_env(gpu: str | None, threads: int = 4) -> dict:
    env = {**os.environ, "PYTHONPATH": str(ROOT), "CUDA_DEVICE_ORDER": "PCI_BUS_ID",
           "CUDA_VISIBLE_DEVICES": "" if gpu is None else str(gpu),
           "OMP_NUM_THREADS": str(threads), "MKL_NUM_THREADS": str(threads)}
    return env


def cmd_dumps(a) -> None:
    rungs = [BY_SPEC[s] for s in a.engines] if a.engines else LADDER
    uuid = gpu_uuid()
    if uuid is None and any(r.gpu for r in rungs):
        print("SUTRA_ASR_GPU is not set (NVML UUID, see nvidia-smi -L): skipping the GPU rungs "
              + " ".join(r.spec for r in rungs if r.gpu), flush=True)
        rungs = [r for r in rungs if not r.gpu]
    jobs = [(r, split) for split in a.split for r in rungs]     # all dev jobs first
    logs = OUT / "ladder_logs"
    logs.mkdir(parents=True, exist_ok=True)
    running: list[tuple[subprocess.Popen, Rung, str]] = []
    started: dict[int, float] = {}
    pending = list(jobs)
    print(f"{len(pending)} jobs", flush=True)
    while pending or running:
        for p, r, split in list(running):
            if p.poll() is not None:
                running.remove((p, r, split))
                print(f"{time.strftime('%H:%M:%S')} done  {r.spec} [{split}] exit={p.returncode}", flush=True)
        busy = running_specs()
        for job in list(pending):
            r, split = job
            if r.spec in busy:                         # another process is writing these dumps
                continue
            todo = [rec for rec in recs_for(split) if not complete(rec, r.spec)]
            if not todo:
                pending.remove(job)
                continue
            if r.gpu is None:
                if sum(1 for _, q, _ in running if q.gpu is None) >= a.cpu_jobs:
                    continue
            else:
                used = max(sum(q.vram_gb for _, q, _ in running if q.gpu), asr_vram_gb(uuid))
                if used + r.vram_gb > GPU_BUDGET_GB or gpu_free_mb(uuid) < (r.vram_gb + 0.4) * 1024:
                    continue
            big = {x for x in busy if x in BY_SPEC and BY_SPEC[x].rss_gb >= 2}   # incl. jobs not started here
            if r.rss_gb >= 2 and len(big) >= a.max_big:
                continue
            loading = sum(q.rss_gb for p, q, _ in running if time.time() - started[p.pid] < 120)
            if mem_available_gb() - loading - r.rss_gb < a.ram_reserve:
                continue
            log = open(logs / f"{r.spec}.{split}.log", "a")
            p = subprocess.Popen([PY, "tools/asr_run.py", "--clock", "arrival", "--out", str(ARRIVAL),
                                  "--engines", r.spec, "--recs", *todo], cwd=ROOT, env=job_env(uuid if r.gpu else None),
                                 stdout=log, stderr=subprocess.STDOUT)
            running.append((p, r, split))
            started[p.pid] = time.time()
            pending.remove(job)
            busy.add(r.spec)
            print(f"{time.strftime('%H:%M:%S')} start {r.spec} [{split}] {len(todo)} recs {'gpu' if r.gpu else 'cpu'}", flush=True)
            time.sleep(20)                             # let it allocate before the next VRAM check
        time.sleep(10)
    print("all done", flush=True)


# ---------------------------------------------------------------- bench

def bench_one(spec: str, device: str, clip: str, threads: int) -> dict:
    """In a fresh process: load the engine, stream the clip in real-time-sized blocks (wall clock)."""
    import numpy as np

    import asr_run
    from asr_run import MemWatch, parse_variant, run_one

    from sutra_companion.asr import get_engine
    from sutra_companion.asr.base import SAMPLE_RATE
    from sutra_companion.asr.sources import load_audio

    rec, start, dur = clip.split(":")
    x = load_audio(str(ROOT / "data" / "audio" / f"{rec}.wav"))
    x = x[int(float(start) * SAMPLE_RATE): int((float(start) + float(dur)) * SAMPLE_RATE)]
    x = np.concatenate([x, np.zeros(int(1.5 * SAMPLE_RATE), np.float32)])
    asr_run.MEM = MemWatch()
    load0 = os.getloadavg()[0]
    name, kw = parse_variant(spec)
    if "torch" in sys.modules or name not in ("zipformer-ctc-small", "zipformer-multi", "zipformer-streaming",
                                              "paraformer-streaming", "sensevoice", "sensevoice-post"):
        try:
            import torch

            torch.set_num_threads(threads)
        except ImportError:
            pass
    t = time.perf_counter()
    eng = get_engine(name, **kw)
    load_s = time.perf_counter() - t
    tmp = OUT / "ladder_logs" / f"bench.{os.getpid()}.jsonl"
    tmp.parent.mkdir(parents=True, exist_ok=True)
    s = run_one(eng, x, str(tmp), "wall")
    lags = []
    for ln in tmp.read_text(encoding="utf-8").splitlines():
        d = json.loads(ln)
        if d.get("is_final") and d.get("text") and "t_arrive" in d:
            lags.append(d["t_emit"] - d["t_arrive"])
    tmp.unlink()
    return {"spec": spec, "device": device, "clip": clip, "threads": threads, "load_s": round(load_s, 1),
            "rtf": s["rtf"], "lag_p50": round(float(np.median(lags)), 3) if lags else None,
            "lag_p95": round(float(np.percentile(lags, 95)), 3) if lags else None,
            "peak_rss_mb": s.get("peak_rss_mb"), "peak_vram_mb": s.get("peak_vram_mb"),
            "load_avg": [round(load0, 1), round(os.getloadavg()[0], 1)], "time": time.strftime("%Y-%m-%d %H:%M")}


def cmd_bench(a) -> None:
    rungs = [BY_SPEC[s] for s in a.engines] if a.engines else LADDER
    for r in rungs:
        for dev in a.device:
            if dev == "gpu" and r.gpu is None:
                continue
            spec = r.spec
            if dev == "cpu":
                spec = spec.replace("@compute_type=float32", "")   # CTranslate2 CPU default: int8
                if r.cpu_kw:
                    spec += ("," if "@" in spec else "@") + r.cpu_kw.format(threads=a.threads)
                gpu = None
            else:
                gpu = gpu_uuid()
                if gpu is None:
                    print(f"  skip {spec} on gpu: SUTRA_ASR_GPU is not set (NVML UUID, see nvidia-smi -L)", flush=True)
                    continue
            print(f"{time.strftime('%H:%M:%S')} bench {spec} on {dev} (gpu={gpu})", flush=True)
            p = subprocess.run([PY, __file__, "_bench1", "--spec", spec, "--device", dev, "--clip", a.clip,
                                "--threads", str(a.threads)], cwd=ROOT, env=job_env(gpu, a.threads),
                               capture_output=True, text=True, timeout=a.timeout)
            line = [ln for ln in p.stdout.splitlines() if ln.startswith("{")]
            if p.returncode != 0 or not line:
                print(f"  FAILED: {p.stderr.strip().splitlines()[-1:]}", flush=True)
                continue
            d = json.loads(line[-1])
            d["rung"] = r.spec
            d["gpu_index"] = gpu
            with open(BENCH, "a") as f:
                f.write(json.dumps(d) + "\n")
            print(f"  rtf={d['rtf']} lag p50/p95={d['lag_p50']}/{d['lag_p95']} rss={d['peak_rss_mb']}MB "
                  f"vram={d['peak_vram_mb']}MB load={d['load_avg']}", flush=True)


# ---------------------------------------------------------------- table

def score_split(split: str, specs: list[str], jobs: int) -> dict[str, dict]:
    """asr_score per engine, `jobs` processes at a time; a cached score is reused unless a dump is newer."""
    d = OUT / "ladder_logs" / "score"
    d.mkdir(parents=True, exist_ok=True)
    recs = recs_for(split)
    todo = []
    for spec in specs:
        j = d / f"{split}.{spec}.json"
        dumps = [p.stat().st_mtime for rec in recs if (p := ARRIVAL / f"{rec}.{spec}.jsonl").exists()]
        # GT and OOC-mask edits change the score without a rerun
        refs = [p.stat().st_mtime for rec in recs for ext in ("gt.json", "ooc.json")
                if (p := ROOT / "data" / "audio" / f"{rec}.{ext}").exists()]
        newest = max(dumps + refs) if dumps else 0.0
        if newest and (not j.exists() or j.stat().st_mtime < newest):
            todo.append((spec, j))
    procs: list[tuple[subprocess.Popen, str]] = []
    while todo or procs:
        while todo and len(procs) < jobs:
            spec, j = todo.pop(0)
            log = open(d / f"{split}.{spec}.log", "w")
            procs.append((subprocess.Popen([PY, "tools/asr_score.py", spec, "--split", split, "--out", str(ARRIVAL),
                                            "--json", str(j)], cwd=ROOT, env=job_env(None), stdout=log,
                                           stderr=subprocess.STDOUT), spec))
        for p, spec in list(procs):
            if p.poll() is not None:
                procs.remove((p, spec))
                if p.returncode:
                    print(f"asr_score failed for {spec} [{split}], see {d / f'{split}.{spec}.log'}", file=sys.stderr)
        time.sleep(1)
    out = {}
    for spec in specs:
        j = d / f"{split}.{spec}.json"
        if j.exists():
            out[spec] = json.loads(j.read_text())[0]
    return out


def cmd_table(a) -> None:
    import numpy as np

    bench: dict[tuple[str, str], dict] = {}
    if BENCH.exists():
        for ln in BENCH.read_text().splitlines():
            d = json.loads(ln)
            if d["device"] == "cpu" and d.get("threads", 4) != 4:     # the table compares 4-thread CPU runs
                continue
            key = (d["rung"], "cpu" if d["device"] == "cpu" else "gpu")
            bench[key] = d                                  # latest wins
    rows_ = LADDER + TRACKER_ROWS
    scores = {split: score_split(split, [r.spec for r in rows_], a.jobs) for split in a.split}
    from asr_score import SLOW_CPM, chant_rate, split_recs

    n_gt = {s: len(split_recs(s)[0]) for s in a.split}
    slow = {s: {rec for rec in split_recs(s)[0] if chant_rate(rec) < SLOW_CPM} for s in a.split}
    mean = lambda v: float(np.mean(v)) if v else float("nan")    # noqa: E731
    med = lambda v: float(np.median(v)) if v else float("nan")   # noqa: E731
    f2 = lambda v, fmt="%.2f": "–" if v is None or v != v else fmt % v   # noqa: E731
    hdr = ["rung", "params M", "disk MB", "runtime"]
    for s in a.split:
        hdr += [f"{s} acc"]
        if slow[s]:
            hdr += [f"{s} acc recitation ({n_gt[s] - len(slow[s])}) / slow ({len(slow[s])})"]
        hdr += [f"{s} wrong", f"{s} lat_med", f"{s} OOC fd"]
    hdr += ["RTF CPU (4 thr)", "RTF RTX 3060", "final lag p95 GPU / CPU s", "peak RSS GB GPU / CPU run",
            "peak VRAM GB"]
    print("| " + " | ".join(hdr) + " |")
    print("|" + "---|" * len(hdr))
    for r in rows_:
        row = [r.spec.replace("@partial_every_s=None", "").replace(",partial_every_s=None", "")
               .replace("@compute_type=float32", ""), f"{r.params_m:.0f}", str(r.disk_mb), r.runtime]
        rss = vram = 0
        for s in a.split:
            sc = scores[s].get(r.spec)
            if not sc or not sc["acc"]:
                row += ["·"] * (5 if slow[s] else 4)
                continue
            m = mean(list(sc["acc"].values()))
            done = len(sc["acc"]) == n_gt[s]
            row += [f"**{m:.3f}**" if done else f"({m:.3f}, {len(sc['acc'])}/{n_gt[s]})"]
            if slow[s]:
                fast_acc = [v for k, v in sc["acc"].items() if k not in slow[s]]
                slow_acc = [v for k, v in sc["acc"].items() if k in slow[s]]
                row += [f"{f2(mean(fast_acc), '%.3f')} / {f2(mean(slow_acc), '%.3f')}"]
            row += [str(sc["wrong"]), f2(med(sc["lat_med"]), "%.1f"), f2(mean(sc["fd"]))]
            rss, vram = max(rss, sc["rss"]), max(vram, sc["vram"])
        bc = bench.get((r.spec, "cpu"))
        bg = bench.get((r.spec, "gpu")) if r.gpu else None
        row += [f2(bc and bc["rtf"]), f2(bg and bg["rtf"]),
                f"{f2(bg and bg['lag_p95'])} / {f2(bc and bc['lag_p95'])}"]
        # the bench ran each config alone: prefer it over the dump summaries (which mix configs)
        gb = lambda b: "–" if not b else f"{(b.get('peak_rss_mb') or 0) / 1024:.1f}"   # noqa: E731
        if r.gpu is None:
            rss_s = gb(bc) if bc else f"{rss / 1024:.1f}"
        else:
            rss_s = f"{gb(bg) if bg else f'{rss / 1024:.1f}'} / {gb(bc)}"
        if bg:
            vram = bg.get("peak_vram_mb") or 0
        row += [rss_s, f"{vram / 1024:.1f}" if vram else "0"]
        print("| " + " | ".join(row) + " |")


def main() -> None:
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    d = sub.add_parser("dumps")
    d.add_argument("--split", nargs="+", default=["dev", "test"])
    d.add_argument("--engines", nargs="+", help="subset of LADDER specs")
    d.add_argument("--cpu-jobs", type=int, default=CPU_JOBS)
    d.add_argument("--max-big", type=int, default=MAX_BIG, help="concurrent jobs with rss_gb >= 2")
    d.add_argument("--ram-reserve", type=float, default=RAM_RESERVE_GB, help="GB of MemAvailable to leave free")
    b = sub.add_parser("bench")
    b.add_argument("--device", nargs="+", default=["cpu", "gpu"])
    b.add_argument("--engines", nargs="+")
    b.add_argument("--clip", default="heart_sutra-lay1_temple:0:120", help="rec:start_s:dur_s")
    b.add_argument("--threads", type=int, default=4)
    b.add_argument("--timeout", type=int, default=3600)
    b1 = sub.add_parser("_bench1")
    b1.add_argument("--spec")
    b1.add_argument("--device")
    b1.add_argument("--clip")
    b1.add_argument("--threads", type=int)
    t = sub.add_parser("table")
    t.add_argument("--split", nargs="+", default=["dev", "test"])
    t.add_argument("--jobs", type=int, default=3, help="asr_score processes at a time")
    a = ap.parse_args()
    if a.cmd == "dumps":
        cmd_dumps(a)
    elif a.cmd == "bench":
        cmd_bench(a)
    elif a.cmd == "_bench1":
        print(json.dumps(bench_one(a.spec, a.device, a.clip, a.threads)), flush=True)
    else:
        cmd_table(a)


if __name__ == "__main__":
    main()
