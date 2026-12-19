"""Web server behind `tools/gt_annotate.py serve`: the annotation page, the session audio and annot.json."""
import json
import secrets
import threading
import webbrowser
from pathlib import Path

HTML = Path(__file__).with_name("gt_annotate.html")


def make_app(sd: Path, key: str | None = None):
    """The annotation app for session folder `sd`; with `key`, every request needs it (?key= or cookie)."""
    from fastapi import FastAPI, HTTPException, Request
    from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
    from starlette.concurrency import run_in_threadpool

    from tools.gt_annotate import Post, align_lines, load_annot, load_texts, save_annot

    texts = load_texts()
    state = {"rev": 0, "post": None}
    lock = threading.Lock()
    app = FastAPI()

    @app.middleware("http")
    async def check_key(request: Request, call_next):
        if key is not None and request.cookies.get("gtkey") != key and request.query_params.get("key") != key:
            return JSONResponse({"error": "open the URL with ?key=... that the server printed"}, status_code=403)
        resp = await call_next(request)
        if key is not None and request.query_params.get("key") == key:
            resp.set_cookie("gtkey", key, httponly=True, samesite="strict")
        return resp

    @app.get("/")
    def index():
        return HTMLResponse(HTML.read_text(encoding="utf-8"), headers={"Cache-Control": "no-store"})

    @app.get("/audio")
    def audio():
        return FileResponse(sd / "mic.wav", media_type="audio/wav")

    @app.get("/api/data")
    def data():
        def jl(name):
            p = sd / name
            return [json.loads(ln) for ln in p.read_text(encoding="utf-8").splitlines() if ln.strip()] \
                if p.exists() else []
        meta = json.loads((sd / "meta.json").read_text(encoding="utf-8")) if (sd / "meta.json").exists() else {}
        tx = sorted(texts.values(), key=lambda t: t.title.get("zh", t.id))
        return {
            "session": sd.name, "meta": {k: meta.get(k) for k in ("engine", "argv", "started", "ended", "git")},
            "texts": [{"id": t.id, "title": t.title, "category": t.category,
                       "segments": [{"zh": s.zh, "repeat": s.repeat, "optional": s.optional} for s in t.segments]}
                      for t in tx],
            "display": [{k: d.get(k) for k in ("t", "status", "text_id", "segment_index", "lost")}
                        for d in jl("display.jsonl")],
            "marks": jl("marks.jsonl"),
            "transcript": json.loads((sd / "transcript.json").read_text(encoding="utf-8"))["tokens"],
            "env": json.loads((sd / "env.json").read_text(encoding="utf-8")),
            "annot": load_annot(sd), "rev": state["rev"],
        }

    @app.post("/api/annot")
    async def put_annot(request: Request):
        body = await request.json()
        annot = body.get("annot") or {}
        secs = annot.get("sections")
        if not isinstance(secs, list) or not secs:
            raise HTTPException(400, "no sections")
        for a, b in zip(secs, secs[1:]):
            if abs(a["t_end"] - b["t_start"]) > 0.011 or b["t_start"] >= b["t_end"]:
                raise HTTPException(400, f"sections do not join at {a['t_end']}")
        with lock:
            if body.get("rev") != state["rev"]:
                raise HTTPException(409, "saved from another tab")
            save_annot(sd, annot)
            state["rev"] += 1
            return {"rev": state["rev"], "updated": annot["updated"]}

    @app.post("/api/align")
    async def align(request: Request):
        q = await request.json()
        t = texts.get(q.get("text_id"))
        if t is None:
            raise HTTPException(400, "unknown text")
        if state["post"] is None:
            state["post"] = await run_in_threadpool(Post.load, sd)
        try:
            return await run_in_threadpool(align_lines, state["post"], t, int(q["seg_from"]), int(q["seg_to"]),
                                           float(q["t_start"]), float(q["t_end"]))
        except ValueError as e:
            raise HTTPException(400, str(e)) from e

    return app


def serve(sd: Path, host: str, port: int, open_browser: bool = False) -> None:
    import uvicorn

    local = host in ("127.0.0.1", "localhost", "::1")
    key = None if local else secrets.token_urlsafe(9)
    app = make_app(sd, key)
    url = f"http://{'127.0.0.1' if local else host}:{port}/"
    print(f"  annotation page for {sd.name}:  {url}" + (f"?key={key}" if key else ""))
    if not local:
        print("  (on the LAN: use this computer's address instead of 0.0.0.0; anyone with the key can hear the "
              "recording)")
    else:
        print(f"  from another computer:  ssh -L {port}:127.0.0.1:{port} <this computer>, then open the URL there")
    print("  Ctrl-C stops the server; the page saves annot.json as you work.")
    if open_browser:
        threading.Timer(1.0, lambda: webbrowser.open(url + (f"?key={key}" if key else ""))).start()
    uvicorn.run(app, host=host, port=port, log_level="warning")
