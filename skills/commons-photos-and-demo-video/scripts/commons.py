# Search Wikimedia Commons, keep reusable large photos, build a numbered contact sheet.
import json, sys, os, urllib.parse, urllib.request, io, re
from PIL import Image, ImageDraw
UA = "web-sample/1.0 (local sample-site build; no contact)"
OK = ("CC BY", "CC0", "Public domain", "CC BY-SA")
out = sys.argv[1]; queries = sys.argv[2:]
os.makedirs(out, exist_ok=True)
def get(url):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=30).read()
items, seen = [], set()
for q in queries:
    u = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&generator=search&gsrnamespace=6"
         "&gsrlimit=40&prop=imageinfo&iiprop=url|size|extmetadata|mime&iiurlwidth=360&gsrsearch=" + urllib.parse.quote(q))
    d = json.loads(get(u))
    for p in d.get("query", {}).get("pages", {}).values():
        ii = p["imageinfo"][0]; m = ii.get("extmetadata", {})
        lic = m.get("LicenseShortName", {}).get("value", "")
        if p["title"] in seen or ii.get("mime") != "image/jpeg": continue
        if max(ii["width"], ii["height"]) < 1500 or not lic.startswith(OK): continue
        seen.add(p["title"])
        artist = re.sub("<[^>]+>", "", m.get("Artist", {}).get("value", "")).strip()
        items.append(dict(q=q, title=p["title"], w=ii["width"], h=ii["height"], lic=lic,
                          artist=artist[:80], url=ii["url"], thumb=ii["thumburl"], page=ii["descriptionurl"]))
json.dump(items, open(f"{out}/items.json", "w"), indent=1)
cols, cw, ch = 6, 300, 300
sheet = Image.new("RGB", (cols * cw, ((len(items) + cols - 1) // cols) * (ch + 28)), "white")
dr = ImageDraw.Draw(sheet)
for i, it in enumerate(items):
    try:
        im = Image.open(io.BytesIO(get(it["thumb"]))).convert("RGB"); im.thumbnail((cw - 6, ch - 6))
    except Exception as e:
        continue
    x, y = (i % cols) * cw, (i // cols) * (ch + 28)
    sheet.paste(im, (x + 3, y + 3)); dr.text((x + 4, y + ch + 4), f"#{i} {it['w']}x{it['h']} {it['lic']}", fill="black")
sheet.save(f"{out}/sheet.jpg", quality=80)
for i, it in enumerate(items): print(i, it["w"], it["h"], it["lic"], "|", it["title"][5:80])
