# Render 1080x1920 reel: Ken Burns stills + kinetic per-word captions, piped to ffmpeg.
import json, re, subprocess, sys, numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
W, H, FPS = 1080, 1920, 30
tl = json.load(open("timeline.json")); words = tl["words"]; TOTAL = tl["total"]
SANS = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
SERIF = "/usr/share/fonts/truetype/noto/NotoSerif-BoldItalic.ttf"
ACCENT = (142, 197, 232)
norm = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
EMPH = {"ciki", "láthatatlan", "életed", "fegyelmed", "elpazarolod", "jövőd", "vakmerő", "gyáva",
        "játék", "véleményük", "bármit", "te", "más"}
wt = {(w["line"], w["idx"]): w for w in words}

CUTS = [(1, 0, "s01", "zin"), (2, 0, "s02", "up"), (2, 1, "s03", "zin"),
        (3, 0, "s04", "zout"), (3, 2, "s04", "punch"), (4, 0, "s05", "left"), (4, 3, "s05", "punch"),
        (5, 0, "s06", "zout"), (5, 3, "s07", "zin"), (6, 0, "s08", "zin"), (6, 3, "s08", "punch"),
        (7, 0, "s09", "zin"), (7, 1, "s10", "right"), (8, 0, "s11", "right"), (8, 2, "s11", "punch"),
        (9, 0, "s12", "zin"), (9, 2, "s12", "punch"), (10, 0, "s13", "zin"),
        (11, 0, "s14", "zin"), (11, 5, "s16", "left"), (11, 9, "s15", "zin"),
        (12, 0, "s17", "zin"), (12, 5, "s18", "zout"), (12, 8, "WHITE", None)]
scenes = []
for k, (ln, wi, img, mv) in enumerate(CUTS):
    s = 0.0 if k == 0 else max(0, wt[(ln, wi)]["s"] - 0.06)
    scenes.append(dict(s=s, img=img, mv=mv))
for k in range(len(scenes)):
    scenes[k]["e"] = scenes[k + 1]["s"] if k + 1 < len(scenes) else TOTAL
imgs = {}
def get_img(n):
    if n not in imgs:
        imgs[n] = Image.open(f"img/{n}.png").convert("RGB").resize((W * 13 // 10, H * 13 // 10), Image.LANCZOS)
    return imgs[n]

def kb(sc, t):
    im = get_img(sc["img"]); iw, ih = im.size
    p = (t - sc["s"]) / max(sc["e"] - sc["s"], 0.01); p = min(max(p, 0), 1)
    ease = p * p * (3 - 2 * p) * 0.6 + p * 0.4
    mv = sc["mv"]; z0, z1, dx, dy = 1.0, 1.10, 0, 0
    if mv == "zout": z0, z1 = 1.12, 1.0
    elif mv == "punch": z0, z1 = 1.28, 1.34
    elif mv == "up": z0, z1, dy = 1.08, 1.12, -0.05
    elif mv == "left": z0, z1, dx = 1.12, 1.14, -0.06
    elif mv == "right": z0, z1, dx = 1.12, 1.14, 0.06
    z = z0 + (z1 - z0) * ease
    cw, ch = iw / 1.3 / z, ih / 1.3 / z
    cx = iw / 2 + (dx * (ease - 0.5)) * iw; cy = ih / 2 + (dy * (ease - 0.5)) * ih
    if mv == "punch": cy -= ih * 0.04
    box = (cx - cw / 2, cy - ch / 2, cx + cw / 2, cy + ch / 2)
    return im.transform((W, H), Image.EXTENT, box, Image.BILINEAR)

# vignette
yy, xx = np.mgrid[0:H, 0:W]; r = np.sqrt(((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2)
VIG = np.clip(1 - 0.38 * np.clip(r - 0.55, 0, 1) ** 1.5, 0, 1)[..., None]

# caption chunks: split after ?,.,, and at most 3 words
chunks = []; cur = []
for w in words:
    if cur and (cur[-1]["line"] != w["line"] or len(cur) >= 3):
        chunks.append(cur); cur = []
    cur.append(w)
    if w["w"][-1] in "?.,":
        chunks.append(cur); cur = []
if cur: chunks.append(cur)
# closing chunk on white card: merge "Ne azt, amit más." into one
last = [w for w in words if w["line"] == 12 and w["idx"] >= 8]
chunks = [c for c in chunks if not (c[0]["line"] == 12 and c[0]["idx"] >= 8)] + [last]
for k, c in enumerate(chunks):
    c_end = chunks[k + 1][0]["s"] - 0.04 if k + 1 < len(chunks) else TOTAL
    chunks[k] = dict(words=c, s=c[0]["s"] - 0.04, e=max(c_end, c[-1]["e"]))
    if c[-1]["line"] != (chunks[k + 1][0]["line"] if k + 1 < len(chunks) else 0):
        chunks[k]["e"] = min(chunks[k]["e"], c[-1]["e"] + 0.35) if k + 1 < len(chunks) else TOTAL
fonts = {}
def font(path, size):
    if (path, size) not in fonts: fonts[(path, size)] = ImageFont.truetype(path, size)
    return fonts[(path, size)]

def layout(c, white):
    base = 86 if white else 76
    items = []
    for w in c["words"]:
        em = norm(w["w"]) in EMPH
        f = font(SERIF, int(base * 1.3)) if em else font(SANS, base)
        bb = f.getbbox(w["w"]); items.append(dict(w=w, f=f, em=em, wd=bb[2] - bb[0], bb=bb))
    sp = int(base * 0.28); rows = [[]]; rw = 0
    for it in items:
        if rows[-1] and rw + sp + it["wd"] > 940: rows.append([]); rw = 0
        rw += (sp if rows[-1] else 0) + it["wd"]; rows[-1].append(it)
    lh = int(base * 1.45); y0 = (H * 0.58 if not white else H * 0.47) - lh * len(rows) / 2
    for ri, row in enumerate(rows):
        tw = sum(i["wd"] for i in row) + sp * (len(row) - 1); x = (W - tw) / 2
        for it in row:
            it["x"], it["y"] = x, y0 + ri * lh; x += it["wd"] + sp
    return items

def draw_caps(frame, t, white):
    for c in chunks:
        if not (c["s"] <= t < c["e"]): continue
        cw = c["words"][0]["line"] == 12 and c["words"][0]["idx"] >= 8
        items = layout(c, cw)
        txt = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(txt)
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ds = ImageDraw.Draw(sh)
        for it in items:
            dt = t - (it["w"]["s"] - 0.05)
            if dt < 0: continue
            a = min(1, dt / 0.12); rise = int((1 - a) * 18)
            col = ACCENT if it["em"] else ((20, 20, 20) if cw else (255, 255, 255))
            if cw and it["em"]: col = (40, 110, 170)
            pos = (it["x"] - it["bb"][0], it["y"] + rise)
            d.text(pos, it["w"]["w"], font=it["f"], fill=col + (int(255 * a),))
            if not cw: ds.text((pos[0] + 3, pos[1] + 4), it["w"]["w"], font=it["f"], fill=(0, 0, 0, int(200 * a)))
        if not cw: frame.alpha_composite(sh.filter(ImageFilter.GaussianBlur(6)))
        frame.alpha_composite(txt)
    return frame

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                       "-i", "-", "-vf", "noise=alls=5:allf=t", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                       "-pix_fmt", "yuv420p", "video_noaudio.mp4"], stdin=subprocess.PIPE)
N = int(TOTAL * FPS)
for f in range(N):
    t = f / FPS
    sc = next(s for s in scenes if s["s"] <= t < s["e"] or s is scenes[-1])
    white = sc["img"] == "WHITE"
    if white:
        prev = scenes[-2]; fade = min(1, (t - sc["s"]) / 0.25)
        bg = np.asarray(kb(prev, t), np.float32) * VIG
        arr = bg * (1 - fade) + 250 * fade
    else:
        arr = np.asarray(kb(sc, t), np.float32) * VIG
        if t - sc["s"] < 0.07 and sc is not scenes[0]: arr = arr * 1.12 + 6  # tiny flash on cut
    frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8)).convert("RGBA")
    frame = draw_caps(frame, t, white)
    ff.stdin.write(frame.convert("RGB").tobytes())
ff.stdin.close(); ff.wait(); print("frames", N)
