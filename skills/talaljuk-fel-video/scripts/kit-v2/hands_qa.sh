#!/bin/bash
# Hand close-up QA stills (Gazda TG 8822): bash hands_qa.sh <sdir> -> <ep>/out/<sdir>/sNNx_FFF_<rig>_<side>.png
# One Blender run per shot; each run.sh takes the shared Blender lock itself.
SD=${1:-hands_before}
TF=$HOME/projects/talaljuk-fel
q() { (cd $TF/$1 && bash run.sh $2 --cuts $3 --still $4 --handcam --sdir $SD 2>&1 | grep -E "Error|Trace|SHOT") ; }
q ep13-pizza-etlap 3 a 60
q ep15-instagram-valasz 1 a 40
q ep15-instagram-valasz 5 a 40
q ep14-webshop-telefon 3 a 40
q ep07-sms-emlekezteto 2 a 40
q ep07-sms-emlekezteto 5 a 40
q ep07-sms-emlekezteto 6 c 40
q ep07-sms-emlekezteto 8 c 40
q ep10-mobilbarat-weboldal 4 a 40
echo HANDS_QA_DONE $SD
