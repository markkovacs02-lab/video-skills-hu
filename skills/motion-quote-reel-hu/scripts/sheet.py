import sys, glob
from PIL import Image
d = sys.argv[1]; files = sorted(glob.glob(f"{d}/pv_*.png")); n = len(files); cols = 6
tw, th = 270, 480; rows = (n + cols - 1) // cols
im = Image.new("RGB", (cols * tw, rows * th), (0, 0, 0))
for i, f in enumerate(files):
    im.paste(Image.open(f).convert("RGB").resize((tw, th)), ((i % cols) * tw, (i // cols) * th))
im.save(f"{d}/sheet.jpg", quality=85); print(n)
