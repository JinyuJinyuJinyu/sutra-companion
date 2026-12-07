"""Character diff of a corpus file's zh against a reference text span (CJK only).

Usage: python tools/corpus_build/diff_zh.py corpus/X.json data/corpus_src/cbeta/Y.txt START END [SKIP_SEGMENTS]
START/END are CJK strings that delimit the reference span; SKIP_SEGMENTS skips leading segments (e.g. 1 for a .000 title).
"""
import json, sys, re, difflib
import lib  # noqa: F401  (puts the repo root on sys.path)
from sutra_companion.phonetics import is_cjk
def cjk(s): return ''.join(c for c in s if is_cjk(c))
corpus, ref, start, end = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
skip = int(sys.argv[5]) if len(sys.argv) > 5 else 0   # segments to skip at start
d = json.load(open(corpus))
mine = cjk(''.join(s['zh'] for s in d['segments'][skip:]))
r = cjk(open(ref).read())
i = r.find(cjk(start)); j = r.find(cjk(end), i)
assert i >= 0 and j >= 0, (i, j)
r = r[i:j + len(cjk(end))]
print(f"mine={len(mine)} ref={len(r)}")
sm = difflib.SequenceMatcher(None, mine, r, autojunk=False)
for op, a1, a2, b1, b2 in sm.get_opcodes():
    if op != 'equal':
        print(f"{op:8s} mine[{a1}]={mine[a1:a2]!r:24s} ref={r[b1:b2]!r}   ctx: …{mine[max(0,a1-6):a1]}|{mine[a1:a2]}|{mine[a2:a2+6]}…")
