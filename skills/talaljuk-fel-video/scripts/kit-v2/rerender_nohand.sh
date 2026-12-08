#!/bin/bash
# 2026-11-29 (Gazda TG 8816, nexus 5238): re-render every phone insert hand-free (beats.over_shoulder default) in
# ep15/ep14/ep10/ep07, splice into the shots, re-compose. Old finals kept as -v1, new ones -> out/epNN-final-v2.mp4.
# Start (holds the shared Blender lock for the whole job):
#   nohup flock $HOME/projects/blender.lock bash rerender_nohand.sh >> out/rerender_nohand.log 2>&1 &
export KIT_LOCK_HELD=1
TF=$HOME/projects/talaljuk-fel
LOG=$TF/kit-v2/STATUS.txt
job() {   # job <ep-dir> "<shot>:<cuts> ..."
  E=$1; shift; EP=$(echo $E | cut -d- -f1); cd $TF/$E || return
  echo "$(date +%H:%M) $EP start" >> $LOG
  SH=""
  for sc in $@; do
    s=${sc%%:*}; c=${sc#*:}
    bash run.sh $s --cuts $c 2>&1 | grep -E "Trace|Error|CUT|DONE"
    SH="$SH $s"
  done
  python3 $TF/kit-v2/compose/splice_cuts.py $TF/$E $SH || { echo "$(date +%H:%M) $EP SPLICE FAILED" >> $LOG; return; }
  [ -f out/$EP-final-v1.mp4 ] || cp out/$EP-final.mp4 out/$EP-final-v1.mp4
  [ -f out/$EP-final-kontaktlap-v1.jpg ] || cp out/$EP-final-kontaktlap.jpg out/$EP-final-kontaktlap-v1.jpg
  (cd compose && bash run_compose.sh) 2>&1 | tail -4
  mv out/$EP-final.mp4 out/$EP-final-v2.mp4; mv out/$EP-final-kontaktlap.jpg out/$EP-final-kontaktlap-v2.jpg
  cp out/$EP-final-v1.mp4 out/$EP-final.mp4; cp out/$EP-final-kontaktlap-v1.jpg out/$EP-final-kontaktlap.jpg
  echo "$(date +%H:%M) $EP DONE out/$EP-final-v2.mp4" >> $LOG
}
job ep15-instagram-valasz 1:b 2:a 3:a 4:a
job ep14-webshop-telefon 1:b 2:a 5:a
job ep07-sms-emlekezteto 1:b 6:d 7:a
job ep10-mobilbarat-weboldal 1:b 2:a 3:a 4:b 6:d 7:a 8:b
echo "$(date +%H:%M) NOHAND ALL_DONE" >> $LOG
echo NOHAND_ALL_DONE
