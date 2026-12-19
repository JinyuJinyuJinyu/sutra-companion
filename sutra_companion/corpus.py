"""Load corpus JSON files and flatten them into a syllable-level reference index."""
from __future__ import annotations

import json
from dataclasses import dataclass, field, replace
from pathlib import Path

import numpy as np

from .phonetics import SyllableVocab, char_readings, valid_syllables

CORPUS_DIR = Path(__file__).resolve().parent.parent / "corpus"


@dataclass
class Segment:
    id: str
    zh: str
    tr: dict[str, str]
    note: dict[str, str] = field(default_factory=dict)
    repeat: int = 1
    optional: bool = False   # often not chanted (e.g. a mantra's title): program mode may skip it


@dataclass
class Text:
    id: str
    title: dict[str, str]
    segments: list[Segment]
    translations: dict[str, dict]
    readings: dict[str, str]
    aliases: list[str] = field(default_factory=list)
    category: str = "sutra"
    raw: dict = field(default_factory=dict)

    @classmethod
    def from_json(cls, d: dict) -> "Text":
        segs = [
            Segment(id=s.get("id", f"{d['id']}.{i:03d}"), zh=s["zh"], tr=s.get("tr", {}),
                    note=s.get("note", {}), repeat=int(s.get("repeat", 1)),
                    optional=bool(s.get("optional", False)))
            for i, s in enumerate(d["segments"])
        ]
        return cls(id=d["id"], title=d.get("title", {}), segments=segs,
                   translations=d.get("translations", {}), readings=d.get("readings", {}),
                   aliases=d.get("aliases", []), category=d.get("category", "sutra"), raw=d)


def load_texts(corpus_dir: Path | str = CORPUS_DIR) -> dict[str, Text]:
    out: dict[str, Text] = {}
    for p in sorted(Path(corpus_dir).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        if "segments" not in d:
            continue
        t = Text.from_json(d)
        out[t.id] = t
    return out


def apply_overlay(texts: dict[str, Text], path: Path | str) -> list[str]:
    """Add a local translation overlay to loaded texts, as an extra language; returns warnings.

    `path` is a JSON file or a folder of them, each
    {"lang": "en-xyz", "translation": {"translator": ..., "source": ..., "license": ..., "status": ...},
     "segments": {"<segment id>": "<translation>", ...}}.
    Used for translations that may not be distributed with the corpus (kept in git-ignored data/local/).
    The overlay only adds the language `lang`; corpus translations are never replaced, so `lang` must
    not be one the corpus already has. Segments the overlay leaves out show nothing in that language.
    """
    p = Path(path)
    files = sorted(p.glob("*.json")) if p.is_dir() else [p]
    by_seg = {s.id: (t, s) for t in texts.values() for s in t.segments}
    warn: list[str] = []
    for f in files:
        d = json.loads(f.read_text(encoding="utf-8"))
        lang = d["lang"]
        touched: set[str] = set()
        for sid, tr in d["segments"].items():
            hit = by_seg.get(sid)
            if hit is None:
                warn.append(f"{f.name}: unknown segment {sid}")
                continue
            t, seg = hit
            if lang in t.translations and t.id not in touched:
                raise ValueError(f"{f.name}: {t.id} already has a '{lang}' translation; use a distinct lang key")
            touched.add(t.id)
            seg.tr[lang] = tr
        for tid in touched:
            texts[tid].translations[lang] = dict(d.get("translation", {}))
    return warn


def load_program(program_id: str, corpus_dir: Path | str = CORPUS_DIR) -> dict:
    return json.loads((Path(corpus_dir) / "programs" / f"{program_id}.json").read_text(encoding="utf-8"))


def program_texts(texts: dict[str, Text], program: dict) -> list[Text]:
    """Use the service book's spellings and readings without indexing two copies of a sutra."""
    selected = texts.copy()
    for tid, variant in program.get("variants", {}).items():
        t = texts[tid]
        zh = variant.get("zh", {})
        omit = set(variant.get("omit", []))
        unknown = (set(zh) | omit) - {s.id for s in t.segments}
        if unknown:
            raise ValueError(f"{tid}: unknown segment IDs {sorted(unknown)}")
        required = [s.id for s in t.segments if s.id in omit and not s.optional]
        if required:
            raise ValueError(f"{tid}: cannot omit required segments {required}")
        segments = [replace(s, zh=zh[s.id]) if s.id in zh else s for s in t.segments if s.id not in omit]
        selected[tid] = replace(t, segments=segments, readings=t.readings | variant.get("readings", {}))
    return [selected[tid] for tid in program["texts"] if tid in selected]


@dataclass
class RefPos:
    text_id: str
    segment_index: int
    repeat_index: int
    char_offset: int  # index among CJK chars of the segment
    char: str


class RefIndex:
    """Flat sequence of reference syllable positions over one or more texts.

    `sequential=True` (a service program) lets the tracker advance from the end of text k
    straight into text k+1. Otherwise texts are independent, and leaving the end of a text
    goes to the start of any text.

    In a program, a text listed several times in a row (a mantra chanted 3x) is treated like a
    repeated line: the count is nominal, so the chanting may leave after any copy (exit arc to the
    text after the run) or go on after the last one (loop arc back to its start). A segment with
    `optional` set (a title that is often not chanted) can be skipped: an exit arc runs from the
    position before it to the position after it.
    """

    def __init__(self, texts: list[Text], sequential: bool = False, vocab: SyllableVocab | None = None):
        self.sequential = sequential
        self.vocab = vocab or SyllableVocab()
        texts = [t for t in texts if t.segments]          # an empty text has nothing to follow
        self.texts = texts
        self.text_by_id = {t.id: t for t in texts}
        pos: list[RefPos] = []
        readings: list[list[int]] = []
        text_idx: list[int] = []
        seg_start: list[bool] = []
        seg_uid: list[int] = []
        uid = -1
        # repeated lines: the written count is nominal, so allow leaving early after any
        # repetition (exit) and chanting extra repetitions (loop on the last one)
        exit_src: list[int] = []
        exit_seg: list[int] = []      # resolved to "first position after the segment" below
        loop_src: list[int] = []
        loop_dst: list[int] = []
        seg_after: dict[int, int] = {}
        text_first: list[int] = []     # flat range of each text occurrence
        text_last: list[int] = []
        text_body: list[int] = []      # first position after leading optional segments
        skips: list[tuple[int, int]] = []   # (position before an optional segment, its uid)
        uid_seg: list[tuple[str, int]] = []   # (text id, segment index) of each uid
        for ti, t in enumerate(texts):
            text_first.append(len(pos))
            body = None
            for si, seg in enumerate(t.segments):
                cr = char_readings(seg.zh, t.readings)
                uid += 1
                uid_seg.append((t.id, si))
                if seg.optional and cr:
                    before = len(pos) - 1 if si > 0 else (text_last[ti - 1] if sequential and ti > 0 else -1)
                    if before >= 0:
                        skips.append((before, uid))
                elif body is None and cr:
                    body = len(pos)
                nrep = max(1, seg.repeat)
                for r in range(nrep):
                    if cr and nrep > 1:
                        start = len(pos)
                        end = start + len(cr) - 1
                        if r < nrep - 1:
                            exit_src.append(end)
                            exit_seg.append(uid)
                        else:
                            loop_src.append(end)
                            loop_dst.append(start)
                    for ci, (ch, rs) in enumerate(cr):
                        pos.append(RefPos(t.id, si, r, ci, ch))
                        readings.append(sorted(self.vocab.id(x) for x in rs))
                        text_idx.append(ti)
                        seg_start.append(ci == 0)
                        seg_uid.append(uid)
                seg_after[uid] = len(pos)
            text_last.append(len(pos) - 1)
            text_body.append(body if body is not None else text_first[-1])
        self.pos = pos
        self.N = len(pos)
        k = max((len(r) for r in readings), default=1)
        self.readings = np.full((self.N, k), -1, dtype=np.int32)
        for i, r in enumerate(readings):
            self.readings[i, : len(r)] = r
        self.text_idx = np.asarray(text_idx, dtype=np.int32)
        self.seg_start = np.asarray(seg_start, dtype=bool)
        # intern every Mandarin syllable now, so the similarity matrix is built once at startup
        # instead of growing (O(V^2)) while chanting is being tracked
        for syl in sorted(valid_syllables()):
            self.vocab.id(syl)
        self.vocab.sim  # noqa: B018  (build the matrix)
        self.seg_uid = np.asarray(seg_uid, dtype=np.int32)   # same for all repeats of a segment
        self.n_seg = uid + 1
        # A program may list a text several times (a mantra chanted 3x). Its copies are the same
        # passages, so the tracker's confidence pools them: seg_key is shared by the same (text,
        # segment) in every copy, canon maps a position to the same character in the text's first
        # copy, text_key is the first copy's text index. Without copies these are the identity.
        keys: dict[tuple[str, int], int] = {}
        self.seg_key = np.asarray([keys.setdefault(k, len(keys)) for k in uid_seg], dtype=np.int32)
        self.n_key = len(keys)
        first_copy: dict[str, int] = {}
        self.canon = np.arange(self.N, dtype=np.int64)
        for ti, t in enumerate(texts):
            f = first_copy.setdefault(t.id, ti)
            if f != ti:
                self.canon[text_first[ti]:text_last[ti] + 1] = np.arange(text_first[f], text_last[f] + 1)
        self.text_key = np.asarray([first_copy[t.id] for t in texts], dtype=np.int32)[self.text_idx] \
            if self.N else np.zeros(0, dtype=np.int32)
        # an early exit from a text's last (repeated) line leaves the text: in a sequential
        # program it continues into the next text, otherwise dst=-1 (tracker: to a text start)
        def _dst(s_: int, u: int) -> int:
            d = seg_after[u]
            if d < len(pos) and (text_idx[d] == text_idx[s_] or sequential):
                return d
            return -1
        ex = [(s_, _dst(s_, u)) for s_, u in zip(exit_src, exit_seg)]
        ex += [(s_, _dst(s_, u)) for s_, u in skips]
        if sequential:   # runs of the same text: leave after any copy, or loop on the last one
            k = 0
            while k < len(texts):
                e = k
                while e + 1 < len(texts) and texts[e + 1].id == texts[k].id:
                    e += 1
                if e > k:
                    after = text_last[e] + 1 if e + 1 < len(texts) else -1
                    ex += [(text_last[c], after) for c in range(k, e)]
                    loop_src.append(text_last[e])
                    loop_dst.append(text_body[e])
                k = e + 1
        self.rep_exit_src = np.asarray([e[0] for e in ex], dtype=np.int64)
        self.rep_exit_dst = np.asarray([e[1] for e in ex], dtype=np.int64)
        self.rep_loop_src = np.asarray(loop_src, dtype=np.int64)
        self.rep_loop_dst = np.asarray(loop_dst, dtype=np.int64)
        self.text_start = np.zeros(self.N, dtype=bool)
        self.text_end = np.zeros(self.N, dtype=bool)
        if self.N:
            self.text_start[0] = True
            self.text_start[1:] = self.text_idx[1:] != self.text_idx[:-1]
            self.text_end[:-1] = self.text_start[1:]
            self.text_end[-1] = True

    def emission_sim(self, syl_id: int) -> np.ndarray:
        """sim(observed syllable, best reading) for every reference position (N,)."""
        sim = self.vocab.sim
        row = np.append(sim[syl_id], 0.0).astype(np.float32)  # index -1 -> 0.0 padding
        return row[self.readings].max(axis=1)

    def segment_span(self, i: int) -> tuple[int, int]:
        """[start, end) flat positions of the segment repetition containing position i."""
        p = self.pos[i]
        s = i
        while s > 0 and not self.seg_start[s]:
            s -= 1
        e = i + 1
        while e < self.N and not self.seg_start[e]:
            e += 1
        del p
        return s, e


def build_index(text_ids: list[str] | None = None, program: str | None = None,
                corpus_dir: Path | str = CORPUS_DIR) -> RefIndex:
    texts = load_texts(corpus_dir)
    if program:
        prog = load_program(program, corpus_dir)
        return RefIndex(program_texts(texts, prog), sequential=True)
    ids = text_ids or list(texts)
    return RefIndex([texts[t] for t in ids], sequential=False)
