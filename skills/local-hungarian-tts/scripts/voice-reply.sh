#!/bin/bash
# Speak a reply to Gazda as a Telegram voice message (local XTTS-v2 Hungarian by default; VOICE_ENGINE=f5 for F5-TTS).
# Usage: voice-reply.sh "<text>" [reply_to_message_id] [chat_id]
# Exit 0 + "OK message_id=N" on success; non-zero on failure (caller then falls
# back to a normal text reply via the reply tool). See docs/voice-output.md.
set -uo pipefail
TEXT="${1:?text}"; REPLY="${2:-}"; CHAT="${3:-${TG_CHAT_ID:?set TG_CHAT_ID}}"
VT="$HOME/voice-tts"; OUT="$(mktemp --suffix=.wav)"; trap 'rm -f "$OUT"' EXIT
# Make the text speakable: drop URLs, markdown, emoji; spell out common symbols.
CLEAN="$(printf '%s' "$TEXT" | python3 -c '
import sys,re
t=sys.stdin.read()
t=re.sub(r"https?://\S+","(a link a szöveges üzenetben)",t)
t=re.sub(r"[*_`#>\[\]|~]","",t)
t=re.sub(r"[\U0001F000-\U0001FAFF☀-➿️]","",t)
t=t.replace("%"," százalék").replace("&"," és ").replace("+"," plusz ")
t=re.sub(r"\s*\n+\s*",". ",t); t=re.sub(r"\.\s*\.",".",t); t=re.sub(r"\s+"," ",t).strip()
print(t[:900])')"
REF="$VT/models/f5hu/samples/ref_01.wav"
ENGINE="${VOICE_ENGINE:-xtts}"   # xtts (default since 2026-09-23: F5 "szétcsúszik") | f5
if [ "$ENGINE" = "f5" ]; then
  REF_TEXT="És a barakkok. Nedves, pállott levegőjű, légyrajoktól hemzsegő deszkaépületek, rohadt, férges gyékényekkel."
  "$VT/f5/bin/python" "$VT/f5_say.py" "$CLEAN" "$OUT" "$REF" "$REF_TEXT" >/dev/null 2>"$OUT.log" || { tail -3 "$OUT.log" >&2; exit 2; }
else
  LD_LIBRARY_PATH="$(ls -d "$VT"/xtts/lib/python3*/site-packages/nvidia/*/lib | tr '\n' ':')" \
    "$VT/xtts/bin/python" "$VT/xtts_say.py" "$CLEAN" "$OUT" "$REF" >/dev/null 2>"$OUT.log" || { tail -3 "$OUT.log" >&2; exit 2; }
fi
"$VT/xtts/bin/python" -c "
import sys, soundfile as sf, numpy as np
d,_=sf.read(sys.argv[1]); r=float(np.sqrt((d**2).mean()))
sys.exit(0 if 0.01<r<0.6 else 1)" "$OUT" || { echo "bad audio (silent/saturated)" >&2; exit 3; }
"$(dirname "$0")"/tg-send-voice.sh "$CHAT" "$OUT" "$REPLY"; rm -f "$OUT.log"
