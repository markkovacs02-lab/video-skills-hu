#!/bin/bash
# quick finger-fix iteration: ep15 1a (phone in front + knee hand), 5a (hand by the head, hand on table), ep13 3a (phone at ear)
SD=${1:-hands_iter}
TF=$HOME/projects/talaljuk-fel
(cd $TF/ep15-instagram-valasz && bash run.sh 1 --cuts a --still 40 --handcam --sdir $SD 2>&1 | grep -E "Error|Trace|SHOT")
(cd $TF/ep15-instagram-valasz && bash run.sh 5 --cuts a --still 40 --handcam --sdir $SD 2>&1 | grep -E "Error|Trace|SHOT")
(cd $TF/ep13-pizza-etlap && bash run.sh 3 --cuts a --still 60 --handcam --sdir $SD 2>&1 | grep -E "Error|Trace|SHOT")
O=/tmp/claude-1001/-home-mark-nexus-ai-agents-tartalomgyar/453d0ed8-df91-4541-b9a3-ce7b7a8dd3b1/scratchpad/hands/$SD.jpg
A=$TF/ep15-instagram-valasz/out/$SD; B=$TF/ep13-pizza-etlap/out/$SD
ffmpeg -loglevel error -y -i $A/s01a_040_you_L.png -i $A/s01a_040_you_R.png -i $A/s05a_040_friend_L.png -i $A/s05a_040_friend_R.png \
  -i $A/s05a_040_you_L.png -i $A/s05a_040_you_R.png -i $B/s03a_060_you_L.png -i $B/s03a_060_you_R.png \
  -filter_complex "[0][1][2][3]hstack=4[a];[4][5][6][7]hstack=4[b];[a][b]vstack" $O
echo ITER_DONE $O
