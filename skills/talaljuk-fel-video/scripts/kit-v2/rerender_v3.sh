#!/bin/bash
# 2026-11-29 (Gazda TG 8822/8825, nexus 5242/5243/5264): full re-render of queue items 03-06 with the finger-fixed kit
# (thumb_on, relaxed v2, hands_on_thighs, Mixamo finger skip) + hand-free inserts + safe-zone compose (CAP_Y 1180,
# pop cap, CTA_SAFE). Old finals stay: out/epNN-final.mp4 (= v1, posted/queued), -v2 = hand-free-only (obsolete).
# New: out/epNN-final-v3.mp4 + -kontaktlap-v3.jpg. Each run.sh takes the shared Blender lock itself.
TF=$HOME/projects/talaljuk-fel
LOG=$TF/kit-v2/STATUS.txt
job() {   # job <ep-dir> <shots...>
  E=$1; shift; EP=$(echo $E | cut -d- -f1); cd $TF/$E || return
  echo "$(date +%H:%M) $EP v3 start ($*)" >> $LOG
  bash render_all.sh "$@" >> out/render_v3.log 2>&1
  [ -f out/$EP-final-v1.mp4 ] || cp out/$EP-final.mp4 out/$EP-final-v1.mp4
  [ -f out/$EP-final-kontaktlap-v1.jpg ] || cp out/$EP-final-kontaktlap.jpg out/$EP-final-kontaktlap-v1.jpg
  (cd compose && bash run_compose.sh > ../out/compose_v3.log 2>&1)
  mv out/$EP-final.mp4 out/$EP-final-v3.mp4; mv out/$EP-final-kontaktlap.jpg out/$EP-final-kontaktlap-v3.jpg
  cp out/$EP-final-v1.mp4 out/$EP-final.mp4; cp out/$EP-final-kontaktlap-v1.jpg out/$EP-final-kontaktlap.jpg
  echo "$(date +%H:%M) $EP v3 DONE out/$EP-final-v3.mp4 $(grep -E 'I:' out/compose_v3.log | tail -1)" >> $LOG
}
job ep15-instagram-valasz 1 2 3 4 5 6
job ep14-webshop-telefon 1 2 3 4 5 6
job ep07-sms-emlekezteto 1 2 3 4 5 6 7 8
job ep10-mobilbarat-weboldal 1 2 3 4 5 6 7 8
echo "$(date +%H:%M) V3 ALL_DONE" >> $LOG
echo V3_ALL_DONE
