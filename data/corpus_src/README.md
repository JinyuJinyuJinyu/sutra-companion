Regenerate: `python tools/corpus_build/fetch_cbeta.py` rebuilds `cbeta/*.txt`, and `python tools/corpus_build/gemmell/make_text.py` rebuilds `gemmell/gemmell_1912_main_text.txt`. The `web/*.wiki` files are raw wikitext (`?action=raw`), fetched 2026-12-05. These are the reference texts the corpus was checked against; the build itself reads only `web/zhws_lengyan_shenzhou.wiki`.

| File | Source | Licence |
|---|---|---|
| [test1219/pages.md](test1219/pages.md), [pinyin.txt](test1219/pinyin.txt) | User-provided chant book photos, pp. 1–27, 60–61 and 90–96. [Photo index and service order](../../test1219/README.md) | For field testing. Original photos stay local. No redistribution permission supplied. |
| `cbeta/T08n0235` 金剛經, `T08n0251` 心經, `T09n0262` 法華經, `T12n0366` 阿彌陀經, `T19n0945` 楞嚴經, `T20n1060` 大悲心陀羅尼經, `J19nB044` 諸經日誦集要 (Ming liturgy), `J30nB260` 書玉 大懺悔文略解, `J32nB277` 雲棲法彙, `X13n0285` 蕅益 楞嚴經文句 | CBETA 中華電子佛典協會, XML P5 (github.com/cbeta-org/xml-p5, master, 2026-12-05). Extracted with `tools/corpus_build/cbeta_text.py`: notes, variant readings and markup dropped; gaiji resolved, and any unresolved one written as `U+XXXX`. Base editions: 大正藏 (© 大藏出版), 卍新纂續藏經 (© 國書刊行會), 嘉興藏 (新文豐) | **CC BY-NC-SA 4.0**, per https://www.cbeta.org/copyright. Keep this notice with the files. **Non-commercial only**: if the app is ever used commercially, delete these files. The build does not read them. |
| `gemmell/cu31924022914588_djvu.xml.gz` (OCR), `gemmell/gemmell_1912_main_text.txt` (cleaned main text) | W. Gemmell, *The Diamond Sutra (Chin-Kang-Ching) or Prajna-Paramita*, London: Kegan Paul, 1912. OCR from https://archive.org/details/cu31924022914588 | Public domain: published 1912. For life+70 countries, verify Gemmell's death date. |
| `web/zhws_lengyan_shenzhou.wiki` | zh.wikisource 「楞嚴經/楞嚴神咒」, https://zh.wikisource.org/wiki/楞嚴經/楞嚴神咒 | CC BY-SA 4.0; authors are listed in the page history. The mantra text itself is public domain. |
| `web/zhws_88fo_dachanhui.wiki` | zh.wikisource 「八十八佛大懺悔文」, https://zh.wikisource.org/wiki/八十八佛大懺悔文 | CC BY-SA 4.0 (as above) |
| `web/enwp_ten_small_mantras.wiki` | English Wikipedia "Ten Small Mantras", https://en.wikipedia.org/wiki/Ten_Small_Mantras | CC BY-SA 4.0 (as above) |

**Not included**, because redistribution rights are unclear or the file is a large binary. Fetch these if needed:
- Diamond Sutra modern transcriptions, the witnesses for `diamond_witnesses/` (save them as `a.txt`, `6l.txt` and `g.txt`):
  - https://www.amtb.tw/pdf/09-23g_word.pdf (save as `a.txt`; convert the PDF to text with pdftotext)
  - https://www.6laws.net/99life/lawbook/金剛經.htm (save as `6l.txt`)
  - https://www.gutenberg.org/ebooks/24098.txt.utf-8 (save as `g.txt`; public domain, under Project Gutenberg's licence terms)
- Amitābha Sutra modern transcriptions used for the cross-check:
  - https://www.6laws.net/99life/lawbook/佛說阿彌陀經.htm
  - https://mail.buddhistelibrary.org/zh/albums/central/ch/Dhamma/AmitabhaSutra.pdf
- Gemmell page scans (PDF, used to check OCR spots): https://archive.org/details/cu31924022914588
- Public-domain English that was checked and not used (see docs/TRANSLATION_SOURCES.md §2):
  - Beal 1865 Heart Sutra: https://archive.org/details/jstor-25207648
  - Beal 1865 Diamond Sutra: https://archive.org/details/jstor-25207647
  - Beal 1871 *Catena*: https://archive.org/details/buddhistscriptur00bealuoft
- CBETA J33nB277 (雲棲法彙 part 2; searched, not used): https://raw.githubusercontent.com/cbeta-org/xml-p5/master/J/J33/J33nB277.xml
