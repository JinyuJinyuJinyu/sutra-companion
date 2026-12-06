# ASR evaluation for chanting (owner: st3)

**Recommendation: keep `default` = `sensevoice`.** This is sherpa-onnx SenseVoiceSmall int8 on CPU, cut
into ≤3 s segments by an absolute-level gate, with a filler filter and partials every 0.5 s.
Among the engines tried it is the most accurate on real chanting, and the only one that stays
usable in the temple mix. With the default gate and filter it outputs nothing on silence, nothing in the
temple mix's drum/silence gaps, and 1 char per minute on drums-only. It needs no torch and no GPU (~230 MB model), and the same model runs on Android/iOS/WASM via sherpa-onnx.
Its ASR latency (median 2 s per char) is hidden by the tracker's tempo extrapolation: st1 measured a
display lag of 0.3–0.5 s and 0.86–0.89 time-accuracy on the four Heart Sutra recordings, with 0 wrong jumps.

Full numbers: section 4. Reproduce with section 6.

## 1. What was built (`sutra_trans/asr/`)

| module | content |
|---|---|
| `base.py` | `AsrEvent`, `AsrEngine` (the contract from DESIGN.md §2), JSONL helpers |
| `sources.py` | `file_source(path, realtime)`, `mic_source(device, block_s)`, `load_audio` (ffmpeg, any format → 16 kHz mono f32) |
| `__init__.py` | `get_engine(name, **kw)`, `available_engines()`. Engine modules are imported lazily |
| `streaming.py` | `VadSegmentEngine` (offline decoder → segments cut by gate silence or at `max_seg_s`, cut at the quietest frame), `VadGatedStreamingEngine` (online decoder, commits each new char), `SegmenterConfig`, filler filter |
| `vad.py` | `EnergyGate` (`abs` default / adaptive `energy`), `SileroVad` (v5 ONNX) |
| `sherpa_engines.py` | `sensevoice`, `paraformer_streaming`, `zipformer_streaming` (± hotwords) |
| `whisper_engine.py` | faster-whisper + hallucination rejection (compression ratio, zh subtitle/YouTube blacklist, char-rate, prompt-copy) + optional `prompt` |
| `funasr_engines.py` | FunASR torch `funasr-sensevoice`, `funasr-paraformer-streaming` (reference only) |
| `text.py` | corpus helpers: reference chars, hotword phrases, whisper prompt, t2s |

Contract details: finals are **incremental and never overlap**. Concatenating all finals gives the
transcript. A final's `t_start`/`t_end` cover the audio it was decoded from. `tokens` = per-char
`(char, time)` for every engine; where the model gives no timestamps they are spread evenly.
Engine variants are written `name@key=value,...` (see `tools/asr_run.py`), e.g.
`get_engine("sensevoice", max_seg_s=2.0, gate="silero")`.

## 2. Test set (`data/audio/`, details and licences in `data/audio/SOURCES.md`)

| recording | kind | GT |
|---|---|---|
| heart_sutra-lay1, -lay2 | REAL, CC0, solo Mandarin chant-recitation, ~130 s each, sung title | forced-aligned |
| heart_sutra-twread | REAL, CC BY-SA, Taiwan-Mandarin *reading*; first half is Kumārajīva's similar text (distractor) | forced-aligned (Xuanzang part) |
| heart_sutra-lay1_temple | AUGMENTED lay1: 4-voice unison, real wooden fish on every syllable, bells, reverb, 15 s instruments-only intro, 22 s silence + drum-roll gap | shifted + `nonspeech` spans |
| great_compassion_mantra-tts (+ _temple) | SYNTHETIC Kokoro zh TTS of all 85 lines, corpus readings applied (+ temple treatment) | forced-aligned |
| amitabha_sutra-tts | SYNTHETIC Kokoro, segments 0–9 (271 chars) | forced-aligned |
| nianfo-chilin_group, names-mycompass_monk, congregation-bodawei_420s, temple-jadebuddha_group, lingyin-group, shurangama-hsuanhua | REAL CC0/CC BY-SA group/monk chanting of **other** texts, with instruments | none (out-of-corpus / hallucination test) |
| noise-drums_bells, noise-silence | real wooden-fish/bell samples, room noise; **no voice** | any output = hallucination |

No openly licensed *real* recordings of the Great Compassion Mantra or the Amitābha Sutra turned up
on Commons, archive.org or freesound. Many YouTube/archive.org uploads exist, but none have a clear licence. Hence TTS.

GT = CTC forced alignment of the **reference text** (not a hypothesis) with FunASR SenseVoiceSmall's
CTC head (`tools/asr_align.py`, 60 ms frames). The Heart Sutra segment boundaries agree with
whisper's independent phrase timing to within ~0.3 s.

## 3. Method (`tools/asr_run.py`, `tools/asr_eval.py`)

* Each engine streams the file in 100 ms chunks. `t_emit` = simulated stream time at which an event
  would be available live: the clock waits for each chunk's arrival and adds measured compute.
  It is written to every JSONL line.
* **CER**: char edit distance (both sides converted to simplified), finals only, within the GT span ±1 s.
* **SER**: toneless-pinyin syllable error rate (`lazy_pinyin` on hyp and ref). **SERf**: the same
  after fuzzy folding zh/z ch/c sh/s n/l f/h -ng/-n (roughly what the tracker forgives).
* **lat50/lat90**: per char, `t_emit` of the final that carries the hyp char minus the GT *end* time of the
  ref char it aligns to (pinyin edit-distance alignment). It includes segment buffering and compute.
* **halluc**: final chars timed inside GT `nonspeech` spans. On no-GT files: **chars/min**.
* **RTF** = compute / audio duration, measured single-threaded per engine (2 ORT threads for sherpa).
  ⚠ Most runs shared the 12-core CPU with other jobs (TTS, other engines, st1's simulator), so
  RTFs are pessimistic. A quiet re-measurement of the default engine is in §4.4.

## 4. Results

### 4.1 Accuracy and latency on recordings with GT (finals only)

SERf / CER per recording; lat50 = median per-char latency (s); halluc = chars in `nonspeech` spans.

| engine | HS lay1 | HS lay2 | HS twread | HS lay1_temple | GCM tts | GCM tts_temple | AMI tts | lat50 | lat90 | RTF* |
|---|---|---|---|---|---|---|---|---|---|---|
| sensevoice | 0.15 / 0.29 | 0.15 / 0.28 | 0.05 / 0.17 | 0.44 / 0.57 | 0.34 / 0.85 | 0.90 / 0.98 | 0.05 / 0.34 | 2.0 | 3.0 | 0.39 |
| funasr-sensevoice | 0.15 / 0.28 | · | · | 0.43 / 0.55 | · | · | · | 2.0 | 3.0 | 0.11 |
| paraformer-streaming | 0.24 / 0.42 | 0.29 / 0.46 | 0.07 / 0.22 | 0.80 / 0.92 ⚠5 | 0.45 / 0.90 | 0.91 / 0.98 ⚠6 | 0.08 / 0.44 | 0.8 | 1.2 | 0.22 |
| funasr-paraformer-streaming | 0.15 / 0.27 | · | · | 0.60 / 0.72 ⚠4 | · | · | · | 1.0 | 1.4 | 0.30 |
| zipformer-streaming | 0.18 / 0.53 | 0.18 / 0.52 | 0.06 / 0.30 | 0.69 / 0.84 ⚠2 | 0.43 / 0.87 | 0.96 / 0.99 | 0.09 / 0.42 | 0.8 | 1.1 | 0.19 |
| whisper-large-v3 | 0.33 / 0.65 | 0.30 / 0.62 | 0.05 / 0.26 | 0.72 / 0.88 ⚠41 | · | · | · | 2.3 | 3.3 | 0.23 |
| whisper-large-v3-prompt | 0.28 / 0.44 | 0.28 / 0.45 | 0.07 / 0.15 | 0.56 / 0.68 ⚠5 | · | · | · | 2.4 | 3.5 | 0.30 |

### 4.2 Hallucination and out-of-corpus output (chars/min of finals; no voice in noise-*)

| engine | noise-silence | noise-drums_bells | nianfo-chilin_group | lingyin-group | temple-jadebuddha_group | names-mycompass_monk | congregation-bodawei_420s |
|---|---|---|---|---|---|---|---|
| sensevoice | 0 | 1 | 34 | 39 | 25 | 48 | 64 |
| paraformer-streaming | 0 | 0 | 8 | 0 | 6 | 24 | 30 |
| zipformer-streaming | 0 | 0 | 0 | 7 | 1 | 18 | 31 |
| whisper-large-v3 | 0 | 57 | 29 | 58 | 61 | · | · |
| whisper-large-v3-prompt | 0 | 0 | 73 | 69 | 63 | · | · |
| sensevoice@gate=none,filler_filter=False,partial_every_s=None | 18 | 8 | 45 | · | · | · | · |
| sensevoice@gate=silero,partial_every_s=None | 0 | 0 | 0 | · | · | · | · |
| whisper-large-v3@gate=none,reject=False | 151 | 174 | · | 70 | · | · | · |
| whisper-large-v3-prompt@gate=none,reject=False | 465 | 215 | · | 512 | · | · | · |

Sample outputs on noise-drums_bells:

* `sensevoice`: 没
* `whisper-large-v3`: 好好好好好好鸡蛋煮到骨頭變成金黃色倒入鸡蛋打碎好放入鸡蛋好好煮到骨頭變成金黃色煮
* `sensevoice@gate=none,filler_filter=False,partial_every_s=None`: 我我我我我我我我
* `whisper-large-v3@gate=none,reject=False`: 请不吝点赞订阅转发打赏支持明镜与点点栏目请不吝点赞订阅转发打赏支持明镜与点点栏目
* `whisper-large-v3-prompt@gate=none,reject=False`: 请不吝点赞订阅转发打赏支持明镜与点点栏目请不吝点赞订阅转发打赏支持明镜与点点栏目

### 4.3 Variants (latency knobs, gates, hotwords, raw whisper) on lay1 / lay1_temple (SERf, lat50, halluc)

| variant | lay1 SERf | lay1 lat50 | temple SERf | temple lat50 | temple halluc (nonspeech chars) |
|---|---|---|---|---|---|
| sensevoice | 0.15 | 2.1 | 0.44 | 2.0 | 0  |
| sensevoice@commit=segment,max_seg_s=2.0 | 0.20 | 1.4 | 0.62 | 1.4 | 0  |
| sensevoice@commit=agree | 0.21 | 1.5 | 0.51 | 1.7 | 0  |
| sensevoice@gate=silero,partial_every_s=None | 0.16 | 2.1 | 0.89 | 1.3 | 0  |
| sensevoice@gate=none,filler_filter=False,partial_every_s=None | 0.15 | 2.1 | 0.44 | 1.9 | 4 我我我我 |
| zipformer-multi | 0.23 | 0.8 | 0.71 | 0.7 | 1 心 |
| zipformer-multi-hw | 0.23 | 0.8 | 0.71 | 0.7 | 1 阴 |
| zipformer-multi-hw@hotwords=heart_sutra | 0.22 | 0.8 | 0.70 | 0.7 | 1 阴 |
| whisper-large-v3@gate=none,reject=False | 0.32 | 2.3 | 0.72 | 1.6 | 117 请不吝点赞订阅转发打赏支持明镜与点点栏目请不吝点赞订阅转发打 |
| whisper-large-v3-prompt@gate=none,reject=False | 1.09 | 2.4 | 0.56 | 2.2 | 124 请不吝点赞订阅转发打赏支持明镜与点点栏目天下之语请不吝点赞订 |

RTF* is the median over the recordings, measured on a loaded machine. ⚠n = chars hallucinated inside
the temple mix's drums-only intro and silence/roll gap. GCM = great_compassion_mantra, AMI =
amitabha_sutra, both SYNTHETIC TTS. "·" = not run.

### 4.4 Compute (heart_sutra-lay1, 133 s, 2 onnxruntime threads, machine moderately loaded)

| engine | RTF | note |
|---|---|---|
| sensevoice (default, partials every 0.5 s) | 0.27 | partials re-decode the open segment; the finals are identical without them |
| sensevoice `partial_every_s=None` | 0.067 | ≈9 s of CPU per 133 s of audio; the choice for phones and low-end laptops |
| paraformer-streaming | 0.098 | |
| zipformer-streaming | 0.125 | |
| funasr-sensevoice (torch, RTX 3060) | 0.11 | no partials |
| whisper-large-v3 (CTranslate2 fp16, RTX 3060) | 0.20–0.30 | word timestamps; 3 s segments |

### 4.5 Tracker (st1's `tools.eval_tracker`, whole 24-text corpus)

time-accuracy / median display lag: sensevoice lay1 0.89 / 0.3 s, lay2 0.88 / 0.4 s, twread 0.87 / 0.4 s,
lay1_temple 0.86 / 0.5 s, 0 wrong jumps. paraformer-streaming: 0.84, 0.87, 0.81, and **0.38** on lay1_temple
(5/13 segments missed). Out-of-corpus recordings: 0 % false display for both, using the tracker's match-quality gate.

## 5. Findings

1. **Speech VADs fail on chanting.** Silero v5 scores real group chanting with instruments at ~0 %
   speech: Chi Lin, Jade Buddha, Lingyin, mycompass and bodawei are all 0.00, and the temple mix is 0.07. It also
   scores 0 on the melodically sung title of lay1. `sensevoice@gate=silero` outputs **nothing at all** on
   nianfo-chilin_group and loses most of the temple mix. A floor-relative energy gate also fails,
   because group chanting is a steady drone (p10…p90 level within ~6 dB). So the default gate (`abs`)
   only removes near-silence (< −50 dBFS), and hallucination control is left to the decoder.
2. **SenseVoice barely hallucinates.** With the gate disabled, its only output on silence and drums is a
   lone "我" (8–18/min). The filler filter (drop events made only of 我啊嗯哦…) plus the abs gate remove
   almost all of it: 0 chars on noise-silence, 0 in the temple mix's nonspeech spans, and 1 char ("没")
   in 60 s of noise-drums_bells.
3. **Whisper hallucinates badly in a temple.** large-v3 with the same gate and with
   compression-ratio, blacklist and char-rate rejection still produces fluent invented text on wooden fish:
   "煮到骨頭變成金黃色", "放入鸡蛋", "谢谢大家" (57 chars/min on drums-only, 41 chars in the temple
   mix's nonspeech spans), plus "謝謝大家 / 阿們 / 阿富汗" on group chanting. It is also *less*
   accurate than SenseVoice on chant (SERf 0.33 vs 0.15 on lay1) and needs a GPU.
4. **Whisper `initial_prompt` (the first 120 chars of the Heart Sutra):** it helps CER (lay1 0.65 → 0.44)
   and, *together with* the rejection rules, suppresses the drum hallucinations. But it still invents text
   on real group chanting ("祈福神父阿们…", 63–73 chars/min). Raw, without gate and rejection
   (`@gate=none,reject=False`), the prompt is not copied verbatim, but it makes things much worse. Both
   variants emit the classic zh caption hallucination "请不吝点赞订阅转发打赏支持明镜与点点栏目" on silence
   and drums: 151 chars/min without the prompt, 465 with it. On lingyin the prompted model loops "祝福你祝福你…",
   and junk insertions give it SERf 1.09 even on the clean lay1. A text-specific prompt would also make the
   ASR depend on knowing which text is chanted, which is the tracker's job. **Not recommended.**
5. **Streaming models are fast but fragile.** sherpa streaming paraformer (bilingual) and the zipformer
   transducers reach lat50 ≈ 0.8 s and RTF ≈ 0.1. On clean solo chant they come within 0.03–0.14
   SERf of SenseVoice. In the temple mix (wooden fish on every syllable + reverb + unison) they collapse to
   SERf 0.69–0.80 vs 0.44 for SenseVoice. On real group recordings they output very little
   (0–8 chars/min on Chi Lin, Lingyin and Jade Buddha, vs 25–39 for SenseVoice).
   st1's tracker on paraformer: 0.38 time-accuracy on the temple mix (5/13 segments missed) vs 0.86 with SenseVoice.
   FunASR's (torch) large zh `paraformer-zh-streaming` is better (lay1 SERf 0.15, temple 0.60,
   lat50 1.0 s) but still well behind SenseVoice in the temple, and it needs torch.
6. **Hotword / contextual biasing (corpus phrases) gave no measurable gain.** Zipformer multi-zh-hans
   with modified beam search and all 1,812 corpus phrases (or only the Heart Sutra) changed SERf by ≤0.01. Both zh
   zipformers use byte-level BPE, so rare chars like 菩薩 are multi-token. SenseVoice (sherpa) has no
   hotword support. The tracker's HMM over the known text already does this biasing, more robustly.
7. **Latency knobs.** `max_seg_s=2.0` lowers lat50 from 2.0 to 1.4 s, but SERf rises 0.15 → 0.20 on lay1
   and 0.44 → 0.62 in the temple mix. An "agree" mode (commit chars that two consecutive 0.5 s re-decodes agree
   on) reached lat50 1.5 s but cost accuracy, and its jittering CTC timestamps caused duplicate
   commits. st1 measured a tracker regression, so it was dropped from the default (`commit="segment"`). The tracker's tempo
   extrapolation already hides the 2 s.
8. **FunASR SenseVoice (torch) = sherpa SenseVoice** in accuracy (same model, SERf 0.15 / 0.43). It only
   helps if a GPU is wanted (RTF 0.11, no partials).
9. **Mantras are the hardest case.** On the clean TTS Great Compassion Mantra, SenseVoice gets SERf 0.34
   (paraformer 0.45, zipformer 0.43). In the temple version *every* engine is ≥0.90, because
   transliterated Sanskrit has no language-model support, and under noise the models drift to Mandarin
   words ("摩托", "中国"). The prose Amitābha Sutra TTS is easy (0.05). For mantras the tracker will have to
   lean on tempo extrapolation, the left-to-right prior and the operator override. Real temple recordings of
   mantras are needed to know how bad this is in practice (the TTS is speaking style, not chant).
10. **Out-of-corpus chanting:** every engine emits *something* on real chanting of other texts
   (SenseVoice 25–64 chars/min of mantra-like syllables). Rejecting it is the tracker's match-quality gate:
   0 % false display on these files (st1).

## 6. Reproduce

```bash
conda activate sutra
pip install -r requirements.txt -r requirements-asr.txt      # + faster-whisper / funasr for the extras
bash tools/asr_fetch_models.sh all
# audio: see data/audio/SOURCES.md (download originals → orig/, then the rebuild commands)
PYTHONPATH=. python tools/asr_run.py --engines sensevoice paraformer-streaming zipformer-streaming \
    whisper-large-v3 whisper-large-v3-prompt --recs all
PYTHONPATH=. python tools/asr_eval.py                         # tables above
PYTHONPATH=. python -m tools.eval_tracker data/asr_out/*.jsonl   # st1's tracker metrics
```

Live: `get_engine("default").stream(mic_source())`. Knobs (`SegmenterConfig`): `max_seg_s` (latency vs
accuracy), `partial_every_s` (None = no partials, RTF ≈ ¼), `gate` (`abs` default; `silero` only
for spoken recitation in a quiet room), `filler_filter`.

## 7. Event dumps (`data/asr_out/<rec>.<engine>[@variant].jsonl`, git-ignored)

One `AsrEvent` per line, plus `t_emit` (simulated live emit time) and `wall`. The last line is
`{"_summary": {audio_s, compute_s, rtf, finals, partials}}`. Reader: `sutra_trans.asr.base.read_jsonl`.

* All 15 recordings: `sensevoice` (the default, with partials), `paraformer-streaming`, `zipformer-streaming`.
* 9 recordings (Heart Sutra ×4, noise ×2, Chi Lin, Lingyin, Jade Buddha): `whisper-large-v3`, `whisper-large-v3-prompt`.
* Experiments (see §4.3): `funasr-sensevoice`, `funasr-paraformer-streaming`, `zipformer-multi{,-hw}`,
  `zipformer-multi-hw@hotwords=heart_sutra`, `sensevoice@commit=agree`, `sensevoice@commit=segment,max_seg_s=2.0`,
  `sensevoice@gate=silero,…`, `sensevoice@gate=none,filler_filter=False,…`, `whisper-large-v3{,-prompt}@gate=none,reject=False`.

GT: `data/audio/<rec>.gt.json` for heart_sutra-lay1, -lay2, -twread, -lay1_temple, great_compassion_mantra-tts{,_temple}
and amitabha_sutra-tts.

## 8. Caveats

* A small test set: 3 real Heart Sutra recordings by 2 speakers. Group chanting *with* GT exists only as
  the augmented temple mix and the TTS mixes. More real recordings with known text are the top need. Recording one service
  at the target temple (with permission) and forced-aligning it with `tools/asr_align.py` takes ~10 min.
* TTS audio is speaking style, not monotone chant. Mantra pronunciations follow the corpus `readings`
  via homophone substitution.
* RTFs were measured on a loaded machine (see §3).
