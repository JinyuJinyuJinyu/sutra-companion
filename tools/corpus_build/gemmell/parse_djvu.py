"""Usage: python parse_djvu.py DJVU_XML[.gz] PAGES_JSON  (archive.org cu31924022914588_djvu.xml)."""
import gzip, re, sys, statistics, json
import xml.etree.ElementTree as ET
src = sys.argv[1]
tree = ET.parse(gzip.open(src) if src.endswith('.gz') else src)
pages = []
for pi, obj in enumerate(tree.getroot().iter('OBJECT')):
    lines = []
    for ln in obj.iter('LINE'):
        ws = []
        for w in ln.iter('WORD'):
            c = list(map(int, w.get('coords').split(',')[:4]))
            ws.append((w.text or "", c + [int(w.get("coords").split(",")[4]) if len(w.get("coords").split(","))>4 else c[1]]))
        if not ws: continue
        hs = [c[1]-c[3] for _, c in ws]
        lines.append({'text': ' '.join(t for t, _ in ws), 'left': min(c[0] for _, c in ws),
                      'right': max(c[2] for _, c in ws), 'bottom': max(c[1] for _, c in ws),
                      'top': min(c[3] for _, c in ws), 'h': statistics.median(hs), 'base': statistics.median([c[4] for _, c in ws])})
    pages.append(lines)
json.dump(pages, open(sys.argv[2], 'w'))
print(len(pages))
