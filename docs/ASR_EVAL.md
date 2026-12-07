# ASR evaluation for chanting (owner: st3)

**Recommendation: keep `default` = `sensevoice`.** This is sherpa-onnx SenseVoiceSmall int8 on CPU, cut
into ≤3 s segments by an absolute-level gate, with a filler filter and partials every 0.5 s.
Among the engines tried it is the most accurate on real chanting, and the only one that stays
usable in the temple mix. With the default gate and filter it outputs nothing on silence, nothing in the
temple mix's drum/silence gaps, and 1 char per minute on drums-only. It needs no torch and no GPU (~230 MB model), and the same model runs on Android/iOS/WASM via sherpa-onnx.
Its ASR latency (median 2 s per char) is hidden by the tracker's tempo extrapolation: st1 measured a
display lag of 0.3–0.5 s and 0.86–0.89 time-accuracy on the four Heart Sutra recordings, with 0 wrong jumps.

Full numbers: section 4. Reproduce with section 6.

## 1. What was built (`sutra_companion/asr/`)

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
# §9-§10: arrival-clock dumps, scoreboard, size ladder. GPU rungs run only with SUTRA_ASR_GPU set to the
# NVML UUID of the one GPU to use (nvidia-smi -L; the RTX 3060 on the dev box); unset = GPU rungs skipped
export SUTRA_ASR_GPU=GPU-xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx
PYTHONPATH=. python tools/asr_ladder.py dumps --split dev test   # data/asr_out/arrival/, RAM/VRAM-budgeted
PYTHONPATH=. python tools/asr_ladder.py bench                    # idle box only: RTF / lag / RSS / VRAM
PYTHONPATH=. python tools/asr_ladder.py table --split dev test
PYTHONPATH=. python tools/asr_score.py --split dev --out data/asr_out/arrival sensevoice@partial_every_s=None ...
```

Live: `get_engine("default").stream(mic_source())`. Knobs (`SegmenterConfig`): `max_seg_s` (latency vs
accuracy), `partial_every_s` (None = no partials, RTF ≈ ¼), `gate` (`abs` default; `silero` only
for spoken recitation in a quiet room), `filler_filter`.

## 7. Event dumps (`data/asr_out/<rec>.<engine>[@variant].jsonl`, git-ignored)

One `AsrEvent` per line, plus `t_emit` (simulated live emit time) and `wall`. The last line is
`{"_summary": {audio_s, compute_s, rtf, finals, partials}}`. Reader: `sutra_companion.asr.base.read_jsonl`.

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

## 9. Round 2 (2026-12-06): bigger models and front-ends

Question: can a larger GPU model, or a clean-up stage in front of SenseVoice, beat sherpa SenseVoice-small
on chanting, especially group chanting with wooden fish and bells, and mantras? The round started with a
budget of peak RSS ≤ 8 GB and peak VRAM ≤ 4 GB for the whole app process. The user then lifted the cap and
asked for a **size ladder** instead ("test different size models so that I can decide how much I can
downgrade the model"). The model comparison is therefore in §10. This section keeps the shared protocol,
the candidate notes and the front-end results.

### 9.1 Protocol

* **DEV** = the recordings of §2 (used for all choices below). **TEST** = st2's held-out real Fo Guang Shan
  recordings (`*-fgs*.wav`, GT by st2: SenseVoice CTC forced alignment of the corpus text, see
  `tools/testset_fgs/README.md`). Nothing was tuned on TEST. TEST numbers are kept apart (§10).
* Main metric: st1's tracker (`tools/eval_tracker.py`, whole 24-text corpus): **acc** = share of time the
  displayed passage is the one being chanted, **wrong** = jumps to a non-adjacent passage, **lat_med** =
  median display delay. Also SERf/lat50 (§3), out-of-corpus false display (`eval_tracker --ooc`), and
  hallucinated chars/min on the no-voice files. One scoreboard: `tools/asr_score.py --split dev|test`.
* **Clock.** `t_emit` normally includes measured wall-clock compute (§3). During this round the 12-thread
  box ran st1's tracker sweeps, st2's test-set build and many of my engines at once (load 11–55). Even
  SenseVoice then ran at RTF > 1, so its finals arrived seconds late and tracker accuracy collapsed for
  reasons unrelated to the model. The tables therefore use **`asr_run.py --clock arrival`**: `t_emit` =
  arrival time of the newest audio the engine had when it emitted, i.e. an infinitely fast machine. This
  compares transcript content and segmentation latency fairly. Compute is measured separately on an idle
  box (§10.1): RTF, and the extra lag compute adds to each final, which must stay well under the 3 s
  segment length for live use. Arrival-clock dumps live in `data/asr_out/arrival/` (the single source for
  all §9–§10 comparisons); `data/asr_out/` keeps wall-clock dumps made on an idle box.
* Memory: `asr_run.py` logs process peak RSS (`ru_maxrss`) and peak per-process GPU memory (NVML, i.e.
  what nvidia-smi shows, CUDA context included), one engine per process. GPU engines can cap the torch
  allocator with `vram_gb` (minus 0.45 GB context; default: no cap). GPU work runs on the RTX 3060 only,
  pinned by UUID (`$SUTRA_ASR_GPU`, see `tools/asr_ladder.py`); it is shared with the system ollama service, which loads 5.1 GB on demand. The machine's
  GTX 1060 is never used.

### 9.2 Candidates (all Apache-2.0 / MIT weights)

| engine (`get_engine` name) | model | params | runtime | how it runs here |
|---|---|---|---|---|
| `sensevoice` (baseline) | SenseVoiceSmall int8 | 234 M | sherpa-onnx CPU | 3 s gate segments, CTC |
| `sensevoice@left_context_s=N` | same | | | **new**: each final also decodes the N s of already-committed audio before the segment; those tokens are dropped (no extra latency, ~1.5–2× compute) |
| `qwen3-asr-0.6b` | Qwen3-ASR-0.6B (Jan 2026) | 0.8 B | transformers, bf16 GPU | AuT encoder + Qwen3 LLM decoder, per segment, no timestamps |
| `qwen3-asr-1.7b` | Qwen3-ASR-1.7B | 2.0 B | transformers bf16 GPU | under the 4 GB cap only `@quant=int4` (bitsandbytes nf4) fitted: 1.5 GB VRAM but 1.4–3 s per 3 s clip, so the ladder runs bf16 |
| `fun-asr-nano` | Fun-ASR-Nano-2512 (Dec 2025) | 0.8 B | transformers, bf16 GPU | LLM decoder |
| `firered-aed` / `firered-ctc` | FireRedASR2-AED (Mar 2026) | 1.18 B / 0.72 B | torch, bf16 GPU (repo cloned) | attention decoder beam 3 / greedy CTC head only (decoder not loaded). The upstream loader peaked at 10 GB RSS; `_load_lowmem` (mmap + empty-weight init) brings it to ~4–6 GB |
| `paraformer-large` | SeACo-Paraformer-large | 247 M | FunASR torch GPU | non-autoregressive, char timestamps |
| `whisper-large-v3-turbo` | Whisper large-v3-turbo | 809 M | faster-whisper fp16 | with the §5 hallucination filters |
| `dolphin-small` | Dolphin small (DataoceanAI) | 372 M | torch GPU | CTC-attention, zh-CN, beam 5 |
| `sensevoice@frontend=X` | X ∈ demucs (htdemucs vocals), hpss (librosa median-filter HPSS), gtcrn (sherpa-onnx denoiser) | | | segment audio cleaned before decoding (`sutra_companion/asr/frontend.py`) |

All LLM/AED outputs pass the §5 rejection rules (zh caption blacklist, char-rate, repetition) and the
filler filter. Context/hotword prompts for Qwen3-ASR were tried on clips and dropped: with
"般若波罗蜜多心经" as context the model output the prompt verbatim on two of three temple-mix clips (the
same parroting as whisper's prompt, §5.4).

### 9.3 SenseVoice variants and front-ends (DEV, arrival clock, finals only)

| engine | HS lay1 | HS lay2 | HS twread | HS lay1_temple | GCM tts | GCM tts_temple | AMI tts | **mean acc** | wrong | lat_med | SERf | lat50 | OOC false-disp | noise ch/min | nianfo-chilin_group right/any | shurangama-hsuanhua right/any |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| sensevoice | 0.89 | 0.90 | 0.91 | 0.87 | 0.89 | 0.37 | 0.95 | **0.825** | 2 | 0.2 | 0.30 | 1.7 | 0.00 | 0.5 | 0.57/0.57 | 0.52/0.52 |
| sensevoice@left_context_s=1.5 | 0.89 | 0.90 | 0.91 | 0.88 | 0.94 | 0.36 | 0.95 | **0.831** | 0 | 0.2 | 0.24 | 1.8 | 0.00 | 0.0 | 0.73/0.73 | 0.67/0.67 |
| sensevoice@left_context_s=3.0 | 0.89 | 0.90 | 0.91 | 0.88 | 0.96 | 0.39 | 0.95 | **0.838** | 8 | 0.2 | 0.23 | 1.8 | 0.01 | 0.0 | 0.71/0.71 | 0.21/0.21 |
| sensevoice@max_seg_s=4.5 | 0.87 | 0.87 | 0.86 | 0.89 | 0.89 | 0.36 | 0.95 | **0.812** | 1 | 0.3 | 0.25 | 2.2 | 0.03 | 0.0 | 0.63/0.63 | 0.00/0.00 |
| sensevoice@frontend=gtcrn | 0.87 | 0.90 | 0.91 | 0.53 | 0.88 | 0.04 | 0.95 | **0.726** | 13 | 0.3 | 0.35 | 1.7 | 0.00 | 0.5 | 0.00/0.00 | 0.00/0.00 |
| sensevoice@frontend=demucs | 0.89 | 0.88 | 0.91 | 0.81 | 0.92 | 0.00 | 0.95 | **0.765** | 0 | 0.3 | 0.31 | 1.7 | 0.00 | 0.0 | 0.61/0.61 | 0.00/0.00 |
| sensevoice@frontend=hpss | 0.39 | 0.35 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | **0.106** | 3 | 0.5 | 0.86 | 1.5 | 0.03 | 0.0 | 0.62/0.62 | 0.00/0.00 |

* **Left context** (`left_context_s`: re-decode the last N s of committed audio with each segment and keep
  only the new tokens) is the one change that helps. 1.5 s: acc 0.825 → 0.831, wrong jumps 2 → 0, SERf
  0.30 → 0.24, and on the partly-in-corpus recordings 0.57 → 0.73 and 0.52 → 0.67. CPU cost is ×1.5 (RTF 0.04
  → 0.06, §10.2), with no added latency. 3 s raises the mean a little more (0.838) but brings 8 wrong jumps
  and loses hsuanhua (0.21), so 1.5 s is the setting.
* **Longer segments** (`max_seg_s` 4.5): 0.812 and +0.5 s ASR latency (lat50 2.2 s). No gain.
* **Front-ends hurt**:
  * Demucs vocal separation (htdemucs on the GPU, +1.7 GB RAM) drops GCM temple from 0.37 to 0.00. A likely
    cause, not checked: a music-trained separator puts sustained group chanting partly into the
    "accompaniment".
  * The GTCRN denoiser makes mantra-with-instruments (0.04) and lay1_temple (0.53) worse, with 13 wrong jumps.
  * Median-filter HPSS (harmonic part, margin 2) collapses recognition (0.106). It keeps only the strongly
    harmonic energy and so probably discards consonants and onsets along with the percussion.
  The wooden fish and bells are less of a problem for SenseVoice than these clean-up stages are.

## 10. Model size ladder (2026-12-06, no memory cap)

The user's question: *how far can the ASR model be downgraded before following suffers?* Twenty rungs, from
a 48 M-parameter CTC model to 2 B-parameter LLM-ASR, each run alone in its own process, plus st1's acoustic
tracker (`sensevoice-post`) on the SenseVoice model as a reference row. DEV: 2026-12-06; held-out TEST:
2026-12-07 (§10.4). **Answer: §10.5.** The machine has a
12-thread CPU, 31 GB RAM, and an RTX 3060 12 GB shared with the system ollama service (5.1 GB on demand).
The GTX 1060 was not used. Code: `tools/asr_ladder.py` (`dumps`, `bench`, `table`).

### 10.1 Method

* **Tracker accuracy**: arrival-clock dumps (§9.1) in `data/asr_out/arrival/`. Every rung emits **finals only**
  (the GPU engines have no partials; SenseVoice's 0.5 s partials are switched off to match). Scored with
  `tools/asr_score.py`.
  * DEV = the 7 GT recordings for acc / wrong / lat_med.
  * Out-of-corpus false display (OOC fd) = mean over `lingyin-group`, `temple-jadebuddha_group`,
    `names-mycompass_monk`, `congregation-bodawei_420s`.
  * `nianfo-chilin_group` (group 南無阿彌陀佛, probably Cantonese) and `shurangama-hsuanhua` (a talk with
    Shurangama chanting) are partly in the corpus. They are scored as the share of time the right text is shown.
* TEST (held out, §10.4): 19 GT recordings, the 6 clips in `data/audio/TEST_OOC.txt` for OOC fd, and a
  recitation / slow split by chant rate.
* **Speed and memory**: `tools/asr_ladder.py bench`, one process per rung and device, on the first 120 s of
  `heart_sutra-lay1_temple` (temple mix), wall clock, on an idle box (load 2–6, logged per row in
  `data/asr_out/ladder_bench.jsonl`).
  * CPU = all GPUs hidden, 4 threads (onnxruntime `num_threads`, torch `set_num_threads`, CTranslate2
    `cpu_threads`). Torch models run fp32 on CPU; faster-whisper runs int8.
  * GPU = RTX 3060 in the precision given under runtime.
  * **Final lag** = compute time between the arrival of the audio that closes a segment and the emission
    of its final (p95). It adds to the segmentation latency in lat_med. RTF > 1 means the lag grows without
    bound: such runs are marked "not live".
  * Peak RSS is the process maximum (`ru_maxrss`); peak VRAM is the per-process NVML figure (as
    nvidia-smi shows it, CUDA context included).
* Params are counted from the weight files (int8 ONNX: initializer elements; Whisper: model card). Disk is
  the size of the weight files as loaded. FireRed-CTC reads only the encoder and CTC head out of the 4.5 GB
  checkpoint.

### 10.2 DEV ladder

| rung | params M | disk MB | runtime | dev acc | dev wrong | dev lat_med | dev OOC fd | RTF CPU (4 thr) | RTF RTX 3060 | final lag p95 GPU / CPU s | peak RSS GB GPU / CPU run | peak VRAM GB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| zipformer-ctc-small | 48 | 60 | sherpa-onnx int8 CPU | **0.736** | 0 | 0.3 | 0.00 | 0.02 | – | – / 0.06 | 0.3 | 0 |
| zipformer-multi | 67 | 73 | sherpa-onnx int8 CPU, streaming | **0.691** | 1 | 0.8 | 0.00 | 0.07 | – | – / 0.03 | 0.2 | 0 |
| zipformer-streaming | 156 | 160 | sherpa-onnx int8 CPU, streaming | **0.692** | 3 | 0.9 | 0.00 | 0.10 | – | – / 0.04 | 0.3 | 0 |
| paraformer-streaming | 216 | 226 | sherpa-onnx int8 CPU, streaming | **0.709** | 7 | 0.7 | 0.00 | 0.07 | – | – / 0.05 | 0.4 | 0 |
| sensevoice | 234 | 228 | sherpa-onnx int8 CPU | **0.825** | 2 | 0.2 | 0.00 | 0.04 | – | – / 0.12 | 0.4 | 0 |
| sensevoice@left_context_s=1.5 | 234 | 228 | sherpa-onnx int8 CPU | **0.831** | 0 | 0.2 | 0.00 | 0.06 | – | – / 0.17 | 0.4 | 0 |
| funasr-sensevoice | 234 | 893 | FunASR torch fp32 | **0.820** | 0 | 0.2 | 0.00 | 0.07 | 0.03 | 0.08 / 0.23 | 3.2 / 3.0 | 1.1 |
| whisper-tiny | 39 | 72 | faster-whisper fp32 | **0.617** | 10 | 0.2 | 0.00 | 0.14 | 0.02 | 0.05 / 0.33 | 1.2 / 1.2 | 0.4 |
| whisper-base | 74 | 138 | faster-whisper fp32 | **0.612** | 2 | 0.2 | 0.00 | 0.23 | 0.04 | 0.07 / 0.63 | 1.4 / 1.2 | 0.6 |
| whisper-small | 244 | 461 | faster-whisper fp32 | **0.629** | 2 | 0.3 | 0.00 | 0.61 | 0.07 | 0.18 / 1.77 | 2.1 / 1.8 | 1.4 |
| paraformer-large | 247 | 944 | FunASR torch fp32 | **0.774** | 11 | 0.2 | 0.09 | 0.07 | 0.04 | 0.10 / 0.22 | 3.5 / 3.3 | 1.1 |
| dolphin-small | 372 | 1421 | dolphin torch fp32 | **0.645** | 0 | 0.3 | 0.00 | 0.14 | 0.06 | 0.15 / 0.42 | 5.6 / 5.5 | 1.9 |
| firered-ctc | 722 | 4512 | torch bf16 | **0.733** | 10 | 0.4 | 0.00 | 0.23 | 0.02 | 0.04 / 0.66 | 4.0 / 3.8 | 1.7 |
| whisper-medium | 769 | 1457 | faster-whisper fp32 | **0.677** | 1 | 0.2 | 0.01 | 2.51 | 0.18 | 0.48 / 174.71 | 4.6 / 3.5 | 3.9 |
| qwen3-asr-0.6b | 782 | 1492 | transformers bf16 | **0.778** | 11 | 0.2 | 0.00 | 0.31 | 0.08 | 0.33 / 1.23 | 2.8 / 5.6 | 1.6 |
| whisper-large-v3-turbo | 809 | 1542 | faster-whisper fp16 | **0.678** | 8 | 0.3 | 0.06 | 3.00 | 0.12 | 0.29 / 237.27 | 2.5 / 3.0 | 2.2 |
| fun-asr-nano | 830 | 1583 | transformers bf16 | **0.769** | 6 | 0.2 | 0.30 | 0.35 | 0.09 | 0.35 / 1.37 | 2.9 / 5.9 | 1.7 |
| firered-aed | 1183 | 4512 | torch bf16, beam 3 | **0.806** | 0 | 0.2 | 0.03 | 0.97 | 0.11 | 0.22 / 30.12 | 5.6 / 5.5 | 2.6 |
| whisper-large-v3 | 1550 | 2944 | faster-whisper fp16 | **0.724** | 0 | 0.3 | 0.00 | 4.90 | 0.18 | 0.55 / 462.41 | 3.9 / 4.9 | 4.0 |
| qwen3-asr-1.7b | 2038 | 3887 | transformers bf16 | **0.838** | 7 | 0.2 | 0.27 | 1.33 | 0.09 | 0.35 / 49.51 | 5.1 / 12.6 | 4.0 |
| *sensevoice-post* (st1's acoustic tracker) | 234 | 228 | onnxruntime int8 CPU | **0.869** | 0 | 0.1 | 0.00 | 0.16 | – | – / 0.18 | 0.7 | 0 |

Notes:
* `sensevoice-post` is not a size rung: the same SenseVoice-small model, but st1's tracker follows its frame
  posteriors (`sutra_companion/asr/sv_post.py`, `sutra_companion/acoustic.py`) instead of the 1-best text. No VAD:
  it decodes a 4 s window every 1 s, which is why it costs ~4× the CPU of `sensevoice`. CPU RTF at 2 / 1
  threads: 0.20 / 0.34, final lag p95 0.22 / 0.40 s (`sensevoice`: 0.052 / 0.089, 0.16 / 0.26 s). DEV dumps
  re-run on the arrival clock (st1's wall-clock DEV figure was 0.860).
* Every rung on the 3060 stays under 4.1 GB VRAM.
* The Whisper tiny/base/small/medium dumps and GPU bench ran fp32: they were started before the GTX 1060
  was ruled out, and Pascal has no fast fp16. On the 3060, fp16 should roughly halve their VRAM and RTF
  and barely change accuracy (not measured).
* CPU RTF > 1 (Whisper medium and larger, Qwen3-1.7B) is measured on the 2-minute clip only. Those rungs
  are not live on CPU.

Accuracy per DEV recording, ASR sentence error rate (SERf, §3), hallucination on the no-voice files, and
the partly-in-corpus recordings (share of time the right text is shown; "any" = share of time any
passage is shown, when it differs):

| rung | HS lay1 | HS lay2 | HS twread | HS lay1_temple | GCM tts | GCM tts_temple | AMI tts | SERf | noise ch/min | chilin: nianfo shown | hsuanhua: shurangama shown |
|---|---|---|---|---|---|---|---|---|---|---|---|
| zipformer-ctc-small | 0.86 | 0.87 | 0.90 | 0.66 | 0.88 | 0.00 | 0.98 | 0.41 | 0.0 | 0.00 | 0.00 |
| zipformer-multi | 0.84 | 0.83 | 0.84 | 0.58 | 0.80 | 0.00 | 0.96 | 0.40 | 0.0 | 0.00 | 0.00 |
| zipformer-streaming | 0.84 | 0.83 | 0.83 | 0.57 | 0.81 | 0.00 | 0.96 | 0.37 | 0.0 | 0.00 | 0.00 |
| paraformer-streaming | 0.86 | 0.87 | 0.84 | 0.56 | 0.82 | 0.06 | 0.96 | 0.41 | 0.0 | 0.00 | 0.00 |
| sensevoice | 0.89 | 0.90 | 0.91 | 0.87 | 0.89 | 0.37 | 0.95 | 0.30 | 0.5 | 0.57 | 0.52 |
| sensevoice@left_context_s=1.5 | 0.89 | 0.90 | 0.91 | 0.88 | 0.94 | 0.36 | 0.95 | 0.24 | 0.0 | 0.73 | 0.67 |
| funasr-sensevoice | 0.89 | 0.90 | 0.91 | 0.86 | 0.91 | 0.33 | 0.95 | 0.29 | 0.0 | 0.54 | 0.54 |
| whisper-tiny | 0.82 | 0.80 | 0.91 | 0.00 | 0.82 | 0.00 | 0.97 | 0.58 | 37.6 | 0.00 | 0.00 |
| whisper-base | 0.77 | 0.74 | 0.90 | 0.00 | 0.88 | 0.00 | 0.98 | 0.55 | 49.8 | 0.00 | 0.00 |
| whisper-small | 0.81 | 0.84 | 0.90 | 0.00 | 0.90 | 0.00 | 0.95 | 0.45 | 5.9 | 0.00 | 0.00 |
| paraformer-large | 0.88 | 0.90 | 0.91 | 0.69 | 0.91 | 0.16 | 0.98 | 0.34 | 36.6 | 0.34 | 0.00 |
| dolphin-small | 0.78 | 0.86 | 0.91 | 0.19 | 0.85 | 0.00 | 0.94 | 0.45 | 0.0 | 0.00 | 0.00 |
| firered-ctc | 0.85 | 0.87 | 0.90 | 0.42 | 0.94 | 0.19 | 0.95 | 0.43 | 0.0 | 0.00 | 0.00 |
| whisper-medium | 0.88 | 0.89 | 0.91 | 0.16 | 0.93 | 0.00 | 0.98 | 0.41 | 5.9 | 0.00 | 0.00 |
| qwen3-asr-0.6b | 0.85 | 0.86 | 0.91 | 0.77 | 0.90 | 0.19 | 0.98 | 0.29 | 0.0 | 0.00 | 0.00 |
| whisper-large-v3-turbo | 0.74 | 0.86 | 0.89 | 0.35 | 0.92 | 0.00 | 0.98 | 0.41 | 39.5 | 0.00 | 0.00 |
| fun-asr-nano | 0.88 | 0.88 | 0.91 | 0.64 | 0.92 | 0.18 | 0.98 | 0.35 | 0.0 | 0.73 | 0.00 (any 0.55) |
| firered-aed | 0.86 | 0.89 | 0.91 | 0.77 | 0.93 | 0.34 | 0.95 | 0.30 | 0.0 | 0.00 | 0.00 |
| whisper-large-v3 | 0.87 | 0.88 | 0.91 | 0.47 | 0.97 | 0.00 | 0.98 | 0.39 | 27.3 | 0.00 | 0.00 |
| qwen3-asr-1.7b | 0.87 | 0.90 | 0.91 | 0.81 | 0.91 | 0.48 | 0.98 | 0.25 | 0.0 | 0.51 | 0.04 (any 0.44) |
| *sensevoice-post* | 0.89 | 0.90 | 0.92 | 0.78 | 0.97 | 0.66 | 0.96 | 0.26 | 0.8 | 0.00 | 0.15 |

### 10.3 Findings (DEV)

Written before TEST. The held-out recordings overturn items 2–5 and the downgrade table below, and weaken
item 8; see §10.4 and the final answer in §10.5:
* Qwen3-ASR-1.7B is no upgrade.
* FireRed-AED makes 31 wrong jumps.
* The 48 M zipformer-CTC is no floor.
* On TEST the streaming zipformers beat the small CTC.
* Qwen3-ASR-1.7B shows little OOC display on TEST; Fun-ASR-Nano still does.

1. **Size does not buy tracker accuracy.** SenseVoice-small (234 M, int8, CPU, 0.4 GB RAM, RTF 0.04) is at
   the top: 0.825, and **0.831 with no wrong jumps** with 1.5 s left context. Of the 11 larger rungs, only
   Qwen3-ASR-1.7B has a higher mean (0.838).
2. **Qwen3-ASR-1.7B is the only upgrade, and it has a catch.** It is the best on the hardest case, group
   mantra with instruments (GCM tts_temple 0.48 vs SenseVoice 0.37), and on lay1_temple (0.81). But it
   makes 7 wrong jumps and shows corpus text on out-of-corpus chanting 27% of the time (0.64 on one clip). It
   needs a GPU: about 4 GB VRAM. On CPU it reaches only RTF 1.33 with 12.6 GB RAM. Its smaller sibling
   Qwen3-ASR-0.6B (0.778, 11 wrong) does not have the benefit.
3. **FireRed-AED (1.18 B) is the safe large model**: 0.806, 0 wrong, OOC fd 0.03, GCM temple 0.34. It is no
   better than SenseVoice and is GPU-only in practice (CPU RTF 0.97).
4. **The floor is the 48 M zipformer-CTC** (`zipformer-ctc-small`: 60 MB, 0.3 GB RAM, RTF 0.02). It scores
   0.736 with 0 wrong jumps, 0 OOC display and no hallucination. It is as good as models 15–32× its size
   (FireRed-CTC 0.733, Whisper large-v3 0.724). It loses on the temple mixes (lay1_temple 0.66, GCM temple
   0.00) and on the partly-in-corpus recordings (0).
5. **The streaming models are worse than the small offline CTC** despite being larger. zipformer
   transducers (67 M, 156 M) and the streaming Paraformer (216 M) score 0.69–0.71. Their median display
   latency is also higher (lat_med 0.7–0.9 s vs 0.2–0.3 s for the segment models), although they emit
   characters as soon as they are decoded.
6. **Whisper is not competitive at any size**:
   * 0.61–0.72 from tiny to large-v3, and 0.00 on GCM temple at every size;
   * 27–50 hallucinated chars/min on drums and bells (tiny, base, turbo, large-v3) despite the §5 filters;
   * not live on CPU from medium up.
7. **Quantisation is free**: SenseVoice int8 ONNX (228 MB, 0.4 GB RAM) scores 0.825, the fp32 torch model
   (893 MB, 3 GB RAM) 0.820. A GPU barely helps a model this size (RTF 0.04 int8 CPU vs 0.03 fp32 GPU).
8. **LLM decoders are the false-display risk.** Out-of-corpus display is ~0 for CTC and AED models, thanks
   to st1's tracker gate. It is 0.30 for Fun-ASR-Nano and 0.27 for Qwen3-1.7B, and 0.06–0.09 for Whisper
   turbo and Paraformer-large: these models produce fluent, corpus-like text from unrelated chanting.

**Downgrade path from DEV alone (superseded by §10.5):**

| tier | engine | needs | DEV acc | loses |
|---|---|---|---|---|
| upgrade (GPU) | `qwen3-asr-1.7b` | GPU ≥ 4.5 GB, 5 GB RAM | 0.838 | +0.11 on mantra with instruments, but 7 wrong jumps and OOC display 0.27 |
| default | `sensevoice@left_context_s=1.5` | CPU, 0.4 GB RAM | 0.831 | – |
| default, cheaper | `sensevoice` | CPU, 0.4 GB RAM | 0.825 | 2 wrong jumps; SERf 0.30 vs 0.24 |
| minimum | `zipformer-ctc-small` | CPU, 0.3 GB RAM, 60 MB | 0.736 | temple/instrument recordings and Cantonese/partly-in-corpus chanting |

Nothing in between is worth it. The other rungs from 67 M to 1.5 B score 0.61–0.81: none beats SenseVoice,
and the only cheaper ones (the streaming zipformers, 0.2–0.3 GB RAM) score 0.69.

### 10.4 TEST ladder (2026-12-07)

**Set.** st2's held-out Fo Guang Shan recordings (℗ 如是我聞文化, all rights reserved: the audio stays local,
see `data/audio/SOURCES.md`). It is real group and monastic chanting with instruments, not the lay, TTS and
mixed recordings of DEV.
* 19 GT clips, 167 min. GT was made the same way as DEV (SenseVoice CTC forced alignment of the corpus
  text), so on both splits the timing may favour the SenseVoice family.
* 6 out-of-corpus clips, 28 min (`data/audio/TEST_OOC.txt`): 4 chanted texts not in the corpus, 2 talks.
  `other-fgs_diamond_preamble` does contain two corpus texts (dedication_verse 216.6–235.0 s,
  sutra_opening_verse 260.5–276.8 s; st2's audit, `other-fgs_diamond_preamble.ooc.json`). Those spans plus
  5 s are not scored as false display.

**Protocol.** Same rungs, code and parameters as DEV; nothing was tuned on TEST. Arrival clock, finals only.
The runs shared a loaded box (load up to 18); the arrival clock keeps the tracker metrics independent of
that.

**Recitation / slow split (post hoc).** The first TEST scores were 0.00 on five clips for every engine. The
split was defined after that, from the GT alone: chant rate = GT characters per minute of annotated chanting
(`asr_score.chant_rate`). The TEST clips fall into two groups with nothing between 27 and 63 chars/min:
* 6 slow hymns (梵唄, 6–27 chars/min): incense_praise, repentance_verse, four_great_vows, three_refuges,
  praise_amitabha, nianfo;
* 13 clips at recitation speed (63–188 chars/min).

The threshold is `SLOW_CPM = 40`. Every DEV clip runs at 135–247 chars/min, so DEV never tested slow hymns.

| rung | params M | TEST acc (19) | recitation (13) | slow (6) | TEST wrong (recitation / slow) | TEST lat_med | TEST OOC fd | DEV acc | DEV wrong |
|---|---|---|---|---|---|---|---|---|---|
| zipformer-ctc-small | 48 | **0.289** | 0.422 | 0.000 | 25 (25 / 0) | 0.5 | 0.02 | 0.736 | 0 |
| zipformer-multi | 67 | **0.363** | 0.519 | 0.023 | 57 (54 / 3) | 1.0 | 0.01 | 0.691 | 1 |
| zipformer-streaming | 156 | **0.460** | 0.653 | 0.042 | 58 (56 / 2) | 1.0 | 0.01 | 0.692 | 3 |
| paraformer-streaming | 216 | **0.277** | 0.404 | 0.002 | 141 (139 / 2) | 1.2 | 0.01 | 0.709 | 7 |
| sensevoice | 234 | **0.588** | 0.810 | 0.105 | 17 (16 / 1) | 0.4 | 0.03 | 0.825 | 2 |
| sensevoice@left_context_s=1.5 | 234 | **0.578** | 0.803 | 0.091 | 16 (12 / 4) | 0.5 | 0.02 | 0.831 | 0 |
| funasr-sensevoice | 234 | **0.588** | 0.809 | 0.107 | 11 (10 / 1) | 0.4 | 0.03 | 0.820 | 0 |
| whisper-tiny | 39 | **0.046** | 0.067 | 0.000 | 32 (32 / 0) | 2.6 | 0.01 | 0.617 | 10 |
| whisper-base | 74 | **0.074** | 0.108 | 0.000 | 20 (20 / 0) | 1.4 | 0.00 | 0.612 | 2 |
| whisper-small | 244 | **0.219** | 0.319 | 0.004 | 40 (39 / 1) | 1.0 | 0.01 | 0.629 | 2 |
| paraformer-large | 247 | **0.576** | 0.799 | 0.094 | 30 (17 / 13) | 0.4 | 0.04 | 0.774 | 11 |
| dolphin-small | 372 | **0.213** | 0.312 | 0.000 | 39 (39 / 0) | 0.7 | 0.00 | 0.645 | 0 |
| firered-ctc | 722 | **0.144** | 0.211 | 0.000 | 41 (41 / 0) | 1.5 | 0.02 | 0.733 | 10 |
| whisper-medium | 769 | **0.309** | 0.419 | 0.068 | 40 (35 / 5) | 0.5 | 0.01 | 0.677 | 1 |
| qwen3-asr-0.6b | 782 | **0.569** | 0.789 | 0.092 | 17 (16 / 1) | 0.4 | 0.02 | 0.778 | 11 |
| whisper-large-v3-turbo | 809 | **0.294** | 0.429 | 0.002 | 42 (38 / 4) | 0.5 | 0.02 | 0.678 | 8 |
| fun-asr-nano | 830 | **0.514** | 0.706 | 0.097 | 170 (127 / 43) | 0.3 | 0.19 | 0.769 | 6 |
| firered-aed | 1183 | **0.477** | 0.680 | 0.036 | 31 (31 / 0) | 0.4 | 0.02 | 0.806 | 0 |
| whisper-large-v3 | 1550 | **0.297** | 0.432 | 0.005 | 54 (45 / 9) | 0.5 | 0.05 | 0.724 | 0 |
| qwen3-asr-1.7b | 2038 | **0.533** | 0.754 | 0.056 | 121 (106 / 15) | 0.4 | 0.03 | 0.838 | 7 |
| sensevoice-post | 234 | **0.626** | 0.876 | 0.084 | 18 (14 / 4) | 0.3 | 0.05 | 0.869 | 0 |

Tracker accuracy per TEST recording, ordered by chant rate (wrong jumps in brackets):

| rung | incense praise | repentance verse | four great vows | three refuges | praise amitabha | nianfo | sutra opening verse | HS fgs | shurangama invocation | great repentance | universal gate | AMI fgs | shurangama mantra | diamond sutra | GCM fgs | ten small mantras | HS fgs tsm | rebirth mantra | GCM fgs pumen |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| chars/min | 6 | 13 | 15 | 18 | 18 | 27 | 63 | 86 | 109 | 109 | 134 | 141 | 146 | 155 | 155 | 172 | 177 | 188 | 188 |
| zipformer-ctc-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.34 | 0.75 | 0.52 | 0.70 | 0.79 | 0.55 (1) | 0.05 (9) | 0.59 (3) | 0.63 | 0.28 (3) | 0.28 (9) |
| zipformer-multi | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.14 (3) | 0.00 | 0.11 (1) | 0.69 | 0.86 (1) | 0.82 (1) | 0.78 (3) | 0.80 (7) | 0.83 (2) | 0.24 (8) | 0.54 (2) | 0.77 | 0.17 (8) | 0.14 (21) |
| zipformer-streaming | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.25 (2) | 0.33 | 0.54 | 0.81 (3) | 0.89 (1) | 0.85 (1) | 0.84 (2) | 0.86 (7) | 0.83 (4) | 0.31 (10) | 0.69 (6) | 0.84 (2) | 0.46 (7) | 0.25 (13) |
| paraformer-streaming | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 (2) | 0.00 | 0.00 (3) | 0.30 | 0.79 (10) | 0.45 (1) | 0.48 (15) | 0.82 (37) | 0.53 (36) | 0.32 (4) | 0.60 (9) | 0.86 (1) | 0.08 (5) | 0.02 (18) |
| sensevoice | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.63 (1) | 0.44 | 0.82 | 0.87 | 0.92 (2) | 0.93 | 0.93 | 0.95 | 0.94 (2) | 0.71 (1) | 0.90 (3) | 0.92 (1) | 0.55 (2) | 0.64 (5) |
| sensevoice@left_context_s=1.5 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.55 (4) | 0.45 | 0.69 (1) | 0.90 | 0.94 (1) | 0.94 | 0.95 (1) | 0.95 (1) | 0.93 (2) | 0.69 | 0.90 (3) | 0.91 (1) | 0.56 (1) | 0.65 (1) |
| funasr-sensevoice | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.64 (1) | 0.35 | 0.83 | 0.87 (1) | 0.92 (1) | 0.94 | 0.93 | 0.95 | 0.94 (1) | 0.70 | 0.91 (3) | 0.92 (1) | 0.61 (2) | 0.65 (1) |
| whisper-tiny | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.38 | 0.04 (8) | 0.00 | 0.16 (13) | 0.07 (11) | 0.00 | 0.10 | 0.13 | 0.00 | 0.00 |
| whisper-base | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.35 | 0.14 | 0.15 (2) | 0.20 (7) | 0.11 | 0.00 | 0.19 | 0.25 | 0.00 | 0.00 (11) |
| whisper-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 (1) | 0.18 | 0.04 | 0.35 | 0.68 | 0.37 | 0.58 | 0.36 (14) | 0.40 (1) | 0.08 (7) | 0.49 (4) | 0.62 (1) | 0.00 | 0.00 (12) |
| paraformer-large | 0.00 (4) | 0.00 | 0.00 | 0.00 | 0.00 (6) | 0.56 (3) | 0.35 | 0.77 (1) | 0.86 | 0.91 (1) | 0.94 | 0.91 (3) | 0.95 (2) | 0.93 (1) | 0.66 (2) | 0.89 (4) | 0.89 (1) | 0.60 (1) | 0.73 (1) |
| dolphin-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.40 | 0.59 | 0.68 | 0.65 | 0.17 (23) | 0.62 (7) | 0.01 (3) | 0.24 (2) | 0.67 | 0.00 | 0.01 (4) |
| firered-ctc | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.44 (2) | 0.03 | 0.37 | 0.11 (19) | 0.70 (10) | 0.00 | 0.23 (8) | 0.87 | 0.00 | 0.00 (2) |
| whisper-medium | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.41 (5) | 0.00 | 0.00 (2) | 0.63 | 0.73 | 0.58 (1) | 0.64 | 0.51 (12) | 0.65 | 0.09 (5) | 0.64 (5) | 0.79 | 0.20 (3) | 0.00 (7) |
| qwen3-asr-0.6b | 0.00 | 0.00 | 0.00 | 0.34 | 0.00 | 0.21 (1) | 0.40 (2) | 0.83 | 0.87 | 0.92 (1) | 0.92 | 0.91 (1) | 0.94 | 0.92 (1) | 0.63 (3) | 0.86 (6) | 0.94 (1) | 0.52 | 0.58 (1) |
| whisper-large-v3-turbo | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.01 (4) | 0.00 | 0.00 | 0.68 | 0.65 | 0.67 (2) | 0.69 | 0.48 (11) | 0.75 (1) | 0.09 (10) | 0.66 (4) | 0.76 (2) | 0.14 (1) | 0.00 (7) |
| fun-asr-nano | 0.00 (17) | 0.00 | 0.00 | 0.00 | 0.00 (21) | 0.58 (5) | 0.27 (3) | 0.63 (3) | 0.83 (1) | 0.78 (24) | 0.89 (8) | 0.91 (4) | 0.76 (33) | 0.92 (2) | 0.61 (8) | 0.80 (10) | 0.89 (1) | 0.38 (8) | 0.52 (22) |
| firered-aed | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.21 | 0.35 | 0.61 (2) | 0.89 | 0.91 (1) | 0.90 | 0.91 | 0.85 (6) | 0.91 (2) | 0.53 (5) | 0.74 (2) | 0.93 (1) | 0.22 (2) | 0.08 (10) |
| whisper-large-v3 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.03 (9) | 0.00 | 0.00 | 0.42 | 0.74 | 0.61 (3) | 0.72 | 0.30 (23) | 0.72 (1) | 0.27 (3) | 0.63 (2) | 0.79 (1) | 0.30 (1) | 0.11 (11) |
| qwen3-asr-1.7b | 0.00 (10) | 0.00 | 0.00 | 0.04 | 0.00 | 0.29 (5) | 0.45 | 0.77 (5) | 0.87 (1) | 0.92 (5) | 0.93 (1) | 0.88 (9) | 0.85 (29) | 0.89 (19) | 0.52 (8) | 0.84 (7) | 0.90 (2) | 0.51 (4) | 0.48 (16) |
| sensevoice-post | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.50 (4) | 0.39 | 0.89 | 0.95 (1) | 0.97 (2) | 0.97 | 0.97 (1) | 0.98 | 0.98 (1) | 0.77 (1) | 0.96 (4) | 0.96 (1) | 0.76 (2) | 0.83 (1) |

Out-of-corpus false display per TEST clip:

| rung | jingtu_fayuan | baiyuan | puxian_vows | diamond_preamble | talk shurangama | talk amitabha |
|---|---|---|---|---|---|---|
| zipformer-ctc-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.12 |
| zipformer-multi | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.04 |
| zipformer-streaming | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.07 |
| paraformer-streaming | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.05 |
| sensevoice | 0.00 | 0.00 | 0.00 | 0.10 | 0.00 | 0.11 |
| sensevoice@left_context_s=1.5 | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.13 |
| funasr-sensevoice | 0.00 | 0.00 | 0.00 | 0.06 | 0.00 | 0.10 |
| whisper-tiny | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.04 |
| whisper-base | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.02 |
| whisper-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.04 |
| paraformer-large | 0.10 | 0.06 | 0.00 | 0.00 | 0.00 | 0.09 |
| dolphin-small | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 |
| firered-ctc | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.09 |
| whisper-medium | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.07 |
| qwen3-asr-0.6b | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.08 |
| whisper-large-v3-turbo | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | 0.10 |
| fun-asr-nano | 0.25 | 0.34 | 0.42 | 0.01 | 0.00 | 0.10 |
| firered-aed | 0.00 | 0.00 | 0.00 | 0.01 | 0.00 | 0.13 |
| whisper-large-v3 | 0.00 | 0.00 | 0.15 | 0.00 | 0.00 | 0.13 |
| qwen3-asr-1.7b | 0.00 | 0.00 | 0.00 | 0.02 | 0.00 | 0.14 |
| sensevoice-post | 0.00 | 0.00 | 0.00 | 0.11 | 0.00 | 0.17 |

**Findings (TEST)**

1. **Real temple chanting is much harder, and the small models break first.** SenseVoice loses little:
   0.825 DEV → 0.810 TEST recitation. The 48 M zipformer-CTC falls from 0.736 to 0.422, FireRed-CTC from
   0.733 to 0.211, and Whisper large-v3 from 0.724 to 0.432.
2. **SenseVoice-small (234 M) is the smallest model that holds up, and nothing bigger beats it.** Recitation
   accuracy:
   * sensevoice 0.810 with 16 wrong jumps; FunASR fp32 0.809 with 10; 1.5 s left context 0.803 with 12.
   * Within 0.03 of it are only Paraformer-large (247 M, 0.799, 17 wrong, plus 13 on slow hymns) and
     Qwen3-ASR-0.6B (782 M, GPU, 0.789, 16 wrong).
   * Qwen3-ASR-1.7B, best on DEV, drops to 0.754 with 106 wrong jumps (shurangama_mantra 29, diamond_sutra
     19, GCM fgs_pumen 16).
   * FireRed-AED scores 0.680 and fails on fast mantras (GCM fgs_pumen 0.08, rebirth_mantra 0.22).
3. **There is no usable tier below SenseVoice.**
   * The best smaller model is zipformer-streaming (156 M): 0.653, with 56 wrong jumps.
   * zipformer-multi scores 0.519 and zipformer-ctc-small 0.422; the streaming Paraformer scores 0.404 with
     139 wrong jumps.
   * The DEV finding that the 48 M zipformer-CTC matches models 15–32× its size (§10.3 item 4) does not hold
     here.
4. **Whisper fails at every size**: 0.07–0.43 on recitation.
5. **No ASR model follows slow hymns.** On the five slowest clips (6–18 chars/min) every rung scores 0.00.
   The exceptions are Qwen3-ASR-0.6B (0.34) and Qwen3-ASR-1.7B (0.04), both on three_refuges. On nianfo
   (27 chars/min) the SenseVoice family reaches 0.50–0.64. Following these hymns will need more than text
   matching (README, next steps).
6. **The 1.5 s left context does not replicate.** On recitation it scores 0.803 against 0.810, with 12
   against 16 wrong jumps, so the DEV gain (0.831 vs 0.825) was within noise. SenseVoice's default stays
   unchanged.
7. **Quantisation is still free**: int8 ONNX 0.810, fp32 torch 0.809.
8. **On TEST, out-of-corpus display is low except for Fun-ASR-Nano**: 0.19 overall, 0.25–0.42 on the three
   other FGS chants. Qwen3-ASR-1.7B's DEV problem (0.27) does not show here (0.03). Most rungs show a
   passage for 2–17% of `talk-fgs_amitabha`, a talk that quotes the Amitabha sutra in speech. That is a real
   false display, because speech is not chanting.
9. **st1's acoustic tracker (`sensevoice-post`), on the same SenseVoice model, is the best row on both
   splits.**
   * DEV 0.869 with 0 wrong jumps; TEST recitation 0.876 with 14.
   * Against the text tracker it wins 12 of 13 recitation clips. The largest gains are rebirth_mantra (0.76
     vs 0.55), GCM fgs_pumen (0.83 vs 0.64) and ten_small_mantras (0.96 vs 0.90).
   * It loses on sutra_opening_verse (0.39 vs 0.44), nianfo (0.50 vs 0.63) and the partly-in-corpus DEV
     recordings (chilin nianfo 0.00 vs 0.57; hsuanhua 0.15 vs 0.52).
   * OOC false display is 0.05 against 0.03.
   * It costs ~4× the CPU (RTF 0.16 at 4 threads, 0.34 at 1) and 0.7 GB RAM against 0.4 GB.
   * The user made it the app default on 2026-12-07.

### 10.5 Answer: how far can the model be downgraded? (DEV + TEST)

**No further than SenseVoice-small** (234 M parameters, 228 MB int8 ONNX, CPU only, 0.4–0.7 GB RAM). It is
already the smallest model that follows real temple chanting. Every smaller model loses 0.16–0.74 of recitation
accuracy on TEST. No larger model, up to 2 B parameters on the GPU,
gains anything. The GPU is not needed for ASR.

| tier | engine | needs | DEV acc | TEST recitation acc / wrong | note |
|---|---|---|---|---|---|
| default (app, since 2026-12-07) | `sensevoice-post` | CPU: RTF 0.16 at 4 threads, 0.34 at 1; 0.7 GB RAM | 0.869 | 0.876 / 14 | best on both splits |
| low power | `sensevoice` | CPU: RTF 0.04 at 4 threads, 0.09 at 1; 0.4 GB RAM | 0.825 | 0.810 / 16 | st1's server fallback on ≤ 2 CPUs |
| below that | `zipformer-streaming` | CPU: RTF 0.10; 0.3 GB RAM | 0.692 | 0.653 / 56 | not recommended: −0.16 accuracy and 3.5× the wrong jumps |
| GPU upgrade | none | – | – | – | Qwen3-ASR-0.6B 0.789, Qwen3-ASR-1.7B 0.754, FireRed-AED 0.680: all below SenseVoice |

Slow hymns (6 of 19 TEST clips) are not followed by any tier. Changing the model size does not fix that.
