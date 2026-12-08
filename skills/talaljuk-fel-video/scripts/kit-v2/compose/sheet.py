"""Tile still PNGs into a labelled contact sheet: python3 sheet.py <dir> <out.jpg> [glob] [cols]"""
import sys, glob, os
from PIL import Image, ImageDraw
d, out = sys.argv[1], sys.argv[2]; pat = sys.argv[3] if len(sys.argv) > 3 else "*.png"; C = int(sys.argv[4]) if len(sys.argv) > 4 else 6
fs = sorted(glob.glob(os.path.join(d, pat))); W, H = 270, 480
S = Image.new("RGB", (W * C, H * ((len(fs) + C - 1) // C)), "black")
for i, f in enumerate(fs):
    im = Image.open(f).convert("RGB").resize((W, H)); ImageDraw.Draw(im).text((6, 6), os.path.basename(f)[:-4], fill=(255, 0, 255))
    S.paste(im, ((i % C) * W, (i // C) * H))
S.save(out, quality=85); print(out, len(fs))
