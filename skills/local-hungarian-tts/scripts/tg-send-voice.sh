#!/bin/bash
# Send an audio file to Telegram as a real voice message (sendVoice), bypassing
# the plugin (which only supports photo/document). Nexus-side only; the plugin
# is never modified.
# Usage: tg-send-voice.sh <chat_id> <audio-file> [reply_to_message_id] [caption]
set -euo pipefail
CHAT="${1:?chat_id}"; IN="${2:?audio file}"; REPLY="${3:-}"; CAPTION="${4:-}"
ENV="${TG_ENV:-$HOME/.claude/channels/telegram/.env}"
TOKEN="$(grep -E '^TELEGRAM_BOT_TOKEN=' "$ENV" | head -1 | cut -d= -f2- | tr -d '\"'"'"' ')"
[ -n "$TOKEN" ] || { echo "no TELEGRAM_BOT_TOKEN in $ENV" >&2; exit 1; }
OGG="$(mktemp --suffix=.ogg)"; trap 'rm -f "$OGG"' EXIT
ffmpeg -loglevel error -y -i "$IN" -ac 1 -ar 48000 -c:a libopus -b:a 48k -application voip "$OGG"
ARGS=(-s -F "chat_id=$CHAT" -F "voice=@$OGG;type=audio/ogg")
[ -n "$REPLY" ] && ARGS+=(-F "reply_to_message_id=$REPLY")
[ -n "$CAPTION" ] && ARGS+=(-F "caption=$CAPTION")
RESP="$(curl "${ARGS[@]}" "https://api.telegram.org/bot$TOKEN/sendVoice")"
echo "$RESP" | python3 -c "import json,sys; d=json.load(sys.stdin); print('OK message_id=%s' % d['result']['message_id'] if d.get('ok') else 'FAIL %s' % d.get('description'))"
