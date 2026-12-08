#!/usr/bin/env python3
"""Append a comment-keyword CTA end card to a finished reel (Gazda's standing rule, nexus 3799/3801).
Card = blurred, darkened last frame + "ÍRD KOMMENTBE:" + tilted yellow keyword sticker + one short line (faceless CTA style).
Audio: the music track continues from T as a fixed -34 dBFS bed (0.45 s fade-in over the original fade-out tail),
plus a whoosh + pop, then faded out. Usage: add_comment_cta.py in.mp4 out.mp4 KEYWORD "subline (| = line break)" [ext_seconds]"""
import math, os, subprocess, sys, tempfile, numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
IN, OUT, KW, SUB = sys.argv[1:5]; EXT = float(sys.argv[5]) if len(sys.argv) > 5 else 2.8
W, H, FPS, SR = 1080, 1920, 30, 48000
FONTS = os.path.expanduser("~/video-assets/fonts"); FX = f"{FONTS}/Poppins-ExtraBold.ttf"
YEL, INK = (255, 212, 0), (17, 17, 17)
MUSIC = os.environ.get("CTA_MUSIC", os.path.expanduser("~/video-assets/music/mixkit-738.mp3"))
VOICE, VOICE_AT = os.environ.get("CTA_VOICE"), float(os.environ.get("CTA_VOICE_AT", "0.3"))  # optional narration over the card
MK = os.path.expanduser("~/video-assets/sfx")
WHOOSH, POP = f"{MK}/mixkit_1491.mp3", f"{MK}/mixkit_1485.mp3"
run = lambda c, **k: subprocess.run(c, check=True, **k)
T = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", IN], capture_output=True, text=True).stdout)
tmp = tempfile.mkdtemp(prefix="cta_")
run(["ffmpeg", "-v", "error", "-y", "-sseof", "-0.6", "-i", IN, "-map", "0:v", "-update", "1", f"{tmp}/last.png"])  # keep the true last video frame (audio may run a few ms longer)
last = Image.open(f"{tmp}/last.png").convert("RGB").resize((W, H))
bg = last.filter(ImageFilter.GaussianBlur(28)).point(lambda v: int(v * 0.42))

ease = lambda x: 1 - (1 - min(1, max(0, x))) ** 3
def back(x, s=1.9): x = min(1, max(0, x)) - 1; return 1 + (s + 1) * x ** 3 + s * x ** 2
def fit(text, size, maxw):
    f = ImageFont.truetype(FX, size)
    while f.getlength(text) > maxw and size > 20: size -= 4; f = ImageFont.truetype(FX, size)
    return f
def wrap(text, f, maxw):
    rows, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if f.getlength(t) > maxw and cur: rows.append(cur); cur = w
        else: cur = t
    return rows + [cur]
# static layers
hdr_f = fit("ÍRD KOMMENTBE:", 92, W - 140)
kw_f = fit(KW, 250, W - 260); kb = kw_f.getbbox(KW); kw_w, kw_h = kb[2] - kb[0], kb[3] - kb[1]
sticker = Image.new("RGBA", (kw_w + 140, kw_h + 120), (0, 0, 0, 0)); sd = ImageDraw.Draw(sticker)
sd.rounded_rectangle((0, 0, sticker.width - 1, sticker.height - 1), 46, fill=YEL + (255,))
sd.text((70 - kb[0], 60 - kb[1]), KW, font=kw_f, fill=INK)
sticker = sticker.rotate(3.5, resample=Image.BICUBIC, expand=True)
glow = Image.new("RGBA", (sticker.width + 160, sticker.height + 160), (0, 0, 0, 0))
glow.paste((255, 212, 0, 110), (80, 80), sticker.getchannel("A")); glow = glow.filter(ImageFilter.GaussianBlur(36))
sub_rows = [p.strip() for p in SUB.upper().split("|")]          # "|" = manual line break; font shrinks until every row fits
sz = 56
while sz > 38 and max(ImageFont.truetype(FX, sz).getlength(r) for r in sub_rows) > W - 190: sz -= 2
sub_f = ImageFont.truetype(FX, sz)
def sub_layer():
    lh = int(sz * 1.3); w = int(max(sub_f.getlength(r) for r in sub_rows)) + 90; h = lh * len(sub_rows) + 44
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((2, 2, w - 3, h - 3), 36, outline=YEL + (255,), width=5, fill=(17, 19, 23, 170))
    for i, r in enumerate(sub_rows): d.text(((w - sub_f.getlength(r)) / 2, 18 + i * lh), r, font=sub_f, fill=YEL)
    return im
SUBL = sub_layer()
CY = 900  # keyword centre
def frame(t):
    a = ease(t / 0.35)
    fr = Image.blend(last, bg, a).convert("RGBA")
    if t > 0.12:                                      # header
        x = ease((t - 0.12) / 0.3); d = ImageDraw.Draw(fr); txt = "ÍRD KOMMENTBE:"; tw = hdr_f.getlength(txt)
        lay = Image.new("RGBA", (W, 160), (0, 0, 0, 0)); ImageDraw.Draw(lay).text(((W - tw) / 2, 20), txt, font=hdr_f, fill=(255, 255, 255, int(255 * x)))
        fr.alpha_composite(lay, (0, CY - kw_h // 2 - 300 + int(40 * (1 - x))))
    if t > 0.35:                                      # keyword sticker pop + gentle pulse
        x = (t - 0.35) / 0.4; s = max(0.05, back(x)) * (1 + 0.025 * math.sin(max(0, t - 0.75) * 5.5))
        st = sticker.resize((max(1, int(sticker.width * s)), max(1, int(sticker.height * s))), Image.BICUBIC)
        gl = glow.resize((max(1, int(glow.width * s)), max(1, int(glow.height * s))))
        fr.alpha_composite(gl, ((W - gl.width) // 2, CY - gl.height // 2)); fr.alpha_composite(st, ((W - st.width) // 2, CY - st.height // 2))
    if t > 0.75:                                      # subline
        x = ease((t - 0.75) / 0.35); s = SUBL.copy(); s.putalpha(s.getchannel("A").point(lambda v: int(v * x)))
        fr.alpha_composite(s, ((W - s.width) // 2, CY + sticker.height // 2 + 70 + int(30 * (1 - x))))
    return fr.convert("RGB")
N = int(round(EXT * FPS))
ff = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                       "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-pix_fmt", "yuv420p", f"{tmp}/card.mp4"], stdin=subprocess.PIPE)
for n in range(N): ff.stdin.write(frame(n / FPS).tobytes())
ff.stdin.close(); ff.wait(); frame(EXT - 1 / FPS).save(OUT.replace(".mp4", "_last.png"))

def rd(f, ch=2):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).reshape(-1, ch).astype(np.float64)
mix = rd(IN); mus = rd(MUSIC)
# music bed under the card: the track continues from T at a fixed -34 dBFS RMS, fading in over the original fade-out tail
BED_DB = -34.0
s0 = int(max(0, T - 0.35) * SR); tot = len(mix) + int(EXT * SR)
out = np.zeros((tot, 2)); out[:len(mix)] = mix
seg = mus[s0:tot].copy(); seg *= 10 ** (BED_DB / 20) / (np.sqrt((seg ** 2).mean()) + 1e-12); g = 10 ** (BED_DB / 20)
env = np.ones(len(seg)); fi = int(0.45 * SR); env[:fi] = np.linspace(0, 1, fi)
tail = int(1.3 * SR); env[-tail:] *= np.linspace(1, 0, tail) ** 1.5
out[s0:s0 + len(seg)] += seg * env[:, None]
for f, at, gain_db in ((WHOOSH, T + 0.02, -25), (POP, T + 0.38, -22)):
    x = rd(f)[: int(1.0 * SR)] * 10 ** (gain_db / 20); i = int(at * SR); out[i:i + len(x)] += x[: tot - i]
if VOICE:
    x = rd(VOICE); i = int((T + VOICE_AT) * SR); out[i:i + len(x)] += x[: tot - i]
out = np.clip(out, -0.95, 0.95)
open(f"{tmp}/a.f32", "wb").write(out.astype(np.float32).tobytes())
run(["ffmpeg", "-v", "error", "-y", "-i", IN, "-i", f"{tmp}/card.mp4", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", f"{tmp}/a.f32",
     "-filter_complex", "[0:v]fps=30,format=yuv420p,setsar=1[v0];[1:v]fps=30,format=yuv420p,setsar=1[v1];[v0][v1]concat=n=2:v=1:a=0[v]",
     "-map", "[v]", "-map", "2:a", "-af", "alimiter=limit=0.84:level=false", "-c:v", "libx264", "-crf", "18", "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p",
     "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", OUT])
print(f"OK {OUT} {T:.2f}+{EXT:.1f}s music_bed={BED_DB:.0f}dBFS")
