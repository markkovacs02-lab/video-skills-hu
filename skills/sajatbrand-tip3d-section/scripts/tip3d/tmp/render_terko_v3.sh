#!/bin/bash
# terko v2 product (TK_har_v3 take, RC fixes): main frames (hard cuts, no dissolve frames) + scene-motion pass; shared lock, one Blender at a time
cd $HOME/video-projects/sajatbrand-social/tip3d
export TMPDIR=$PWD/work
BL=${BLENDER:-blender}
free -g | sed -n 2p
flock $HOME/projects/blender.lock $BL -b --factory-startup -P src/scene_terko.py -- --range 0 1425 2>&1 | grep -E "Error|Traceback|DONE"
flock $HOME/projects/blender.lock $BL -b --factory-startup -P src/scene_terko.py -- --motion 1 2>&1 | grep -E "Error|Traceback|DONE"
echo RENDER_ALL_DONE
