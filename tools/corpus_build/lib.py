"""Tiny helper to emit corpus JSON in the DESIGN.md §1 schema.

Output goes to <repo>/corpus, or to $SUTRA_CORPUS_OUT if set (used to check that a rebuild is identical).
Importing this module also puts the repo root on sys.path, so `sutra_companion` can be imported.
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
SRC = ROOT / "data" / "corpus_src"
CORPUS = Path(os.environ.get("SUTRA_CORPUS_OUT") or ROOT / "corpus")

def emit(tid, title, aliases, category, source, translations, segments, readings=None,
         first=1, extra=None):
    """segments: list of dicts with zh, en, optional note, repeat, optional. ids numbered from `first`."""
    segs = []
    for i, s in enumerate(segments):
        d = {"id": f"{tid}.{i + first:03d}", "zh": s["zh"], "tr": {"en": s["en"]}}
        if s.get("note"):
            d["note"] = {"en": s["note"]}
        if s.get("repeat", 1) != 1:
            d["repeat"] = s["repeat"]
        if s.get("optional"):
            d["optional"] = True
        segs.append(d)
    doc = {"id": tid, "title": title, "aliases": aliases, "category": category,
           "source": source, "script": "traditional", "translations": translations}
    if readings:
        doc["readings"] = readings
    if extra:
        doc.update(extra)
    doc["segments"] = segs
    CORPUS.mkdir(parents=True, exist_ok=True)
    p = CORPUS / f"{tid}.json"
    p.write_text(json.dumps(doc, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("wrote", p, len(segs), "segments")

def S(zh, en, note=None, repeat=1):
    return {"zh": zh, "en": en, "note": note, "repeat": repeat}

DRAFT_EN = {"translator": "AI draft (Claude) for sutra-companion; unreviewed, must be checked by a qualified translator",
            "source": "original draft for sutra-companion, translated directly from the Chinese text in this file",
            "license": "draft", "status": "draft"}
