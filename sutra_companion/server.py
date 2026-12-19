"""Chanting follower server: audio -> ASR -> tracker -> WebSocket viewers.

One listening machine (laptop near the master or the PA) serves any number of viewers on the LAN.
Each viewer opens http://<ip>:8000/ on a phone and picks a language.

  python -m sutra_companion.server --mic [--engine default]          live
  python -m sutra_companion.server --mic --record --open             live, recorded to data/live/<time>/,
                                                                 debug page opened in the browser
  python -m sutra_companion.server --file chant.wav [--engine ...]   file, played in real time
  python -m sutra_companion.server --replay data/asr_out/x.jsonl     replay dumped ASR events (no ASR deps)
  python -m sutra_companion.server --sim heart_sutra --level medium  simulated ASR (UI demo, no audio)
Options: --program morning_service (sequential service) | --texts a,b,c | --corpus DIR
The operator page /operator?key=<printed key> gives manual prev/next/goto, which re-anchors the tracker.
The debug page /debug?key=<same key> shows the mic level, what the ASR hears, the tracker's estimate and
what viewers see, and takes timestamped notes (tools/mic_test.py wraps all this for laptop-mic tests).
"""
from __future__ import annotations

import argparse
import asyncio
import json
import os
import random
import secrets
import socket
import threading
import time
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, JSONResponse

from .corpus import CORPUS_DIR, RefIndex, apply_overlay, load_program, load_texts, program_texts
from .live import LiveTap
from .phonetics import chant_reading
from .tracker import Follower, Position

WEB = Path(__file__).resolve().parent / "web"

try:
    from opencc import OpenCC
    _t2s = OpenCC("t2s").convert
except Exception:  # noqa: BLE001  simplified display is optional
    def _t2s(x: str) -> str:
        return x


class Session:
    """One listening session: tracker-follower + clock + viewer messages. Thread-safe."""

    def __init__(self, index: RefIndex, title: str = "", speed: float = 1.0):
        self.index = index
        self.fol = Follower(index)
        self.lock = threading.Lock()
        self.mode = "auto"          # auto | manual
        self.title = title
        self.speed = speed
        self.t0 = time.time()
        self.listeners: list = []   # callables(msg: dict)
        self.last_asr = ""
        self.status = "listening"
        self._last_key: tuple | None = None
        self._last_msg: dict | None = None     # served to HTTP/WS without taking the lock
        self._readings_cache: dict[tuple[str, int], str] = {}
        self.tap: LiveTap | None = None          # debug page feed + session recording

    def clock(self) -> float:
        """Current position on the audio timeline (seconds since the stream started)."""
        return (time.time() - self.t0) * self.speed

    def start_clock(self) -> None:
        self.t0 = time.time()

    # ---------------------------------------------------------------- inputs
    def on_asr(self, ev) -> None:
        if self.tap:
            self.tap.on_asr(ev)
        with self.lock:
            self.last_asr = ev.text if not ev.is_final else ev.text or self.last_asr
            if self.mode == "manual":
                if ev.is_final:
                    self.fol.tracker.feed(ev)    # keep tracking so "auto" resumes in sync
            elif ev.is_final:
                pos = self.fol.tracker.feed(ev)
                self.fol.on_position(pos, ev.t_end)
                if pos is not None:
                    self.status = "lost" if pos.lost else (
                        "following" if self.fol.display.shown is not None else "listening")
            else:
                self.fol.on_partial(ev)
        self.tick(force=True, partial=not ev.is_final)

    def end_of_stream(self) -> None:
        with self.lock:
            self.status = "ended"
            self.fol.predictor.freeze()
        self.tick(force=True)

    def tick(self, force: bool = False, partial: bool = False) -> None:
        """Called every ~250 ms and after events: push the (extrapolated) view if it changed."""
        with self.lock:
            view = self._view()
            key = (view.text_id, view.segment_index, view.repeat_index, view.char_offset) if view else None
            if not force and key == self._last_key:
                return
            self._last_key = key
            msg = self._snapshot(view, partial)
            self._last_msg = msg
            if self.tap:
                self._tap_track(view, msg, force)
            # schedule while holding the lock: the event loop sends in scheduling order, so a
            # ticker message can never overtake a newer ASR message
            for fn in list(self.listeners):
                fn(msg)

    def _tap_track(self, view: Position | None, msg: dict, force: bool) -> None:
        raw = self.fol.tracker.last
        raw_d = None
        if raw is not None:
            t = self.index.text_by_id[raw.text_id]
            raw_d = {"text_id": raw.text_id, "title": t.title, "segment_index": raw.segment_index,
                     "n_segments": len(t.segments), "char_offset": raw.char_offset,
                     "quality": round(raw.quality, 3), "confidence": round(raw.confidence, 3), "lost": raw.lost}
        shown = None
        if view is not None and msg.get("cur"):
            shown = {"text_id": view.text_id, "title": msg.get("title"), "segment_index": view.segment_index,
                     "n_segments": msg.get("n_segments"), "zh": msg["cur"].get("zh"),
                     "tr": msg["cur"].get("tr"), "lost": view.lost}
        self.tap.on_track(self.status if self.mode == "auto" else "manual", raw_d, shown, force)

    def _view(self) -> Position | None:
        if self.mode == "manual":
            return self.fol.display.shown
        return self.fol.view(self.clock(), predict=self.status != "lost")

    def control(self, action: str, text_id: str | None = None, segment_index: int | None = None) -> None:
        with self.lock:
            idx = self.index
            cur = self._view()
            if action == "auto":
                self.mode = "auto"
            elif action == "manual":
                self.mode = "manual"
            elif action in ("next", "prev", "goto"):
                if action == "goto":
                    target = self._flat_of(text_id, segment_index or 0, cur.flat if cur else 0)
                elif cur is None:
                    target = 0
                else:
                    # whole segments (all repetitions of a repeated line count as one step)
                    s, e = self._seg_bounds(cur.flat)
                    if action == "next":
                        target = e if e < idx.N else s
                    else:
                        target = self._seg_bounds(s - 1)[0] if s > 0 else 0
                if target is None:
                    return
                self.fol.anchor(target, self.clock())
                self.status = "following"
        self.tick(force=True)

    def _seg_bounds(self, flat: int) -> tuple[int, int]:
        """[start, end) of all repetitions of the segment containing `flat`."""
        uid = self.index.seg_uid
        s = e = flat
        while s > 0 and uid[s - 1] == uid[flat]:
            s -= 1
        while e < self.index.N and uid[e] == uid[flat]:
            e += 1
        return s, e

    def _flat_of(self, text_id: str | None, seg: int, near: int = 0) -> int | None:
        """First char of (text, segment); if a program has several copies, the one nearest `near`."""
        hits = [i for i, p in enumerate(self.index.pos)
                if p.text_id == text_id and p.segment_index == seg and p.char_offset == 0
                and p.repeat_index == 0]
        return min(hits, key=lambda i: abs(i - near)) if hits else None

    # ---------------------------------------------------------------- outputs
    def _seg_payload(self, text_id: str, si: int) -> dict | None:
        t = self.index.text_by_id.get(text_id)
        if t is None or not (0 <= si < len(t.segments)):
            return None
        seg = t.segments[si]
        key = (text_id, si)
        if key not in self._readings_cache:
            self._readings_cache[key] = (" ".join(chant_reading(seg.zh, t.readings)), _t2s(seg.zh))
        py, zh_s = self._readings_cache[key]
        return {"index": si, "id": seg.id, "zh": seg.zh, "zh_s": zh_s, "pinyin": py,
                "tr": seg.tr, "note": seg.note, "repeat": seg.repeat}

    def snapshot(self) -> dict:
        """Latest state for HTTP / new WebSocket clients. Uses the last broadcast message, so the
        event loop never waits on the tracker lock."""
        msg = self._last_msg
        if msg is not None:
            return msg
        with self.lock:
            return self._snapshot(self._view())

    def _snapshot(self, shown: Position | None, partial: bool = False) -> dict:
        msg: dict = {"type": "state", "mode": self.mode, "status": self.status,
                     "asr": self.last_asr[-60:], "partial": partial, "t": time.time()}
        if shown is not None:
            t = self.index.text_by_id[shown.text_id]
            si = shown.segment_index
            nxt = self._seg_payload(t.id, si + 1)
            if nxt is None:
                # next text in a sequential program (by position: a program may repeat a text)
                ti = int(self.index.text_idx[shown.flat])
                if self.index.sequential and ti + 1 < len(self.index.texts):
                    nt = self.index.texts[ti + 1]
                    first = self._seg_payload(nt.id, 0)
                    nxt = (first | {"title": nt.title}) if first else None
            msg.update({
                "text_id": t.id, "title": t.title, "category": t.category,
                "translations": {k: {kk: v.get(kk) for kk in ("translator", "status", "license")}
                                 for k, v in t.translations.items()},
                "n_segments": len(t.segments),
                "cur": self._seg_payload(t.id, si), "prev": self._seg_payload(t.id, si - 1), "next": nxt,
                "repeat_index": shown.repeat_index, "char_offset": shown.char_offset,
                "confidence": round(shown.confidence, 3),
            })
        return msg


# -------------------------------------------------------------------- input pipelines
def run_ticker(session: Session, period: float = 0.25) -> None:
    while True:
        time.sleep(period)
        try:
            session.tick()
        except Exception as e:  # noqa: BLE001  keep the UI clock alive
            print("tick error:", e)


def cpu_count() -> int:
    """CPUs this process may run on (respects taskset/containers where the OS reports it)."""
    try:
        return len(os.sched_getaffinity(0))
    except AttributeError:  # macOS / Windows
        return os.cpu_count() or 1


def parse_engine_spec(spec: str) -> tuple[str, dict]:
    """'sensevoice@left_context_s=1.5,partial_every_s=None' -> ('sensevoice', {...}), as tools/asr_run."""
    name, _, rest = spec.partition("@")
    kw: dict = {}
    for item in filter(None, rest.split(",")):
        k, _, v = item.partition("=")
        if v in ("None", "none") and k != "gate":     # whisper's gate=none is a mode name
            val = None
        elif v in ("True", "False"):
            val = v == "True"
        else:
            try:
                val = int(v)
            except ValueError:
                try:
                    val = float(v)
                except ValueError:
                    val = v
        kw[k.strip()] = val
    return name, kw


def asr_options(engine_name: str, low_power: str = "auto", ncpu: int | None = None) -> tuple[str, dict, str]:
    """(engine spec, engine kwargs, note) for this machine. Low-power mode (default on <= 2 CPUs) runs the
    SenseVoice *text* path on one thread without partial results: about 4x less compute than with partials,
    the same accuracy, ~0.1 s more delay (temple-mix recording). The default acoustic tracker (sensevoice-post)
    re-decodes a 4 s window every second, so on a low-power machine 'default' falls back to that text path.
    Explicitly named engines other than sensevoice are left as they are."""
    name = parse_engine_spec(engine_name)[0]
    ncpu = ncpu or cpu_count()
    on = low_power == "on" or (low_power == "auto" and ncpu <= 2)
    if not on or name not in ("default", "sensevoice"):
        return engine_name, {}, ""
    from .asr import TEXT_ENGINE
    spec = TEXT_ENGINE if name == "default" else engine_name
    return spec, {"num_threads": 1, "partial_every_s": None}, \
        f"low-power ASR: SenseVoice text tracker, 1 thread, no partials ({ncpu} CPUs)"


def run_asr(session: Session, engine_name: str, source, engine_kw: dict | None = None) -> None:
    from .asr import get_engine  # lazy: needs st3's engines
    name, kw = parse_engine_spec(engine_name)
    eng = get_engine(name, **{**(engine_kw or {}), **kw})
    if session.tap:
        source = session.tap.wrap(source)
    session.start_clock()
    for ev in eng.stream(source):
        try:
            session.on_asr(ev)
        except Exception as e:  # noqa: BLE001  one bad event must not stop listening
            print("asr event error:", repr(e))
    session.end_of_stream()


def run_replay(session: Session, path: str) -> None:
    from .asr.base import read_jsonl
    raw = [json.loads(ln) for ln in open(path, encoding="utf-8") if ln.strip()]
    evs = read_jsonl(path)
    session.start_clock()
    for d, ev in zip(raw, evs):
        t_emit = d.get("t_emit", ev.t_end)
        delay = (t_emit - session.clock()) / session.speed
        if delay > 0:
            time.sleep(delay)
        session.on_asr(ev)
    session.end_of_stream()


def run_sim(session: Session, order: list[tuple[str, int | None, int | None]], level: str,
            syl_s: float = 0.45, asr_lag: float = 0.8) -> None:
    from tools.simulate import corrupt, truth_stream  # dev-only
    from .asr.base import AsrEvent
    truth = truth_stream(session.index.text_by_id, order)
    rng = random.Random(0)
    session.start_clock()
    time.sleep(2.0)
    for hyp, _ in corrupt(truth, level, rng):
        t_start = session.clock()
        time.sleep(max(1, len(hyp)) * syl_s + asr_lag)
        session.on_asr(AsrEvent(" ".join(hyp), t_start, session.clock() - asr_lag, True))


# -------------------------------------------------------------------- web app
def make_app(follower: Session, op_key: str) -> FastAPI:
    clients: set[WebSocket] = set()
    debug_clients: set[WebSocket] = set()
    if follower.tap is None:
        follower.tap = LiveTap(clock=follower.clock)
    loop_holder: dict = {}

    @asynccontextmanager
    async def lifespan(_app: FastAPI):
        loop_holder["loop"] = asyncio.get_running_loop()
        yield

    app = FastAPI(title="Sutra chanting follower", lifespan=lifespan)

    async def _send_all(msg: dict) -> None:
        dead = []
        for ws in list(clients):
            try:
                await ws.send_json(msg)
            except Exception:  # noqa: BLE001
                dead.append(ws)
        for ws in dead:
            clients.discard(ws)

    def broadcast(msg: dict) -> None:
        loop = loop_holder.get("loop")
        if loop is not None:
            asyncio.run_coroutine_threadsafe(_send_all(msg), loop)

    follower.listeners.append(broadcast)

    async def _send_debug(msg: dict) -> None:
        for ws in list(debug_clients):
            try:
                await ws.send_json(msg)
            except Exception:  # noqa: BLE001
                debug_clients.discard(ws)

    def broadcast_debug(msg: dict) -> None:
        loop = loop_holder.get("loop")
        if loop is not None and debug_clients:
            asyncio.run_coroutine_threadsafe(_send_debug(msg), loop)

    follower.tap.listeners.append(broadcast_debug)

    @app.get("/")
    async def index() -> FileResponse:
        return FileResponse(WEB / "index.html")

    @app.get("/lianxin.png", include_in_schema=False)
    async def mascot() -> FileResponse:
        return FileResponse(WEB / "lianxin.png", headers={"Cache-Control": "public, max-age=86400"})

    @app.get("/operator")
    async def operator() -> FileResponse:
        return FileResponse(WEB / "operator.html")

    @app.get("/debug")
    async def debug() -> FileResponse:
        return FileResponse(WEB / "debug.html")

    @app.post("/api/mark")
    async def mark(req: Request) -> JSONResponse:
        body = await req.json()
        if body.get("key") != op_key:
            raise HTTPException(403, "bad operator key")
        return JSONResponse({"ok": True, "t": follower.tap.mark(str(body.get("note", "")))})

    @app.get("/api/state")
    async def state() -> JSONResponse:
        return JSONResponse(follower.snapshot())

    @app.get("/api/texts")
    async def texts() -> JSONResponse:
        return JSONResponse([{"id": t.id, "title": t.title, "n_segments": len(t.segments),
                              "langs": sorted(t.translations)} for t in follower.index.texts])

    @app.get("/api/text/{text_id}")
    async def text(text_id: str) -> JSONResponse:
        t = follower.index.text_by_id.get(text_id)
        if t is None:
            raise HTTPException(404)
        return JSONResponse({"id": t.id, "title": t.title, "translations": t.translations,
                             "segments": [follower._seg_payload(t.id, i) for i in range(len(t.segments))]})

    @app.post("/api/control")
    async def control(req: Request) -> JSONResponse:
        body = await req.json()
        if body.get("key") != op_key:
            raise HTTPException(403, "bad operator key")
        follower.control(body.get("action", ""), body.get("text_id"), body.get("segment_index"))
        return JSONResponse({"ok": True})

    @app.websocket("/ws")
    async def ws(websocket: WebSocket) -> None:
        await websocket.accept()
        clients.add(websocket)
        await websocket.send_json(follower.snapshot())
        try:
            while True:
                await websocket.receive_text()  # keepalive pings from client
        except WebSocketDisconnect:
            clients.discard(websocket)

    @app.websocket("/ws/debug")
    async def ws_debug(websocket: WebSocket) -> None:
        if websocket.query_params.get("key") != op_key:
            await websocket.close(code=4403)
            return
        await websocket.accept()
        for msg in follower.tap.history():
            await websocket.send_json(msg)
        debug_clients.add(websocket)
        try:
            while True:
                await websocket.receive_text()
        except WebSocketDisconnect:
            debug_clients.discard(websocket)

    return app


def lan_ip() -> str:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


LIVE_DIR = Path(__file__).resolve().parent.parent / "data" / "live"


def main(argv: list[str] | None = None) -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    src = ap.add_mutually_exclusive_group(required=True)
    src.add_argument("--mic", action="store_true")
    src.add_argument("--file")
    src.add_argument("--replay")
    src.add_argument("--sim", help="text_id[,text_id...] to simulate")
    ap.add_argument("--engine", default="default")
    ap.add_argument("--device", default=None, help="mic device (tools/mic_test.py devices); 'monitor' = "
                    "what this computer's speakers play")
    ap.add_argument("--mic-backend", default="auto", choices=["auto", "sounddevice", "pulse", "alsa"])
    ap.add_argument("--channel", type=int, default=None, help="use one mic channel (0 = left) instead of the mix")
    ap.add_argument("--record", nargs="?", const="auto", default=None, metavar="DIR",
                    help="record the session (audio, ASR events, display, notes); default folder "
                         "data/live/<date-time>[-label]")
    ap.add_argument("--label", default="", help="suffix for the recording folder name")
    ap.add_argument("--open", action="store_true", help="open the debug page in the browser")
    ap.add_argument("--low-power", choices=["auto", "on", "off"], default="auto",
                    help="one ASR thread, no partial results (auto: on when <= 2 CPUs)")
    ap.add_argument("--level", default="medium")
    ap.add_argument("--speed", type=float, default=1.0)
    ap.add_argument("--program")
    ap.add_argument("--texts")
    ap.add_argument("--corpus", default=str(CORPUS_DIR))
    ap.add_argument("--tr-overlay", default=None, metavar="PATH",
                    help="extra translation layer (JSON file or folder, e.g. data/local/...): adds a language "
                         "the viewer can choose; off unless given")
    ap.add_argument("--host", default="0.0.0.0")
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--key", default=None, help="operator key (default: random)")
    a = ap.parse_args(argv)

    texts = load_texts(a.corpus)
    if not texts:
        raise SystemExit(f"no texts in {a.corpus}")
    if a.tr_overlay:
        for w in apply_overlay(texts, a.tr_overlay):
            print("  overlay:", w)
    if a.program:
        prog = load_program(a.program, a.corpus)
        index = RefIndex(program_texts(texts, prog), sequential=True)
        title = prog.get("title", {}).get("en", a.program)
    else:
        ids = a.texts.split(",") if a.texts else list(texts)
        index = RefIndex([texts[t] for t in ids], sequential=False)
        title = ""
    follower = Session(index, title, speed=a.speed)
    op_key = a.key or secrets.token_urlsafe(6)

    meta = {"engine": a.engine, "texts": [{"id": t.id, "title": t.title} for t in index.texts],
            "argv": argv if argv is not None else __import__("sys").argv[1:]}
    if a.mic or a.file:
        from .asr.sources import file_source, mic_backend, mic_source
        dev = int(a.device) if a.device and a.device.isdigit() else a.device
        if a.mic:
            backend = mic_backend(a.mic_backend)
            source = mic_source(device=dev, backend=backend, channel=a.channel)
            meta["source"] = f"mic: {a.device or 'default'} ({backend}" + (
                f", channel {a.channel})" if a.channel is not None else ")")
        else:
            source = file_source(a.file, realtime=True)
            meta["source"] = f"file: {a.file}"
        engine, engine_kw, note = asr_options(a.engine, a.low_power)
        if note:
            print(f"  {note}")
        from .asr import DEFAULT_ENGINE
        meta["engine"] = DEFAULT_ENGINE if engine == "default" else engine   # the engine that really runs
        target, args = run_asr, (follower, engine, source, engine_kw)
    elif a.replay:
        target, args = run_replay, (follower, a.replay)
    else:
        order = [(t, None, None) for t in a.sim.split(",")]
        target, args = run_sim, (follower, order, a.level)
    meta.setdefault("source", f"replay: {a.replay}" if a.replay else f"sim: {a.sim}")
    rec_dir = None
    if a.record:
        rec_dir = Path(a.record) if a.record != "auto" else LIVE_DIR / (
            time.strftime("%Y%m%d-%H%M%S") + (f"-{a.label}" if a.label else ""))
    follower.tap = LiveTap(rec_dir, meta, clock=follower.clock)
    threading.Thread(target=target, args=args, daemon=True).start()
    threading.Thread(target=run_ticker, args=(follower,), daemon=True).start()

    ip = lan_ip()
    url = f"http://{ip}:{a.port}/"
    debug_url = f"http://127.0.0.1:{a.port}/debug?key={op_key}"
    print(f"\n  Viewers : {url}\n  Operator: {url}operator?key={op_key}\n  Debug   : {debug_url}"
          f"\n  Index   : {len(index.texts)} texts, {index.N} syllables")
    if rec_dir:
        print(f"  Recording to {rec_dir}/")
    print()
    try:
        import qrcode  # optional
        q = qrcode.QRCode(border=1)
        q.add_data(url)
        q.print_ascii(invert=True)
    except ImportError:
        pass
    if a.open:
        import webbrowser
        threading.Timer(1.5, webbrowser.open, args=(debug_url,)).start()
    import uvicorn
    try:
        uvicorn.run(make_app(follower, op_key), host=a.host, port=a.port, log_level="warning")
    finally:
        summ = follower.tap.close()
        if rec_dir:
            print(f"\n  Session saved: {rec_dir}/  ({summ['audio_s']:.0f} s audio, {summ['asr_finals']} ASR results,"
                  f" clipped {100 * summ['clipped_share']:.2f}%, ASR lag max {summ['max_behind_s']:.1f} s)")


if __name__ == "__main__":
    main()
    # skip interpreter teardown: the ASR thread may still be inside native code (onnxruntime / torch),
    # whose destruction would abort the process after the session was saved
    import sys
    sys.stdout.flush()
    os._exit(0)
