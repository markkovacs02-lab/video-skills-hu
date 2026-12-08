#!/bin/bash
# ComfyUI lifecycle helper (rule from nexus 2026-09-30, msg 1643): start only for generation, stop after the queue is idle.
# usage: comfy_ctl.sh start | stop | status | idle-watch [minutes=15]
CD=$HOME/ComfyUI; API=http://127.0.0.1:8188; LOG=$CD/server_test.log
case "$1" in
 start)
  if curl -s $API/queue >/dev/null 2>&1; then echo "already running"; exit 0; fi
  cd $CD && nohup venv/bin/python main.py --listen 127.0.0.1 --port 8188 --lowvram > $LOG 2>&1 &
  for i in $(seq 1 60); do sleep 2; curl -s $API/queue >/dev/null 2>&1 && { echo "started"; exit 0; }; done; echo "start timeout"; exit 1;;
 stop)
  pkill -f "[m]ain.py --listen 127.0.0.1 --port 8188"; sleep 2; pgrep -f "[m]ain.py --listen 127.0.0.1 --port 8188" >/dev/null && pkill -9 -f "[m]ain.py --listen 127.0.0.1 --port 8188"; echo "stopped";;
 status)
  curl -s $API/queue | python3 -c "import json,sys;d=json.load(sys.stdin);print('running',len(d['queue_running']),'pending',len(d['queue_pending']))" 2>/dev/null || echo "not running";;
 idle-watch)
  M=${2:-15}; idle=0
  while true; do
    q=$(curl -s $API/queue 2>/dev/null) || { echo "server gone"; exit 0; }
    busy=$(echo "$q" | python3 -c "import json,sys;d=json.load(sys.stdin);print(len(d['queue_running'])+len(d['queue_pending']))" 2>/dev/null || echo 1)
    if [ "$busy" = "0" ]; then idle=$((idle+1)); else idle=0; fi
    if [ $idle -ge $M ]; then echo "idle ${M} min -> stopping ComfyUI $(date +%H:%M)"; "$0" stop; exit 0; fi
    sleep 60
  done;;
 ram-watch)
  MIN=${2:-3000}   # MB of MemAvailable below which ComfyUI is stopped to protect the host (nexus rule 2026-10-03)
  while curl -s $API/queue >/dev/null 2>&1; do
    avail=$(awk '/MemAvailable/{print int($2/1024)}' /proc/meminfo)
    if [ "$avail" -lt "$MIN" ]; then echo "RAM low: ${avail} MB available < ${MIN} -> stopping ComfyUI $(date +%H:%M)"; "$0" stop; exit 2; fi
    sleep 30
  done; echo "server gone, ram-watch exit"; exit 0;;
 *) echo "usage: $0 start|stop|status|idle-watch [min]|ram-watch [minMB]"; exit 1;;
esac
