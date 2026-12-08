#!/bin/bash
# Hand close-ups of every character cut (Gazda TG 8822/8825 finger QA).
#   bash hands_qa_all.sh before|after <frame> <ep-dir>...
# before = episode script run against kit-v2/src_before (pre-fix pose/props/acts), after = current kit-v2/src.
# Out: <ep>/out/hands_<mode>/sNNx_FFF_<rig>_<L|R>.png ; each Blender run takes the shared lock itself (kit run.sh).
MODE=$1; FR=$2; shift 2
TF=$HOME/projects/talaljuk-fel
for E in "$@"; do
  cd $TF/$E || continue
  S=$(ls src/ep[0-9]*.py | grep -v _kb | head -1)
  if [ "$MODE" = before ]; then
    sed "s#kit-v2/src\"#kit-v2/src_before\"#" $S > ${S%.py}_kb.py; S=${S%.py}_kb.py
  fi
  N=$(python3 -c "import re,sys; t=open(sys.argv[1]).read(); print(max(int(x) for x in re.findall(r'(\d+): \[\(', t)))" $S)
  for sh in $(seq 1 $N); do
    bash $TF/kit-v2/run.sh $S --shot $sh --still $FR --handcam --sdir hands_$MODE 2>&1 | grep -E "Error|SHOT" | cut -c1-120
  done
  [ "$MODE" = before ] && python3 -c "import os,sys; os.remove(sys.argv[1])" $S
  echo "$E $MODE done"
done
echo HANDS_ALL_DONE $MODE
