#!/usr/bin/env bash
# Scaffold a cartoon-ad project (once) and a new ad folder from the starter template.
# Usage: new_ad.sh <project_dir> <ad_name>
# Layout: <project>/{scripts,fonts,sfx,ads/<ad_name>/{scene.html,plan.json}}
set -euo pipefail
SK="$(cd "$(dirname "$0")/.." && pwd)"; P="${1:?project dir}"; N="${2:?ad name}"
mkdir -p "$P/ads"
[ -d "$P/scripts" ] || cp -r "$SK/scripts" "$P/scripts"
[ -d "$P/fonts" ] || cp -r "$SK/assets/fonts" "$P/fonts"
[ -d "$P/sfx" ] || python3 "$P/scripts/sfxgen.py" "$P/sfx"
[ -e "$P/ads/$N" ] && { echo "exists: $P/ads/$N"; exit 1; }
cp -r "$SK/templates/starter" "$P/ads/$N"
sed -i "s/\"starter_ad\"/\"$N\"/" "$P/ads/$N/plan.json"
echo 'window.TIMELINE={"fps":30,"duration":10,"mouth":[],"lines":[]};' > "$P/ads/$N/timeline.js"
command -v edge-tts >/dev/null || [ -x "$P/.ttsenv/bin/edge-tts" ] || { python3 -m venv "$P/.ttsenv" && "$P/.ttsenv/bin/pip" -q install edge-tts; }
echo "ready: $P/ads/$N  ->  python3 $P/scripts/plan.py $P/ads/$N/plan.json --tts && python3 $P/scripts/build.py $P/ads/$N/spec.json"
