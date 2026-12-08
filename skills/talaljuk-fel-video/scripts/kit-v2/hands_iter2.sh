#!/bin/bash
# finger-fix round 2 (TA review 11-29): ear, sofa thighs, hanging, palm-up note, walk, arms crossed, hips
SD=${1:-hands_it2}
TF=$HOME/projects/talaljuk-fel
q() { (cd $TF/$1 && bash run.sh $2 --cuts $3 --still $4 --handcam --sdir $SD 2>&1 | grep -E "Error|Trace|SHOT") ; }
q ep13-pizza-etlap 3 c 60        # ear + sofa thigh hand
q ep13-pizza-etlap 4 b 40        # standing hanging hands + courier
q ep15-instagram-valasz 5 a 40   # seated cafe, hand by the head
q ep07-sms-emlekezteto 3 a 40    # palm-up note, seated juli
q ep07-sms-emlekezteto 6 b 30    # walk (Mixamo)
q ep14-webshop-telefon 4 a 40    # hands on hips
q ep14-webshop-telefon 6 b 40    # host arms crossed
O=/tmp/claude-1001/-home-mark-nexus-ai-agents-tartalomgyar/453d0ed8-df91-4541-b9a3-ce7b7a8dd3b1/scratchpad/hands/$SD.jpg
python3 - "$SD" "$O" <<'X'
import sys, glob, os
from PIL import Image, ImageDraw
sd, out = sys.argv[1:3]
fs = sorted(glob.glob(os.path.expanduser("~") + f"/projects/talaljuk-fel/*/out/{sd}/*.png"))
c = 300; per = 5; rows = (len(fs) + per - 1) // per
sh = Image.new("RGB", (per * c, rows * (c + 22)), (30, 30, 30)); d = ImageDraw.Draw(sh)
for i, f in enumerate(fs):
    x, y = (i % per) * c, (i // per) * (c + 22)
    sh.paste(Image.open(f).convert("RGB").resize((c, c)), (x, y + 22))
    d.text((x + 4, y + 4), f.split("/")[4][:5] + " " + os.path.basename(f)[:-4], fill=(255, 220, 90))
sh.save(out, quality=85); print("ITER_DONE", out, len(fs))
X
