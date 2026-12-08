#!/usr/bin/env python3
"""Reel (b), nexus 3495/3498: the demo quote chat screen recording (rec/actions.json + rec/frames) time-mapped onto the
narration (tts/b1-b6), phone frame on a dark stage, kinetic captions, lead summary card, CTA. Output out/het1/reel2_ajanlatkero.mp4"""
import json, bisect, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
sys.path.insert(0, os.path.expanduser("~/.claude/skills/app-demo-short/scripts"))
import shortlib as L

R = os.path.dirname(os.path.abspath(__file__)); os.chdir(R)
FONTS = os.path.expanduser("~/video-assets/fonts")
FX, FS = f"{FONTS}/Poppins-ExtraBold.ttf", f"{FONTS}/Poppins-SemiBold.ttf"
W, H, FPS = 1080, 1920, 30
ACC, BG = (255, 212, 0), (17, 19, 23)
OUT = "out/het1/reel2_ajanlatkero.mp4"; WORK = "out/het1/work_reel2"; os.makedirs(WORK, exist_ok=True)

rec = json.load(open("rec/actions.json")); fr = rec["frames"]; ts = [f[0] for f in fr]
A = {k: t for t, k in rec["acts"]}; t0 = A["start"]
ra = lambda k: A[k] - t0                                   # recording time of an action
tts = lambda k: L.dur(f"tts/{k}.mp3")
# segments: (narration, recording start, recording end or None = hold last frame, output length, caption lines)
SEG = [("b1", 0.0, ra("type") - 0.1, 3.6, ["ESTE 10.", "*VALAKI AJÁNLATOT KÉR."]),
       ("b2", ra("type") - 0.1, ra("m2send") + 0.9, 3.6, ["*GOMBBAL VÁLASZOL,", "NEM KELL GÉPELNI."]),
       ("b3", ra("m2send") + 0.9, ra("form") - 0.1, 3.1, ["PÁR KÉRDÉS,", "*KB. 1 PERC."]),
       ("b4", ra("form") - 0.1, ra("stop") + 0.3, 3.4, ["A VÉGÉN", "*NEVET ÉS SZÁMOT HAGY."]),
       ("b5", ra("stop") + 0.3, None, 2.7, ["REGGEL MINDEN", "*OTT VAN NÁLAD."]),
       ("b6", ra("stop") + 0.3, None, 3.6, ["ILYET A TE", "*OLDALADRA IS."])]
starts = np.cumsum([0] + [s[3] for s in SEG]).tolist(); T = starts[-1]
for s in SEG: assert tts(s[0]) + 0.15 < s[3], s[0]

def rec_frame(rt):
    i = max(0, bisect.bisect(ts, t0 + rt) - 1); return "rec/" + fr[i][1]

def caption(lines):
    img = Image.new("RGBA", (W, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(img); y = 40
    for ln in lines:
        acc = ln.startswith("*"); ln = ln.lstrip("*"); size = 76
        f = ImageFont.truetype(FX, size)
        while d.textlength(ln, font=f) > W - 100: size -= 4; f = ImageFont.truetype(FX, size)
        d.text(((W - d.textlength(ln, font=f)) / 2, y), ln, font=f, fill=ACC if acc else (255, 255, 255)); y += size + 10
    return img
CAPS = [caption(s[4]) for s in SEG]

# phone: recording 780x1688 scaled to 700 wide, rounded, thin bezel
PW = 700; PH = round(1688 * PW / 780); PX, PY = (W - PW) // 2, 330
mask = Image.new("L", (PW, PH), 0); ImageDraw.Draw(mask).rounded_rectangle((0, 0, PW - 1, PH - 1), 46, fill=255)
base = Image.new("RGB", (W, H), BG); bd = ImageDraw.Draw(base)
bd.rounded_rectangle((PX - 12, PY - 12, PX + PW + 12, PY + PH + 12), 56, fill=(42, 45, 52))
tag_f = ImageFont.truetype(FS, 24)
tag = "Képernyőfelvétel: bemutató oldal  ·  Hang: AI"
bd.text(((W - bd.textlength(tag, font=tag_f)) / 2, H - 52), tag, font=tag_f, fill=(150, 152, 160))

def summary_card():
    c = Image.new("RGBA", (860, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle((0, 0, 859, 559), 40, fill=(250, 250, 252, 250))
    d.rounded_rectangle((36, 34, 116, 114), 20, fill=ACC)
    d.text((58, 38), "✓", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54), fill=(17, 17, 17))
    d.text((140, 36), "EMAIL · reggel 7:02", font=ImageFont.truetype(FS, 26), fill=(110, 110, 118))
    d.text((140, 68), "Új ajánlatkérés", font=ImageFont.truetype(FX, 40), fill=(17, 17, 17))
    rows = [("Munka", "Fürdőszoba, 6 m²"), ("Hol", "Budapest"), ("Mikorra", "1-2 hónapon belül"), ("Keret", "1-5 M Ft"), ("Név", "Minta Anna")]
    fk, fv = ImageFont.truetype(FS, 30), ImageFont.truetype(FX, 34)
    for i, (k, v) in enumerate(rows):
        y = 150 + i * 80; d.line((36, y, 824, y), fill=(232, 232, 238), width=2)
        d.text((40, y + 20), k, font=fk, fill=(120, 120, 128)); d.text((250, y + 16), v, font=fv, fill=(17, 17, 17))
    return c
CARD = summary_card()
def cta_pill():
    f = ImageFont.truetype(FX, 84); w = int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength("sajatbrand.hu", font=f)) + 100
    c = Image.new("RGBA", (w, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(c); d.rounded_rectangle((0, 0, w - 1, 149), 75, fill=ACC)
    d.text((50, 18), "sajatbrand.hu", font=f, fill=(17, 17, 17)); return c
PILL = cta_pill()
ff_f = ImageFont.truetype(FX, 34)

ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
def back(x, s=1.7): x = min(1, max(0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
cache = {}
def phone_img(path, dim=0.0):
    key = (path, round(dim, 2))
    if key not in cache:
        if len(cache) > 40: cache.clear()
        im = Image.open(path).convert("RGB").resize((PW, PH), Image.LANCZOS)
        if dim: im = Image.blend(im, im.filter(ImageFilter.GaussianBlur(8)), dim).point(lambda v: int(v * (1 - 0.55 * dim)))
        cache[key] = im
    return cache[key]

ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", f"{WORK}/video.mp4"], stdin=subprocess.PIPE)
N = int(round(T * FPS)); taps = []
for n in range(N):
    t = n / FPS; si = bisect.bisect(starts, t) - 1; k, r0, r1, dur, _ = SEG[si]; u = (t - starts[si]) / dur
    rt = r0 + (r1 - r0) * u if r1 is not None else r0
    dim = 0.0 if r1 is not None else min(1, (t - starts[si] + (0 if k == "b5" else 1)) / 0.35)
    frame = base.copy(); frame.paste(phone_img(rec_frame(rt), dim), (PX, PY), mask)
    if k == "b3":                                   # fast-forward badge
        d = ImageDraw.Draw(frame); d.rounded_rectangle((PX + PW - 190, PY + 150, PX + PW - 20, PY + 210), 30, fill=(17, 19, 23))
        for k2 in (0, 22): d.polygon([(PX + PW - 166 + k2, PY + 165), (PX + PW - 140 + k2, PY + 180), (PX + PW - 166 + k2, PY + 195)], fill=ACC)
        d.text((PX + PW - 104, PY + 158), "x3", font=ff_f, fill=ACC)
    if k == "b5":
        x = (t - starts[si]) / 0.4; s = 0.85 + 0.15 * back(x); c = CARD.resize((int(860 * s), int(560 * s)))
        c.putalpha(c.getchannel("A").point(lambda v: int(v * min(1, x * 3))))
        frame.paste(c, ((W - c.width) // 2, 760 - c.height // 2 + int(80 * (1 - ease(x)))), c)
    if k == "b6":
        x = (t - starts[si] - 0.5) / 0.35
        if x > 0:
            s = back(x); p = PILL.resize((max(1, int(PILL.width * s)), max(1, int(150 * s)))); frame.paste(p, ((W - p.width) // 2, 900 - p.height // 2), p)
    cx = (t - starts[si]) / 0.25; cap = CAPS[si]
    if cx < 1: cap = cap.copy(); cap.putalpha(cap.getchannel("A").point(lambda v: int(v * ease(cx))))
    frame.paste(cap, (0, 30 + int(30 * (1 - ease(cx)))), cap)
    ff.stdin.write(frame.tobytes())
ff.stdin.close(); ff.wait()

# audio: narration per segment, taps mapped from recording time, music under it
def out_t(rt):
    for (k, r0, r1, dur, _), s in zip(SEG, starts):
        if r1 is not None and r0 <= rt < r1: return s + (rt - r0) / (r1 - r0) * dur
ev = [(L.SFXF["click"], out_t(ra(a) + 0.18), -22) for a in ("open", "type", "m2send", "state", "material", "where", "when", "budget", "photo", "name", "phone", "consent")]
ev = [e for e in ev if e[1] is not None]
ev += [(L.SFXF["whoosh"], starts[2], -24), (L.SFXF["ding"], starts[4] + 0.05, -18), (L.SFXF["whoosh2"], starts[5], -22), (L.SFXF["impact"], starts[5] + 0.5, -18)]
ins = []; fc = []
for i, (k, *_ ) in enumerate(SEG):
    ins += ["-i", f"tts/{k}.mp3"]; d = int((starts[i] + 0.15) * 1000); fc.append(f"[{i}:a]aresample=48000,pan=stereo|c0=c0|c1=c0,adelay={d}|{d}[n{i}]")
nv = len(SEG)
for j, (f, at, db) in enumerate(ev):
    ins += ["-i", f]; d = int(at * 1000); fc.append(f"[{nv + j}:a]aresample=48000,volume={db}dB,adelay={d}|{d}[s{j}]")
music = os.path.expanduser("~/video-assets/music/mixkit-738.mp3")
ins += ["-i", music]; m = nv + len(ev)
fc.append(f"[{m}:a]aresample=48000,volume=-26dB,atrim=0:{T:.2f},afade=t=out:st={T - 1.2:.2f}:d=1.2[mu]")
fc.append("".join(f"[n{i}]" for i in range(nv)) + "".join(f"[s{j}]" for j in range(len(ev))) + f"[mu]amix=inputs={nv + len(ev) + 1}:normalize=0:duration=longest,atrim=0:{T:.2f},loudnorm=I=-16:TP=-1.5:LRA=11[a]")
L.run(["ffmpeg", "-v", "error", "-y", *ins, "-filter_complex", ";".join(fc), "-map", "[a]", "-ar", "48000", f"{WORK}/mix.wav"])
L.run(["ffmpeg", "-v", "error", "-y", "-i", f"{WORK}/video.mp4", "-i", f"{WORK}/mix.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
       "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUT])
print("FINAL", OUT, f"{T:.2f}s", "segments", [round(s, 2) for s in starts])
