# Chant book · test1219

[Read the Chinese by page](../data/corpus_src/test1219/pages.md), check the
[tone-marked pinyin](../data/corpus_src/test1219/pinyin.txt) or use the
[photo index](#photo-index) to check a passage against its original. The HEIC links
open the local files in this folder. The corpus and tests work without the photos.

## Running the service

The operator menu lists only the texts loaded when the server starts. **For a rehearsal
of all photographed pages**, including 上供文 and 變食真言, use the combined program.

```bash
python -m sutra_companion.server --mic --program test1219 --open
```

This follows page order. To browse the entire corpus without a fixed service order,
run `python -m sutra_companion.server --mic --open` without `--program`.

Run these commands from the repository root in the `sutra` environment. They listen
to the microphone without saving audio. After a restart, open the new operator URL
printed in the terminal.

| Pages | Individual service | Command |
|---|---|---|
| 1–27 | 念佛課誦程序 | `python -m sutra_companion.server --mic --program nianfo_service --open` |
| 60–61 | 三皈依文、回向偈 | `python -m sutra_companion.server --mic --program refuges_dedication --open` |
| 90–96 | 上供文、變食真言、天廚妙供讚 | `python -m sutra_companion.server --mic --program food_offering --open` |

The second and third programs cover photographed excerpts. The book gives no order
connecting the three services. See the [field guide](../docs/FIELD_TEST.md) for the
operator controls, recording with permission, and testing on a phone. English is an
unreviewed draft. The new mantras have English captions.

## 念佛課誦程序

The pink contents page gives the start of each section. Several pages contain the
end of one section and the start of the next.

| 項次 | 題名 | 起頁 |
|---|---|---|
| 一 | 爐香讚 | [1](../data/corpus_src/test1219/pages.md#p1) |
| 二 | 佛說阿彌陀經 | [2](../data/corpus_src/test1219/pages.md#p2) |
| 三 | 往生咒 | [18](../data/corpus_src/test1219/pages.md#p18) |
| 四 | 讚佛偈 | [19](../data/corpus_src/test1219/pages.md#p19) |
| 五 | 稱誦彌陀聖號 | [20](../data/corpus_src/test1219/pages.md#p20) |
| 六 | 拜願 | [21](../data/corpus_src/test1219/pages.md#p21) |
| 七 | 淨土文 | [22](../data/corpus_src/test1219/pages.md#p22) |
| 八 | 大慈菩薩發願偈 | [24](../data/corpus_src/test1219/pages.md#p24) |
| 九 | 三皈依文 | [26](../data/corpus_src/test1219/pages.md#p26) |
| 十 | 回向偈 | [27](../data/corpus_src/test1219/pages.md#p27) |

## Photo index

Read each spread from the right page to the left, with vertical columns read from
right to left. The spreads from IMG_6127 onward need a quarter turn counterclockwise.
An asterisk marks a page number inferred from the sequence and the contents page
where available. The bottom edge is outside the frame in those shots.

| Sequence | Original | Printed page | Title or passage |
|---:|---|---|---|
| 01 | [IMG_6115.HEIC](IMG_6115.HEIC) | [1](../data/corpus_src/test1219/pages.md#p1) | 一、爐香讚 |
| 02 | [IMG_6116.HEIC](IMG_6116.HEIC) | [60](../data/corpus_src/test1219/pages.md#p60) | 七、三皈依文 · heading on the facing page |
| 03 | [IMG_6117.HEIC](IMG_6117.HEIC) | [61](../data/corpus_src/test1219/pages.md#p61) | 八、回向偈 · 慈悲喜捨遍法界 |
| 04 | [IMG_6118.HEIC](IMG_6118.HEIC) | [90](../data/corpus_src/test1219/pages.md#p90) | 二、上供文 · 南無靈山會上佛菩薩 |
| 05 | [IMG_6119.HEIC](IMG_6119.HEIC) | [91*](../data/corpus_src/test1219/pages.md#p91) | 上供文 · 南無本師釋迦牟尼佛 |
| 06 | [IMG_6120.HEIC](IMG_6120.HEIC) | [92](../data/corpus_src/test1219/pages.md#p92) | 上供文 · 南無大智文殊師利菩薩 |
| 07 | [IMG_6121.HEIC](IMG_6121.HEIC) | [93*](../data/corpus_src/test1219/pages.md#p93) | 上供文 · 南無大願地藏王菩薩 |
| 08 | [IMG_6122.HEIC](IMG_6122.HEIC) | [94](../data/corpus_src/test1219/pages.md#p94) | 三、變食真言 · 曩謨薩嚩怛他誐多 |
| 09 | [IMG_6123.HEIC](IMG_6123.HEIC) | [95](../data/corpus_src/test1219/pages.md#p95) | 變食真言 · 此食色香味 |
| 10 | [IMG_6124.HEIC](IMG_6124.HEIC) | [96](../data/corpus_src/test1219/pages.md#p96) | 四、天廚妙供讚 |
| 11 | [IMG_6125.HEIC](IMG_6125.HEIC) | [96*](../data/corpus_src/test1219/pages.md#p96) | 天廚妙供讚 · second exposure of the same page |
| 12 | [IMG_6126.HEIC](IMG_6126.HEIC) | [目錄](#念佛課誦程序) | 念佛課誦程序 |
| 13 | [IMG_6127.HEIC](IMG_6127.HEIC) | [2](../data/corpus_src/test1219/pages.md#p2)–[3](../data/corpus_src/test1219/pages.md#p3) | 二、佛說阿彌陀經 · 南無蓮池海會佛菩薩、如是我聞 |
| 14 | [IMG_6128.HEIC](IMG_6128.HEIC) | [4](../data/corpus_src/test1219/pages.md#p4)–[5](../data/corpus_src/test1219/pages.md#p5) | 佛說阿彌陀經 · 從是西方、七寶池 |
| 15 | [IMG_6129.HEIC](IMG_6129.HEIC) | [6](../data/corpus_src/test1219/pages.md#p6)–[7](../data/corpus_src/test1219/pages.md#p7) | 佛說阿彌陀經 · 盛眾妙華、微風吹動 |
| 16 | [IMG_6130.HEIC](IMG_6130.HEIC) | [8](../data/corpus_src/test1219/pages.md#p8)–[9](../data/corpus_src/test1219/pages.md#p9) | 佛說阿彌陀經 · 彼佛光明無量、阿鞞跋致 |
| 17 | [IMG_6131.HEIC](IMG_6131.HEIC) | [10](../data/corpus_src/test1219/pages.md#p10)–[11](../data/corpus_src/test1219/pages.md#p11) | 佛說阿彌陀經 · 執持名號、東方、南方 |
| 18 | [IMG_6132.HEIC](IMG_6132.HEIC) | [12](../data/corpus_src/test1219/pages.md#p12)–[13](../data/corpus_src/test1219/pages.md#p13) | 佛說阿彌陀經 · 西方、北方、下方 |
| 19 | [IMG_6133.HEIC](IMG_6133.HEIC) | [14](../data/corpus_src/test1219/pages.md#p14)–[15](../data/corpus_src/test1219/pages.md#p15) | 佛說阿彌陀經 · 上方、一切諸佛所護念經 |
| 20 | [IMG_6134.HEIC](IMG_6134.HEIC) | [16](../data/corpus_src/test1219/pages.md#p16)–[17](../data/corpus_src/test1219/pages.md#p17) | 佛說阿彌陀經 · 已發願、五濁惡世 |
| 21 | [IMG_6135.HEIC](IMG_6135.HEIC) | [18](../data/corpus_src/test1219/pages.md#p18)–[19](../data/corpus_src/test1219/pages.md#p19) | 佛說阿彌陀經結題、三、往生咒、四、讚佛偈 |
| 22 | [IMG_6136.HEIC](IMG_6136.HEIC) | [20](../data/corpus_src/test1219/pages.md#p20)–[21*](../data/corpus_src/test1219/pages.md#p21) | 讚佛偈、五、稱誦彌陀聖號、六、拜願 |
| 23 | [IMG_6137.HEIC](IMG_6137.HEIC) | [22](../data/corpus_src/test1219/pages.md#p22)–[23](../data/corpus_src/test1219/pages.md#p23) | 拜願、七、淨土文 |
| 24 | [IMG_6138.HEIC](IMG_6138.HEIC) | [24](../data/corpus_src/test1219/pages.md#p24)–[25](../data/corpus_src/test1219/pages.md#p25) | 淨土文、八、大慈菩薩發願偈 |
| 25 | [IMG_6139.HEIC](IMG_6139.HEIC) | [26](../data/corpus_src/test1219/pages.md#p26)–[27](../data/corpus_src/test1219/pages.md#p27) | 九、三皈依文、十、回向偈 · 願生西方淨土中 |

## Reading and repeat cues

- The transcription keeps the printed page breaks and the five columns of 24 characters
  on each full sutra page. Punctuation and spacing have been regularized. Quoted lines
  describe directions. The tracker excludes these, section headings and musical symbols.
- The pinyin reference follows the lines of the Chinese source. It skips the 拜願 grid
  on pp. 21–22, which has no printed pinyin. The app displays toneless readings, including 阿彌陀
  *o mi tuo*, 舍利弗 *she li fo*, 衣祴 *yi ge*, 信樂 *xin yao*, 戒行 *jie heng* and 唵 *an*.
- On p. 18 the closing sutra title and the long name of the dhāraṇī are optional.
  The three repetitions apply to the mantra body.
- On p. 20 the six-syllable name can continue for 100 or 1,000 recitations. The tracker
  uses 100 for the six-syllable form and 10 for the open-ended four-syllable form.
  Both can end early or continue. The east and west columns on pp. 21–22 give each name twice.
- On p. 93, 再回念各三遍 is modeled as three recitations of each name. If the leader
  reads the list once first, jump back to 南無常住十方佛 for the return pass.
  On p. 94 repeat each mantra three times separately. On p. 95 recite the verse once
  and the final mantra three times. Use the operator controls for slow sung praises.
