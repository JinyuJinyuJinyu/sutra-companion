"""Extract plain body text from a CBETA P5 XML file (lem readings, gaiji resolved, notes dropped)."""
import sys, xml.etree.ElementTree as ET
NS = {'tei': 'http://www.tei-c.org/ns/1.0', 'cb': 'http://www.cbeta.org/ns/1.0'}
T = '{http://www.tei-c.org/ns/1.0}'; CB = '{http://www.cbeta.org/ns/1.0}'
tree = ET.parse(sys.argv[1]); root = tree.getroot()
gaiji = {}
for ch in root.iter(T + 'char'):
    cid = ch.get('{http://www.w3.org/XML/1998/namespace}id')
    val = None
    for m in ch.iter(T + 'mapping'):
        if m.get('type') in ('unicode', 'normal_unicode') and m.text:
            val = val or m.text
    for c in ch.iter(T + 'charProp'):
        if c.find(T + 'localName') is not None and c.find(T + 'localName').text == 'composition':
            comp = c.find(T + 'value').text
            if val is None: val = '[' + comp + ']'
    gaiji[cid] = val or '?'
out = []
SKIP = {T + 'note', T + 'rdg', CB + 'mulu', T + 'teiHeader', CB + 'docNumber', CB + 'fan', CB + 't_skip'}
def walk(e):
    if e.tag in SKIP: 
        out.append(e.tail or ''); return
    if e.tag == T + 'g':
        out.append(gaiji.get(e.get('ref', '').lstrip('#'), '?'))
        out.append(e.tail or ''); return
    if e.tag == T + 'lb': out.append('')
    if e.tag in (T + 'p', T + 'lg', T + 'l', T + 'head', CB + 'jhead', T + 'byline', CB + 'juan', T + 'item'): out.append('\n')
    out.append(e.text or '')
    for c in e: walk(c)
    if e.tag == T + 'l': out.append(' ')
    out.append(e.tail or '')
body = root.find('.//' + T + 'body')
walk(body)
import re
txt = ''.join(out)
txt = re.sub(r'[ \t]*\n[ \t\n]*', '\n', txt)
print(txt)
