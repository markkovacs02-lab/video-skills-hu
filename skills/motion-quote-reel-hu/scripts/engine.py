# Minimal motion-graphic engine for dark "figures" quote reels (1080x1920, 30 fps).
# Layers: bg -> world band (2x supersampled, reflected below baseline) -> glow (additive) -> overlay (text, chips, dust)
import io, math, os, random, subprocess, sys, json, wave
import numpy as np
import soundfile as sf
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
BASE = 1330            # baseline (feet) y
BAND_TOP = 420         # world band covers y in [BAND_TOP, BAND_TOP + BAND_H)
BAND_H = 1260
REFL_H = 260
GREEN = (110, 235, 130); RED = (255, 85, 85); WHITE = (240, 240, 240); GREY = (150, 150, 150); DARK = (10, 10, 10)
AMBER = (255, 200, 90)
LATO = "/usr/share/fonts/truetype/lato/"
F = {}
def font(name, size):
    k = (name, size)
    if k not in F:
        path = {"bold": LATO + "Lato-Bold.ttf", "black": LATO + "Lato-Black.ttf", "med": LATO + "Lato-Medium.ttf",
                "serif": "/usr/share/fonts/truetype/noto/NotoSerif-Italic.ttf"}[name]
        F[k] = ImageFont.truetype(path, size)
    return F[k]

def clamp01(x): return max(0.0, min(1.0, x))
def ease(x): x = clamp01(x); return 1 - (1 - x) ** 3
def easeio(x): x = clamp01(x); return 3 * x * x - 2 * x ** 3
def seg(t, a, b): return ease((t - a) / (b - a)) if b > a else 1.0
def lerp(a, b, k): return a + (b - a) * k
def mix(c, a, bgc=(14, 14, 14)): return tuple(int(bgc[i] + (c[i] - bgc[i]) * clamp01(a)) for i in range(3))

def make_bg():
    yy, xx = np.mgrid[0:H, 0:W]
    r = np.sqrt(((xx - W / 2) / W) ** 2 + ((yy - 700) / H) ** 2)
    v = np.clip(0.19 - r * 0.42, 0, 1) * 255 * 0.55 + 7
    return np.repeat(v[..., None], 3, axis=2).clip(0, 255).astype(np.uint8)
BG = make_bg()
BAND2X = Image.fromarray(BG[BAND_TOP:BAND_TOP + BAND_H]).resize((W * 2, BAND_H * 2), Image.BILINEAR)
rnd = random.Random(7)
DUST = [(rnd.uniform(0, W), rnd.uniform(0, H), rnd.uniform(0.7, 1.7), rnd.uniform(0.15, 0.7), rnd.uniform(5, 16)) for _ in range(34)]

class Scene:
    """Per-frame drawing surface. Coordinates are always full-frame 1x pixels."""
    def __init__(self, t):
        self.t = t
        self.band = BAND2X.copy(); self.w = ImageDraw.Draw(self.band)
        self.glow = Image.new("RGB", (W // 4, H // 4), (0, 0, 0)); self.g = ImageDraw.Draw(self.glow)
        self.ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); self.o = ImageDraw.Draw(self.ov)
    # ---- world (reflected) ----
    def X(self, x): return x * 2
    def Y(self, y): return (y - BAND_TOP) * 2
    def circle(self, cx, cy, r, fill=None, outline=None, width=3):
        self.w.ellipse([self.X(cx - r), self.Y(cy - r), self.X(cx + r), self.Y(cy + r)], fill=fill, outline=outline, width=int(width * 2))
    def ell(self, cx, cy, rx, ry, fill=None, outline=None, width=3):
        self.w.ellipse([self.X(cx - rx), self.Y(cy - ry), self.X(cx + rx), self.Y(cy + ry)], fill=fill, outline=outline, width=int(width * 2))
    def rrect(self, x0, y0, x1, y1, r, fill=None, outline=None, width=3, corners=None):
        self.w.rounded_rectangle([self.X(x0), self.Y(y0), self.X(x1), self.Y(y1)], radius=r * 2, fill=fill, outline=outline,
                                 width=int(width * 2), corners=corners)
    def line(self, pts, fill=WHITE, width=3):
        self.w.line([(self.X(x), self.Y(y)) for x, y in pts], fill=fill, width=int(width * 2), joint="curve")
    def poly(self, pts, fill=WHITE, outline=None):
        self.w.polygon([(self.X(x), self.Y(y)) for x, y in pts], fill=fill, outline=outline)
    def chord(self, cx, cy, r, a0, a1, fill):
        self.w.chord([self.X(cx - r), self.Y(cy - r), self.X(cx + r), self.Y(cy + r)], a0, a1, fill=fill)
    def arc(self, cx, cy, r, a0, a1, fill=WHITE, width=3):
        self.w.arc([self.X(cx - r), self.Y(cy - r), self.X(cx + r), self.Y(cy + r)], a0, a1, fill=fill, width=int(width * 2))
    # ---- glow (additive, 1/4 res) ----
    def gcircle(self, cx, cy, r, color):
        self.g.ellipse([(cx - r) / 4, (cy - r) / 4, (cx + r) / 4, (cy + r) / 4], fill=color)
    def grect(self, x0, y0, x1, y1, color, r=8):
        self.g.rounded_rectangle([x0 / 4, y0 / 4, x1 / 4, y1 / 4], radius=r / 4, fill=color)
    def gline(self, pts, color, width=10):
        self.g.line([(x / 4, y / 4) for x, y in pts], fill=color, width=max(1, int(width / 4)))
    # ---- overlay (1x, text etc) ----
    def text(self, xy, s, f, fill=WHITE, anchor="mm", alpha=1.0):
        self.o.text(xy, s, font=f, fill=tuple(fill) + (int(255 * clamp01(alpha)),), anchor=anchor)
    def chip(self, cx, cy, s, f, color=WHITE, alpha=1.0, pad=(26, 14), fillbg=(0, 0, 0)):
        l, t, r, b = self.o.textbbox((cx, cy), s, font=f, anchor="mm")
        a = int(255 * clamp01(alpha))
        self.o.rounded_rectangle([l - pad[0], t - pad[1], r + pad[0], b + pad[1]], radius=(b - t + 2 * pad[1]) // 2,
                                 fill=tuple(fillbg) + (int(190 * clamp01(alpha)),), outline=tuple(color) + (a,), width=3)
        self.o.text((cx, cy), s, font=f, fill=tuple(color) + (a,), anchor="mm")
    def ovcircle(self, cx, cy, r, fill, alpha=1.0):
        self.o.ellipse([cx - r, cy - r, cx + r, cy + r], fill=tuple(fill) + (int(255 * clamp01(alpha)),))
    def ovline(self, pts, fill=WHITE, width=3, alpha=1.0):
        self.o.line(pts, fill=tuple(fill) + (int(255 * clamp01(alpha)),), width=width)

    def compose(self, glow_gain=0.9, dust=True):
        band1 = np.asarray(self.band.resize((W, BAND_H), Image.LANCZOS), np.float32)
        fr = BG.astype(np.float32).copy()
        fr[BAND_TOP:BAND_TOP + BAND_H] = band1
        # reflection of everything above the baseline
        by = BASE - BAND_TOP
        src = band1[by - REFL_H:by][::-1]
        a = (0.30 * (1 - np.arange(REFL_H) / REFL_H) ** 1.6)[:, None, None]
        dst = fr[BASE:BASE + REFL_H]
        fr[BASE:BASE + REFL_H] = BG[BASE:BASE + REFL_H] * (1 - a) + src * a
        # dashed baseline
        for x0 in range(70, W - 70, 26):
            fr[BASE:BASE + 2, x0:x0 + 14] = (100, 100, 100)
        # glow
        gl = self.glow.filter(ImageFilter.GaussianBlur(5)).resize((W, H), Image.BILINEAR)
        fr = np.clip(fr + np.asarray(gl, np.float32) * glow_gain, 0, 255)
        img = Image.fromarray(fr.astype(np.uint8)).convert("RGBA")
        if dust:
            d = ImageDraw.Draw(img, "RGBA")
            for (x, y, r, al, sp) in DUST:
                yy = (y - self.t * sp) % H; xx = x + 14 * math.sin(self.t * 0.4 + x)
                d.ellipse([xx - r, yy - r, xx + r, yy + r], fill=(255, 255, 255, int(40 * al)))
        img = Image.alpha_composite(img, self.ov)
        return img.convert("RGB")

# ---------------- figures ----------------
def person(S, cx, base, h, fill=(235, 235, 235), outline=None, width=3, glow=None, bob=0.0, label=None, alpha=1.0):
    fill = mix(fill, alpha); outline = mix(outline, alpha) if outline else None
    r = 0.15 * h
    hy = base - h + r + bob
    S.rrect(cx - 0.27 * h, base - 0.66 * h + bob * 0.5, cx + 0.27 * h, base, 0.22 * h, fill=fill, outline=outline, width=width,
            corners=(True, True, False, False))
    S.circle(cx, hy, r, fill=fill, outline=outline, width=width)
    if glow:
        c = tuple(int(v * 0.55 * alpha) for v in glow)
        S.gcircle(cx, hy, r * 1.5, c); S.grect(cx - 0.3 * h, base - 0.68 * h, cx + 0.3 * h, base, c, 40)
    if label:
        S.text((cx, base + 34), label, font("bold", 22), fill=(130, 130, 130), alpha=alpha)

def old_man(S, cx, base, lvl, t, k=1.3):
    """Old narrator: flat cap, glasses, white beard, cane. lvl = speech loudness 0..1 (animates mouth + speech arcs)."""
    bob = (-3 * lvl + 1.5 * math.sin(t * 1.6)) * k
    X = lambda dx: cx + dx * k
    Y = lambda dy: base + dy * k + bob
    # body
    S.rrect(X(-64), Y(-215) - bob * 0.5, X(64), base, 40 * k, fill=(18, 18, 18), outline=WHITE, width=4, corners=(True, True, False, False))
    S.line([(cx, Y(-190) - bob * 0.5), (cx, base - 30 * k)], fill=(90, 90, 90), width=3)
    hy = Y(-262); hx = X(6)
    S.circle(hx, hy, 46 * k, fill=(18, 18, 18), outline=WHITE, width=4)
    for sx in (-1, 1): S.circle(hx + sx * 44 * k, hy + 6 * k, 11 * k, fill=(235, 235, 235))
    # flat cap
    S.chord(hx, hy - 4 * k, 50 * k, 180, 360, (235, 235, 235))
    S.rrect(hx - 22 * k, hy - 20 * k, hx + 66 * k, hy - 11 * k, 5 * k, fill=(235, 235, 235))
    # glasses
    for sx in (-1, 1):
        S.circle(hx + sx * 19 * k, hy + 6 * k, 12 * k, fill=(18, 18, 18), outline=WHITE, width=2)
        S.circle(hx + sx * 19 * k + 1.5, hy + 7 * k, 3 * k, fill=WHITE)
    S.line([(hx - 7 * k, hy + 6 * k), (hx + 7 * k, hy + 6 * k)], fill=WHITE, width=2)
    # beard (below the glasses) + mouth
    S.chord(hx, hy + 12 * k, 44 * k, 8, 172, (235, 235, 235))
    S.ell(hx, hy + 33 * k, 9 * k, (2.5 + lvl * 8) * k, fill=(40, 40, 40))
    # cane
    S.line([(X(92), Y(-150) - bob), (X(92), base)], fill=WHITE, width=5)
    S.arc(X(80), Y(-150) - bob, 12 * k, 180, 360, fill=WHITE, width=5)
    # speech arcs
    for i, rr in enumerate((40, 60, 80)):
        a = clamp01(lvl * 1.6 - i * 0.28)
        if a > 0.02:
            col = tuple(int(v * a) for v in GREEN)
            S.arc(hx + 52 * k, hy, rr * k, -45, 45, fill=col, width=3)
            S.gline([(hx + 52 * k + rr * k * math.cos(math.radians(-30)), hy + rr * k * math.sin(math.radians(-30))),
                     (hx + 52 * k + rr * k * math.cos(math.radians(30)), hy + rr * k * math.sin(math.radians(30)))], tuple(int(v * 0.25 * a) for v in GREEN), 8)

# ---------------- subtitles ----------------
def draw_subtitle(S, show, a, y0=350, gap=96, size=66):
    lines = show.split("|")
    slide = int((1 - a) * 22)
    for k, ln in enumerate(lines):
        y = y0 + slide + k * gap
        if ln.startswith("!!"):
            S.text((W // 2, y + 10), ln[2:], font("black", 104), fill=WHITE, alpha=a)
            continue
        parts = []; cur = ""; acc = False
        for ch in ln:
            if ch == "*":
                if cur: parts.append((cur, acc))
                cur = ""; acc = not acc
            else: cur += ch
        if cur: parts.append((cur, acc))
        sz = size
        while True:
            fonts = [font("serif", sz + 4) if acc else font("bold", sz) for _, acc in parts]
            widths = [S.o.textlength(p, font=f) for (p, _), f in zip(parts, fonts)]
            if sum(widths) <= W - 110 or sz <= 40: break
            sz -= 2
        x = (W - sum(widths)) / 2
        for (p, acc), f, w_ in zip(parts, fonts, widths):
            S.text((x, y), p, f, fill=GREEN if acc else WHITE, anchor="lm", alpha=a)
            x += w_

# ---------------- audio ----------------
def load_audio(path, sr=24000):
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ar", str(sr), "-ac", "1", "-f", "wav", "-"], capture_output=True)
    x, _ = sf.read(io.BytesIO(p.stdout)); return x.astype(np.float32)

class Timeline:
    def __init__(self, vdir, gap=0.5, lead=0.7, tail=1.8, sr=24000):
        self.spec = json.load(open(f"{vdir}/script.json")); self.sr = sr; n = len(self.spec["sentences"])
        self.clips = [load_audio(f"{vdir}/audio/s{i:02d}.mp3", sr) for i in range(n)]
        self.starts = []; t = lead
        gaps = [s.get("gap", gap) for s in self.spec["sentences"]]
        for i, c in enumerate(self.clips): self.starts.append(t); t += len(c) / sr + gaps[i]
        self.total = t - gaps[-1] + tail
        self.audio = np.zeros(int((self.total + 0.5) * sr), np.float32)
        for st, c in zip(self.starts, self.clips): self.audio[int(st * sr):int(st * sr) + len(c)] += c
        win = int(sr / FPS)
        rms = np.array([np.sqrt((self.audio[i:i + win] ** 2).mean() + 1e-12) for i in range(0, len(self.audio) - win, win)])
        self.env = np.clip(rms / (np.percentile(rms, 92) + 1e-6), 0, 1)
        self.vdir = vdir
    def lvl(self, t):
        i = int(t * FPS); return float(self.env[min(max(i, 0), len(self.env) - 1)])
    def cur(self, t):
        c = None
        for i, s in enumerate(self.starts):
            if t >= s - 0.05: c = i
        return c

def render_video(vdir, scene_fn, out, music=None, preview=None):
    tl = Timeline(vdir)
    sf.write(f"{vdir}/voice.wav", tl.audio, tl.sr)
    n = int(tl.total * FPS)
    frames = range(n) if preview is None else [int(p * FPS) for p in preview]
    if preview is None:
        p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-i", f"{vdir}/voice.wav", "-af", "loudnorm=I=-16:TP=-1.5:LRA=9", "-c:v", "libx264", "-preset", "medium", "-crf", "18",
                              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-shortest", out], stdin=subprocess.PIPE)
    for f in frames:
        t = f / FPS
        S = Scene(t)
        scene_fn(S, t, tl)
        cur = tl.cur(t)
        if cur is not None:
            a = seg(t, tl.starts[cur] - 0.05, tl.starts[cur] + 0.25)
            draw_subtitle(S, tl.spec["sentences"][cur]["show"], a)
        img = S.compose()
        k = min(1 - seg(t, tl.total - 0.5, tl.total), seg(t, 0, 0.6))
        if k < 1: img = Image.fromarray((np.asarray(img, np.float32) * k).astype(np.uint8))
        if preview is None: p.stdin.write(img.tobytes())
        else: img.save(f"{out}_{f:04d}.png")
    if preview is None:
        p.stdin.close(); p.wait()
    return tl
