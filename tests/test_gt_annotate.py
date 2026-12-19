"""tools/gt_annotate: forced alignment of lines on syllable posteriors, and session scoring."""
import json

import numpy as np

from sutra_companion.corpus import load_texts
from sutra_companion.phonetics import chant_reading
from tools.gt_annotate import Post, align_lines, draft_sections, line_seq, score


def _fake_post(text, seg_from, seg_to, t0=2.0, char_s=0.48, gap_s=1.2, dt=0.06):
    """Posteriors where every char's chanted syllable peaks for a few frames, blank in between."""
    seq = line_seq(text, seg_from, seg_to)
    syls = [s for si, _ in seq for s in chant_reading(text.segments[si].zh, text.readings)]
    names = sorted(set(syls) | {"a"})
    T = int((t0 + len(syls) * char_s + len(seq) * gap_s + 3) / dt)
    pb = np.full(T, 0.98, np.float32)
    ps = np.full((T, len(names)), 0.02 / len(names), np.float32)
    t, starts, k = t0, [], 0
    for si, _ in seq:
        starts.append(t)
        for s in chant_reading(text.segments[si].zh, text.readings):
            f = int(round(t / dt))
            ps[f:f + 3, names.index(s)] = 0.9
            pb[f:f + 3] = 0.05
            t += char_s
            k += 1
        t += gap_s
    return Post(pb, ps, names, dt), starts, T * dt


def test_align_lines_recovers_line_starts():
    t = load_texts()["heart_sutra"]
    post, starts, dur = _fake_post(t, 0, 4)
    res = align_lines(post, t, 0, 4, 0.0, dur)
    assert len(res["lines"]) == len(starts)
    for ln, s in zip(res["lines"], starts):
        assert abs(ln["t_start"] - s) <= 0.07
    assert res["conf"] > 0.5


def test_align_lines_accepts_alternative_readings():
    # 阿 in 大悲咒 is chanted "o" at Fo Guang Shan; the posteriors say "o", the aligner must still lock on
    t = load_texts()["great_compassion_mantra"]
    post, starts, dur = _fake_post(t, 1, 3)
    res = align_lines(post, t, 1, 3, 0.0, dur)
    assert [abs(ln["t_start"] - s) <= 0.07 for ln, s in zip(res["lines"], starts)] == [True] * len(starts)


def test_score_live_display(tmp_path):
    (tmp_path / "display.jsonl").write_text("\n".join(json.dumps(d) for d in [
        {"t": 0.0, "status": "lost", "text_id": None, "segment_index": None, "lost": False},
        {"t": 12.0, "status": "following", "text_id": "heart_sutra", "segment_index": 0, "lost": False},
        {"t": 20.0, "status": "following", "text_id": "heart_sutra", "segment_index": 1, "lost": False},
        {"t": 30.0, "status": "following", "text_id": "heart_sutra", "segment_index": 2, "lost": False},
        {"t": 40.0, "status": "lost", "text_id": None, "segment_index": None, "lost": False},
    ]) + "\n")
    annot = {"duration": 60.0, "sections": [
        {"t_start": 0.0, "t_end": 10.0, "kind": "speech", "verified": True},
        {"t_start": 10.0, "t_end": 40.0, "kind": "text", "text_id": "heart_sutra", "seg_from": 0, "seg_to": 2,
         "verified": True, "lines": [{"seg": 0, "rep": 0, "t_start": 10.0, "t_end": 20.0},
                                     {"seg": 1, "rep": 0, "t_start": 20.0, "t_end": 30.0},
                                     {"seg": 2, "rep": 0, "t_start": 30.0, "t_end": 40.0}]},
        {"t_start": 40.0, "t_end": 60.0, "kind": "silence", "verified": True},
    ]}
    sm = score(tmp_path, annot, source="live")["summary"]
    assert abs(sm["text_acc"] - 28 / 30) < 0.01      # shown from 12 s
    assert abs(sm["line_acc"] - 28 / 30) < 0.01
    assert sm["lock_on_med"] == 2.0
    assert sm["false_disp"] == 0.0
    assert sm["wrong"] == 0


def test_draft_covers_the_recording():
    texts = load_texts()
    t = texts["heart_sutra"]
    toks, tt = [], 20.0
    for s in t.segments:
        for c in s.zh:
            if "一" <= c <= "鿿":
                toks.append([round(tt, 2), c])
                tt += 0.4
    dur = tt + 30
    env = {"dt": 0.1, "db": [-30] * int(dur / 0.1)}
    secs = draft_sections(toks, env, dur, texts)
    assert secs[0]["t_start"] == 0.0 and secs[-1]["t_end"] == round(dur, 2)
    assert all(abs(a["t_end"] - b["t_start"]) < 1e-6 for a, b in zip(secs, secs[1:]))
    hs = [s for s in secs if s["kind"] == "text"]
    assert hs and hs[0]["text_id"] == "heart_sutra"


def test_server_saves_and_aligns(tmp_path):
    """The page's API: data, save (with the stale-tab guard), align, and the LAN key."""
    import shutil

    from fastapi.testclient import TestClient

    from tools.gt_annotate import save_annot
    from tools.gt_server import make_app

    t = load_texts()["heart_sutra"]
    post, starts, dur = _fake_post(t, 0, 2)
    np.savez(tmp_path / "post.npz", pb=post.pb, ps=post.ps, names=np.array(post.names), dt=post.dt)
    (tmp_path / "mic.wav").write_bytes(b"RIFF")
    (tmp_path / "transcript.json").write_text('{"dt": 0.06, "tokens": [[2.0, "觀"]]}')
    (tmp_path / "env.json").write_text('{"dt": 0.1, "db": [-30, -30]}')
    annot = {"version": 1, "session": "x", "duration": dur, "sections": [
        {"id": "a", "t_start": 0.0, "t_end": 1.0, "kind": "silence"},
        {"id": "b", "t_start": 1.0, "t_end": dur, "kind": "text", "text_id": "heart_sutra", "seg_from": 0, "seg_to": 2}]}
    save_annot(tmp_path, annot)
    c = TestClient(make_app(tmp_path))
    d = c.get("/api/data").json()
    assert d["annot"]["sections"][1]["text_id"] == "heart_sutra" and d["transcript"] == [[2.0, "觀"]]
    d["annot"]["sections"][0]["verified"] = True
    r = c.post("/api/annot", json={"rev": d["rev"], "annot": d["annot"]})
    assert r.status_code == 200, r.text
    assert c.post("/api/annot", json={"rev": d["rev"], "annot": d["annot"]}).status_code == 409   # stale tab
    assert json.loads((tmp_path / "annot.json").read_text())["sections"][0]["verified"] is True
    bad = json.loads(json.dumps(d["annot"]))
    bad["sections"][1]["t_start"] = 2.0                                                          # gap
    assert c.post("/api/annot", json={"rev": r.json()["rev"], "annot": bad}).status_code == 400
    r = c.post("/api/align", json={"text_id": "heart_sutra", "seg_from": 0, "seg_to": 2, "t_start": 1.0, "t_end": dur})
    assert r.status_code == 200, r.text
    assert [abs(ln["t_start"] - s) <= 0.07 for ln, s in zip(r.json()["lines"], starts)] == [True] * 3
    shutil.rmtree(tmp_path / "annot.bak")
    locked = TestClient(make_app(tmp_path, key="k"))
    assert locked.get("/api/data").status_code == 403
    assert locked.get("/?key=k").status_code == 200 and locked.get("/api/data").status_code == 200  # cookie
