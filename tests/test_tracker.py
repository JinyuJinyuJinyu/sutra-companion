import random
from pathlib import Path

import pytest

from sutra_trans.corpus import RefIndex, load_texts
from sutra_trans.phonetics import char_readings, chant_reading, hyp_syllables, syllable_similarity
from sutra_trans.tracker import DisplayState, Tracker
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
    from sutra_trans.tracker import Follower
    from sutra_trans.asr.base import AsrEvent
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
    from sutra_trans.corpus import Segment, Text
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
    from sutra_trans.corpus import Segment, Text
    a = Text("a", {}, [Segment("a.0", "南無觀世音菩薩", {}, repeat=3)], {}, {})
    b = Text("b", {}, [Segment("b.0", "願以此功德普及於一切", {})], {}, {})
    idx = RefIndex([a, b], sequential=True)
    assert (idx.rep_exit_dst >= 0).all()
    tr, ds = Tracker(idx), DisplayState(idx)
    ds.update(tr.feed_text("南無觀世音菩薩"))
    ds.update(tr.feed_text("願以此功德"))
    assert ds.shown.text_id == "b"
