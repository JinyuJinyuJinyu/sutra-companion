# Test audio: sources and licences

Audio files (`*.wav`, `*.mp3`, `*.ogg`) are git-ignored. Re-download the originals into `data/audio/orig/`
using the URLs below. Then rebuild the 16 kHz files and the derived files with the commands at the end.
Ground truth (`*.gt.json`) is committed.

## Real recordings (originals in `orig/`)

| test file | original | licence | author | notes |
|---|---|---|---|---|
| heart_sutra-lay1.wav | [Commons: Bore Xinjing … recited by a Chinese Buddhist layperson.ogg](https://commons.wikimedia.org/wiki/File:Bore_Xinjing_%E8%88%AC%E8%8B%A5%E5%BF%83%E7%BB%8F_(Heart_Sutra)_in_Mandarin_recited_by_a_Chinese_Buddhist_layperson.ogg) | CC0 | Nyarlathotep1001 (2025) | solo Mandarin chant-recitation of the liturgical Heart Sutra, 133 s; the title is sung melodically |
| heart_sutra-lay2.wav | [Commons: … layperson 2.ogg](https://commons.wikimedia.org/wiki/File:Bore_Xinjing_%E8%88%AC%E8%8B%A5%E5%BF%83%E7%BB%8F_(Heart_Sutra)_in_Mandarin_recited_by_a_Chinese_Buddhist_layperson_2.ogg) | CC0 | Nyarlathotep1001 (2025) | second take, 129 s |
| heart_sutra-twread.wav | [Commons: 摩訶般若波羅蜜多心經.ogg](https://commons.wikimedia.org/wiki/File:%E6%91%A9%E8%A8%B6%E8%88%AC%E8%8B%A5%E6%B3%A2%E7%BE%85%E8%9C%9C%E5%A4%9A%E5%BF%83%E7%B6%93.ogg) | CC BY-SA 4.0 | Peacearth (2016) | Taiwan-Mandarin *reading* (not chant), 212 s. 0–119 s: Wikisource intro + Kumārajīva's 摩訶般若波羅蜜大明咒經 (a different, very similar text). 120.9–200.4 s: Xuanzang Heart Sutra (the GT). 201–212 s: licence outro |
| lingyin-group.wav | [Commons: Chanting at Lingyin Temple, Hangzhou.ogg](https://commons.wikimedia.org/wiki/File:Chanting_at_Lingyin_Temple,_Hangzhou.ogg) | CC BY-SA 3.0 | LouiseBrown1981 (2010) | monks in a temple hall, 63 s, text unknown / unintelligible |
| shurangama-hsuanhua.wav | [Commons: Buddhism Shurangama dharani chant 120 150.ogg](https://commons.wikimedia.org/wiki/File:Buddhism_Shurangama_dharani_chant_120_150.ogg) | CC BY-SA 3.0 | Ven. Master Hsuan Hua (via archive.org Shurangama_Mantra_003) | 30 s clip from a dharma talk with chanting |
| nianfo-chilin_group.wav | [freesound 458983](https://freesound.org/people/Oplurus/sounds/458983/) "Monks chanting in Chi Lin nunnery, Hong Kong" | CC0 | Oplurus | group 南無阿彌陀佛 recitation with instruments, 91 s (HQ preview mp3) |
| temple-jadebuddha_group.wav | [freesound 186677](https://freesound.org/people/timsc/sounds/186677/) "Monks Chanting in Jade Buddha Temple, Shanghai" | CC0 | timsc | distant group chanting + crowd, 292 s |
| names-mycompass_monk.wav | [freesound 383167](https://freesound.org/people/mycompasstv/sounds/383167/) "Buddhist Monk Chant / prayer, China" | CC0 | mycompasstv | monk chanting Buddha names (南無…佛) and mantras with instruments, 174 s |
| congregation-bodawei_420s.wav | [freesound 825191](https://freesound.org/people/bodawei/sounds/825191/) "Buddhist Monks and congregation chanting" | CC0 | bodawei | 300 s excerpt (420–720 s) of a 30 min service, fast group sutra recitation (probably 地藏經) |

Also downloaded but not used in a test file: freesound [320270](https://freesound.org/people/xserra/sounds/320270/) (CC BY 4.0, xserra, Buddhist song), [546980](https://freesound.org/people/mmiron/sounds/546980/) (CC BY 4.0, mmiron, city-temple mantra singing), [197287](https://freesound.org/people/Adrian_Gomar/sounds/197287/) (CC BY 3.0, Adrian_Gomar).

## FGS test set: held-out TEST split (originals in `orig/fgs/`)

Studio recordings by 佛光山梵唄讚頌團 (Fo Guang Shan Buddhist Choir), from the choir's official YouTube
channel 佛光山梵唄讚頌團-如是我聞 (one track via the label's auto-generated "Topic" channel).
**Licence: ℗ 如是我聞文化股份有限公司, all rights reserved.** Use them for local evaluation only. Never commit,
redistribute, ship or upload the audio. The `*.m4a` and `*.wav` files are git-ignored; the `*.gt.json` files
(timings + corpus text) and `TEST_OOC.txt` are committed. Everything here is TEST. The recordings above
are the dev set: tune nothing on these files.

All 25 clips are unison group chanting (monastics) with ritual percussion (法器), clean studio sound and no
crowd noise. The exceptions are the two `talk-` clips (one monastic speaking Mandarin). Mantras:
大悲咒 ×2, 十小咒, 往生咒 ×3, 楞嚴咒. There are 19 corpus clips (167 min) and 6 out-of-corpus clips (28 min,
listed in `TEST_OOC.txt`), 3.25 h in all.

| original (`orig/fgs/`) | source | duration | contents |
|---|---|---|---|
| fgs-zwk_amitabha.m4a | [56ORxkfgi8U](https://www.youtube.com/watch?v=56ORxkfgi8U) 早晚課《佛說阿彌陀經》 (2020) | 1830 s | 蓮池讚 · 阿彌陀經 · 往生咒 ×3 · 讚佛偈 · 念佛 · 淨土發願文 · 回向 |
| fgs-zwk_shurangama.m4a | [G_j8ShD7jgQ](https://www.youtube.com/watch?v=G_j8ShD7jgQ) 早晚課《大佛頂首楞嚴神咒》 (2020) | 1720 s | 本師 ×3 · 開經偈 · 妙湛總持 · 楞嚴咒 · 三皈依 · 回向 |
| fgs-zwk_repentance88.m4a | [LDffkmSgUm8](https://www.youtube.com/watch?v=LDffkmSgUm8) 早晚課《八十八佛大懺悔文》 (2021) | 1645 s | 八十八佛 · 懺悔偈 · 四弘誓願 · 三皈依 · 回向 |
| fgs-zwk_universal_gate.m4a | [tukLNS8vUYU](https://www.youtube.com/watch?v=tukLNS8vUYU) 早晚課《普門品》 (2020) | 1550 s | 南無大悲觀世音菩薩 · 開經偈 · 普門品 · 大悲咒 · 拜願 · 回向 |
| fgs-zwk_samantabhadra.m4a | [yieC0zMVTQI](https://www.youtube.com/watch?v=yieC0zMVTQI) 早晚課《普賢十大願》 (2020) | 1590 s | 0–578 s is the **same recording** as fgs-dabei_tsm (waveform r = 0.98), so only an OOC clip comes from here: 觀文佛號 · 普賢十大願 · 四生九有 · 三皈依 · 回向 |
| fgs-dabei_tsm.m4a | [KSnlKQmh3rs](https://www.youtube.com/watch?v=KSnlKQmh3rs) 〈大悲十小咒〉 (2022) | 583 s | 大悲咒 · 十小咒 · 心經 |
| fgs-heart_sutra.m4a | [05afVkG-JmM](https://www.youtube.com/watch?v=05afVkG-JmM) 般若波羅蜜多心經, album 千佛禮讚 (2007) | 340 s | 本師 · 心經 · 摩訶般若波羅蜜多 |
| fgs-incense_praise.m4a | [uyFkFDBmi6U](https://www.youtube.com/watch?v=uyFkFDBmi6U) 01 爐香讚, album 淨行品 (2021) | 638 s | 爐香讚, very slow and melismatic |
| fgs-fyql05_diamond.m4a | [sqY7lltXF-Q](https://www.youtube.com/watch?v=sqY7lltXF-Q) 法音清流 05 金剛經 (2025) | 3746 s | 戒定真香讚 · preamble 真言s · 金剛經 · closing 真言s · 金剛讚 · 三皈依 · 回向 |
| fgs-talk_shurangama.m4a | [x_wMSEijDFA](https://www.youtube.com/watch?v=x_wMSEijDFA) 開示 永本法師 (2021) | 185 s | talk about the 楞嚴咒 |
| fgs-talk_amitabha.m4a | [CEZckQrUOZU](https://www.youtube.com/watch?v=CEZckQrUOZU) 開示 永餘法師 (2021) | 218 s | talk about the 阿彌陀經 |

| test file | from (original, s) | duration | GT notes |
|---|---|---|---|
| amitabha_sutra-fgs | zwk_amitabha 0–900 | 900 s | all 73 segments. The 蓮池讚 opening is in `offtext` |
| rebirth_mantra-fgs | zwk_amitabha 880–990 | 110 s | 往生咒 ×3: 33 segment entries (11 × 3 passes) |
| praise_amitabha-fgs | zwk_amitabha 970–1192 | 222 s | 讚佛偈, melismatic (low posterior) |
| nianfo-fgs | zwk_amitabha 1180–1600 | 420 s | FGS chants seg 0 in the short form 南無西方極樂世界大慈大悲阿彌陀佛 (chars = what is chanted), then cycles 南無阿彌陀佛 / 阿彌陀佛 (`repeats`). The 淨土發願文 at 359–420 s is `offtext` |
| sutra_opening_verse-fgs | zwk_shurangama 15–95 | 80 s | 開經偈. 61–65 s is the cantor intoning 無上 solo and quietly before the group joins |
| shurangama_invocation-fgs | zwk_shurangama 70.1–257.9 | 188 s | 15/16: seg 0 南無楞嚴會上佛菩薩 is not chanted |
| shurangama_mantra-fgs | zwk_shurangama 223.7–1380 | 1156 s | 101/101, transliteration (median char posterior 0.10: lowest confidence of the long texts) |
| three_refuges-fgs | zwk_shurangama 1375–1720.1 | 345 s | 3/4: 和南聖眾 is not chanted (near-silence + instrument hits). 回向 in `offtext` |
| great_repentance-fgs | zwk_repentance88 2.4–958.1 | 956 s | 89/92: segs 2–4 (南無皈依金剛上師…, 我今發心…) are not chanted |
| repentance_verse-fgs | zwk_repentance88 962.9–1140.8 | 178 s | 懺悔偈, very melismatic (low posterior) |
| four_great_vows-fgs | zwk_repentance88 1114.8–1287.7 | 173 s | 四弘誓願 |
| universal_gate-fgs | zwk_universal_gate 0–1080 | 1080 s | 86/86. The 南無大悲觀世音菩薩 opening and the 開經偈 are in `offtext` |
| great_compassion_mantra-fgs_pumen | zwk_universal_gate 1040–1300 | 260 s | 84/85 (title not chanted). A faster performance (162 s) than the one below |
| great_compassion_mantra-fgs | dabei_tsm 0.6–233 | 232 s | 84/85 (title not chanted) |
| ten_small_mantras-fgs | dabei_tsm 198.6–479.4 | 281 s | 46/46, no titles chanted |
| heart_sutra-fgs_tsm | dabei_tsm 444.7–574.5 | 130 s | 13/13 |
| heart_sutra-fgs | heart_sutra 0–339.4 | 339 s | 13/13. 本師 and the closing 摩訶般若波羅蜜多 are in `offtext` |
| incense_praise-fgs | incense_praise 0–638.2 | 638 s | 3 segments over 10 min, last one ×3 (`repeats`). The model barely follows this chant (median posterior 0.01): **lowest-confidence GT** |
| diamond_sutra-fgs | fyql05_diamond 730–3080 | 2350 s | 230/230. In 1033–1078, 1727–1734 and 1996–2001 s the audio is loud and continuous but the model outputs nothing, so the GT timing there is interpolated. The first 60 s are the end of the preamble. 0–18 s is `dedication_verse` (the 2nd half of seg 0 and all of seg 1, chanted word for word inside the 金剛經 發願文), 19–43 s is 云何梵, and 44–60 s is the 開經偈 (`sutra_opening_verse`). They are all in `offtext`, the corpus ones marked "(corpus)" |
| other-fgs_jingtu_fayuan | zwk_amitabha 1539–1830.1 | 291 s | OOC: 淨土發願文 + 回向. Shares words with the Pure Land texts (a near-miss test) |
| other-fgs_baiyuan | zwk_universal_gate 1250–1550.1 | 300 s | OOC: 拜願 (悉發菩提心文) + 回向 |
| other-fgs_puxian_vows | zwk_samantabhadra 852–1236 | 384 s | OOC: 普賢十大願 + 四生九有 |
| other-fgs_diamond_preamble | fyql05_diamond 513–790 | 277 s | OOC: 淨口業 / 淨三業 / 安土地 / 普供養真言 (not in the corpus), 奉請八金剛四菩薩, 發願文, 云何梵, 開經偈. **Not purely OOC (audit of 2026-12-07):** 216.6–235.0 s chants `dedication_verse` (the 2nd half of seg 0, all of seg 1) word for word inside the 發願文, and 260.5–276.8 s is the 開經偈 = `sutra_opening_verse`. A display of those texts there is correct. The spans are in `other-fgs_diamond_preamble.ooc.json` (`corpus_spans`); `eval_tracker` masks them, plus 5 s grace |
| talk-fgs_shurangama | talk_shurangama 0–185.1 | 185 s | OOC: speech |
| talk-fgs_amitabha | talk_amitabha 0–217.5 | 218 s | OOC: speech. It quotes and paraphrases short phrases of the 阿彌陀經 in ordinary speech (≈30–55 s segs 62/37–38, 65–75 s seg 10, 120–145 s segs 23/18). It is not chanted, so a display there is still false |

**FGS GT format.** It is the format below with three extensions. `segments` lists one entry per chanted pass
(a mantra chanted 3× has every segment 3 times, in time order), and `repeats: n` marks one segment chanted
n times in a row. `offtext: [[t_start, t_end, label]]` lists other chanting in the clip. A label ending in
"(corpus)" is a different corpus text that is really chanted there, e.g. the neighbouring text at a clip
edge. A tracker that shows that text at that time is right, not a false display. `chars` are in time order. The
alignment is `tools/testset_fgs/` (the long-audio variant of `tools/asr_align.py`): 30 s chunks. Loop and
skip arcs in the CTC graph pick the repeat counts and the optional lines. Every clip's bounds are pinned
in `build_testset.py`, so a GT-only fix leaves the wavs byte-identical. GT char times are not bit-reproducible on a shared GPU: a rerun can move a few chars by one 60 ms frame (segments and repeats stay the same). Spot checks: QA report
`data/asr_out/fgs_testset_qa.txt` (greedy hypothesis vs reference per segment). No segment contains ≥4 s of
silence, and no segment of 6+ chars goes faster than 4.5 chars/s.

Rebuild (≈2 min on a GPU, ≈30 min on CPU): `bash tools/testset_fgs/fetch_fgs.sh && PYTHONPATH=. conda run -n sutra python tools/testset_fgs/build_testset.py`
(yt-dlp in the `sutra` env, node for its JS runtime).

## Sound effects used for augmentation

| file | source | licence | author |
|---|---|---|---|
| sfx-mokugyo_jono.mp3 | [freesound 607215](https://freesound.org/people/jonopodmore/sounds/607215/) Mokugyo.wav | CC0 | jonopodmore |
| sfx-mokugyo_george.mp3 | [freesound 837177](https://freesound.org/people/George_Papargyris/sounds/837177/) Mokugyo drum sounds | CC BY 4.0 | George_Papargyris |
| sfx-muyu_horst.mp3 | [freesound 205999](https://freesound.org/people/the_very_Real_Horst/sounds/205999/) Fischtrommel_Muyu | CC BY 4.0 | the_very_Real_Horst |
| sfx-rin_struck.ogg | [Commons: Japanese rin played as struck idiophone.ogg](https://commons.wikimedia.org/wiki/File:Japanese_rin_played_as_struck_idiophone.ogg) | CC BY-SA 4.0 | MichaelMaggs |
| sfx-woodblock_fannii.mp3, sfx-bell_tindoductran.mp3 | freesound [510987](https://freesound.org/people/fannii/sounds/510987/) (CC BY 4.0), [536459](https://freesound.org/people/tindoductran/sounds/536459/) (CC0) | | downloaded, not used (536459 contains chanting) |

## Derived files: AUGMENTED (real voice) and SYNTHETIC

| test file | how | GT |
|---|---|---|
| heart_sutra-lay1_temple.wav | **AUGMENTED**: lay1 + 3 unison copies (time-varying 0–230 ms delays, band-pass EQ), a real wooden-fish hit on every syllable onset (from the GT), a rin at each segment start, RT60 1.3 s reverb, room noise, a 15 s instruments-only intro, and 12 s silence + 10 s accelerating wooden-fish roll before segment 7 (`tools/asr_make_audio.py`) | shifted lay1 GT, plus `nonspeech` spans |
| noise-drums_bells.wav | **SYNTHETIC mix of real SFX**: 60 s wooden fish (steady 72 bpm, accelerando roll, real muyu playing) + rin, reverb, room noise. **No voice** | every output char is a hallucination |
| noise-silence.wav | 10 s digital silence + 25 s pink room noise at −55 dBFS. **No voice** | every output char is a hallucination |
| great_compassion_mantra-tts.wav | **SYNTHETIC**: Kokoro-82M v1.1-zh (sherpa-onnx int8, speaker 60, speed 0.75), all 85 lines; corpus `readings` applied via homophones (`tools/asr_make_tts.py`). Speaking style, not monotone chant | forced alignment |
| great_compassion_mantra-tts_temple.wav | the above + the same temple treatment as lay1_temple (gap before line 40) | shifted |
| amitabha_sutra-tts.wav | **SYNTHETIC**: Kokoro speaker 85, speed 0.8, segments 0–9 of amitabha_sutra | forced alignment (segments 0–9) |

Kokoro-82M is Apache-2.0. The model came from the sherpa-onnx `tts-models` release `kokoro-int8-multi-lang-v1_1`.

## Ground truth

`<rec>.gt.json` = `{"text_id", "segments":[{"segment_index","t_start","t_end"}], "method", "chars":[{"char","segment_index","t_start","t_end"}], ["nonspeech":[[t0,t1],...]]}`.
It comes from CTC forced alignment of the corpus reference text using FunASR SenseVoiceSmall's CTC head
(`tools/asr_align.py`, 60 ms frames). The alignment uses only the reference text, not any
hypothesis. 罣 is not in the model vocabulary, so the alignment uses a homophone (挂). For twread, the
translator line 唐三藏法師玄奘譯 is aligned as unsegmented text (`segment_index: null`).

## Rebuild

```bash
cd data/audio
for r in heart_sutra-lay1 heart_sutra-lay2 heart_sutra-twread lingyin-group shurangama-hsuanhua; do
  ffmpeg -v error -y -i orig/$r.ogg -ac 1 -ar 16000 -c:a pcm_s16le $r.wav; done
ffmpeg -v error -y -i orig/fs-chilin-group.mp3 -ac 1 -ar 16000 -c:a pcm_s16le nianfo-chilin_group.wav
ffmpeg -v error -y -i orig/fs-jadebuddha-group.mp3 -ac 1 -ar 16000 -c:a pcm_s16le temple-jadebuddha_group.wav
ffmpeg -v error -y -i orig/fs-mycompass-monk.mp3 -ac 1 -ar 16000 -c:a pcm_s16le names-mycompass_monk.wav
ffmpeg -v error -y -ss 420 -t 300 -i orig/fs-bodawei-congregation.mp3 -ac 1 -ar 16000 -c:a pcm_s16le congregation-bodawei_420s.wav
cd ../..
PYTHONPATH=. python tools/asr_make_audio.py                     # lay1_temple + noise-*
PYTHONPATH=. python tools/asr_make_tts.py great_compassion_mantra --sid 60 --speed 0.75
PYTHONPATH=. python tools/asr_make_tts.py amitabha_sutra --segments 0-9 --sid 85 --speed 0.8
PYTHONPATH=. python tools/asr_align.py data/audio/great_compassion_mantra-tts.wav great_compassion_mantra
PYTHONPATH=. python tools/asr_align.py data/audio/amitabha_sutra-tts.wav amitabha_sutra --segments 0-9
PYTHONPATH=. python tools/asr_make_audio.py --temple great_compassion_mantra-tts:40
```
