# Translation sources and licensing

## What the temple needs to do (read this first)

1. **Ask for one licence that covers most of the service.** The **Buddhist Text Translation Society (BTTS)** at btts.org
   (Dharma Realm Buddhist Association, City of Ten Thousand Buddhas, Ukiah, California) publishes a bilingual
   Chinese–English *Daily Recitation Handbook* for the same morning/evening liturgy this corpus follows. It covers the Heart Sutra, the Great Compassion
   Mantra, the Amitābha Sutra, the Universal Door chapter and the short verses. Write to BTTS through the contact page on its website and ask for
   permission to display its English, segment by segment, on screens and phones during services. Say that the use is non-commercial and
   that each passage will be credited. If BTTS declines, the next candidates are Fo Guang Shan, Dharma Drum Mountain and Chung Tai (§3), whose bilingual
   chant books follow the same tradition.
2. **Until a licence arrives, the drafts may be shown only as drafts.** Every text except the Diamond Sutra currently has
   `status: draft` with unreviewed English. Either have a
   monastic or other qualified translator in the temple's lineage review and correct these drafts, then mark them
   `license: permission`, `status: accredited`, translator = the reviewer, or keep them clearly labelled "draft translation" in the UI.
3. **Diamond Sutra:** the English is William Gemmell's 1912 translation, public domain (published 1912), mapped segment by segment,
   `status: accredited`. It can be shown with the credit "tr. William Gemmell (1912)". Two caveats. First, Gemmell is free and Edwardian
   (e.g. 非身 → "not to a physical body, but to mental and spiritual concepts of bodies"); a temple may still prefer a licensed modern
   version. Second, if the app is used outside the US, confirm Gemmell's death date for life+70 countries.
4. **Mantras (大悲咒, 往生咒, …)** are chanted untranslated. The English shown is a Sanskrit restoration plus a short
   interpretive gloss. Have a reviewer approve the glosses, or switch them off.
5. **Check the Chinese against the temple's own chant book.** Printings differ in a few characters (listed in each file's
   `source.text_basis`). Glyph variants don't affect tracking, but different words do.

---

Owner: st2 (corpus). This file records, for every text in `corpus/`:
* where the Chinese came from,
* what the English is and under what terms it may be shown, and
* what can replace each draft.

The app will be shown publicly in temples, so **only `status: accredited` translations are cleared for real
use**. Every `status: draft` translation is a placeholder until a qualified translator has reviewed it, or a licensed text has replaced it.

## 1. Current status (per corpus file)

| id | Chinese | en translation | license / status | Notes |
|---|---|---|---|---|
| diamond_sutra | 金剛般若波羅蜜經 (T235, 鳩摩羅什), modern 流通本 wording incl. the §21 62-char passage; 230 segs | **William Gemmell 1912** | public-domain / **accredited** | Section headings in note.en. Gemmell condenses twice (.020, .202). Free, archaic style (see top, point 3) |
| heart_sutra | 般若波羅蜜多心經 (T251, 玄奘) | AI draft (Claude) | draft / draft | PD options rejected (see §2) |
| great_compassion_mantra | 大悲咒, 84 lines (T1060 lineage) | IAST restoration + interpretive gloss, AI draft | draft / draft | Restoration follows commonly circulated reconstructions; glosses informed by L. Chandra 1988 |
| rebirth_mantra | 往生咒 | IAST restoration + gloss, AI draft | draft / draft | Standard reconstruction (amṛtodbhave …) |
| amitabha_sutra | 佛說阿彌陀經 (T366, 鳩摩羅什) | AI draft (Claude) | draft / draft | No PD translation of the Chinese was found |
| universal_gate | 普門品 (T262 ch.25) | AI draft (Claude) | draft / draft | Beal 1871 is PD but abridged (see §2) |
| incense_praise | 爐香讚 | AI draft | draft / draft | |
| sutra_opening_verse | 開經偈 | AI draft | draft / draft | |
| three_refuges | 三皈依 | AI draft | draft / draft | |
| dedication_verse | 迴向偈 (願以此功德，莊嚴佛淨土…) | AI draft | draft / draft | |
| universal_dedication | 普回向 (願以此功德，普及於一切…) | AI draft | draft / draft | |
| praise_amitabha | 讚佛偈 | AI draft | draft / draft | |
| nianfo | 念佛 + 菩薩聖號 | AI draft | draft / draft | Mostly names; low risk |
| four_great_vows | 四弘誓願 | AI draft | draft / draft | |
| repentance_verse | 懺悔偈 | AI draft | draft / draft | |
| samantabhadra_admonition | 普賢警眾偈 | AI draft | draft / draft | |
| lotus_pool_invocation | 蓮池讚 opening line 南無蓮池海會佛菩薩 | AI draft | draft / draft | Evening service opener |
| shurangama_invocation | 楞嚴咒 preface: 妙湛總持… verse + 南無常住十方佛… homages | AI draft | draft / draft | Precedes shurangama_mantra |
| shurangama_mantra | 楞嚴咒, five assemblies, 2622 chars (Ming-edition wording, T945 lineage) | **Structural captions only** ("Assembly n of 5 · part k") + a few glosses and the heart-mantra restoration in note.en | draft / draft | Chanted untranslated; no line-by-line restoration attempted. Segments are groups of the ．-separated phrases, not the 427 numbered lines of some 課誦本 |
| ten_small_mantras | 十小咒 (如意寶輪王 … 大吉祥天女), 46 segs | IAST restoration + interpretive gloss, AI draft | draft / draft | 功德寶山, 觀音靈感, 七佛滅罪 and 吉祥天女 restorations are uncertain. The 準提 preface verse is translated. #9 duplicates rebirth_mantra |
| great_repentance | 禮佛大懺悔文: 88 Buddhas + 35-Buddha confession + 普賢 vow verses | AI draft (Buddha names rendered literally) | draft / draft | Chinese checked against J19 (Ming) and 書玉 1709 commentary J30nB260 |
| pure_land_vow | 大慈菩薩發願偈 (十方三世佛…) | AI draft | draft / draft | From J32nB277 雲棲法彙 |
| weituo_praise | 韋馱讚 | AI draft | draft / draft | |
| qielan_praise | 伽藍讚 | AI draft | draft / draft | |
| rebirth_preface, amitabha_recitation, bowing_vows | 經末結題、往生咒題、稱誦彌陀聖號、拜願 | AI draft (OpenAI) | draft / draft | [Chant book](../test1219/README.md), pp. 18–22 |
| pure_land_prayer, ten_directions_homage, vow_completion | 淨土文、十方三世一切佛、情與無情同圓種智 | AI draft (OpenAI) | draft / draft | pp. 22–25 |
| pure_land_dedication, compassion_dedication | 回向偈 | AI draft (OpenAI) | draft / draft | Distinct verses on pp. 27 and 61 |
| offering_invocation, offering_homages | 上供文 | AI draft (OpenAI) | draft / draft | pp. 90–93 |
| food_transformation_mantra, food_offering_verse, heavenly_offering_praise | 變食真言、天廚妙供讚 | AI draft (OpenAI) | draft / draft | pp. 94–96. Captions for the mantras |

All drafts were translated directly from the Chinese in the corpus file. Each draft aims to be a faithful sentence-level rendering that a
reviewer can correct, not a polished liturgical English. Known style choices: the bodhisattva is called "Guanshiyin" in
the Universal Gate and "Avalokiteśvara" in the Heart Sutra (as the Chinese names differ: 觀世音 vs 觀自在); bodhisattvas
are not given gendered pronouns; Sanskrit terms keep IAST diacritics.

## 2. Public-domain English translations that were checked

| Translation | Covers | Status | Why it is (not) used |
|---|---|---|---|
| Samuel Beal, "The Páramitá-hṛidaya Sútra", *JRAS* n.s. 1 (1865) 25–28. archive.org `jstor-25207648` (JSTOR Early Journal Content) | Heart Sutra, from Xuanzang's Chinese | PD | **Rejected for display.** It renders 空 as "space" (ākāśa) throughout, reorganises the text under headings ("Avalokiteswara. [The Devata of the Sutra]"), and leaves the mantra unexplained. Unsuitable for a temple audience. |
| Samuel Beal, "Vajra-chhediká, the 'Kin Kong King,' or Diamond Sútra", *JRAS* n.s. 1 (1865). archive.org `jstor-25207647` | Diamond Sutra (Kumārajīva) | PD | Not used: Gemmell (below) is complete and was preferred. |
| William Gemmell, *The Diamond Sutra (Chin-Kang-Ching) or Prajna-Paramita*, London: Kegan Paul, 1912. archive.org `cu31924022914588` | Diamond Sutra (Kumārajīva), complete | PD (published 1912; Gemmell d. before 1950 per catalogue data, but verify death date for life+70 countries) | **Used for diamond_sutra.** Translated from Kumārajīva's Chinese, complete, in Edwardian English. Mapped segment by segment; the joined English is word-for-word identical to the printed main text (OCR checked against page images; footnotes and running heads removed). |
| Samuel Beal, *A Catena of Buddhist Scriptures from the Chinese*, London: Trübner, 1871, pp. 389–396. archive.org `buddhistscriptur00bealuoft` | Universal Gate (普門品) incl. gāthās | PD | **Not used: abridged and dated.** The 33 manifestations are condensed into one bracketed summary, the prose repeats are cut ("so great, etc."), 善男子 is mistranslated "Illustrious youth", and names are in Wade-era forms (Kwan-shai-yin, Akchayamati). The gāthā section (stanzas 1–26) is complete and roughly maps 1:1 onto our gāthā segments. It could serve as an attributed alternative for those segments only. |
| F. Max Müller, *Buddhist Texts from Japan* (Anecdota Oxoniensia, 1881/1884); *Sacred Books of the East* vol. 49 (1894) | Heart Sutra, Smaller Sukhāvatīvyūha | PD | **Not used: translated from the Sanskrit, not the Chinese.** Wording and structure differ from 玄奘/鳩摩羅什 (e.g. the Sanskrit Amitābha text has extra passages and different Buddha lists), so segments would not match. |
| H. Kern, *Saddharma-Puṇḍarīka*, SBE 21 (1884) | Lotus Sutra incl. ch.24 (= Chinese ch.25) | PD | **Not used: translated from the Sanskrit.** The Sanskrit gāthās differ substantially from the Chinese ones. |
| W. E. Soothill, *The Lotus of the Wonderful Law*, Oxford: Clarendon, 1930 | Lotus Sutra (Kumārajīva), **abridged** | PD in the US since 2026-01-01 (published 1930) and in life+70 countries (Soothill d. 1935). Verify for the target country. | **Not checked for content** (no digital copy located). Abridged, so likely incomplete for ch.25. |

## 3. Modern translations: candidates for the temple to license

These are under copyright. **Do not copy them into the corpus** unless the temple obtains permission. Listed by
relevance to this corpus. Contact routes are the publishers' own permission or contact pages: no individual addresses are recorded here.

| Translator / publisher | Covers | Notes |
|---|---|---|
| **Buddhist Text Translation Society (BTTS)**, Dharma Realm Buddhist Association (City of Ten Thousand Buddhas, Ukiah, CA). Website: btts.org (permissions via BTTS contact page) | Heart Sutra, Amitabha Sutra, Universal Door chapter, Great Compassion Mantra; the *Daily Recitation Handbook* (bilingual 早晚課) | **Best single licence:** the Handbook covers nearly the whole morning/evening service in the same Chinese liturgy, with established English. |
| **BDK America** (Numata Center / Bukkyō Dendō Kyōkai). Website: bdkamerica.org | BDK English Tripiṭaka: *The Lotus Sutra* (Kubo & Yuyama), *The Three Pure Land Sutras* (Inagaki & Stewart), *The Heart Sutra* commentaries | Free PDFs for reading; redistribution or display needs permission. |
| **Fo Guang Shan** (佛光山) International Translation Center / BLIA | Bilingual chanting books (早晚課, verses) | Taiwanese liturgy, same tradition as this corpus. |
| **Dharma Drum Mountain** (法鼓山), Chung Tai Chan Monastery (中台禪寺), Hsi Lai Temple | Bilingual liturgy booklets | Same tradition; often willing to grant use to other temples. |
| **Plum Village / Parallax Press** (Thich Nhat Hanh Foundation) | Heart Sutra (2014 revision), chants | Translation differs deliberately from the Chinese wording; only for the Heart Sutra. |
| **Red Pine** (Bill Porter), *The Heart Sutra*, Counterpoint 2004 | Heart Sutra | Translated from the Sanskrit and Chinese with commentary. |
| **Edward Conze**, *Buddhist Wisdom Books*, Allen & Unwin 1958 (now Routledge) | Heart Sutra, Diamond Sutra | From the Sanskrit. |
| **Burton Watson**, *The Lotus Sutra*, Columbia UP 1993 (rights partly held by Soka Gakkai) | Lotus ch.25 | From Kumārajīva; widely used. |
| **Leon Hurvitz**, *Scripture of the Lotus Blossom of the Fine Dharma*, Columbia UP 1976/2009 | Lotus ch.25 | Scholarly. |
| **Gene Reeves**, *The Lotus Sutra*, Wisdom Publications 2008 | Lotus ch.25 | Readable modern English. |
| **Kato, Tamura & Miyasaka**, *The Threefold Lotus Sutra*, Kosei 1975 | Lotus ch.25 | Revision of Soothill/Schiffer. |
| **Hisao Inagaki**, *The Three Pure Land Sutras* (BDK 2003; Nagata Bunshodo 1994) | Amitabha Sutra | Standard Pure Land translation. |
| **Shin Buddhism Translation Series** (Hongwanji International Center) | Amida Sutra | Jōdo Shinshū usage. |
| **A. Charles Muller** (acmuller.net) | Heart Sutra (direct from T251) | Short, precise; ask the author for permission. |
| **Amitabha Buddhist Society / Pure Land Learning College** (淨空法師 lineage) | Amitabha Sutra, verses | Often free-distribution ("not for sale"); ask for written permission. |
| **Lokesh Chandra**, *The Thousand-Armed Avalokiteśvara*, IGNCA/Abhinav 1988 | Great Compassion Dhāraṇī reconstruction | Scholarly reconstruction: cite it, don't copy it. |
| **D. T. Suzuki**, *Manual of Zen Buddhism*, 1935 | Heart Sutra, Great Compassion Dhāraṇī, Kannon sutra | PD in Japan (d. 1966). US status uncertain (1935 publication + URAA restoration): do not assume PD. |

Openly licensed: English Wikisource hosts some translations under CC BY-SA 4.0, which allows reuse with attribution and share-alike. Check
each page's history and licence before use. 84000 translations are from the Tibetan and are CC BY-NC-ND, so they are unsuitable.

## 4. Chinese text sources

* CBETA XML P5 (github.com/cbeta-org/xml-p5), Taishō and Jiaxing canon. Used for character-level diffs:
  T08n0251 (Heart), T20n1060 (大悲咒), T12n0366 (Amitābha), T09n0262 (Lotus), J19nB044 諸經日誦集要 (Ming liturgy collection).
  Also T19n0945 (楞嚴經 for the 楞嚴咒), X13n0285 (蕅益 楞嚴經文句: Ming-edition 楞嚴咒), J32nB277 雲棲法彙 (韋馱讚, 伽藍讚, 大慈菩薩發願偈).
  J30nB260 書玉《大懺悔文略解》(1709) for the 禮佛大懺悔文.
* 楞嚴咒: liturgical transcription from zh.wikisource "楞嚴經/楞嚴神咒". Its conversion artifacts were corrected against T0945/X0285
  (details in `shurangama_mantra.json` `source.text_basis`). 十小咒: modern text as transcribed in English Wikipedia "Ten Small Mantras",
  cross-checked against J19nB044. Both are transcriptions of public-domain liturgy. Only the character sequence is used, re-segmented by us.
* Modern liturgical wording (課誦本, 禪門日誦 / 佛門必備課誦本 tradition): for the Amitābha Sutra it was confirmed against two
  independent modern online transcriptions. Where sources disagree, the choice is recorded in each file's
  `source.text_basis`.
* Reproducibility: the generators are in `tools/corpus_build/`; `build_all.py` rebuilds `corpus/` byte for byte. The reference texts are in
  `data/corpus_src/`, with sources, licences and URLs for files not included in its README.
* CBETA texts are free for non-commercial use under CBETA's terms (CC BY-NC-SA 4.0). The canonical Chinese wording itself is centuries old
  and in the public domain. Our segmentation and punctuation are our own.

## 5. Open items

* diamond_sutra: the wording follows the modern 流通本, which differs from both Taishō and Ming in ten places with 即 for 則 (listed in
  `source.text_basis`). Check these against the temple's own book.
* Have every draft reviewed by a qualified translator, ideally a monastic of the temple's lineage. Then either
  promote it to `status: accredited` (license `permission` or the temple's own grant) or replace it with a licensed text.
* Check the 大悲咒 glyph choices (悉吉慄埵, 愣, 參, 摩麼, 羯懞, 那摩婆薩多) against the temple's own chant book, because printings differ.
* 楞嚴咒: check against the temple's printed 課誦本, especially the syllable variants listed in `source.text_basis`
  (e.g. 毗陀夜闍 vs 毗陀耶闍, 什伐囉 vs 什佛囉) and readings that vary between temples (若闍 ruo/re she). If the temple's book
  numbers the mantra in 427 lines, the segments could be re-cut one per line, as for the 大悲咒.
* 十小咒: the Sanskrit restorations for 功德寶山神咒, 觀音靈感真言, 七佛滅罪真言 and 大吉祥天女咒 are uncertain. Have a reviewer
  approve them or hide tr.en for these mantras.
* Programs still list as `todo`: 蒙山施食 (mengshan_food_offering). The Ming J19 copy is abbreviated (it has rubrics such as 念心經了，往生咒), so it needs
  a modern 課誦本 source. Its many short mantras also need IAST restorations.
