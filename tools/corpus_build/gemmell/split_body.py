"""Split Gemmell OCR pages into body text vs footnotes using baseline spacing (body ~62px, notes ~50px)."""
import json, sys, re
P = json.load(open(sys.argv[1]))
out = []
dbg = open(sys.argv[3], 'w')
for pi, lines in enumerate(P):
    # drop junk (tiny / marginal) lines
    L = [l for l in lines if (l['h'] >= 18 or re.search(r'[A-Za-z]{4}', l['text'])) and (l['right'] - l['left']) > 60]
    if not L: continue
    head = None
    if 'DIAMOND' in L[0]['text'] and 'SUTRA' in L[0]['text']:
        head = L[0]['text']; L = L[1:]
    elif len(L) > 1 and 'DIAMOND' in L[1]['text'] and len(L[0]['text']) < 4:
        head = L[1]['text']; L = L[2:]
    if head is None: continue
    m = re.search(r'(\S+)\s*THE DIAMOND|SUTRA\s*(\S+)', head)
    pg = (m.group(1) or m.group(2)) if m else '?'
    n = len(L)
    gp = [None] + [L[i]['base'] - L[i-1]['base'] for i in range(1, n)]
    gn = gp[1:] + [None]
    isb = []
    for i in range(n):
        b = (gp[i] is not None and 56 <= gp[i] <= 76) or (gn[i] is not None and 56 <= gn[i] <= 76)
        isb.append(b)
    # first line on page after head is body if next gap body-ish or it's alone
    last = -1
    for i in range(n):
        if isb[i]:
            # stop if we've seen >=2 consecutive non-body lines before (footnote block began)
            if i >= 2 and not isb[i-1] and not isb[i-2] and last >= 0:
                break
            last = i
    # page-final short body line (superscript marker shrinks its baseline gap)
    if last >= 0 and last + 1 < n and 48 <= gp[last+1] <= 57 and (last + 2 >= n or gp[last+2] > 75):
        print('extra', pg, L[last+1]['text'])
        last += 1
    body = L[:last+1]; notes = L[last+1:]
    out.append({'page': pg, 'pi': pi, 'body': [l['text'] for l in body], 'left': [l['left'] for l in body], 'right': [l['right'] for l in body], 'gp': gp[:len(body)]})
    dbg.write(f"===== p{pg} (pi {pi})\n")
    for i, l in enumerate(L):
        dbg.write(f"{'B' if i <= last else ' '}{'*' if isb[i] else ' '} {gp[i] if gp[i] is not None else 0:5.0f} | {l['text']}\n")
json.dump(out, open(sys.argv[2], 'w'), indent=0, ensure_ascii=False)
