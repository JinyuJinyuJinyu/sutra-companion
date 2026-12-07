"""Re-download the CBETA XML P5 sources and re-extract data/corpus_src/cbeta/*.txt.

Usage: python tools/corpus_build/fetch_cbeta.py [WORK ...]   (default: every .txt already in data/corpus_src/cbeta)
Source: https://github.com/cbeta-org/xml-p5 (master). CBETA licence: CC BY-NC-SA 4.0, see data/corpus_src/README.md.
"""
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

from lib import SRC

HERE = Path(__file__).resolve().parent
OUT = SRC / "cbeta"
works = sys.argv[1:] or sorted(p.stem for p in OUT.glob("*.txt"))
with tempfile.TemporaryDirectory() as tmp:
    for w in works:
        url = f"https://raw.githubusercontent.com/cbeta-org/xml-p5/master/{w[0]}/{w[:3]}/{w}.xml"
        xml = Path(tmp) / f"{w}.xml"
        req = urllib.request.Request(url, headers={"User-Agent": "sutra-companion corpus build"})
        with urllib.request.urlopen(req, timeout=120) as r:
            xml.write_bytes(r.read())
        txt = subprocess.run([sys.executable, str(HERE / "cbeta_text.py"), str(xml)],
                             check=True, capture_output=True, text=True).stdout
        (OUT / f"{w}.txt").write_text(txt, encoding="utf-8")
        print(w, len(txt), "chars")
