# Tracker evaluation

All numbers come from the whole 24-text corpus (15,816 syllables), so the tracker must also work out
*which* text is being chanted. Reproduce them with:

```bash
export PYTHONPATH=$PWD
python -m tools.eval_tracker data/asr_out/heart_sutra-*.sensevoice.jsonl          # real audio vs ground truth
python -m tools.eval_tracker --ooc data/asr_out/{lingyin-group,temple-jadebuddha_group,names-mycompass_monk,noise-drums_bells,noise-silence}.sensevoice.jsonl
python -m tools.simulate                                                          # synthetic ASR noise
python -m tools.replay_timeline data/asr_out/<rec>.<engine>.jsonl                 # what viewers would see
```

Metrics (eval_tracker):
* **acc**: the share of *time* (0.25 s grid, from the first to the last annotated segment) during which the
  viewer shows the passage actually being chanted. In pauses between segments either neighbour counts. A dimmed
  ("Listening…") display counts as wrong. This metric is strict: a passage shown 1 s late on a 6 s line already
  costs 17%.
* **lat_med**: the median delay from a segment's start until viewers see it.
* **missed**: segments never shown while being chanted.
* **wrong**: display changes to a passage that is neither current nor adjacent.
* **false-display** (`--ooc`): for audio that is *not* in the corpus (other chants, conversation, drums,
  silence), the share of time any passage is shown as being followed. The target is 0.

## Held-out test set: FGS monastic chanting (default tracker chosen on this, 2026-12-07)

19 recordings of Fo Guang Shan monastic group chanting with ritual instruments (2.8 h, studio sound) plus 6
out-of-corpus clips (other chants, two talks), prepared by st2 (`tools/testset_fgs/`, ground truth by CTC
forced alignment). The audio is all-rights-reserved and stays local. Nothing was tuned on it: the tracker
parameters were frozen on the development recordings below before it was run. Arrival clock (results do
not depend on machine load), whole-corpus index, finals only.

```bash
PYTHONPATH=. python tools/asr_run.py --clock arrival --out data/asr_out/arrival --engines sensevoice-post --recs <test recs>
PYTHONPATH=. python tools/asr_score.py sensevoice-post "sensevoice@partial_every_s=None" --split test --out data/asr_out/arrival
```

| tracker | recitation acc (13) | wrong | slow hymns acc (6) | wrong | all 19 | lat_med | OOC false display |
|---|---|---|---|---|---|---|---|
| **frame-synchronous** (`sensevoice-post`, default) | **0.876** | 14 | 0.084 | 4 | **0.626** | 0.3 s | 0.047 |
| text (`sensevoice`, low-power fallback) | 0.810 | 16 | 0.105 | 1 | 0.588 | 0.4 s | 0.034 |

Slow = at most 40 chanted characters per minute (st3's split in `tools/asr_score.py`); there are none
between 27 and 63 characters/min, and the development set has none below 135/min.

| recording | chars/min | default acc | wrong | text acc | wrong |
|---|---|---|---|---|---|
| amitabha_sutra-fgs | 141 | **0.97** | 1 | 0.93 | 0 |
| diamond_sutra-fgs | 155 | **0.98** | 1 | 0.94 | 2 |
| great_compassion_mantra-fgs | 155 | **0.77** | 1 | 0.71 | 1 |
| great_compassion_mantra-fgs_pumen | 188 | **0.83** | 1 | 0.64 | 5 |
| great_repentance-fgs | 109 | **0.97** | 2 | 0.92 | 2 |
| heart_sutra-fgs | 86 | **0.89** | 0 | 0.82 | 0 |
| heart_sutra-fgs_tsm | 177 | **0.96** | 1 | 0.92 | 1 |
| rebirth_mantra-fgs | 188 | **0.76** | 2 | 0.55 | 2 |
| shurangama_invocation-fgs | 109 | **0.95** | 1 | 0.87 | 0 |
| shurangama_mantra-fgs | 146 | **0.98** | 0 | 0.95 | 0 |
| sutra_opening_verse-fgs | 63 | 0.39 | 0 | **0.44** | 0 |
| ten_small_mantras-fgs | 172 | **0.96** | 4 | 0.90 | 3 |
| universal_gate-fgs | 134 | **0.97** | 0 | 0.93 | 0 |
| four_great_vows-fgs (slow) | 15 | 0.00 | 0 | 0.00 | 0 |
| incense_praise-fgs (slow) | 6 | 0.00 | 0 | 0.00 | 0 |
| nianfo-fgs (slow) | 27 | 0.50 | 4 | **0.63** | 1 |
| praise_amitabha-fgs (slow) | 18 | 0.00 | 0 | 0.00 | 0 |
| repentance_verse-fgs (slow) | 13 | 0.00 | 0 | 0.00 | 0 |
| three_refuges-fgs (slow) | 18 | 0.00 | 0 | 0.00 | 0 |

* The frame-synchronous tracker wins 12 of 13 recited recordings; the gain is largest on mantras
  (往生咒 0.76 vs 0.55, 大悲咒 普門 0.83 vs 0.64), where the ASR text is weakest.
* Slow sung hymns are not followed by either tracker: at 6–18 characters/min the ASR output is unrelated
  characters, so nothing locks on (README "Next steps" 6). 念佛 (27/min) is worse with the default tracker.
* All false display comes from two out-of-corpus clips. st2's audit (2026-12-07): the Diamond Sutra preface
  really chants two corpus texts (回向偈 216.6–235.0 s, 開經偈 260.5–276.8 s), listed in
  `data/audio/other-fgs_diamond_preamble.ooc.json` and not scored (`eval_tracker.ooc_mask_for`, plus 5 s grace).
  What remains there (0.11 / 0.10) is real: 安土地 / 普供養真言 shown as 楞嚴咒, 奉請…菩薩 as 念佛, 云何梵
  (which contains 金剛) as the Diamond Sutra title. The talk on the Amitābha Sutra (0.17 / 0.11) quotes sutra
  phrases in ordinary speech; the tracker follows each quote, jumping 62→63→38→10→23→18. Speech is not chanting,
  so these count as false display.
* Development recordings, same clock (st3's re-run): the default scores 0.869 with 0 wrong jumps and no false
  display. But on the two partly chanted development clips without ground truth it shows the right text far
  less than the text tracker (with 1.5 s left context): group 念佛 (nianfo-chilin_group) 0.00 vs 0.73, and a talk with
  楞嚴咒 chanting (shurangama-hsuanhua) 0.15 vs 0.67. Together with nianfo-fgs this is the default tracker's
  known weak spot: repetitive name recitation and chanting mixed with speech.
* Speed (st3's bench, idle machine, CPU only, 120 s of temple chanting): about 4× the compute of the text
  tracker, because it re-decodes a 4 s window every second. RTF 0.15 / 0.21 / 0.34 on 4 / 2 / 1 threads
  (text tracker 0.036 / 0.052 / 0.089); compute added to each display update p95 0.18 / 0.24 / 0.40 s; peak RSS
  0.71 GB (0.43 GB). Machines with ≤ 2 CPUs still use the text tracker by default (`--low-power auto`): a CPU
  about 3× slower than this desktop would reach real time on one thread.
* The scorer covers the span from the first to the last ground-truth segment. Neighbouring corpus texts
  chanted at a clip's edges (`offtext` labels ending in "(corpus)") are not scored.

## Real recordings, Heart Sutra (ground truth from CTC forced alignment, by st3)

| recording | SenseVoice (default) | paraformer-stream | zipformer-stream | whisper-large-v3 | whisper + prompt |
|---|---|---|---|---|---|
| lay1: solo layperson, CC0 | **0.89** / 0.4 s | 0.85 / 1.0 s | 0.84 / 1.1 s | 0.88 / 0.3 s | 0.87 / 0.4 s |
| lay2: solo layperson, CC0 | **0.90** / 0.4 s | 0.88 / 0.7 s | 0.83 / 1.2 s | 0.88 / 0.3 s | 0.85 / 0.4 s |
| twread: Taiwan-Mandarin reading, preceded by Kumārajīva's version | **0.87** / 0.4 s | 0.81 / 0.8 s | 0.84 / 0.8 s | 0.86 / 0.4 s | 0.86 / 0.3 s |
| lay1_temple: lay1 + 3 unison voices, wooden fish on every syllable, bells, reverb, a 15 s drum intro and a 22 s gap | **0.87** / 0.5 s | 0.56 / 1.4 s | 0.57 / 1.2 s | 0.48 / 1.5 s | 0.58 / 1.0 s |

Cells show acc / lat_med. For every engine the one missed segment is the sung title (.000) in the first
seconds, before lock-on. There are 0 wrong jumps with SenseVoice. On `twread` the first 2 minutes are
Kumārajīva's Heart Sutra translation, which is not in the corpus. The tracker follows it as the (nearly
identical) Xuanzang text. That is arguably helpful, and it is outside the scored span.

**Tempo extrapolation** (`Predictor`) has the largest single effect. ASR finals arrive about 2 s after the
syllables were chanted. Extrapolating at the estimated chanting tempo moves the display forward between updates:

| SenseVoice, lay1 / lay2 / twread / temple | without | with |
|---|---|---|
| acc | 0.72 / 0.71 / 0.54 / 0.72 | 0.89 / 0.90 / 0.87 / 0.87 |
| lat_med | 2.3–3.2 s | 0.4–0.5 s |

## Out-of-corpus audio: never show a wrong passage

| audio | before the quality gate | after |
|---|---|---|
| names-mycompass_monk (a Buddha-name and mantra litany that is not in the corpus) | confident Shurangama / 念佛 matches (conf up to 0.93) | 0.00 |
| lingyin-group, temple-jadebuddha_group (mostly visitors talking) | — | 0.00 |
| noise-drums_bells, noise-silence | — | 0.00 |
| the same with whisper-large-v3, which hallucinates "谢谢大家" and cooking instructions over drums | — | 0.00 |

Viewers see the last passage dimmed with "Listening…" until real matching resumes. The gate uses the
running *match quality*: the expected phonetic similarity of recent syllables under the tracker's prediction.
Real in-corpus chanting scores a median of 0.59–0.75; out-of-corpus audio scores 0.17–0.27.

## Synthetic audio (Kokoro TTS with corpus readings, by st3)

| recording | SenseVoice | paraformer |
|---|---|---|
| amitabha_sutra-tts (segments 0–9) | 0.95 | 0.96 |
| great_compassion_mantra-tts (85 short lines) | 0.89 | 0.80 |
| great_compassion_mantra-tts_temple | **0.36** | 0.06 |

The mantra in temple noise is the open problem. Transliterated Sanskrit has no meaning in Mandarin, so the
ASR language model turns it into unrelated words ("摩托", "中华人民共和国"…), and nothing is left to align.
The tracker mostly stays silent ("Listening…") rather than wrong (0 wrong jumps), but this is not usable yet. See "Next steps"
in the README.

## Simulated ASR noise (`tools/simulate.py`, display accuracy per ASR chunk)

| scenario | clean | ~15% syllable errors | ~35% + dropped chunks | ~50% + garbage chunks |
|---|---|---|---|---|
| Heart Sutra, full | 0.98 | 0.93 | 0.89 | ~0.8 |
| Service chain: 開經偈 → 心經 → 迴向偈 | 0.97 | 0.94 | 0.83 | ~0.8 |
| 念佛 (repeat counts differ from the book) | 1.00 | 0.95 | 0.81 | ~0.85 |
| Great Compassion Mantra (85 lines of ~5 syllables) | 1.00 | 0.88 | 0.88 | ~0.7 |
| Amitābha Sutra (1,864 syllables) | — | 0.98 | 0.96 | 0.87 |

Short mantra lines are the hardest case: a 5-syllable line lasts about 1.5 s, so even small delays straddle a
boundary.

## Robustness features, each covered by a test in tests/
* Homophone and accent errors: pinyin matching with confusable initials and finals (zh/z, n/l, -n/-ng…).
* Liturgical readings (南無 na mo, 佛 fo, 般若 bo re, mantra syllables): global and per-text readings.
* Melodic filler sounds (啊嗯呃哦…) are dropped. Engine tags (`<|zh|>`) and English hallucinations are ignored.
* Noise bursts: a sticky "paused" state holds the position.
* Repeat counts are nominal: a line may be chanted fewer or more times than written.
* Late join, repeated lines, jumps: jump transitions plus display hysteresis.
* Operator override: prev/next/goto re-anchors the tracker, and auto-follow continues from there.

## Tuned parameters
Gate thresholds (`TrackerParams.lost_quality=0.25`, `DisplayState.min_quality_first=0.35`) were swept over the
real recordings, the out-of-corpus set and the simulator. Out-of-corpus false display was 0 for every setting
tried; these values maximise real-audio accuracy (mean 0.88). HMM noise parameters (`pause`, `resume`,
`bg_sim`, `beta`) were tuned on the simulator. Re-tune both on recordings from the target temple; the
tools above make that a one-command loop.
