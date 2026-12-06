"""Word-level diff of concatenated tr.en (segments 1..) against cleaned Gemmell OCR text."""
import json, re, difflib, sys
d = json.load(open(sys.argv[1]))
mine = ' '.join(s['tr']['en'] for s in d['segments'][1:])
ref = open(sys.argv[2]).read()
def toks(t):
    t = t.replace('—', ' ').replace('/', ' ')
    return re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", t.lower())
a, b = toks(mine), toks(ref)
print('mine', len(a), 'ref', len(b))
sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
for op, a1, a2, b1, b2 in sm.get_opcodes():
    if op != 'equal':
        print(f"{op:8s} mine={' '.join(a[a1:a2])!r:40s} ref={' '.join(b[b1:b2])!r}   ctx: {' '.join(a[max(0,a1-5):a1])} | {' '.join(a[a2:a2+4])}")
# punctuation sanity
for s in d['segments']:
    e = s['tr']['en']
    if re.search(r"\s[,.;:!?]|\s'\s|\s\"\s|[a-z]\.[A-Za-z]|  ", e):
        print('PUNCT?', s['id'], e[:120])
