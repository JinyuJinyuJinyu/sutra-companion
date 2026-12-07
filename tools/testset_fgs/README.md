Regenerate the FGS test set (clips + GT in data/audio/): `bash tools/testset_fgs/fetch_fgs.sh && PYTHONPATH=. conda run -n sutra python tools/testset_fgs/build_testset.py [--device cpu]`

- `fetch_fgs.sh`: downloads the 11 originals (official 佛光山梵唄讚頌團 YouTube uploads) into data/audio/orig/fgs/ (all rights reserved: local evaluation only, git-ignored).
- `ctc_long.py`: SenseVoiceSmall CTC log-probs in 30 s chunks (long files), plus a greedy transcript per 10 s for finding boundaries.
- `align_long.py`: forced alignment of a window holding several texts. Repeat counts and optional lines are chosen by the alignment (loop/skip arcs in the CTC graph). `peek` shows a greedy transcript of a stretch.
- `build_testset.py`: what is chanted where (WINDOWS), which clips to cut (CLIPS, OTHER), and writes data/audio/<stem>.wav + <stem>.gt.json. The QA report goes to data/asr_out/fgs_testset_qa.txt.
