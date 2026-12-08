import os
"""Contact sheet of the finished reel: one frame every STEP s, timestamp in magenta. python3 final_kontaktlap.py in.mp4 out.jpg"""
import sys, subprocess, json
from PIL import Image, ImageDraw, ImageFont
src, dst = sys.argv[1:3]; STEP = 2.3; W, H, C = 250, 444, 8
dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
ts = [round(i * STEP, 2) for i in range(int(dur / STEP) + 1)]
F = ImageFont.truetype(os.path.expanduser("~/video-assets/fonts/Poppins-Bold.ttf"), 22)
rows = (len(ts) + C - 1) // C
S = Image.new("RGB", (W * C, H * rows), (0, 0, 0))
for i, t in enumerate(ts):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", src, "-frames:v", "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-"], capture_output=True).stdout
    if len(raw) < W * H * 3:
        continue
    im = Image.frombytes("RGB", (W, H), raw[:W * H * 3]); d = ImageDraw.Draw(im)
    m, s = divmod(t, 60)
    d.text((8, 4), f"00:{int(m):02d}:{s:06.3f}", font=F, fill=(255, 0, 255))
    S.paste(im, ((i % C) * W, (i // C) * H))
S.save(dst, quality=88); print("ok", len(ts))
