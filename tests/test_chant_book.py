"""Check the live programs against the photographed pages, including page turns."""
import itertools
import re
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pypinyin.contrib.tone_convert import to_normal

from sutra_companion.corpus import build_index, load_program, load_texts, program_texts
from sutra_companion.phonetics import chant_reading, is_cjk
from sutra_companion.server import Session, make_app

SOURCE = Path(__file__).resolve().parents[1] / "data" / "corpus_src" / "test1219"


def pages(filename):
    """Read the page headings and skip section titles and printed directions."""
    out = {}
    for line in (SOURCE / filename).read_text(encoding="utf-8").splitlines():
        if heading := re.fullmatch(r"(?:## )?p(\d+)", line):
            number = int(heading[1])
            assert number not in out
            out[number] = []
        elif line and not line.startswith(("#", ">", "[")):
            out[number].append(line)
    return out


@pytest.mark.parametrize("program,first,last", [
    ("nianfo_service", 1, 27),
    ("refuges_dedication", 60, 61),
    ("food_offering", 90, 96),
])
def test_program_matches_printed_pages(program, first, last):
    zh, py = pages("pages.md"), pages("pinyin.txt")
    expected, pronunciations = [], []
    for page in range(first, last + 1):
        columns = ["".join(filter(is_cjk, line)) for line in zh[page]]
        if 3 <= page <= 17:
            assert list(map(len, columns)) == [24] * 5
        expected.extend(columns)
        # The bowing grid has no interlinear pinyin.
        if page == 21:
            columns = []
        if page == 22:
            columns = columns[1:]
        assert [len(line.split()) for line in py[page]] == list(map(len, columns))
        pronunciations.extend(to_normal(syl).replace("v", "ü") for line in py[page] for syl in line.split())

    order = load_program(program)
    assert not order["todo"]
    texts = program_texts(load_texts(), order)
    assert [t.id for t in texts] == order["texts"]
    actual, readings = [], []
    # A 三遍 direction prints the text once. Only the incense refrain and the
    # east/west columns spell out the same words multiple times.
    for _, copies in itertools.groupby(texts, key=lambda t: t.id):
        t = next(copies)
        for s in t.segments:
            count = s.repeat if t.id in ("incense_praise", "bowing_vows") else 1
            actual.append("".join(filter(is_cjk, s.zh)) * count)
            if t.id != "bowing_vows":
                readings.extend(chant_reading(s.zh, t.readings) * count)
    assert "".join(actual) == "".join(expected)
    assert readings == pronunciations


def test_book_variants_are_local_to_the_program():
    texts = load_texts()
    service = program_texts(texts, load_program("nianfo_service"))
    assert [t.id for t in service].count("rebirth_mantra") == 3
    assert [t.id for t in service].count("ten_directions_homage") == 2
    shared = {t.id: t for t in service}
    assert len(shared["three_refuges"].segments) == 3
    assert len(texts["three_refuges"].segments) == 4
    assert "雨天曼" in shared["amitabha_sutra"].segments[14].zh
    assert "天雨曼" in texts["amitabha_sutra"].segments[14].zh
    assert "弗" not in texts["amitabha_sutra"].readings
    assert [s.repeat for s in shared["bowing_vows"].segments] == [2] * 4
    assert [s.repeat for s in shared["amitabha_recitation"].segments] == [1, 100, 10]


def test_book_variants_cannot_drop_required_lines_or_target_unknown_segments():
    texts = load_texts()
    program = load_program("refuges_dedication")
    variant = program["variants"]["three_refuges"]
    variant["omit"] = ["three_refuges.003"]
    with pytest.raises(ValueError, match="cannot omit required segments"):
        program_texts(texts, program)
    variant["omit"] = ["three_refuges.999"]
    with pytest.raises(ValueError, match="unknown segment IDs"):
        program_texts(texts, program)


def test_rehearsal_menu_includes_all_photographed_sections():
    texts = load_texts()
    programs = ("nianfo_service", "refuges_dedication", "food_offering")
    expected = [t for pid in programs for t in program_texts(texts, load_program(pid))]
    index = build_index(program="test1219")
    assert index.texts == expected
    with TestClient(make_app(Session(index), "test")) as client:
        menu = client.get("/api/texts").json()
        assert [item["id"] for item in menu] == [t.id for t in expected]
        titles = {item["title"]["zh"] for item in menu}
        assert {"佛說阿彌陀經", "上供文", "變食真言"} <= titles


def test_offering_mantras_and_operator_advance():
    index = build_index(program="food_offering")
    assert [s.repeat for s in index.text_by_id["offering_homages"].segments] == [3] * 18
    assert [s.repeat for s in index.text_by_id["food_transformation_mantra"].segments] == [3, 3]
    assert [s.repeat for s in index.text_by_id["food_offering_verse"].segments] == [1, 1, 1, 1, 3]
    session = Session(index)
    session.control("goto", "food_transformation_mantra", 0)
    assert session.snapshot()["cur"]["pinyin"].startswith("nang mo sa wa da ta ye duo")
    session.control("next")
    assert session.snapshot()["cur"]["zh"].startswith("曩謨蘇嚕")
    session.control("next")
    assert session.snapshot()["cur"]["zh"].startswith("此食色香味")
