Regenerate the corpus: `conda run -n sutra python tools/corpus_build/build_all.py` (rewrites `corpus/*.json` and `corpus/programs/*.json`; then run `python -m tools.check_corpus`).

- One generator per text or text family; `build_all.py` maps each script to the files it writes. Chinese, English, notes and pinyin are inline in the scripts. The exception is `lyz.py` (楞嚴咒), which parses `data/corpus_src/web/zhws_lengyan_shenzhou.wiki`. `programs.py` runs last; programs keep only texts that exist, and list the rest under `todo`.
- `lib.py` (`emit`, `S`, `DRAFT_EN`) and `readings.py` (`derive`: minimal per-text `readings` from (zh, pinyin) pairs) are shared. Set `SUTRA_CORPUS_OUT=dir` to write elsewhere, e.g. to `diff -r` a rebuild against `corpus/`.
- `chant_book.py` adds the chants in [test1219](../../test1219/README.md). `programs.py` applies the book's spellings and readings to shared texts. Run `python -m pytest tests/test_chant_book.py` to compare the three sections with the Chinese and pinyin transcriptions and check the combined `test1219` operator menu.
- Verification aids, not needed for a rebuild:
  - `diff_zh.py`: diff a file's zh against a span of a `data/corpus_src/cbeta` text.
  - `gemmell/`: rebuild and check the Diamond Sutra English.
  - `diamond_witnesses/`: Taishō/Ming/modern multi-witness diff.
  - `fetch_cbeta.py`: re-download the CBETA sources.
