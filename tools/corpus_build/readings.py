"""Derive minimal per-text `readings`: only lines/words whose default chant_reading differs."""
import lib  # noqa: F401  (puts the repo root on sys.path)
from sutra_companion.phonetics import chant_reading, is_cjk

def cjk(s): return ''.join(c for c in s if is_cjk(c))

def derive(pairs, existing=None):
    """pairs: list of (zh_chunk, pinyin). Each chunk must be a contiguous CJK run (punctuation ok, stripped).
    Returns dict of chunks whose default reading (global table + existing) differs from the given pinyin."""
    out = dict(existing or {})
    for zh, py in pairs:
        k = cjk(zh); syl = py.split()
        assert len(k) == len(syl), (zh, py)
        if chant_reading(k, out) != syl:
            out[k] = ' '.join(syl)
    # prune keys made redundant by keys added later (e.g. a line key covered by a shorter word key)
    for k in list(out):
        if existing and k in existing: continue
        trial = {x: v for x, v in out.items() if x != k}
        if all(chant_reading(cjk(zh), trial) == py.split() for zh, py in pairs):
            out = trial
    # verify
    for zh, py in pairs:
        got = chant_reading(cjk(zh), out)
        assert got == py.split(), (zh, got, py)
    return out
