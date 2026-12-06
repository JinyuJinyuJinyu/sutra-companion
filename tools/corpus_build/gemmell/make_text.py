"""Rebuild data/corpus_src/gemmell/gemmell_1912_main_text.txt from the archive.org OCR (djvu XML).

Usage: python tools/corpus_build/gemmell/make_text.py
Steps: parse_djvu.py (OCR words -> lines) -> split_body.py (drop running heads and footnotes by line spacing)
-> clean_gemmell.py (join lines into paragraphs, undo hyphenation) -> fix_gemmell.py (OCR fixes checked against
page images). "NOT FOUND" lines from fix_gemmell.py are rules for OCR variants that do not occur; they are harmless.
Then check the corpus English: python tools/corpus_build/gemmell/en_check.py corpus/diamond_sutra.json data/corpus_src/gemmell/gemmell_1912_main_text.txt
(expected: two differences only, the OCR fixes perfeet->perfect and thirtytwo->thirty-two made in the corpus).
"""
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE.parents[2] / "data" / "corpus_src" / "gemmell"


def run(script, *args):
    subprocess.run([sys.executable, str(HERE / script), *map(str, args)], check=True)


with tempfile.TemporaryDirectory() as tmp:
    t = Path(tmp)
    run("parse_djvu.py", SRC / "cu31924022914588_djvu.xml.gz", t / "pages.json")
    run("split_body.py", t / "pages.json", t / "body.json", t / "debug.txt")
    run("clean_gemmell.py", t / "body.json", t / "paras.txt", t / "hyphen_joins.txt")
    run("fix_gemmell.py", t / "paras.txt", SRC / "gemmell_1912_main_text.txt")
print("wrote", SRC / "gemmell_1912_main_text.txt")
