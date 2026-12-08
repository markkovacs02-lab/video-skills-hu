#!/bin/bash
# build.sh K|R|B NAME : render main -> OLDAL end card (CTA_SAFE, CTA voice = TC "Írd kommentbe: OLDAL.", no music) -> -14 LUFS -> out/NAME.mp4 + contact sheet
set -e; cd "$(dirname "$0")"; V=$1; NAME=$2; mkdir -p out tmp work
export TMPDIR="$PWD/work"  # keep temp files on disk, /tmp is RAM-backed tmpfs
PY=python3
python3 render.py $V
SUB="és ingyen megmutatom,|hogy nézne ki a te weboldalad"
EXT=$(python3 -c "import subprocess;print(round(float(subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0','tmp/${V}_cta.wav'],capture_output=True,text=True).stdout)+0.8,2))")
CTA_SAFE=1 CTA_MUSIC=$HOME/video-assets/silence.wav CTA_VOICE=tmp/${V}_cta.wav CTA_FPS=30 $PY $HOME/projects/talaljuk-fel/kit-v2/compose/add_comment_cta_logo.py tmp/${V}_main.mp4 tmp/${V}_ctaout.mp4 OLDAL "$SUB" $EXT
python3 compose/finalize.py tmp/${V}_ctaout.mp4 out/$NAME.mp4
python3 compose/final_kontaktlap.py out/$NAME.mp4 out/$NAME-kontaktlap.jpg
ffmpeg -hide_banner -nostdin -i out/$NAME.mp4 -af ebur128=framelog=quiet -f null - 2>&1 | grep -E "^\s+I:" | tail -1
echo BUILD_DONE $NAME
