#!/bin/bash
# Redo only the end card (current kit logo) + loudness finalize from an episode's existing compose/main.mp4.
# usage: bash cta_only.sh <episode dir> <output mp4 name in out/>
set -e
cd "$1/compose"
PY=python3
EXT=$(python3 -c "import subprocess;print(round(float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','cta_voice.wav'],capture_output=True,text=True).stdout)+0.8,2))")
CTA_MUSIC=silence.wav CTA_VOICE=cta_voice.wav CTA_FPS=24 $PY $HOME/projects/talaljuk-fel/kit-v2/compose/add_comment_cta_logo.py main.mp4 main_cta_logo2.mp4 OLDAL "és ingyen megmutatom,|hogy nézne ki a te weboldalad" $EXT
python3 finalize.py main_cta_logo2.mp4 ../out/$2
python3 final_kontaktlap.py ../out/$2 ../out/${2%.mp4}-kontaktlap.jpg
echo "DONE $1 $2"
