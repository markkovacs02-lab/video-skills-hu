#!/bin/bash
# terko v2 product (TK_har_v3, RC fixes): compose -> OLDAL end card (shared kit-v2, CTA_SAFE=1, no music) -> -14 LUFS -> contact sheet -> QA
set -e
cd $HOME/video-projects/sajatbrand-social/tip3d
export TMPDIR=$PWD/work
TIP=../tipreel; V=W4; NAME=tip3d-terko-v2
PY=python3
python3 src/compose_terko.py 2>&1 | grep -vE "^frame [0-9]"
SUB="és ingyen megmutatom,|hogy nézne ki a te weboldalad"
EXT=$(python3 -c "import subprocess;print(round(float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','tmp/${V}_cta.wav'],capture_output=True,text=True).stdout)+0.8,2))")
CTA_SAFE=1 CTA_MUSIC=$HOME/video-assets/silence.wav CTA_VOICE=tmp/${V}_cta.wav CTA_FPS=30 $PY $HOME/projects/talaljuk-fel/kit-v2/compose/add_comment_cta_logo.py tmp/${V}_main.mp4 tmp/${V}_ctaout.mp4 OLDAL "$SUB" $EXT
python3 $TIP/compose/finalize.py tmp/${V}_ctaout.mp4 out/$NAME.mp4
python3 $TIP/compose/final_kontaktlap.py out/$NAME.mp4 out/$NAME-kontaktlap.jpg
source $TIP/compose/env.sh
for i in $(seq 1 60); do u=$(nvidia-smi --query-gpu=memory.used --format=csv,noheader,nounits); [ "$u" -lt 1500 ] && break; sleep 10; done
TIP3D_REEL=terko $HOME/.local/share/nexus-voice/venv/bin/python $TIP/compose/qa.py $V $NAME
echo BUILD_DONE
