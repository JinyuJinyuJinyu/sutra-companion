"""Live-session tap (sutra_companion/live.py) and the server's debug endpoints."""
from __future__ import annotations

import json
import time

import numpy as np
import soundfile as sf
from fastapi.testclient import TestClient

from sutra_companion.asr.base import AsrEvent
from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.live import LiveTap
from sutra_companion.server import Session, make_app
from tools.eval_tracker import load_events


def test_tap_records_audio_events_display_marks(tmp_path):
    clock = {"t": 0.0}
    tap = LiveTap(tmp_path / "s", {"engine": "x", "source": "mic: test"}, clock=lambda: clock["t"])
    msgs = []
    tap.listeners.append(msgs.append)
    rng = np.random.default_rng(0)
    chunks = [0.1 * rng.standard_normal(1600).astype(np.float32) for _ in range(20)]
    chunks[5][:100] = 1.0                                      # some clipping
    for x in tap.wrap(iter(chunks)):
        clock["t"] += 0.1
    tap.on_asr(AsrEvent("guan zi zai", 0.2, 1.4, True))
    tap.on_track("following", {"text_id": "heart_sutra", "segment_index": 1}, {"text_id": "heart_sutra",
                 "segment_index": 1, "lost": False})
    tap.on_track("following", {"text_id": "heart_sutra", "segment_index": 1}, {"text_id": "heart_sutra",
                 "segment_index": 1, "lost": False})          # unchanged: no new display row
    assert tap.mark("start heart sutra") == 2.0
    s = tap.close()

    d = tmp_path / "s"
    x, sr = sf.read(d / "mic.wav")
    assert sr == 16000 and len(x) == 20 * 1600
    assert s["audio_s"] == 2.0 and s["clipped_share"] > 0
    ev = load_events(d / "asr.jsonl")                          # same format as tools/asr_run dumps
    assert len(ev) == 1 and ev[0][0] == 2.0 and ev[0][1].text == "guan zi zai"
    assert len((d / "display.jsonl").read_text().splitlines()) == 1
    assert json.loads((d / "marks.jsonl").read_text())["note"] == "start heart sutra"
    assert json.loads((d / "meta.json").read_text())["summary"]["audio_s"] == 2.0
    kinds = [m["type"] for m in msgs]
    assert kinds.count("level") == 10 and {"asr", "track", "mark"} <= set(kinds)
    lv = [m for m in msgs if m["type"] == "level"]
    assert max(m["clip"] for m in lv) > 0 and -30 < lv[0]["rms_db"] < -10
    tap.on_asr(AsrEvent("after close", 3.0, 3.5, True))        # late events are ignored, no crash


def test_debug_page_endpoints_need_key():
    texts = load_texts()
    sess = Session(RefIndex([texts["heart_sutra"]]))
    with TestClient(make_app(sess, "k")) as c:
        assert c.post("/api/mark", json={"key": "bad", "note": "x"}).status_code == 403
        r = c.post("/api/mark", json={"key": "k", "note": "hello"})
        assert r.status_code == 200 and r.json()["ok"]
        with c.websocket_connect("/ws/debug?key=k") as ws:
            first = ws.receive_json()
            assert first["type"] == "hello"
            assert any(ws.receive_json()["type"] == "mark" for _ in range(1))
        try:
            with c.websocket_connect("/ws/debug?key=bad") as ws:
                ws.receive_json()
            assert False, "debug feed must refuse a wrong key"
        except Exception as e:  # noqa: BLE001  starlette raises WebSocketDisconnect
            assert "4403" in repr(e) or "Disconnect" in type(e).__name__
        # a tracker update reaches the debug feed
        sess.on_asr(AsrEvent("guan zi zai pu sa xing shen bo re bo luo mi duo shi", 0.0, 3.0, True))
        time.sleep(0.05)
        assert sess.tap.backlog and sess.tap.backlog[-1]["type"] == "track"
