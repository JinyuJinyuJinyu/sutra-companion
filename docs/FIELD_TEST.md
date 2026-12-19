# Field test: following a live service

A checklist for running the app at a real service: a laptop listens to the chanting, phones on the
same network show the current passage. It assumes the repository is set up as in the README (conda
env `sutra`, models downloaded). The example is the Great Compassion Repentance (大悲懺), program
`great_compassion_repentance_service`. For another service, swap in its program id (`corpus/programs/`).

## 1. Before the day

- **Rehearse at home** with the same laptop and the same commands as in section 3. Play a recording of
  the service, or chant a few passages yourself.
- **Ask permission first.** Ask the temple's guest office or the service's organizer before recording
  anything, and say what the recording is for. Audio stays on the laptop: sessions are saved under
  `data/live/`, which git ignores. It is not uploaded or shared. If recording is not allowed, use the
  no-recording command (section 3c).
- **Translations shown to viewers:** the corpus English (an unreviewed AI draft) is the default. A
  translation the temple owns may be shown only with its permission. If you have it, load it as a
  local overlay (section 3d); otherwise don't.
- **Charge everything:** the laptop, the phones and a power bank. Turn off sleep and screen lock on the
  laptop (Settings › Power) and close heavy programs.
- **Network:** the laptop and the phones must be on the same network. Check that the temple Wi-Fi allows
  phones to reach each other; many guest networks block this. If it doesn't, use a phone hotspot that the
  laptop and the viewing phones join.
- **Hardware:** the default runs on the laptop CPU, so no external GPU is needed. Low-power mode (one ASR
  thread) switches on by itself on machines with 2 CPUs or fewer; `--low-power on` forces it.

## 2. Placing the laptop and microphone

- Sit among or just behind the congregation, where the chanting is loud and clear. The laptop's
  built-in microphone is enough. A USB microphone pointing at the assembly is better.
- Stay about 2 m or more from the bell, the wooden fish and the large bowl bell (磬). Close percussion
  clips the input.
- Don't sit right under a loudspeaker or beside a fan, an air conditioner or a door.
- If the temple uses a PA, the speaker carrying the leader's voice is a good target. The tracker follows
  the leader as well as the congregation.
- Keep the laptop still, lid open, and on mains power if possible.

## 3. Commands

Run these from the repository folder:

```bash
conda activate sutra
export PYTHONPATH=.
```

### 3a. Microphone check (on site, before the service)

```bash
python tools/mic_test.py devices                 # list microphones, if not using the default
python tools/mic_test.py check                   # 10 s: stay quiet a moment, then chant or speak
python tools/mic_test.py check --set-volume 0.6  # adjust the input volume if it says too quiet or clipping
```

If possible, run the check while people are already chanting, so you see real levels. Add
`--device <name>` to use a USB microphone.

### 3b. Live, recorded (default)

```bash
python tools/mic_test.py live --program great_compassion_repentance_service --label gcr-sat
```

- The command prints three addresses:
  - **Viewers:** `http://<laptop-ip>:8000/`, also shown as a QR code. Phones open it and pick a
    language.
  - **Operator:** `http://<laptop-ip>:8000/operator?key=…`. Keep this on the laptop or a phone you
    hold.
  - **Debug:** opens in the laptop browser. It shows the mic level, what the ASR hears, the tracker's
    estimate and what viewers see.
- **Notes:** on the debug page, press `m`, type a note and press Enter. Notes are saved with timestamps
  and make the after-test analysis much easier. Mark at least:
  - the start of each section (e.g. `start mantra 1`, `start mantra 2`);
  - the dedication being read;
  - the talk;
  - anything that looks wrong (e.g. `screen stuck on X`, `leader skipped Y`).
- **Operator page:**
  - **Next / Prev** (or → / space and ←) move by whole passages. A repeated line counts as one step.
  - **Clicking a passage** jumps straight to it.
  - Either action re-anchors the tracker, which keeps following from there.
  - **Auto-follow** off = manual mode: the screen moves only when you press keys.
  - The text menu lists each copy of a repeated text (the mantra appears once per listed repetition).
    Any copy works: a jump goes to the nearest one.
- **Ctrl-C** ends the session and saves it in `data/live/<date-time>-gcr-sat/`.

### 3c. Live without recording

```bash
python -m sutra_companion.server --mic --program great_compassion_repentance_service --open
```

This gives the same pages, with no audio or log saved. Notes typed on the debug page are not kept either.

### 3d. Optional: a local translation overlay

A translation that may not be distributed can be kept in the git-ignored folder `data/local/`. Load it
with `--tr-overlay`:

```bash
python tools/mic_test.py live --program great_compassion_repentance_service --label gcr-sat \
    --tr-overlay data/local/<overlay>.json
```

The overlay adds an extra language to the viewers' menu (e.g. `en-fgs`), and the page footer names its
source. The default stays the corpus English. Use it only with the owner's permission.

## 4. What to expect

From dry runs with simulated ASR and synthetic speech, not yet confirmed at a real service:

- **Repetitions:** the mantra may be chanted any number of times, and a repeated block may be chanted
  fewer or more times than the program lists. The screen should follow either way and move on when the
  next section starts.
- **The mantra's title:** it may be skipped (it usually is, within the repentance).
- **Spoken parts:** during the dedication read aloud (宣讀文疏) and the talk (開示), the screen mostly
  goes dim (not following). It may show the next line a few seconds early, or stay on the last line
  while dimmed.
  - When the speaker quotes the liturgy (the mantra's name, 南無千手千眼觀世音菩薩, …), that passage can
    come up for a while.
  - To keep the screen still during a long talk, switch Auto-follow off on the operator page, then back
    on when chanting resumes.
  - Note when you do this.
- **Short delay:** expect a few seconds' lag behind the chanting. It is longest at section changes and
  in fast mantras.
- **Weak spots:**
  - slow, melismatic sung praises (讚), where one syllable lasts several seconds;
  - the very first lock-on;
  - noisy moments (bells, people moving).
  Use the operator page to put the screen right; the tracker then continues from there.

## 5. After the test

```bash
python tools/mic_test.py sessions                # list sessions
python tools/mic_test.py timeline                # what viewers saw, with notes (latest session)
python tools/mic_test.py timeline --asr          # ... and every ASR result
python tools/mic_test.py compare                 # re-run the audio through the other tracker, side by side
```

**Accuracy scores** need a ground truth. For a whole service, annotate it on the ground-truth page:

```bash
python tools/gt_annotate.py prep <SESSION>       # once, ~10 min on the CPU for 2.5 h: transcript, draft
python tools/gt_annotate.py serve <SESSION> --open
python tools/gt_annotate.py status <SESSION>     # progress
python tools/gt_annotate.py score <SESSION> --sections               # replay of the live ASR stream
python tools/gt_annotate.py score <SESSION> --source live            # what viewers really saw
python tools/gt_annotate.py score <SESSION> --program great_compassion_repentance_service
```

The page cuts the recording into sections: a corpus text (with the lines chanted, and optionally when
each line starts), unscripted chanting (with a name and, if you like, what is chanted), speech,
instruments or silence. `prep` drafts them from the transcript; press `?` on the page for the keys.
Everything is saved in `data/live/<SESSION>/annot.json`.

For one text in a short span, the older route still works: align that text alone.

```bash
python tools/mic_test.py align <SESSION> great_compassion_mantra --start 1520 --end 1650
python tools/mic_test.py compare <SESSION>       # now also prints accuracy for that span
```

`align` writes `gt.json` for one text and one span, and a new run replaces it. Check a few segment times
by ear before trusting the scores. Forced alignment runs on the CPU unless `SUTRA_ASR_GPU` names a GPU
by its UUID.

**Keep the material private:**
- back up `data/live/<session>/` to an external drive;
- don't commit it or share it outside the project without the temple's agreement;
- delete it if the temple asks.

**Write down for the next round:**
- which sections the screen got wrong;
- how many times the mantra and the repeated blocks were actually chanted;
- whether lines were skipped, added or worded differently from the program;
- how long the spoken parts were.
