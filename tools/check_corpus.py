"""Validate corpus JSON files against docs/DESIGN.md §1.

usage: python -m tools.check_corpus [FILES or DIR ...] [--show]   (default: corpus/)
  --show  print each segment's chanting reading (toneless pinyin) so you can eyeball it
Exit code 1 if any ERROR.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

from sutra_companion.phonetics import chant_reading, char_readings, is_cjk

ROOT = Path(__file__).resolve().parent.parent
PUNCT_OK = set("，。、；：？！「」『』（）《》〈〉…—·．,.;:?! 　\n\t-'\"“”‘’()[]")
ID_RE = re.compile(r"^[a-z0-9_]+$")


def check_text(path: Path, show: bool) -> tuple[int, int]:
    errs = warns = 0

    def err(msg):
        nonlocal errs
        errs += 1
        print(f"  ERROR {msg}")

    def warn(msg):
        nonlocal warns
        warns += 1
        print(f"  warn  {msg}")

    try:
        d = json.loads(path.read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        print(f"{path.name}: ERROR invalid JSON: {e}")
        return 1, 0
    tid = d.get("id")
    nseg = len(d.get("segments", []))
    nchar = sum(sum(is_cjk(c) for c in s.get("zh", "")) for s in d.get("segments", []))
    print(f"{path.name}: id={tid} segments={nseg} syllables={nchar} langs={sorted(d.get('translations', {}))}")
    if tid != path.stem:
        err(f"id {tid!r} != file stem {path.stem!r}")
    if not tid or not ID_RE.match(tid or ""):
        err("id must be snake_case [a-z0-9_]")
    for k in ("title", "segments", "translations", "source"):
        if k not in d:
            err(f"missing top-level key {k!r}")
    if d.get("category") not in ("sutra", "mantra", "verse", "liturgy"):
        warn(f"category {d.get('category')!r} not in sutra|mantra|verse|liturgy")
    langs = d.get("translations", {})
    for lang, meta in langs.items():
        for k in ("translator", "source", "license", "status"):
            if k not in meta:
                err(f"translations.{lang} missing {k!r}")
        if meta.get("status") not in ("accredited", "draft"):
            err(f"translations.{lang}.status must be accredited|draft")
    readings = d.get("readings", {})
    for k, v in readings.items():
        n_ch = sum(is_cjk(c) for c in k)
        n_sy = len(v.split())
        if n_ch != n_sy or n_ch != len(k):
            err(f"readings[{k!r}]={v!r}: {len(k)} chars vs {n_sy} syllables")
        if re.search(r"[0-9āáǎàēéěèīíǐìōóǒòūúǔùǖǘǚǜ]", v):
            err(f"readings[{k!r}] must be toneless pinyin without digits: {v!r}")
    seen = set()
    for i, s in enumerate(d.get("segments", [])):
        sid = s.get("id", f"#{i}")
        if sid in seen:
            err(f"duplicate segment id {sid}")
        seen.add(sid)
        if not sid.startswith(f"{tid}."):
            warn(f"segment id {sid} should be '{tid}.NNN'")
        zh = s.get("zh", "")
        if not zh:
            err(f"{sid}: empty zh")
            continue
        bad = sorted({c for c in zh if not is_cjk(c) and c not in PUNCT_OK})
        if bad:
            err(f"{sid}: unexpected non-CJK chars {bad}")
        # chars with no usable reading after dictionary + global/per-text liturgical readings
        nr = [c for c, rs in char_readings(zh, readings) if not rs]
        if nr:
            err(f"{sid}: no dictionary reading for {nr}; add to readings")
        for lang in langs:
            if not s.get("tr", {}).get(lang):
                err(f"{sid}: missing tr.{lang}")
        if int(s.get("repeat", 1)) < 1:
            err(f"{sid}: repeat must be >= 1")
        if show:
            print(f"    {sid}: {zh}\n      {' '.join(chant_reading(zh, readings))}")
    return errs, warns


def check_program(path: Path, ids: set[str]) -> int:
    d = json.loads(path.read_text(encoding="utf-8"))
    missing = [t for t in d.get("texts", []) if t not in ids]
    print(f"programs/{path.name}: {len(d.get('texts', []))} texts" + (f"  ERROR unknown ids {missing}" if missing else ""))
    return len(missing)


def main(argv: list[str]) -> int:
    show = "--show" in argv
    args = [a for a in argv if a != "--show"] or [str(ROOT / "corpus")]
    files: list[Path] = []
    for a in args:
        p = Path(a)
        files += sorted(p.glob("*.json")) if p.is_dir() else [p]
    errs = warns = 0
    ids = set()
    for f in files:
        e, w = check_text(f, show)
        errs += e
        warns += w
        ids.add(f.stem)
    for a in args:
        pd = Path(a) / "programs"
        if pd.is_dir():
            all_ids = {p.stem for p in Path(a).glob("*.json")}
            for f in sorted(pd.glob("*.json")):
                errs += check_program(f, all_ids)
    print(f"\n{len(files)} files, {errs} errors, {warns} warnings")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
