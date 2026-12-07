"""Make CJK-only, heading-free, glyph-normalised bodies of the Diamond Sutra witnesses.

Usage: python tools/corpus_build/diamond_witnesses/mkcjk.py WITNESS_DIR OUT_DIR
WITNESS_DIR must hold plain-text copies of the modern transcriptions, which are not redistributed here
(see data/corpus_src/README.md): a.txt (amtb.tw PDF via pdftotext), g.txt (Gutenberg #24098), 6l.txt (6laws.net).
T (Taishō) and M (Ming J19) come from data/corpus_src/cbeta. Then run multidiff.py OUT_DIR.
"""
import re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lib import SRC
from sutra_companion.phonetics import is_cjk
W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)
def cjk(s): return ''.join(c for c in s if is_cjk(c))
HEAD = re.compile(r'[一-鿿]{2,4}分第[一二三四五六七八九十]+')
VAR = str.maketrans({'恒': '恆', '鉢': '缽', '祗': '祇', '阤': '陀', '溼': '濕', '筭': '算', '脩': '修'})
def body(txt, start, end):
    t = HEAD.sub('', txt)
    t = cjk(t)
    i = t.find(start); j = t.find(end, i)
    assert i >= 0 and j >= 0, (start, end, i, j)
    return t[i:j + len(end)]
src = {
 'T': (SRC / 'cbeta/T08n0235.txt').read_text(),
 'M': (SRC / 'cbeta/J19nB044.txt').read_text().split('姚秦三藏法師鳩摩羅什奉詔譯')[1],
 'A': (W / 'a.txt').read_text(),
 'G': (W / 'g.txt').read_text(),
 'L': (W / '6l.txt').read_text(),
}
for k, v in src.items():
    b = body(v, '如是我聞', '信受奉行')
    (OUT / f'{k}.raw').write_text(b)
    (OUT / f'{k}.cjk').write_text(b.translate(VAR))
    print(k, len(b))
