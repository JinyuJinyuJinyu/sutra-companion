#!/usr/bin/env bash
# Download the ASR models into $SUTRA_ASR_MODELS (default ~/.cache/sutra-companion/models).
#   bash tools/asr_fetch_models.sh            # default engine only (SenseVoice int8 + silero VAD), ~165 MB
#   bash tools/asr_fetch_models.sh all        # also the streaming paraformer/zipformer models (~1.4 GB)
# faster-whisper models download themselves from Hugging Face on first use; FunASR models from ModelScope;
# transformers models (qwen3-asr-*, fun-asr-nano) and FireRedASR2-AED from Hugging Face; dolphin-small via
# ModelScope into ~/.cache/dolphin. FireRed also needs its code: see sutra_companion/asr/firered_engine.py.
set -euo pipefail
M="${SUTRA_ASR_MODELS:-$HOME/.cache/sutra-companion/models}"
B=https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models
mkdir -p "$M" && cd "$M"
get() { [ -d "$1" ] || { echo "fetching $1"; curl -fSL "$B/$1.tar.bz2" | tar xj; }; }
[ -f silero_vad_v5.onnx ] || curl -fSL -o silero_vad_v5.onnx "$B/silero_vad_v5.onnx"
get sherpa-onnx-sense-voice-zh-en-ja-ko-yue-int8-2024-07-17   # NOT the 2025-09-09 one (Cantonese fine-tune)
if [ "${1:-}" = all ]; then
  get sherpa-onnx-streaming-paraformer-bilingual-zh-en
  get sherpa-onnx-streaming-zipformer-zh-int8-2025-06-30
  get sherpa-onnx-streaming-zipformer-multi-zh-hans-int8-2023-12-13
  get sherpa-onnx-zipformer-ctc-small-zh-int8-2025-07-16        # zipformer-ctc-small (size ladder, 60 MB)
  T=https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models
  [ -d kokoro-int8-multi-lang-v1_1 ] || curl -fSL "$T/kokoro-int8-multi-lang-v1_1.tar.bz2" | tar xj  # test-audio TTS only
fi
ls "$M"
