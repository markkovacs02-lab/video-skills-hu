# Build a larger contact sheet for chosen candidates: args = set:index ...
import json, sys, io, urllib.request
from PIL import Image, ImageDraw
UA = "web-sample/1.0 (local sample-site build; no contact)"
out = sys.argv[1]; picks = sys.argv[2:]
tiles = []
for p in picks:
    s, i = p.split(":"); it = json.load(open(f"{s}/items.json"))[int(i)]
    url = it["thumb"].replace("/360px-", "/640px-")
    im = Image.open(io.BytesIO(urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read())).convert("RGB")
    im.thumbnail((440, 440)); tiles.append((p, im))
cols = 4; W = 450
sheet = Image.new("RGB", (cols * W, ((len(tiles) + cols - 1) // cols) * (W + 24)), "white"); d = ImageDraw.Draw(sheet)
for k, (p, im) in enumerate(tiles):
    x, y = (k % cols) * W, (k // cols) * (W + 24); sheet.paste(im, (x + 5, y + 5)); d.text((x + 6, y + W + 4), p, fill="black")
sheet.save(out, quality=85)
