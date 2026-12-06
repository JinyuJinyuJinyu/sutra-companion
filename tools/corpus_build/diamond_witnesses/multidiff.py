"""Usage: python multidiff.py CMP_DIR [WITNESS ...]  (CMP_DIR = OUT_DIR of mkcjk.py; default witnesses M A G)."""
import difflib, sys
D = sys.argv[1].rstrip('/') + '/'
names = sys.argv[2:] if len(sys.argv) > 2 else ['M', 'A', 'G']
T = open(D + 'T.cjk').read()
W = {k: open(D + f'{k}.cjk').read() for k in names}
# per witness: map of T-span -> replacement
diffs = {}
for k, w in W.items():
    sm = difflib.SequenceMatcher(None, T, w, autojunk=False)
    for op, a1, a2, b1, b2 in sm.get_opcodes():
        if op != 'equal':
            diffs.setdefault((a1, a2), {})[k] = w[b1:b2]
for (a1, a2) in sorted(diffs):
    d = diffs[(a1, a2)]
    row = '  '.join(f"{k}={d.get(k, '·')!s:6s}" for k in names)
    print(f"{a1:5d} T={T[a1:a2]!s:6s} {row}  ctx …{T[max(0,a1-8):a1]}|{T[a1:a2]}|{T[a2:a2+8]}…")
