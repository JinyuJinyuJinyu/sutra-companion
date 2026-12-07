#!/usr/bin/env bash
# Download the FGS test-set originals (official 佛光山梵唄讚頌團-如是我聞 YouTube uploads, AAC m4a)
# into data/audio/orig/fgs/. All rights reserved (℗ 如是我聞文化): local evaluation only, never commit,
# redistribute or ship them (data/audio/**/*.m4a is git-ignored).
#   conda run -n sutra pip install yt-dlp     # once
#   bash tools/testset_fgs/fetch_fgs.sh
set -euo pipefail
cd "$(dirname "$0")/../.."
mkdir -p data/audio/orig/fgs
YTDLP=${YTDLP:-"conda run -n sutra yt-dlp"}
while read -r name id; do
  [ -f "data/audio/orig/fgs/$name.m4a" ] && continue
  $YTDLP -q --no-playlist --js-runtimes node -f "140/bestaudio[ext=m4a]" --sleep-interval 2 \
    -o "data/audio/orig/fgs/$name.%(ext)s" "https://www.youtube.com/watch?v=$id"
  echo "ok $name"
done <<'EOF'
fgs-zwk_shurangama G_j8ShD7jgQ
fgs-zwk_amitabha 56ORxkfgi8U
fgs-zwk_repentance88 LDffkmSgUm8
fgs-zwk_universal_gate tukLNS8vUYU
fgs-zwk_samantabhadra yieC0zMVTQI
fgs-dabei_tsm KSnlKQmh3rs
fgs-heart_sutra 05afVkG-JmM
fgs-incense_praise uyFkFDBmi6U
fgs-fyql05_diamond sqY7lltXF-Q
fgs-talk_shurangama x_wMSEijDFA
fgs-talk_amitabha CEZckQrUOZU
EOF
