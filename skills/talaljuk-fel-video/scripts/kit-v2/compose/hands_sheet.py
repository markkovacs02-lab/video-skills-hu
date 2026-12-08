"""Before/after hand close-up sheet: python3 hands_sheet.py <ep_root> <out.jpg> [cell]
Pairs <ep>/out/hands_before/X.png with <ep>/out/hands_after/X.png; 3 pairs per row, label = cut + rig + side."""
import os, sys
from PIL import Image, ImageDraw, ImageFont

ep, out = sys.argv[1], sys.argv[2]
cell = int(sys.argv[3]) if len(sys.argv) > 3 else 300
B, A = os.path.join(ep, "out", "hands_before"), os.path.join(ep, "out", "hands_after")
names = sorted(n for n in os.listdir(B) if n.endswith(".png") and os.path.exists(os.path.join(A, n)))
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
per = 3; lab = 26
rows = (len(names) + per - 1) // per
W = per * (2 * cell + 16); H = rows * (cell + lab + 8) + 40
sheet = Image.new("RGB", (W, H), (30, 30, 30)); d = ImageDraw.Draw(sheet)
d.text((10, 8), f"{os.path.basename(ep)}  |  bal: ELŐTTE   jobb: UTÁNA", fill=(255, 255, 255), font=font)
for i, n in enumerate(names):
    x = (i % per) * (2 * cell + 16); y = 40 + (i // per) * (cell + lab + 8)
    d.text((x + 4, y), n[:-4], fill=(255, 220, 90), font=font)
    for j, src in enumerate((B, A)):
        im = Image.open(os.path.join(src, n)).convert("RGB").resize((cell, cell))
        sheet.paste(im, (x + j * (cell + 4), y + lab))
sheet.save(out, quality=85)
print(out, len(names), "pairs")
