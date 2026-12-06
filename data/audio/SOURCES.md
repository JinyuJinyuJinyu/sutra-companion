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
