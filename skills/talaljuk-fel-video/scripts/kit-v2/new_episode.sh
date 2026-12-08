#!/bin/bash
# Scaffold an episode folder from ep06 (compose pipeline, run scripts) + Harrison TTS of script.md lines (Higgsfield credits!)
# usage: bash new_episode.sh <ep-folder-name>    e.g. ep08-facebook-hirdetes
set -e
B=$HOME/projects/talaljuk-fel; S=$B/ep06-google-ertekelesek; E=$1; D=$B/$E; N=${E%%-*}
mkdir -p $D/{src,el,compose,shots,frames,out,assets_ep}
cp $S/compose/{render.py,mix.py,qa.py,asr.py,build_voice.py,finalize.py,final_kontaktlap.py,env.sh,silence.wav,run_compose.sh} $D/compose/
cp -r $S/compose/sfx $D/compose/; cp $S/el_tts.py $S/stills.sh $S/render_all.sh $D/; cp $S/src/encode.py $D/src/
ln -sfn $B/ep01-weboldal/assets $D/assets
sed "s/ep06.py/$N.py/" $S/run.sh > $D/run.sh
cd $D
python3 - > /tmp/claude-1001/args_$N.txt <<'X'
import re
t=open("script.md").read()
for m in re.finditer(r"^(s\d|cta): (.+)$", t, re.M):
    k=m.group(1); print(f"{k}a={m.group(2)}" if k!="cta" else f"cta={m.group(2)}")
X
[ -n "$NO_TTS" ] && { echo "$(date +%H:%M) scaffold (no TTS)" >> STATUS.txt; exit 0; }
B0=$(higgsfield account status | grep -oE "[0-9.]+ credits" | cut -d' ' -f1)
mapfile -t A < /tmp/claude-1001/args_$N.txt
python3 el_tts.py 573e5163-59b3-4926-aab1-951ef2985f81 har "${A[@]}"
B1=$(higgsfield account status | grep -oE "[0-9.]+ credits" | cut -d' ' -f1)
echo "$(date +%H:%M) $N TTS: $B0 -> $B1" | tee -a $B/kit-v2/STATUS.txt
echo "$(date +%H:%M) scaffold + TTS ($B0 -> $B1 cr)" >> STATUS.txt
