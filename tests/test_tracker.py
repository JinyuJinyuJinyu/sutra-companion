import random
from pathlib import Path

import pytest

from sutra_companion.corpus import RefIndex, load_texts
from sutra_companion.phonetics import char_readings, chant_reading, hyp_syllables, syllable_similarity
from sutra_companion.tracker import DisplayState, Tracker
from tools.simulate import corrupt, run, truth_stream

FIX = Path(__file__).parent / "fixtures" / "corpus"


@pytest.fixture(scope="module")
def texts():
    return load_texts(FIX)


@pytest.fixture(scope="module")
def index(texts):
    return RefIndex(list(texts.values()))


def test_liturgical_readings():
    assert chant_reading("南無阿彌陀佛") == ["na", "mo", "e", "mi", "tuo", "fo"]
    assert chant_reading("般若波羅蜜多") == ["bo", "re", "bo", "luo", "mi", "duo"]
    # dictionary readings stay allowed alongside overrides
    r = dict(char_readings("南無阿彌陀佛"))
    assert {"nan", "na"} <= r["南"] and {"fo", "fu"} <= r["佛"]


def test_script_independent():
    assert hyp_syllables("观自在菩萨") == hyp_syllables("觀自在菩薩")
    assert hyp_syllables("guan zi zai pu sa") == ["guan", "zi", "zai", "pu", "sa"]


def test_similarity():
    assert syllable_similarity("shi", "shi") == 1.0
    assert syllable_similarity("shi", "si") > 0.5          # zh/z-type accent merger
    assert syllable_similarity("jing", "jin") > 0.5        # -ng/-n merger
    assert syllable_similarity("kong", "bei") < 0.2


def test_homophone_asr_error_tracks(index):
    tr = Tracker(index)
    # "照見五蘊皆空" heard with homophone errors: 照建武运接空
    pos = tr.feed_text("觀自在菩薩 行深波惹波羅蜜多時 照建武运接空")
    assert (pos.text_id, pos.segment_index) == ("heart_sutra", 0)
    pos = tr.feed_text("舍利子 色不異空 空不異色")
    assert (pos.text_id, pos.segment_index) == ("heart_sutra", 1)


def test_identifies_text_from_middle(index):
    tr = Tracker(index)
    pos = tr.feed_text("上報四重恩 下濟三途苦")
    assert (pos.text_id, pos.segment_index) == ("dedication_verse", 1)


def test_repetitions_counted(index):
    tr = Tracker(index)
    for k in range(4):
        pos = tr.feed_text("南無阿彌陀佛")
    assert pos.text_id == "nianfo" and pos.repeat_index == 3


def test_garbage_is_lost_not_jumping(index):
    tr = Tracker(index)
    ds = DisplayState(index)
    shown, _ = ds.update(tr.feed_text("舍利子 色不異空 空不異色 色即是空"))
    rng = random.Random(1)
    junk = "的了是我你他在有个这那就都和也很到说要去会着没看好"
    for _ in range(8):
        pos = tr.feed_text("".join(rng.choice(junk) for _ in range(6)))
        ds.update(pos)
    assert pos.lost
    assert (ds.shown.text_id, ds.shown.segment_index) == ("heart_sutra", 1)


@pytest.mark.parametrize("level,min_acc", [("easy", 0.95), ("medium", 0.9), ("hard", 0.8)])
def test_simulated_accuracy(texts, index, level, min_acc):
    truth = truth_stream(texts, [("sutra_opening_verse", None, None), ("heart_sutra", None, None),
                                 ("dedication_verse", None, None)])
    accs = [run(index, corrupt(truth, level, random.Random(s)))["acc"] for s in range(4)]
    assert sum(accs) / len(accs) >= min_acc


def test_peek_does_not_commit(index):
    tr = Tracker(index)
    tr.feed_text("觀自在菩薩 行深般若波羅蜜多時")
    a0 = tr.alpha.copy()
    p = tr.peek_text("照見五蘊皆空")
    assert p.segment_index == 0 and p.char_offset > 12
    assert (tr.alpha == a0).all()


def test_predictor_extrapolates_within_text(index):
    from sutra_companion.tracker import Follower
    from sutra_companion.asr.base import AsrEvent
    fol = Follower(index)
    fol.on_final(AsrEvent("觀自在菩薩行深般若", 0.0, 4.0, True))
    fol.on_final(AsrEvent("波羅蜜多時照見五蘊", 4.0, 8.0, True))
    v0 = fol.view(8.0)
    v1 = fol.view(10.0)            # 2 s later, nothing new heard: extrapolated forward
    assert v1.flat > v0.flat
    far = fol.view(1000.0)         # capped: never runs past max_ahead_s or the text end
    assert far.flat - v0.flat <= fol.predictor.max_tempo * fol.predictor.max_ahead_s
    assert far.text_id == "heart_sutra"


def test_hyp_filters_tags_and_english():
    assert hyp_syllables("<|zh|><|NEUTRAL|><|Speech|>观自在 Thank you [music]") == ["guan", "zi", "zai"]


def _nianfo_index():
    from sutra_companion.corpus import Segment, Text
    t = Text("nf", {}, [Segment("nf.0", "南無阿彌陀佛", {}, repeat=10),
                        Segment("nf.1", "阿彌陀佛", {}, repeat=10),
                        Segment("nf.2", "南無觀世音菩薩", {}, repeat=3)], {}, {})
    return RefIndex([t])


@pytest.mark.parametrize("n", [4, 14])
def test_repeat_counts_are_nominal(n):
    idx = _nianfo_index()
    tr, ds = Tracker(idx), DisplayState(idx)
    for _ in range(n):
        ds.update(tr.feed_text("南無阿彌陀佛"))
    assert ds.shown.segment_index == 0
    for _ in range(2):
        ds.update(tr.feed_text("阿彌陀佛"))
    assert ds.shown.segment_index == 1
    for _ in range(12):             # more than written
        ds.update(tr.feed_text("阿彌陀佛"))
    assert ds.shown.segment_index == 1
    ds.update(tr.feed_text("南無觀世音菩薩"))
    assert ds.shown.segment_index == 2


def test_anchor_at_text_start_stays_in_text(index):
    tr = Tracker(index)
    start = [i for i, p in enumerate(index.pos) if p.text_id == "praise_amitabha" and p.segment_index == 0
             and p.char_offset == 0][0]
    tr.anchor(start)
    pos = tr.feed_text("阿彌陀佛身")
    assert pos.text_id == "praise_amitabha" and pos.segment_index == 0
    assert tr.top_texts(1)[0][0] == "praise_amitabha"


def test_repeat_transitions_conserve_mass():
    import numpy as np
    idx = _nianfo_index()                        # seg0 = 6 chars x 10 reps (flat 0..59)
    tr = Tracker(idx)
    tr.params.jump, tr.params.beta, tr.params.pause = 0.0, 0.0, 0.0   # flat evidence, no jumps
    src = int(idx.rep_exit_src[0])               # end of repetition 0 (flat 5)
    dst = int(idx.rep_exit_dst[0])               # start of seg1 (flat 60)
    a = np.zeros(idx.N)
    a[src] = 0.5                                 # hypothesis A: at a repetition boundary
    a[20] = 0.5                                  # hypothesis B: mid-line, no special transitions
    tr.alpha, tr.paused = a, np.zeros(idx.N)
    tr._step("xx")
    mass_a = tr.alpha[src:src + 6].sum() + tr.alpha[dst]
    mass_b = tr.alpha[20:26].sum()
    assert abs(mass_a - 0.5) < 1e-9 and abs(mass_b - 0.5) < 1e-9


def test_early_exit_from_last_repeated_line_into_next_program_text():
    from sutra_companion.corpus import Segment, Text
    a = Text("a", {}, [Segment("a.0", "南無觀世音菩薩", {}, repeat=3)], {}, {})
    b = Text("b", {}, [Segment("b.0", "願以此功德普及於一切", {})], {}, {})
    idx = RefIndex([a, b], sequential=True)
    assert (idx.rep_exit_dst >= 0).all()
    tr, ds = Tracker(idx), DisplayState(idx)
    ds.update(tr.feed_text("南無觀世音菩薩"))
    ds.update(tr.feed_text("願以此功德"))
    assert ds.shown.text_id == "b"



def _gcr_program(copies=3):
    """A miniature 大悲懺: preface, a mantra (optional title + 3 lines) listed `copies` times, closing."""
    from sutra_companion.corpus import Segment, Text
    pre = Text("pre", {}, [Segment("pre.0", "一心頂禮十方常住三寶", {})], {}, {})
    m = Text("m", {}, [Segment("m.0", "千手千眼無礙大悲心陀羅尼", {}, optional=True),
                       Segment("m.1", "南無喝囉怛那哆囉夜耶", {}),
                       Segment("m.2", "南無阿唎耶婆盧羯帝", {}),
                       Segment("m.3", "悉殿都漫多囉跋陀耶娑婆訶", {})], {}, {})
    post = Text("post", {}, [Segment("post.0", "觀世音菩薩說此咒已大地六變震動", {})], {}, {})
    return RefIndex([pre] + [m] * copies + [post], sequential=True)


def _chant(tr, ds, lines):
    for z in lines:
        for k in range(0, len(z), 4):          # ASR-sized chunks
            ds.update(tr.feed_text(z[k:k + 4]))
    return ds.shown


MANTRA = ["南無喝囉怛那哆囉夜耶", "南無阿唎耶婆盧羯帝", "悉殿都漫多囉跋陀耶娑婆訶"]


def test_optional_title_can_be_skipped_in_a_program():
    idx = _gcr_program()
    tr, ds = Tracker(idx), DisplayState(idx)
    _chant(tr, ds, ["一心頂禮十方常住三寶"])
    shown = _chant(tr, ds, MANTRA[:1])         # straight into line 1, no title
    assert shown.text_id == "m" and shown.segment_index == 1


@pytest.mark.parametrize("times", [1, 3, 5])
def test_program_text_runs_are_nominal(times):
    """The mantra is listed 3x; chanting it 1x or 5x must still follow, and lead on to the next text."""
    idx = _gcr_program(copies=3)
    tr, ds = Tracker(idx), DisplayState(idx)
    _chant(tr, ds, ["一心頂禮十方常住三寶"])
    for _ in range(times):
        shown = _chant(tr, ds, MANTRA)
        assert shown.text_id == "m" and shown.segment_index == 3
    shown = _chant(tr, ds, ["觀世音菩薩說此咒已大地六變震動"])
    assert shown.text_id == "post"


def test_program_copies_of_a_text_pool_confidence():
    """Relocking inside a text the program lists 7x must be as confident as with one copy."""
    one, seven = _gcr_program(copies=1), _gcr_program(copies=7)
    confs = []
    for idx in (one, seven):
        tr = Tracker(idx)
        pos = tr.feed_text("南無阿唎耶婆盧羯帝悉殿都漫多")
        assert (pos.text_id, pos.segment_index) in {("m", 2), ("m", 3)}
        confs.append(pos.confidence)
    assert confs[1] > 0.8 * confs[0]
    assert seven.canon[seven.N - 1] == seven.N - 1 and len(set(seven.canon.tolist())) < seven.N

def test_text_run_arcs_conserve_mass_with_shared_sources():
    """The end of a repeated text that is also a repeated line has several arcs from one position."""
    import numpy as np
    from sutra_companion.corpus import Segment, Text
    a = Text("a", {}, [Segment("a.0", "南無觀世音菩薩", {}, repeat=3)], {}, {})
    b = Text("b", {}, [Segment("b.0", "願以此功德", {})], {}, {})
    idx = RefIndex([a, a, b], sequential=True)
    src = np.concatenate([idx.rep_exit_src, idx.rep_loop_src])
    assert len(src) > len(set(src.tolist()))   # shared sources exist
    tr = Tracker(idx)
    tr.params.jump, tr.params.beta, tr.params.pause = 0.0, 0.0, 0.0
    end_first = 7 * 3 - 1                       # last char of copy 1
    a0 = np.zeros(idx.N)
    a0[end_first] = 1.0
    tr.alpha, tr.paused = a0, np.zeros(idx.N)
    tr._step("xx")
    assert abs(tr.alpha.sum() - 1.0) < 1e-9 and (tr.alpha >= 0).all()


# ---------------------------------------------------------------- acoustic (frame-posterior) mode
def _frames(syls, rng, blanks=4, noise=0.0, vocab=("shi", "de", "you", "zhong", "guo", "ren", "min", "da")):
    """Synthetic CTC posteriors: each syllable = one spike frame (+ a confusable alternative)
    followed by `blanks` blank frames. With prob `noise` a spike is replaced by an unrelated one."""
    f = []
    for s in syls:
        if rng.random() < noise:
            s = rng.choice(vocab)
        f.append([0.02, [[s, 0.7], [rng.choice(vocab), 0.2]]])
        f.extend([[0.99, []]] * blanks)
    return f


def _post_events(frames, per=17, t0=0.0, dt=0.06):
    from sutra_companion.asr.base import AsrEvent
    evs = []
    for i in range(0, len(frames), per):
        chunk = frames[i:i + per]
        a = t0 + i * dt
        evs.append(AsrEvent("", a, a + len(chunk) * dt, True, post={"t0": a, "dt": dt, "f": chunk}))
    return evs


def test_frame_mode_locks_on_and_follows(texts, index):
    rng = random.Random(0)
    hs = texts["heart_sutra"]
    syls = [s for seg in hs.segments[:4] for s in chant_reading(seg.zh, hs.readings)]
    tr = Tracker(index)
    pos = None
    for ev in _post_events(_frames(syls, rng, noise=0.15)):
        pos = tr.feed(ev) or pos
    assert pos.text_id == "heart_sutra" and pos.segment_index == 3 and not pos.lost
    assert pos.quality > 0.5          # frame mode reports sequential progress as quality


def test_frame_mode_silence_holds_and_garbage_is_lost(texts, index):
    rng = random.Random(1)
    hs = texts["heart_sutra"]
    syls = [s for seg in hs.segments[:2] for s in chant_reading(seg.zh, hs.readings)]
    tr = Tracker(index)
    for ev in _post_events(_frames(syls, rng)):
        tr.feed(ev)
    before = tr.last
    silent = _post_events([[1.0, []]] * 170, t0=60.0)
    assert all(tr.feed(ev) is None for ev in silent)          # no evidence, no report
    assert (tr.last.text_id, tr.last.segment_index) == (before.text_id, before.segment_index)
    # unrelated speech: syllables that resemble nothing in the chanted text
    from sutra_companion.phonetics import valid_syllables
    ref = {r for seg in hs.segments for r in chant_reading(seg.zh, hs.readings)}
    junk = sorted(v for v in valid_syllables() if max(syllable_similarity(v, r) for r in ref) < 0.5)[:12] * 4
    pos = None
    shown = set()
    for ev in _post_events(_frames(junk, rng, noise=0.0, vocab=junk), t0=80.0):
        pos = tr.feed(ev) or pos
        if not pos.lost:
            shown.add((pos.text_id, pos.segment_index))
    assert pos.lost
    assert len(shown) <= 2      # no wandering through the text while it isn't being chanted
