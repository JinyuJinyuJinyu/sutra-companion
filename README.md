<p align="center">
  <a href="docs/mascots/README.md"><img src="sutra_companion/web/lianxin.png" width="144" height="144" alt="蓮心 (Lianxin), a smiling lotus bud"></a>
</p>

<h1 align="center">Sutra Chanting Companion</h1>

Follow Chinese Buddhist chanting on your phone, even if you don't read Chinese. A laptop listens
to the chanting and sends the current passage to everyone on the same local network. The viewer
highlights the Chinese characters as they are chanted and shows pinyin and a translation alongside them.

Our lotus mascot, [**蓮心 (Lianxin)**](docs/mascots/README.md), appears on the waiting screen
until the first passage arrives. You'll also see Lianxin in the operator header and browser tabs.

The app displays translations stored with each passage. **Most English translations are drafts.**
See the [translation notes](docs/TRANSLATION_SOURCES.md) before using them in a public service.

## Quick start

### Try the Heart Sutra demo

Run these commands from the repository root. The silent demo simulates speech recognition results
so you can try the viewer without a microphone or a model download.

```bash
conda create -n sutra python=3.11 && conda activate sutra
pip install -r requirements.txt
export PYTHONPATH=$PWD
python -m sutra_companion.server --sim heart_sutra --level medium
```

Open the viewer URL printed in the terminal or scan the QR code on a phone connected to the same
Wi-Fi network. Keep the operator and debug links private. Both contain the operator key.

| Page | What you can do |
|---|---|
| Viewer (`/`) | Choose a language and text size, toggle Chinese, pinyin and nearby passages, or keep the screen awake. |
| Operator (`/operator?key=…`) | Step through passages, jump to a line or pause automatic tracking. A jump tells the tracker where to resume. |
| Debug (`/debug?key=…`) | Check microphone levels, compare the tracker's estimate with the viewer and add notes to a recorded session. |

### Follow live chanting

Stop the demo with Ctrl+C. Install the speech recognition dependencies and download the models once
in the same environment, then start the microphone.

```bash
pip install -r requirements-asr.txt
bash tools/asr_fetch_models.sh
python -m sutra_companion.server --mic
```

By default the operator can choose from the entire corpus. Use `--program` to follow a service in
order. The operator menu then lists **only the texts in that program**.

To rehearse all three sections of the [photographed chant book](test1219/README.md) in page order,
stop the server with Ctrl+C and restart it with `--program test1219`. The `--open` flag opens the
debug page. Use the new operator link printed in the terminal to select passages.

```bash
python -m sutra_companion.server --mic --program test1219 --open
```

| Chant book section | Pages | Program |
|---|---|---|
| 念佛課誦程序 | 1–27 | `nianfo_service` |
| 三皈依文、回向偈 | 60–61 | `refuges_dedication` |
| 上供文、變食真言、天廚妙供讚 | 90–96 | `food_offering` |

To rehearse one section, replace `test1219` with its program name. You can also read the
[Chinese text by page](data/corpus_src/test1219/pages.md) and [tone-marked pinyin](data/corpus_src/test1219/pinyin.txt).

### Other ways to run the server

```bash
# Follow a morning service in order
python -m sutra_companion.server --mic --program morning_service
# Play a local recording in real time
python -m sutra_companion.server --file data/audio/heart_sutra-lay1_temple.wav
# Replay saved speech recognition results without loading a model
python -m sutra_companion.server --replay data/asr_out/heart_sutra-lay1.sensevoice.jsonl
```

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

## How tracking works

1. SenseVoice listens to the chanting. The tracker can follow a passage even when speech
   recognition gets individual words wrong.
2. A left-to-right hidden Markov model aligns the sound with the sutras' toneless pinyin syllables.
   The default tracker uses per-frame syllable probabilities directly. On low-power machines, a
   fallback tracker matches the recognised text and allows for similar sounds and accents.
3. The server sends the matching passage and its stored translations to every viewer over WebSocket.

```
mic ─► ASR (zh) ─► syllables ─► HMM tracker over known texts ─► passage id ─► WebSocket ─► phones
                                     ▲
                corpus/*.json: liturgical Chinese, split into meaning units, + translations
```

### How the tracker copes with real conditions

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

## Translation review

The Diamond Sutra uses William Gemmell's 1912 English translation. The other English texts are
marked `status: draft` and the viewer labels them accordingly. Before public use, have a qualified
teacher review the drafts or obtain permission to display an accredited translation. See
[translation sources and licensing](docs/TRANSLATION_SOURCES.md) for details.

To add a language to a text, supply its `translations.<lang>` metadata and a `tr.<lang>` entry
for each segment. For a translation that must stay local, use `--tr-overlay` with a JSON file
or directory under the Git-ignored `data/local/` folder.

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
