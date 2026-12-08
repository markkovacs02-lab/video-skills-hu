import os
"""Procedural motion-graphics B-roll for talking-head shorts (PIL, 0 Ft, no external assets).

Every generator draws one frame at local time t (seconds since the insert started) into a stage:
  full mode -> opaque 1080x1920 frame (replaces the face), content kept above y=1350 so captions stay readable
  card mode -> RGBA rounded card that pops over the upper part of the face
Kinds: phone (app screen + notification bubbles), counter, chart, search (Google-like result, you are #1),
       map (pin drop + service radius), icons (emoji grid), text (slam words).
Each generator also reports sfx cue times via sfx_times(params) so the audio pass can add dings/pops.
"""
import math, random
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont, ImageFilter

FD = os.path.expanduser("~/video-assets/fonts")
F_XB, F_B, F_SB = f"{FD}/Poppins-ExtraBold.ttf", f"{FD}/Poppins-Bold.ttf", f"{FD}/Poppins-SemiBold.ttf"
EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
YEL, GRN, WHITE, INK = (255, 212, 0, 255), (34, 197, 94, 255), (255, 255, 255, 255), (17, 24, 39, 255)
BG_TOP, BG_BOT = (9, 16, 34), (22, 48, 92)
W_, H_ = 1080, 1920
CARD_Y, CARD_H = 1390, 780     # card mode: lower half, so the face (upper third) stays visible; captions move above it

@lru_cache(64)
def font(path, size): return ImageFont.truetype(path, int(size))

@lru_cache(256)
def emoji(ch, size):
    """Colour emoji as RGBA (Noto Color Emoji only rasterises at 109 px, so render then resize)."""
    f = ImageFont.truetype(EMOJI, 109); im = Image.new("RGBA", (160, 160), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox() or (0, 0, 160, 160))
    s = size / max(im.size); return im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.LANCZOS)

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease_out(x): x = clamp(x); return 1 - (1 - x) ** 3
def ease_in_out(x): x = clamp(x); return 4 * x ** 3 if x < 0.5 else 1 - (-2 * x + 2) ** 3 / 2
def back(x, s=1.9): x = clamp(x); return 1 + (s + 1) * (x - 1) ** 3 + s * (x - 1) ** 2

@lru_cache(4)
def gradient(w, h):
    g = Image.new("RGBA", (w, h)); d = ImageDraw.Draw(g)
    for y in range(h):
        k = y / h; d.line([(0, y), (w, y)], fill=tuple(int(BG_TOP[i] + (BG_BOT[i] - BG_TOP[i]) * k) for i in range(3)) + (255,))
    # soft accent glow
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0)); ImageDraw.Draw(glow).ellipse((w * 0.1, h * 0.05, w * 0.9, h * 0.5), fill=(255, 212, 0, 38))
    return Image.alpha_composite(g, glow.filter(ImageFilter.GaussianBlur(160)))

def shadowed(im, blur=22, alpha=110, off=(0, 14)):
    pad = blur * 3; sh = Image.new("RGBA", (im.width + 2 * pad, im.height + 2 * pad), (0, 0, 0, 0))
    a = im.split()[3].point(lambda v: v * alpha // 255); blk = Image.new("RGBA", im.size, (0, 0, 0, 255)); blk.putalpha(a)
    sh.paste(blk, (pad + off[0], pad + off[1]), blk); sh = sh.filter(ImageFilter.GaussianBlur(blur)); sh.alpha_composite(im, (pad, pad))
    return sh, pad

def paste_scaled(dst, im, cx, cy, scale=1.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if abs(scale - 1) > 0.005: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BICUBIC)
    if alpha < 0.99: im = im.copy(); im.putalpha(im.split()[3].point(lambda v: int(v * alpha)))
    dst.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))

def pill(text, size, fg=INK, bg=YEL, padx=30, pady=12, fpath=F_XB):
    f = font(fpath, size); tw = f.getlength(text); a, d = f.getmetrics()
    im = Image.new("RGBA", (int(tw + 2 * padx), a + d + 2 * pady), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    dr.rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=im.height // 2, fill=bg); dr.text((padx, pady), text, font=f, fill=fg)
    return im

def text_center(dr, cx, y, text, size, fill=WHITE, fpath=F_XB):
    f = font(fpath, size); dr.text((cx - f.getlength(text) / 2, y), text, font=f, fill=fill)

# --- generators --------------------------------------------------------------------------------
def notif_card(n, w, u):
    h = int(170 * u); card = Image.new("RGBA", (int(w), h), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
    cd.rounded_rectangle((0, 0, card.width - 1, h - 1), radius=int(34 * u), fill=WHITE)
    cd.ellipse((22 * u, 30 * u, 132 * u, 140 * u), fill=tuple(n.get("color", (255, 243, 196, 255))))
    e = emoji(n.get("icon", "🔔"), int(64 * u)); card.alpha_composite(e, (int(77 * u - e.width / 2), int(85 * u - e.height / 2)))
    cd.text((156 * u, 26 * u), n["title"], font=font(F_XB, 38 * u), fill=INK)
    cd.text((156 * u, 84 * u), n.get("text", ""), font=font(F_SB, 32 * u), fill=(75, 85, 99, 255))
    return card

def notif_stack(dst, t, notifs, x_center, y_top, w, u, max_h):
    shown = [n for n in notifs if t >= n["t"]]; card_h = 170 * u; gap = 22 * u
    for i, n in enumerate(reversed(shown)):          # newest on top, older ones pushed down
        k = ease_out((t - n["t"]) / 0.28); a = back((t - n["t"]) / 0.32)
        y = y_top + i * (card_h + gap) - (1 - k) * 110 * u
        if y + card_h > max_h: continue
        cs, pad = shadowed(notif_card(n, w, u), blur=12, alpha=70, off=(0, 8))
        paste_scaled(dst, cs, x_center, y + card_h / 2, (0.88 + 0.12 * a) if i == 0 else 1.0, k)

def g_phone(stage, t, p, s):
    """Phone with an app header; notifications drop in at p['notifs'][i]['t']. Card mode: notifications only."""
    sw, sh = stage.size
    if sh < 1500:
        d = ImageDraw.Draw(stage); d.text((50, 40), p.get("app", ""), font=font(F_XB, 46), fill=WHITE)
        d.text((50, 102), p.get("status", ""), font=font(F_SB, 32), fill=(255, 212, 0, 255))
        notif_stack(stage, t, p.get("notifs", []), sw / 2, 170, sw - 80, 1.0, sh - 20); return
    ph_h = 1240; ph_w = 690; cx, cy = sw // 2, int(sh * 0.40)
    enter = ease_out(t / 0.35); cy += int((1 - enter) * 160)
    ph = Image.new("RGBA", (ph_w, ph_h), (0, 0, 0, 0)); d = ImageDraw.Draw(ph); r = 84
    d.rounded_rectangle((0, 0, ph_w - 1, ph_h - 1), radius=r, fill=(20, 20, 24, 255))
    m = 22; d.rounded_rectangle((m, m, ph_w - m, ph_h - m), radius=r - m, fill=(243, 244, 246, 255))
    d.rounded_rectangle((ph_w * 0.38, m + 16, ph_w * 0.62, m + 52), radius=18, fill=(20, 20, 24, 255))     # island
    d.text((m + 40, 100), p.get("app", "Asszisztens"), font=font(F_XB, 50), fill=INK)
    d.ellipse((m + 42, 178, m + 62, 198), fill=GRN); d.text((m + 74, 168), p.get("status", "online, 0-24"), font=font(F_SB, 32), fill=(75, 85, 99, 255))
    notif_stack(ph, t, p.get("notifs", []), ph_w / 2, 250, ph_w - 2 * m - 36, 1.0, ph_h - m)
    phs, pad = shadowed(ph, blur=30, alpha=140, off=(0, 24))
    paste_scaled(stage, phs, cx, cy, 0.92 + 0.08 * enter, enter)

def g_counter(stage, t, p, s):
    sw, sh = stage.size; cx = sw // 2; cy = int(sh * (0.42 if sh > 1500 else 0.45)); d = ImageDraw.Draw(stage)
    k = ease_out((t - 0.1) / max(0.3, p.get("count_dur", 0.9))); v = p.get("from", 0) + (p["to"] - p.get("from", 0)) * k
    num = (f"{v:.{p.get('dec', 0)}f}").replace(".", ","); unit = p.get("unit", "")
    if p.get("icon"): paste_scaled(stage, emoji(p["icon"], 150 * s), cx, cy - 300 * s, back(t / 0.35))
    f = font(F_XB, 260 * s); fu = font(F_XB, 110 * s); tw = f.getlength(num) + (fu.getlength(" " + unit) if unit else 0)
    x = cx - tw / 2; pop = back(t / 0.3)
    layer = Image.new("RGBA", stage.size, (0, 0, 0, 0)); ld = ImageDraw.Draw(layer)
    ld.text((x, cy - 170 * s), num, font=f, fill=YEL)
    if unit: ld.text((x + f.getlength(num), cy - 30 * s), " " + unit, font=fu, fill=WHITE)
    if abs(pop - 1) > 0.01:
        layer = layer.resize((int(layer.width * pop), int(layer.height * pop)), Image.BICUBIC)
        layer = layer.crop((int((layer.width - sw) / 2), int((layer.height - sh) / 2), int((layer.width + sw) / 2), int((layer.height + sh) / 2)))
    stage.alpha_composite(layer)
    if p.get("label") and t > 0.35:
        lb = pill(p["label"], 48 * s, fg=WHITE, bg=(255, 255, 255, 40), fpath=F_SB); paste_scaled(stage, lb, cx, cy + 170 * s, back((t - 0.35) / 0.3))

def g_chart(stage, t, p, s):
    sw, sh = stage.size; vals = p.get("values", [3, 4, 4, 6, 7, 9, 12]); n = len(vals); mx = max(vals)
    x0, x1 = int(sw * 0.12), int(sw * 0.88); base = int(sh * (0.66 if sh > 1500 else 0.82)); top = int(sh * (0.27 if sh > 1500 else 0.25))
    d = ImageDraw.Draw(stage); bw = (x1 - x0) / n * 0.64
    d.line([(x0, base), (x1, base)], fill=(255, 255, 255, 90), width=int(4 * s))
    for i, v in enumerate(vals):
        k = ease_out((t - 0.1 - i * 0.08) / 0.4); h = (base - top) * v / mx * k; x = x0 + (x1 - x0) * (i + 0.18) / n
        col = YEL if i == n - 1 else (255, 255, 255, 120)
        if h > 2: d.rounded_rectangle((x, base - h, x + bw, base), radius=int(14 * s), fill=col)
    pts = [(x0 + (x1 - x0) * (i + 0.18) / n + bw / 2, base - (base - top) * v / mx * ease_out((t - 0.1 - i * 0.08) / 0.4) - 26 * s) for i, v in enumerate(vals)]
    seg = int(clamp((t - 0.2) / (0.08 * n + 0.4)) * (n - 1) * 10) / 10
    if seg > 0:
        d.line([pts[i] for i in range(int(seg) + 1)], fill=GRN, width=int(9 * s), joint="curve")
    if p.get("label"):
        lb = pill(p["label"], 92 * s, fg=INK, bg=GRN); paste_scaled(stage, lb, sw / 2, top - 90 * s, back((t - 0.6) / 0.3))
    if p.get("title"): text_center(d, sw / 2, base + 30 * s, p["title"], 52 * s, fill=(255, 255, 255, 220), fpath=F_SB)

def g_search(stage, t, p, s):
    sw, sh = stage.size; d = ImageDraw.Draw(stage); x0, x1 = int(sw * 0.07), int(sw * 0.93); y = int(sh * (0.17 if sh > 1500 else 0.08))
    q = p.get("query", "villanyszerelő a közelben"); typed = q[:int(clamp((t - 0.05) / 0.45) * len(q))]
    d.rounded_rectangle((x0, y, x1, y + 120 * s), radius=int(60 * s), fill=WHITE)
    paste_scaled(stage, emoji("🔍", 54 * s), x0 + 70 * s, y + 60 * s)
    d.text((x0 + 120 * s, y + 30 * s), typed + ("|" if int(t * 4) % 2 == 0 and t < 0.9 else ""), font=font(F_SB, 46 * s), fill=INK)
    res = p.get("results", [("Mester Villany", "villanymester.hu", True), ("Gyors Szerelő Kft.", "gyorsszerelo.hu", False), ("Villanyszerelés 0-24", "villany024.hu", False)])
    for i, (title, url, mine) in enumerate(res):
        k = ease_out((t - 0.6 - i * 0.12) / 0.3)
        if k <= 0: continue
        cy = y + 200 * s + i * 230 * s + (1 - k) * 60 * s
        card = Image.new("RGBA", (x1 - x0, int(200 * s)), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((0, 0, card.width - 1, card.height - 1), radius=int(30 * s), fill=(255, 255, 255, 255 if mine else 150),
                             outline=GRN if mine else None, width=int(8 * s) if mine else 0)
        cd.text((40 * s, 34 * s), url, font=font(F_SB, 32 * s), fill=(22, 101, 52, 255) if mine else (75, 85, 99, 255))
        cd.text((40 * s, 84 * s), title, font=font(F_XB, 52 * s), fill=(29, 78, 216, 255) if mine else (55, 65, 81, 255))
        if mine:
            b = pill("#1", 46 * s, fg=INK, bg=YEL); card.alpha_composite(b, (int(card.width - b.width - 30 * s), int(30 * s)))
        paste_scaled(stage, card, sw / 2, cy + 100 * s, 1.0 + (0.04 * back((t - 1.0) / 0.3) - 0.04 * ease_out((t - 1.3) / 0.3) if mine else 0), k)

def g_map(stage, t, p, s):
    sw, sh = stage.size; d = ImageDraw.Draw(stage); x0, y0, x1, y1 = int(sw * 0.06), int(sh * (0.12 if sh > 1500 else 0.06)), int(sw * 0.94), int(sh * (0.70 if sh > 1500 else 0.94))
    m = Image.new("RGBA", (x1 - x0, y1 - y0), (232, 236, 228, 255)); md = ImageDraw.Draw(m); rnd = random.Random(7)
    for _ in range(4):   # parks / water
        x, y = rnd.randint(0, m.width), rnd.randint(0, m.height); md.ellipse((x - 120, y - 80, x + 160, y + 100), fill=(200, 230, 190, 255))
    for i in range(14):  # streets
        if i % 2: y = rnd.randint(0, m.height); md.line([(0, y), (m.width, y + rnd.randint(-120, 120))], fill=WHITE, width=rnd.choice([10, 16, 26]))
        else: x = rnd.randint(0, m.width); md.line([(x, 0), (x + rnd.randint(-120, 120), m.height)], fill=WHITE, width=rnd.choice([10, 16, 26]))
    md.line([(0, m.height * 0.7), (m.width, m.height * 0.35)], fill=(255, 214, 120, 255), width=30)
    mk = Image.new("L", m.size, 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, m.width - 1, m.height - 1), radius=int(44 * s), fill=255); m.putalpha(mk)
    k = ease_out(t / 0.3); ms, pad = shadowed(m, blur=20, alpha=120); paste_scaled(stage, ms, (x0 + x1) / 2, (y0 + y1) / 2 + (1 - k) * 80, 0.94 + 0.06 * k, k)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    rr = (m.width * 0.38) * ease_out((t - 0.55) / 0.6)
    if rr > 4:
        ring = Image.new("RGBA", stage.size, (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
        rd.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=(34, 197, 94, 60), outline=GRN, width=int(7 * s)); stage.alpha_composite(ring)
    drop = ease_out((t - 0.25) / 0.35); pin = emoji("📍", 150 * s)
    if t > 0.25: paste_scaled(stage, pin, cx, cy - 70 * s - (1 - drop) * 260 * s, back((t - 0.25) / 0.4))
    if p.get("label") and t > 0.8:
        lb = pill(p["label"], 52 * s); paste_scaled(stage, lb, cx, y1 - 80 * s, back((t - 0.8) / 0.3))

def g_icons(stage, t, p, s):
    sw, sh = stage.size; ems = p.get("emojis", ["📞", "📅", "✅", "💬"]); n = len(ems); cols = 2 if n <= 4 else 3
    cx, cy = sw / 2, sh * (0.40 if sh > 1500 else 0.45); cell = 300 * s
    rows = (n + cols - 1) // cols
    for i, e in enumerate(ems):
        r, c = divmod(i, cols); x = cx + (c - (cols - 1) / 2) * cell; y = cy + (r - (rows - 1) / 2) * cell
        a = back((t - 0.08 - i * 0.12) / 0.3)
        if a <= 0: continue
        tile = Image.new("RGBA", (int(250 * s), int(250 * s)), (0, 0, 0, 0)); ImageDraw.Draw(tile).rounded_rectangle((0, 0, tile.width - 1, tile.height - 1), radius=int(60 * s), fill=(255, 255, 255, 235))
        em = emoji(e, 150 * s); tile.alpha_composite(em, ((tile.width - em.width) // 2, (tile.height - em.height) // 2))
        ts, pad = shadowed(tile, blur=14, alpha=90); paste_scaled(stage, ts, x, y + math.sin(t * 5 + i) * 6 * s, a)
    if p.get("title"):
        d = ImageDraw.Draw(stage); text_center(d, sw / 2, cy + rows * cell / 2 + 10 * s, p["title"], 64 * s)

def g_text(stage, t, p, s):
    sw, sh = stage.size; lines = p.get("lines", ["NEM DRÁGA.", "NEM BONYOLULT."]); cy0 = sh * (0.36 if sh > 1500 else 0.32)
    for i, ln in enumerate(lines):
        st = 0.05 + i * p.get("stagger", 0.45); a = back((t - st) / 0.22, 2.6)
        if a <= 0: continue
        col = YEL if i == len(lines) - 1 else WHITE
        im = pill(ln, 112 * s, fg=INK if col == YEL else WHITE, bg=col if col == YEL else (0, 0, 0, 0), padx=34, pady=6)
        if im.width > sw * 0.86: im = im.resize((int(sw * 0.86), int(im.height * sw * 0.86 / im.width)), Image.LANCZOS)
        rot = (-4 if i % 2 else 3) * (1 - ease_out((t - st) / 0.3)) + (-2 if i % 2 else 2)
        im = im.rotate(rot, resample=Image.BICUBIC, expand=True)
        paste_scaled(stage, im, sw / 2, cy0 + i * 190 * s, min(1.06, 1.5 - 0.5 * a if a < 1 else a))

GENS = {"phone": g_phone, "counter": g_counter, "chart": g_chart, "search": g_search, "map": g_map, "icons": g_icons, "text": g_text}

def sfx_times(kind, p):
    """Local times (s) inside an insert where a short cue sound fits: (time, sfx name)."""
    if kind == "phone": return [(n["t"], "ding") for n in p.get("notifs", [])]
    if kind == "icons": return [(0.08 + i * 0.12, "pop") for i in range(len(p.get("emojis", [1, 2, 3, 4])))]
    if kind == "text": return [(0.05 + i * p.get("stagger", 0.45), "hit") for i in range(len(p.get("lines", [1, 2])))]
    if kind == "search": return [(0.6, "pop"), (1.0, "ding")]
    if kind == "map": return [(0.45, "pop")]
    if kind == "chart": return [(0.6, "ding")]
    if kind == "counter": return [(0.1, "tick")]
    return []

def render(kind, t, p, mode="full"):
    """RGBA frame for an insert. full -> 1080x1920 opaque; card -> 1080x1920 transparent with a card in the upper half."""
    if mode == "full":
        stage = gradient(W_, H_).copy(); GENS[kind](stage, t, p, 1.0)
        # entry: quick zoom-settle so the cut feels like a transition, not a slideshow
        z = 1 + 0.08 * (1 - ease_out(t / 0.18)) + 0.05 * clamp(t / max(p.get("_dur", 2.0), 0.5))
        if z > 1.001:
            big = stage.resize((int(W_ * z), int(H_ * z)), Image.BILINEAR); ox, oy = (big.width - W_) // 2, (big.height - H_) // 2
            stage = big.crop((ox, oy, ox + W_, oy + H_))
        return stage
    cw, ch = 960, CARD_H; card = gradient(cw, ch).copy(); GENS[kind](card, t, p, 0.8)
    mk = Image.new("L", (cw, ch), 0); ImageDraw.Draw(mk).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=48, fill=255); card.putalpha(mk)
    ImageDraw.Draw(card).rounded_rectangle((0, 0, cw - 1, ch - 1), radius=48, outline=(255, 255, 255, 120), width=4)
    cs, pad = shadowed(card, blur=26, alpha=150, off=(0, 18))
    out = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); paste_scaled(out, cs, W_ / 2, CARD_Y, back(t / 0.28), ease_out(t / 0.12))
    return out
