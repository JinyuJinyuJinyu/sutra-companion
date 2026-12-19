# Sutra Chanting Follower: Design

Goal: while a master chants a Chinese sutra, show listeners the current passage in their own
language. It does **not** machine-translate. It works out **where in a known text** the chanting
is, then shows the accredited translation stored for that passage.

```
 mic / file ──► ASR (zh) ──► phonetic tokens ──► Tracker (HMM over known text) ──► segment id
                                                       ▲                               │
                                        corpus (zh segments + translations)            ▼
                                                                         WebSocket ─► viewers (phones / screen)
```

## Why alignment works where translation fails
* The text is known in advance, so the ASR output does not need to be correct. It only has to sound
  roughly like the right place in the text.
* Matching uses **toneless pinyin syllables with fuzzy similarity**, so homophone errors (波惹 vs 般若),
  regional accents (zh/z, n/l, -n/-ng) and traditional/simplified script differences have little effect.
* Chanting moves forward through the text, so a left-to-right HMM prior makes the tracking robust even
  when ASR accuracy is poor.

## Components and contracts

### 1. Corpus (`corpus/*.json`): owned by st2
One JSON file per text. UTF-8. Keep the Chinese **as chanted in common liturgy (課誦本)**, which may differ from the Taishō text.

```jsonc
{
  "id": "heart_sutra",                      // snake_case, unique, = file name stem
  "title": {"zh": "般若波羅蜜多心經", "en": "Heart Sutra"},
  "aliases": ["心經", "般若心經"],
  "category": "sutra|mantra|verse|liturgy", // mantra = dhāraṇī (transliterated Sanskrit)
  "source": {"canon": "T0251", "translator_zh": "玄奘", "text_basis": "where the zh text came from"},
  "script": "traditional",                  // script of the zh field
  "translations": {                          // one entry per language present
    "en": {"translator": "...", "source": "book/URL", "license": "public-domain|CC-BY-...|permission|draft",
           "status": "accredited|draft"}      // draft = placeholder, must be replaced before real use
  },
  "readings": {"南無": "na mo"},             // optional chanting readings (toneless pinyin, space-separated,
                                             //   1 syllable per char) that override the dictionary for this text
  "segments": [
    {"id": "heart_sutra.001",
     "zh": "觀自在菩薩，行深般若波羅蜜多時，照見五蘊皆空，度一切苦厄。",   // one MEANING unit (what one translation sentence covers)
     "tr": {"en": "..."},
     "note": {"en": "optional gloss, e.g. for mantra lines"}}
  ]
}
```
Rules: the segment `zh` may contain punctuation and spaces, which are ignored for alignment. Every
CJK character counts as one chanted syllable. If a liturgy repeats a line (for example 3×), list it
3 times, or set `"repeat": 3` on the segment. `corpus/programs/*.json` lists ordered service programs
(`{"id":"morning_service","title":{...},"texts":["shurangama_mantra","great_compassion_mantra",...]}`).

A program can supply `variants` keyed by text ID for a particular chant book. Each entry can
override `zh` by segment ID, supply local `readings`, and `omit` optional segment IDs. For example,
`nianfo_service` uses 雨天曼陀羅華 and ends the Three Refuges at 一切無礙. Use `program_texts`
to resolve the texts before indexing. Other programs and the shared translations keep their original values.

### 2. ASR (`sutra_companion/asr/`): owned by st3
Interface (in `sutra_companion/asr/base.py`):
```python
@dataclass
class AsrEvent:
    text: str            # recognised hanzi (or pinyin syllables separated by spaces)
    t_start: float       # seconds from stream start
    t_end: float
    is_final: bool       # the tracker consumes only finals; partials are for display/latency only
    tokens: list[tuple[str, float]] | None = None   # optional per-char (char, time)

class AsrEngine(Protocol):
    def stream(self, audio: Iterator[np.ndarray]) -> Iterator[AsrEvent]: ...   # 16 kHz mono float32 chunks
```
Plus audio sources: `mic_source(device=None, block_s=0.1)` and `file_source(path, realtime=True)`, which yields 16 kHz mono float32.
Targets: latency from end of syllable to final event ≤ about 2 s, running on a laptop (CPU OK, GPU optional).

### 3. Tracker (`sutra_companion/tracker.py`, `phonetics.py`, `corpus.py`): owned by st1
`Tracker(corpus_index).feed(event: AsrEvent) -> Position | None`, where
`Position(text_id, segment_index, char_offset, confidence)`.

### 4. Server and UI (`sutra_companion/server.py`, `sutra_companion/web/`): st1
FastAPI + WebSocket. One listening laptop serves many viewers on the LAN. Each viewer picks a language.
There is a manual next/prev override for an operator.

## Environment
conda env `sutra` (python 3.11). Run with `conda run -n sutra ...` or `~/miniconda3/envs/sutra/bin/python`.
GPU: RTX 3060 12 GB (cuda:0 may be the GTX 1060, so check). `faster-whisper-large-v3` is cached in ~/.cache/huggingface.
