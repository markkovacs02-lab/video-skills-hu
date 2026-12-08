#!/bin/bash
# Robust Flux batch: renders only the missing panels of a spec, restarts ComfyUI if the RAM guard stopped it,
# retries up to 4 times, never claims success while panels are missing. Usage: flux_set.sh spec.json [ramlog]
SPEC=$1; RAMLOG=${2:-/dev/null}; S=$HOME/video-projects/story-series; C=$HOME/.claude/skills/free-local-story-pipeline/scripts/comfy_ctl.sh
mkdir -p "$(python3 -c "import json;print(json.load(open('$SPEC'))['outdir'])")"
for attempt in 1 2 3 4; do
  mapfile -t MISSING < <(python3 $S/flux_missing.py "$SPEC")
  if [ ${#MISSING[@]} -eq 0 ]; then echo "set complete: $SPEC $(date +%m-%d' '%H:%M)"; exit 0; fi
  echo "attempt $attempt: ${#MISSING[@]} missing in $SPEC $(date +%H:%M)"
  if ! curl -sf -m 5 http://127.0.0.1:8188/system_stats >/dev/null; then
    $C start; for i in $(seq 1 60); do curl -sf -m 5 http://127.0.0.1:8188/system_stats >/dev/null && break; sleep 5; done
  fi
  pgrep -f "comfy_ctl.sh ram-watch" >/dev/null || ($C ram-watch 3000 >> "$RAMLOG" 2>&1 &)
  (cd $S && python3 flux_panels.py "$SPEC" "${MISSING[@]}") || { echo "flux_panels exited with error (RAM guard?) $(date +%H:%M)"; sleep 120; }
done
mapfile -t MISSING < <(python3 $S/flux_missing.py "$SPEC")
[ ${#MISSING[@]} -eq 0 ] && { echo "set complete: $SPEC $(date +%m-%d' '%H:%M)"; exit 0; }
echo "SET FAILED: ${#MISSING[@]} still missing in $SPEC: ${MISSING[*]}"; exit 1
