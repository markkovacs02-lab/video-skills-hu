#!/bin/bash
# usage: bash run.sh <script.py> [-- extra args]   (headless Blender 4.2 + MPFB2, one Blender at a time)
BL=${BLENDER:-blender}
export BLENDER_USER_RESOURCES=$HOME/projects/talaljuk-fel/blender-proba/assets/blender-user
SCRIPT=$1; shift
# shared exclusive lock with other agents (coordinator 2026-11-11): never two Blenders at once.
# KIT_LOCK_HELD=1: the caller already holds $HOME/projects/blender.lock for a whole episode (flock ... render_all.sh)
if [ -n "$KIT_LOCK_HELD" ]; then exec $BL -b --factory-startup -P "$SCRIPT" -- "$@"; fi
exec flock $HOME/projects/blender.lock $BL -b --factory-startup -P "$SCRIPT" -- "$@"
