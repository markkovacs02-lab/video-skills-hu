#!/bin/bash
# 2026-11-29 RC (rc0306) fixes for queue 03-06: re-render only the flagged shots, re-compose with the nearest-frame
# render.py (no ghosting). Output overwrites out/epNN-final-v3.mp4 (not yet delivered); v1 stays as epNN-final.mp4.
TF=$HOME/projects/talaljuk-fel
LOG=$TF/kit-v2/STATUS.txt
job() {   # job <ep-dir> <shots...>
  E=$1; shift; EP=$(echo $E | cut -d- -f1); cd $TF/$E || return
  echo "$(date +%H:%M) $EP v3b start ($*)" >> $LOG
  [ $# -gt 0 ] && bash render_all.sh "$@" >> out/render_v3b.log 2>&1
  (cd compose && bash run_compose.sh > ../out/compose_v3b.log 2>&1)
  mv out/$EP-final.mp4 out/$EP-final-v3.mp4; mv out/$EP-final-kontaktlap.jpg out/$EP-final-kontaktlap-v3.jpg
  cp out/$EP-final-v1.mp4 out/$EP-final.mp4; cp out/$EP-final-kontaktlap-v1.jpg out/$EP-final-kontaktlap.jpg
  echo "$(date +%H:%M) $EP v3b DONE $(grep -E 'I:' out/compose_v3b.log | tail -1)" >> $LOG
}
job ep15-instagram-valasz 5
job ep14-webshop-telefon 2 5
job ep10-mobilbarat-weboldal 6
job ep07-sms-emlekezteto 1 3 5 6 8
echo "$(date +%H:%M) V3B ALL_DONE" >> $LOG
echo V3B_ALL_DONE
