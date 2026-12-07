from pathlib import Path

from fastapi.testclient import TestClient

from sutra_companion.asr.base import AsrEvent
from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.server import parse_engine_spec, Session, asr_options, make_app

FIX = Path(__file__).parent / "fixtures" / "corpus"


def _session():
    return Session(RefIndex(list(load_texts(FIX).values())))


def test_follow_and_snapshot():
    s = _session()
    s.on_asr(AsrEvent("观自在菩萨行深般若波罗蜜多时照见五蕴皆空", 0, 6, True))
    snap = s.snapshot()
    assert snap["status"] == "following" and snap["text_id"] == "heart_sutra"
    assert snap["cur"]["index"] == 0 and snap["cur"]["zh_s"].startswith("观自在")
    assert snap["next"]["index"] == 1 and "en" in snap["cur"]["tr"]


def test_control_requires_key_and_reanchors():
    s = _session()
    client = TestClient(make_app(s, "k"))
    assert client.post("/api/control", json={"key": "bad", "action": "next"}).status_code == 403
    r = client.post("/api/control", json={"key": "k", "action": "goto", "text_id": "heart_sutra", "segment_index": 5})
    assert r.status_code == 200
    assert client.get("/api/state").json()["cur"]["index"] == 5
    # auto-follow continues from the anchor
    s.on_asr(AsrEvent("以無所得故菩提薩埵依般若波羅蜜多故心無罣礙", 0, 6, True))
    assert s.snapshot()["cur"]["index"] == 6


def test_websocket_sends_state():
    s = _session()
    client = TestClient(make_app(s, "k"))
    with client.websocket_connect("/ws") as ws:
        assert ws.receive_json()["type"] == "state"
    assert client.get("/").status_code == 200 and client.get("/operator").status_code == 200
    assert client.get("/api/text/heart_sutra").json()["segments"][0]["zh"]


def test_empty_final_does_not_undo_operator_jump():
    s = _session()
    s.on_asr(AsrEvent("观自在菩萨行深般若波罗蜜多时照见五蕴皆空", 0, 6, True))
    s.control("goto", "heart_sutra", 7)
    for junk in ("啊", "[music]", ""):
        s.on_asr(AsrEvent(junk, 6, 7, True))
    assert s.snapshot()["cur"]["index"] == 7


def test_next_preview_with_repeated_program_text():
    from sutra_companion.corpus import RefIndex, load_texts
    t = load_texts(FIX)
    idx = RefIndex([t["sutra_opening_verse"], t["sutra_opening_verse"], t["dedication_verse"]], sequential=True)
    s = Session(idx)
    last_copy_end = [i for i, p in enumerate(idx.pos) if idx.text_idx[i] == 1][-1]
    s.fol.anchor(last_copy_end, 0.0)
    s.tick(force=True)
    assert s.snapshot()["next"]["title"]["zh"] == t["dedication_verse"].title["zh"]


def test_operator_next_skips_all_repetitions():
    s = _session()
    s.control("goto", "nianfo", 0)
    s.control("next")
    snap = s.snapshot()
    assert snap["text_id"] != "nianfo" or snap["cur"]["index"] != 0


def test_low_power_asr_options():
    assert asr_options("default", "auto", ncpu=8) == ("default", {}, "")     # -> sensevoice-post
    eng, kw, note = asr_options("default", "auto", ncpu=2)                   # low power: text path
    assert eng == "sensevoice" and kw == {"num_threads": 1, "partial_every_s": None} and note
    assert asr_options("sensevoice", "on", ncpu=16)[:2] == ("sensevoice", kw)
    assert asr_options("default", "off", ncpu=1) == ("default", {}, "")
    assert asr_options("sensevoice-post", "on", ncpu=1) == ("sensevoice-post", {}, "")
    assert asr_options("paraformer-streaming", "on", ncpu=1) == ("paraformer-streaming", {}, "")


def test_default_engine_is_acoustic_tracker():
    from sutra_companion.asr import DEFAULT_ENGINE, TEXT_ENGINE
    assert (DEFAULT_ENGINE, TEXT_ENGINE) == ("sensevoice-post", "sensevoice")


def test_parse_engine_spec():
    assert parse_engine_spec("sensevoice") == ("sensevoice", {})
    assert parse_engine_spec("sensevoice@left_context_s=1.5,partial_every_s=None") == \
        ("sensevoice", {"left_context_s": 1.5, "partial_every_s": None})
    assert parse_engine_spec("whisper-medium@compute_type=float32,beam=5")[1] == {"compute_type": "float32", "beam": 5}
    assert asr_options("sensevoice@left_context_s=1.5", "on")[1]["num_threads"] == 1
