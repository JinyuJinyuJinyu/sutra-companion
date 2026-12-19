# Sutra chanting companion

Helps people who don't read Chinese follow sutra chanting in a temple. While the master chants,
everyone sees on their phone **where the chanting is** and an **accredited translation of that
passage** in their own language, plus pinyin so they can chant along.

It does **not** machine-translate. Sutras are too subtle for that. Instead:

1. ASR (SenseVoice) listens to the chanting. It does not need to get the words right.
2. The **tracker** aligns what it hears to the known sutra with a left-to-right HMM over toneless pinyin
   syllables. The default tracker reads the ASR model's per-frame syllable probabilities directly
   (frame-synchronous); a text tracker that aligns the recognised text with fuzzy, accent-tolerant
   matching is the low-power fallback. Homophone errors, traditional/simplified script and regional
   accents don't matter much.
3. The aligned passage's stored translation is pushed to every viewer.

```
mic ─► ASR (zh) ─► syllables ─► HMM tracker over known texts ─► passage id ─► WebSocket ─► phones
                                     ▲
                corpus/*.json: liturgical Chinese, split into meaning units, + translations
```

## Quick start

```bash
conda create -n sutra python=3.11 && conda activate sutra
pip install -r requirements.txt -r requirements-asr.txt
bash tools/asr_fetch_models.sh  # SenseVoice etc. (see docs/ASR_EVAL.md)
export PYTHONPATH=$PWD

# UI demo with simulated noisy ASR (no audio, no models)
python -m sutra_companion.server --sim heart_sutra --level medium
# live from the microphone
python -m sutra_companion.server --mic --engine default
# a recording, played in real time
python -m sutra_companion.server --file data/audio/heart_sutra-lay1_temple.wav
# replay a dumped ASR stream (no models needed)
python -m sutra_companion.server --replay data/asr_out/heart_sutra-lay1.sensevoice.jsonl
# a whole service, in order (sequential program)
python -m sutra_companion.server --mic --program morning_service
```

The server prints a viewer URL (with a QR code if `qrcode` is installed) and an operator URL.
* **Viewers** (`/`): choose a language, text size, show/hide Chinese/pinyin/context, keep screen awake.
  Draft translations are labelled as such.
* **Operator** (`/operator?key=…`): prev/next/jump to any passage, or turn auto-follow off. A manual
  jump also re-anchors the tracker, so auto-follow continues from there.
* **Debug** (`/debug?key=…`, same key): mic level, what the ASR hears, the tracker's estimate next to
  what viewers see, a timeline, and a note box whose notes are saved with a recorded session.

For all pages in the [photographed chant book](test1219/README.md), use `--program test1219`.
The operator dropdown only lists texts in the active program. To limit it to a single service,
use `--program nianfo_service` (念佛課誦,
pp. 1–27), `--program refuges_dedication` (三皈依文、回向偈, pp. 60–61) or
`--program food_offering` (上供, pp. 90–96). The index links each photo to its transcribed pages.

### Testing on a laptop microphone

```bash
python tools/mic_test.py check          # 10 s level check: says if the input clips or is too quiet
python tools/mic_test.py live           # the app on the mic + debug page; records to data/live/<time>/
python tools/mic_test.py timeline       # afterwards: what viewers saw, with your notes
python tools/mic_test.py compare        # the same audio through the other tracker, side by side
python tools/mic_test.py align <session> heart_sutra   # optional: ground truth -> compare also scores
```

`live --device monitor` listens to what the computer's speakers play (e.g. a chant video) instead of
the mic. Without PortAudio the mic is read through ffmpeg from PipeWire/PulseAudio (or ALSA).
Laptop mics often ship with the input volume at 100%, which clips badly: `check` tells you, and
`check --set-volume 0.5` lowers it (PipeWire). Recorded sessions contain your voice and stay local
(`data/live/` is git-ignored).

## How the tracker copes with real conditions

| Situation | Handling |
|---|---|
| ASR homophones (照見 → 照建) | compares pinyin syllables, not characters |
| Accents (zh/z, n/l, -n/-ng), tones | fuzzy syllable similarity; tones ignored |
| Liturgical readings (南無 *na mo*, 佛 *fo*, 般若 *bo re*, mantra syllables) | per-text `readings` + global table, added as extra allowed readings |
| Missed or extra syllables, dropped chunks | skip transitions (up to 5), sticky "paused" state |
| Talking, drums, ASR hallucinations | "paused" state: position is frozen, viewers keep the last passage, status → *Listening…* |
| Which sutra is it? | all texts are tracked at once; the posterior picks the text |
| Late join, master repeats a line, skips ahead | jump transitions favour passage starts; display hysteresis stops flicker |
| Repeated lines (念佛 ×10, mantra ×3) | `repeat` field; repetition counter shown |

### Measured results (details in docs/TRACKER_EVAL.md)

Held-out test set: 19 recordings of Fo Guang Shan monastic group chanting (2.8 h), never used for
tuning. Share of time the right passage is on screen:

| | default (frame-synchronous) | text tracker (low-power) |
|---|---|---|
| Recited sutras and mantras (13 recordings) | **87.6%**, 14 wrong jumps | 81.0%, 16 wrong jumps |
| Slow sung hymns (6 recordings, 6–27 characters/min) | 8% (not followed: see Next steps) | 11% |
| Out-of-corpus chanting and talks (6 recordings) | 4.7% false display | 3.4% |

Earlier development recordings (used while building the tracker, text tracker):

| | correct passage on screen | display delay |
|---|---|---|
| Real solo Heart Sutra recitations (3 recordings) | 87–90% of the time | ~0.4 s |
| Same voice + 3 unison voices, wooden fish, bells, reverb, drum intro, 22 s gap | 87% | 0.5 s |
| Out-of-corpus chanting, temple chatter, drums, silence | nothing shown (0% false display) | — |
| Synthetic Amitābha Sutra / Great Compassion Mantra (solo) | 95% / 89% | ~0 s |
| Synthetic Great Compassion Mantra in temple noise | 36% (otherwise shows "Listening…", 0 wrong jumps) | — |

The remaining misses are mostly the first few seconds (lock-on) and passage boundaries. The weak spot is
**mantras in noisy group chanting**: the Mandarin ASR turns transliterated Sanskrit into unrelated words.
ASR engine comparison: docs/ASR_EVAL.md. SenseVoice-Small via sherpa-onnx is the ASR: CPU-only, under 1 GB RAM.
Larger models (Qwen3-ASR 1.7B, FireRed-AED, Whisper) did worse on the test set.

## Layout

| Path | What |
|---|---|
| `corpus/*.json`, `corpus/programs/` | texts, one JSON per text (schema in docs/DESIGN.md §1); service orders |
| `docs/TRANSLATION_SOURCES.md` | translation licensing status and candidates to license |
| `sutra_companion/phonetics.py` | hanzi → toneless pinyin, liturgical readings, syllable similarity |
| `sutra_companion/corpus.py` | loads texts, flattens them into a syllable index |
| `sutra_companion/tracker.py` | HMM tracker + display hysteresis |
| `sutra_companion/asr/` | ASR engines (`get_engine`), mic/file sources |
| `sutra_companion/server.py`, `web/` | FastAPI + WebSocket server, viewer and operator pages |
| `tools/simulate.py` | noisy-ASR simulator and accuracy benchmark |
| `tools/eval_tracker.py`, `tools/replay_timeline.py` | score the tracker on real ASR dumps; print what viewers would see |
| `tools/check_corpus.py` | corpus validator (`--show` prints chanting readings) |
| `tools/asr_*.py` | ASR evaluation, dumping event streams |

## Translations: please read
The app is only as good as its translations. The texts currently ship with **draft English
translations** (marked `status: draft`), because the respected modern translations are
copyrighted. Before public use, a temple should license an accredited translation (candidates and
publishers are in `docs/TRANSLATION_SOURCES.md`), or have a qualified teacher review the drafts, and
then set `status: accredited`. Adding a language means adding `tr.<lang>` to every segment.

## Next steps
1. **Translations**: license an accredited translation (BTTS's bilingual Daily Recitation Handbook would cover
   most of the morning and evening services), or have a teacher review the drafts. Add more languages.
2. **Field test in a temple** with the real chant book. Check the Chinese text and the liturgical readings
   against the temple's own book, since readings differ between temples (see corpus notes).
3. **Mantras in group chanting**: try a phoneme-level or syllable-level acoustic model (CTC over pinyin
   syllables, with no Mandarin language model), or fine-tune SenseVoice on a few hours of temple recordings
   aligned with this tracker.
4. **Other chanting traditions**: Cantonese, Taiwanese Hokkien, Japanese on'yomi, Korean and Vietnamese
   readings. The phonetic layer is the only part that needs to change.
5. **Phone app**: sherpa-onnx runs SenseVoice on-device, and the tracker is a few hundred lines of numpy that
   can be ported to Kotlin/Swift. Then no laptop is needed.
6. **Slow sung hymns** (爐香讚, 三皈依, 四弘誓願, 懺悔偈, 讚佛偈; 念佛 partly): neither tracker follows them
   (0% on the test set). At a few seconds per syllable the ASR output is unrelated characters. Collect a
   separate tuning set (other temples' recordings of these hymns, *not* the FGS test clips), then try a
   slow-chant mode (tempo/melody, syllable-onset detection); until then the operator page picks the passage.
   念佛 is also weaker with the default tracker than with the text tracker (50% vs 63%).
