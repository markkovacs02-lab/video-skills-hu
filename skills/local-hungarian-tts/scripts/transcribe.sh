#!/usr/bin/env bash
# Hungarian speech-to-text wrapper on top of the nexus-voice toolkit
# (scripts/voice/_vtools.py). Takes an audio file path, prints the Hungarian
# transcript to stdout. Language is fixed to hu.
#
# Usage:
#   scripts/transcribe.sh [options] <audio-file>
#
# Options:
#   --model <size>     whisper model to try first (large-v3, medium, small...)
#   --device <dev>     cuda | cpu            (default: cuda)
#   --compute <type>   int8_float16, int8, float16...
#                      (default: int8_float16 on cuda, int8 on cpu)
#
# Any container ffmpeg can read works: Telegram sends voice messages as
# .oga/opus and video_notes as .mp4, and _vtools.py normalizes whatever
# arrives to 16 kHz mono PCM with ffmpeg before the decoder sees it.
#
# Without --model the default cascade runs: cuda/large-v3/int8_float16, then
# cuda/medium/int8_float16 if that OOMs on the 6 GB card, then cpu/small/int8
# if CUDA is unavailable. Whichever one actually ran is logged to stderr as
# "[stt] <device>/<model>/<compute_type>", so stdout stays clean transcript.
set -euo pipefail

DEST="$HOME/.local/share/nexus-voice"
VENV_PY="$DEST/venv/bin/python"
VTOOLS="$DEST/_vtools.py"

AUDIO=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --model)   export NEXUS_STT_MODEL="${2:?--model needs a value}"; shift 2 ;;
    --device)  export NEXUS_STT_DEVICE="${2:?--device needs a value}"; shift 2 ;;
    --compute) export NEXUS_STT_COMPUTE="${2:?--compute needs a value}"; shift 2 ;;
    -h|--help) sed -n '2,25p' "$0"; exit 0 ;;
    -*)        echo "Unknown option: $1" >&2; exit 2 ;;
    *)         AUDIO="$1"; shift ;;
  esac
done

if [[ ! -x "$VENV_PY" || ! -f "$VTOOLS" ]]; then
  echo "Voice toolkit not installed -- run: bash $(cd "$(dirname "$0")" && pwd)/install-voice.sh" >&2
  exit 1
fi

[[ -n "$AUDIO" ]] || { echo "usage: transcribe.sh [--model M] [--device D] [--compute C] <audio-file>" >&2; exit 2; }
[[ -f "$AUDIO" ]] || { echo "No such file: $AUDIO" >&2; exit 1; }

# The second argument is a state_dir, only consulted when the first argument is
# a Telegram file_id (that path needs a bot token to download). For a local file
# it is unused, so the install dir serves fine as a placeholder.
exec "$VENV_PY" "$VTOOLS" transcribe "$(readlink -f "$AUDIO")" "$DEST"
