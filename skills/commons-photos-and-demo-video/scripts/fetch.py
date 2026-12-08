# Download chosen Commons originals (as 1920px renders, a standard thumbnail width; odd widths get 429s) into raw/ and write credits.json
import json, os, sys, time, urllib.error, urllib.request, urllib.parse
UA = "web-sample/1.0 (local sample-site build; no contact)"
def get(u):
    # Commons answers 429 after a few quick runs: back off and retry
    for wait in (0, 10, 30, 60, 120):
        time.sleep(wait or 0.3)
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": UA}), timeout=60).read()
        except urllib.error.HTTPError as e:
            if e.code != 429 or wait == 120: raise
credits = []
os.makedirs(sys.argv[1], exist_ok=True)
for arg in sys.argv[2:]:
    key, ref = arg.split("="); s, i = ref.split(":"); it = json.load(open(f"{s}/items.json"))[int(i)]
    api = ("https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url|extmetadata&iiurlwidth=1920&titles="
           + urllib.parse.quote(it["title"]))
    p = list(json.loads(get(api))["query"]["pages"].values())[0]["imageinfo"][0]
    dest = f"{sys.argv[1]}/{key}.jpg"
    if not (os.path.exists(dest) and os.path.getsize(dest) > 0):  # resume after a 429 crash
        open(dest, "wb").write(get(p.get("thumburl") or p["url"]))
        time.sleep(2)
    m = p["extmetadata"]
    credits.append(dict(key=key, title=it["title"][5:], artist=it["artist"], license=it["lic"],
                        license_url=m.get("LicenseUrl", {}).get("value", ""), page=it["page"]))
json.dump(credits, open(f"{sys.argv[1]}/credits.json", "w"), indent=1, ensure_ascii=False)
for c in credits: print(c["key"], "|", c["artist"], "|", c["license"])
