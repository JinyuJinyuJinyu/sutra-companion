"""Join Gemmell body lines into paragraphs; log hyphen joins for manual review."""
import json, re, sys
B = json.load(open(sys.argv[1]))
paras = []; cur = []; log = []
def flush():
    global cur
    if cur: paras.append(cur)
    cur = []
for p in B:
    if p['pi'] < 36: continue
    base = min(p['left'])
    for i, (t, l) in enumerate(zip(p['body'], p['left'])):
        t = t.strip()
        if l - base > 35 and not (i == 0 and cur and not re.search(r'[.!?"\']\s*[\^*\'/]?\s*$', cur[-1][0])):
            flush()
        cur.append((t, p['page']))
flush()
out = []
for para in paras:
    s = ''
    for t, pg in para:
        if not s:
            s = t; continue
        if re.search(r'[A-Za-z]-\s*$', s):
            w1 = re.search(r'(\S+)-\s*$', s).group(1); w2 = t.split()[0] if t.split() else ''
            log.append(f"{w1}-|{w2}   (p{pg})")
            s = re.sub(r'-\s*$', '', s) + t
        else:
            s = s.rstrip() + ' ' + t
    out.append(s)
open(sys.argv[2], 'w').write('\n\n'.join(out) + '\n')
open(sys.argv[3], 'w').write('\n'.join(log) + '\n')
print(len(out), 'paragraphs', len(log), 'hyphen joins')
