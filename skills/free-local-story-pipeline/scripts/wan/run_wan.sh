#!/bin/bash
# usage: run_wan.sh <shot_id> <panel.png>   -> queues wan_<shot>.json on the chosen still, waits, copies to clips/<shot>.mp4
cd $HOME/video-projects/story-series/ohboy
ID=$1; PNG=$2; cp "$PNG" $HOME/ComfyUI/input/ohboy_$ID.png
PID=$(curl -s -X POST http://127.0.0.1:8188/prompt -H "Content-Type: application/json" -d @wan_$ID.json | python3 -c "import json,sys;print(json.load(sys.stdin)['prompt_id'])")
echo "wan $ID queued $PID $(date +%H:%M)"
until curl -s http://127.0.0.1:8188/history/$PID | grep -q "\"$PID\""; do sleep 30; done
f=$(ls -t $HOME/ComfyUI/output/video/ohboy_${ID}*.mp4 2>/dev/null | head -1); [ -n "$f" ] && cp "$f" clips/$ID.mp4 && echo "WAN DONE $ID clips/$ID.mp4 $(date +%H:%M)" || echo "WAN NO OUTPUT $ID"
