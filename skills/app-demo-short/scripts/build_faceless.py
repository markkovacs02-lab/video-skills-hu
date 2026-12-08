#!/usr/bin/env python3
"""Template 3, faceless website-lead short (nexus 3233): no face, local TTS narration over scripted phone UI flows.

Narration = one local XTTS wav per sentence (trimmed, tempo-matched, joined with short gaps), timed word by word with
Whisper + the script. Each scene is a phone flow (an HTML page driven by tools/record_flow.cjs, event times taken from
the narration words) or the built-in CTA card. On top: eased zooms onto details, automatic punch-ins, whip transitions,
red circles / arrows / stickers placed from the recorder's element boxes, word captions, hook, ducked music, tap SFX.

Usage: build_faceless.py spec.json        (effects-pack venv: cv2, numpy, PIL)
Spec: jobs/faceless-oldal/spec.json. Times are phrases from the script ("at": "számot") or seconds.
Boxes: "r": "<data-r name>" (first visible position; "name@last" = last position) or "box": [x, y, w, h] frame fractions.
"""
import os, sys, math, re, json, hashlib, random, subprocess, urllib.parse
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/ai-promo-video-pipeline/scripts"))
from PIL import Image, ImageDraw, ImageFilter
import shortlib as L, mg
from ovl import pill_text, F_XB, F_SB, YEL, WHITE, BLACK

W_, H_, FPS = L.W_, L.H_, L.FPS
RED = (232, 34, 34, 255); GREEN = (22, 190, 80, 255)
TOOLS = os.path.dirname(os.path.abspath(__file__))
J = L.Job(sys.argv[1]); S = J.spec

# --- narration ------------------------------------------------------------------------------------------
voice, starts, owords = J.narration()
VT = L.dur(voice); T = round(VT + S.get("tail", 0.6), 3); NF = int(round(T * FPS))
L.log(f"narration {VT:.2f}s, sentences at {starts}, total {T:.2f}s")
at = J.when

# --- scenes -----------------------------------------------------------------------------------------------
class Scene:
    def __init__(self, c, a, b):
        self.c, self.a, self.b = c, a, b; self.kind = c.get("kind", "flow"); self.last = None; self.reader = None
        # zoom key: (t, z, rect name, cx, cy, fy = where the target lands on the frame (0.5 = centre), free = may show past the page edge)
        self.keys = sorted((at(z["at"]) + z.get("offset", -0.08), z.get("z", 1.0), z.get("r"), z.get("cx", 0.5), z.get("cy", 0.5), z.get("fy", 0.5), z.get("free", False))
                           for z in c.get("zoom", []))
        if self.kind == "flow": self.record()
    def record(self):
        ev = {"flow": self.c["flow"]}
        for k, v in self.c.get("events", {}).items():
            ev[k] = [round(at(x) - self.a, 3) for x in v] if isinstance(v, list) else round(at(v) - self.a, 3)
        url = "file://" + J.P(self.c["page"]) + "#" + urllib.parse.quote(json.dumps(ev, separators=(",", ":")))
        secs = round(self.b - self.a + 0.6, 2); h = hashlib.md5((url + str(secs) + str(os.path.getmtime(J.P(self.c["page"])))).encode()).hexdigest()[:10]
        self.src = J.W(f"flow_{self.c['flow']}_{h}.mp4")
        if not os.path.exists(self.src):
            L.log(f"recording flow {self.c['flow']} {secs}s {ev}")
            L.run(["node", os.path.join(TOOLS, "record_flow.cjs"), url, self.src, str(secs)], env={**os.environ, "NODE_PATH": os.path.expanduser("~/nexus_ai/node_modules")})
        self.rects = json.load(open(self.src.replace(".mp4", ".rects.json")))
        self.sw, self.sh = 780, 1386; self.k0 = W_ / self.sw
    def rect(self, name):
        n, _, which = name.partition("@"); r = self.rects[n]; return r["box_last"] if which == "last" else r["box"]
    def frame(self):
        if self.reader is None:
            self.reader = subprocess.Popen(["ffmpeg", "-v", "error", "-i", self.src, "-vf", f"fps={FPS},format=rgb24", "-f", "rawvideo", "-"],
                                           stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        b = self.reader.stdout.read(self.sw * self.sh * 3)
        if len(b) == self.sw * self.sh * 3: self.last = np.frombuffer(b, np.uint8).reshape(self.sh, self.sw, 3)
        return self.last
    def target(self, key):
        tk, z, r, cx, cy, fy, free = key
        if z <= 1.0: return (1.0, self.sw / 2, self.sh / 2, 0.5)
        if r: x, y, w, h = self.rect(r); cx, cy = x + w / 2, y + h / 2
        cx, cy = cx * self.sw, cy * self.sh
        if not free:          # keep the view inside the page
            sc = self.k0 * z; hw = W_ / 2 / sc
            cx = min(max(cx, hw), self.sw - hw); cy = min(max(cy, fy * H_ / sc), self.sh - (1 - fy) * H_ / sc)
        return (z, cx, cy, fy)
    def view(self, t):
        ident = (1.0, self.sw / 2, self.sh / 2, 0.5); cur = prev = ident; t_prev = self.a
        for key in self.keys:
            if t < key[0]: break
            prev, t_prev, cur = cur, key[0], self.target(key)
        k = mg.ease_in_out((t - t_prev) / 0.32) if t_prev > self.a else 1.0
        z, cx, cy, fy = (p + (c - p) * k for p, c in zip(prev, cur))
        return self.k0 * z * punch(t), cx, cy, fy
    def to_out(self, t, u, v):
        sc, cx, cy, fy = self.view(t); return W_ / 2 + (u * self.sw - cx) * sc, fy * H_ + (v * self.sh - cy) * sc
    def render(self, t):
        if self.kind == "cta": return cta_frame(self, t)
        fr = self.frame(); sc, cx, cy, fy = self.view(t)
        M = np.float32([[sc, 0, W_ / 2 - cx * sc], [0, sc, fy * H_ - cy * sc]])
        return cv2.warpAffine(fr, M, (W_, H_), flags=cv2.INTER_LINEAR if sc < 2.2 else cv2.INTER_CUBIC, borderValue=(246, 246, 248))

# automatic punch-ins: alternate 1.0 / 1.07 every ~2.4 s where no zoom key is close (ref1/ref2 rhythm)
PUNCH = []
def plan_punches(scenes):
    keys = [k[0] for s in scenes for k in s.keys] + [s.a for s in scenes]; t, on = 1.2, False
    while t < T - 0.8:
        if all(abs(t - k) > 0.7 for k in keys): on = not on; PUNCH.append((t, 1.07 if on else 1.0))
        t += S.get("punch_every", 2.4)
def punch(t):
    z, zp, tp = 1.0, 1.0, -9
    for tk, zk in PUNCH:
        if t < tk: break
        zp, z, tp = z, zk, tk
    return zp + (z - zp) * mg.ease_out((t - tp) / 0.1)

scenes, cfg = [], S["scenes"]
for i, c in enumerate(cfg):
    a = 0.0 if i == 0 else at(c["at"]) - 0.06
    b = T if i + 1 == len(cfg) else at(cfg[i + 1]["at"]) - 0.06
    scenes.append(Scene(c, a, b))
for s in scenes: L.log(f"scene {s.kind:4s} {s.a:6.2f}-{s.b:6.2f}s zoom keys {len(s.keys)}")
plan_punches(scenes)
def scene_at(t): return next((s for s in scenes if s.a <= t < s.b), scenes[-1])
WHIPS = [s.a for s in scenes[1:]] + [at(x) for x in S.get("whips", [])]      # hard cuts inside a flow get the whip too

# --- notes --------------------------------------------------------------------------------------------------
notes = []
for c in S.get("notes", []):
    a = at(c["at"]) + c.get("offset", -0.05); b = at(c["until"], after=a, end=True) if "until" in c else a + c.get("dur", 1.6)
    notes.append({**c, "a": round(a, 3), "b": round(b, 3)})
def wobble_ellipse(x0, y0, x1, y1, seed, turns=1.12, n=90):
    rnd = random.Random(seed); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; rx, ry = (x1 - x0) / 2 * 1.1 + 14, (y1 - y0) / 2 * 1.25 + 14
    ph = rnd.uniform(0, 2 * math.pi); pts = []
    for i in range(n + 1):
        a = ph + 2 * math.pi * turns * i / n; j = 1 + 0.05 * math.sin(3 * a + seed) + 0.03 * (i / n)
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a) * (1 - 0.06 * i / n)))
    return pts
def note_box(n, sc, t):
    if "box" in n and n.get("space") == "out": x, y, w, h = n["box"]; return x * W_, y * H_, (x + w) * W_, (y + h) * H_
    x, y, w, h = sc.rect(n["r"]) if "r" in n else n["box"]
    (X0, Y0), (X1, Y1) = sc.to_out(t, x, y), sc.to_out(t, x + w, y + h); return X0, Y0, X1, Y1
VIS = {}
def check_visible(n, x0, y0, x1, y1, cap):
    """QA: part of the note box off screen or under the caption pill."""
    area = max(1, (x1 - x0) * (y1 - y0))
    inside = max(0, min(x1, W_) - max(x0, 0)) * max(0, min(y1, H_) - max(y0, 0))
    hid = area - inside
    if cap: cx0, cy0, cx1, cy1 = cap; hid += max(0, min(x1, cx1) - max(x0, cx0)) * max(0, min(y1, cy1) - max(y0, cy0))
    VIS[id(n)] = (n, max(hid / area, VIS.get(id(n), (n, 0))[1]))
def draw_note(im, n, t, sc, cap):
    lt = t - n["a"]; d = ImageDraw.Draw(im); k = n["kind"]; col = GREEN if n.get("good") else RED
    if k in ("circle", "arrow", "x", "highlight"):
        x0, y0, x1, y1 = note_box(n, sc, t); check_visible(n, x0, y0, x1, y1, cap)
    if k == "circle":
        pts = wobble_ellipse(x0, y0, x1, y1, seed=int(n["a"] * 100)); m = max(2, int(len(pts) * mg.clamp(lt / 0.3)))
        d.line(pts[:m], fill=col, width=n.get("width", 12), joint="curve")
    elif k == "highlight":
        xe = x0 + (x1 - x0) * mg.ease_out(lt / 0.3); hl = Image.new("RGBA", im.size, (0, 0, 0, 0))
        ImageDraw.Draw(hl).rounded_rectangle((x0 - 8, y0 - 4, xe + 8, y1 + 4), radius=10, fill=(255, 214, 0, 105)); im.alpha_composite(hl)
    elif k == "arrow":      # hand-drawn arrow flying in from a side, tip at the box edge
        side = n.get("from", "below"); tx, ty = (x0 + x1) / 2, (y1 + 10 if side == "below" else y0 - 10)
        if side in ("left", "right"): tx, ty = (x0 - 10 if side == "left" else x1 + 10), (y0 + y1) / 2
        dx, dy = {"below": (0.25, 1), "above": (-0.25, -1), "left": (-1, 0.35), "right": (1, 0.35)}[side]
        Ln = n.get("len", 230); kk = mg.ease_out(lt / 0.25); sx, sy = tx + dx * Ln, ty + dy * Ln / max(1, abs(dy) if side in ("below", "above") else 1)
        ex, ey = sx + (tx - sx) * kk, sy + (ty - sy) * kk
        d.line([(sx, sy), (ex, ey)], fill=col, width=14)
        ang = math.atan2(ey - sy, ex - sx)
        for s_ in (-1, 1): d.line([(ex, ey), (ex - 52 * math.cos(ang + s_ * 0.55), ey - 52 * math.sin(ang + s_ * 0.55))], fill=col, width=14)
        n["_lab"] = (sx, sy + (40 if side == "below" else -40))
    elif k == "x":
        kk = mg.clamp(lt / 0.22); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; r = max(x1 - x0, y1 - y0) / 2 * 0.8
        d.line([(cx - r, cy - r), (cx - r + 2 * r * kk, cy - r + 2 * r * kk)], fill=col, width=16)
        if lt > 0.22: k2 = mg.clamp((lt - 0.22) / 0.22); d.line([(cx + r, cy - r), (cx + r - 2 * r * k2, cy - r + 2 * r * k2)], fill=col, width=16)
    elif k == "sticker":
        em = mg.emoji(n.get("emoji", "😱"), n.get("size", 210)).rotate(math.sin(lt * 12) * 8 * (1 - mg.clamp(lt / 0.8)), resample=Image.BICUBIC, expand=True)
        x, y = n.get("pos", [0.8, 0.3]); mg.paste_scaled(im, em, x * W_, y * H_, mg.back(lt / 0.25, 2.6))
        if n.get("text") and lt > 0.15:
            tx = pill_text(n["text"], size=58, fill=BLACK, bg=YEL, fpath=F_XB, padx=24, pady=6, radius=22).rotate(n.get("rot", 6), expand=True, resample=Image.BICUBIC)
            mg.paste_scaled(im, tx, x * W_, y * H_ + em.height / 2 + 40, mg.back((lt - 0.15) / 0.25))
    elif k == "tag":
        tg = pill_text(n["text"], size=n.get("size", 60), fill=n.get("fg", WHITE), bg=tuple(n.get("bg", RED)), fpath=F_XB, padx=28, pady=10, radius=30)
        tg = tg.rotate(n.get("rot", -4), expand=True, resample=Image.BICUBIC); x, y = n.get("pos", [0.5, 0.5])
        mg.paste_scaled(im, tg, x * W_, y * H_, mg.back(lt / 0.25))
    if n.get("label") and k in ("circle", "arrow", "x") and lt > 0.25:
        lb = pill_text(n["label"], size=54, fill=WHITE, bg=col, fpath=F_XB, padx=24, pady=8, radius=24).rotate(-4, expand=True, resample=Image.BICUBIC)
        if "lpos" in n: lx, ly = n["lpos"][0] * W_, n["lpos"][1] * H_
        elif k == "arrow": lx, ly = n["_lab"]
        else: lx, ly = (x0 + x1) / 2, (y1 + 70 if y1 + 140 < H_ * 0.74 else y0 - 70)
        lx = min(max(lx, lb.width / 2 + 20), W_ - lb.width / 2 - 20)
        mg.paste_scaled(im, lb, lx, ly, mg.back((lt - 0.25) / 0.25))

# --- captions + hook --------------------------------------------------------------------------------------------
cs = S.get("captions", {}); NW = cs.get("words_per_line", 3); KEYS = set(L.norm(k) for k in cs.get("keys", []))
CAP_FROM = at(cs.get("from", 0.0)); CAP_UNTIL = at(cs["until"]) if "until" in cs else 1e9; CAP_Y = sorted((at(m["at"]) - 0.06, m["y"]) for m in cs.get("y", [{"at": 0.0, "y": 0.8}]))
# never end a chunk on a negation / article / conjunction: "NEM | BIZTONSÁGOS" would read as the opposite (nexus 3235)
NO_END = {"nem", "sem", "se", "ne", "nincs", "a", "az", "egy", "és", "de", "ha", "hogy", "be", "ki", "meg"}
groups, g = [], []
cwords = [w for w in owords if w["t0"] >= CAP_FROM - 0.05]
for i, w in enumerate(cwords):
    g.append(w); nxt = cwords[i + 1] if i + 1 < len(cwords) else None
    brk = len(g) >= NW or re.search(r"[.,?!:]$", w["w"]) or not nxt or nxt["t0"] - w["t1"] > 0.25
    if brk and nxt and L.norm(w["w"]) in NO_END and len(g) < NW + 2 and not re.search(r"[.,?!:]$", w["w"]): brk = False
    if brk: groups.append(g); g = []
if cs.get("chunks"):        # explicit chunking from the spec ("a b | c d e | ..."), word counts must match the captioned words
    sizes = [len(c.split()) for c in cs["chunks"].split("|")]
    if sum(sizes) != len(cwords): sys.exit(f"captions.chunks has {sum(sizes)} words, narration {len(cwords)}")
    groups, k_ = [], 0
    for n_ in sizes: groups.append(cwords[k_:k_ + n_]); k_ += n_
capcache = {}
def caption(t):
    gi = None
    for k_, g_ in enumerate(groups):
        if g_[0]["t0"] <= t + 0.02: gi = k_
        else: break
    if gi is None or t > groups[gi][-1]["t1"] + 0.4 or t >= CAP_UNTIL: return None
    g_ = groups[gi]; wi = max(j for j, w in enumerate(g_) if w["t0"] <= t + 0.02)
    if (gi, wi) not in capcache:
        txt = " ".join(re.sub(r"[.,?!;:]", "", w["w"]) for w in g_).upper()
        capcache[(gi, wi)] = pill_text(txt, size=66, fill=WHITE, bg=(0, 0, 0, 185), fpath=F_XB, highlight=wi,
                                       hl_color=((34, 197, 94, 255) if L.norm(g_[wi]["w"]) in KEYS else YEL), max_w=960)
    age = t - g_[0]["t0"]; s = 1.0 if age > 0.12 else (0.8 + 0.3 * age / 0.08 if age < 0.08 else 1.1 - 0.1 * (age - 0.08) / 0.04)
    y = [y for (tk, y) in CAP_Y if tk <= t][-1] if any(tk <= t for tk, _ in CAP_Y) else 0.8
    return capcache[(gi, wi)], y * H_, s
hook = None; HK = S.get("hook")
if HK:
    imgs = [pill_text(l, size=HK.get("size", 92), fill=BLACK, bg=YEL, fpath=F_XB, padx=34, pady=10, radius=26, max_w=1000) for l in HK["lines"]]
    hook = Image.new("RGBA", (max(i.width for i in imgs), sum(i.height for i in imgs) - 20 * (len(imgs) - 1)), (0, 0, 0, 0)); y = 0
    for i in imgs: hook.alpha_composite(i, ((hook.width - i.width) // 2, y)); y += i.height - 20
    HOOK_B = at(HK.get("until", "s2")) - 0.05; HOOK_Y = HK.get("y", 0.6)

# --- CTA card (last scene) ---------------------------------------------------------------------------------------
CT = S.get("cta", {})
def cta_assets(sc):
    if hasattr(sc, "_bg"): return
    first = next(s for s in scenes if s.kind == "flow")
    fr = subprocess.check_output(["ffmpeg", "-v", "error", "-ss", "0.5", "-i", first.src, "-frames:v", "1", "-vf", "format=rgb24", "-f", "rawvideo", "-"])
    old = Image.frombuffer("RGB", (780, 1386), fr).resize((W_, H_), Image.LANCZOS)
    sc._bg = np.asarray(old.filter(ImageFilter.GaussianBlur(26)), np.float32) * 0.32
    th = old.resize((430, 764), Image.LANCZOS).convert("RGBA"); fr_ = Image.new("RGBA", (th.width + 20, th.height + 20), (255, 255, 255, 255))
    fr_.paste(th, (10, 10)); sc._thumb = mg.shadowed(fr_)[0].rotate(-5, expand=True, resample=Image.BICUBIC)
    sc._q = pill_text(CT.get("q", "Ilyen a te oldalad is?"), size=64, fill=WHITE, bg=None, fpath=F_XB)
def cta_frame(sc, t):
    cta_assets(sc); lt = t - sc.a; ov = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    k = mg.back(lt / 0.35); th = sc._thumb
    mg.paste_scaled(ov, th, W_ * 0.5, H_ * 0.31, 0.92 * k)                      # the old site as a small tilted card
    if lt > 0.35: mg.paste_scaled(ov, sc._q, W_ / 2, H_ * 0.06, mg.back((lt - 0.35) / 0.25))
    tk = at(CT.get("word_at", "kommentbe")) - sc.a
    if lt > tk - 0.3:     # comment bubble with typing, then the big keyword
        kb = mg.back((lt - tk + 0.3) / 0.3); bub = Image.new("RGBA", (860, 190), (0, 0, 0, 0)); bd = ImageDraw.Draw(bub)
        bd.rounded_rectangle((0, 0, 859, 189), radius=40, fill=(255, 255, 255, 250))
        bd.ellipse((30, 45, 130, 145), fill=(249, 115, 22, 255)); bd.text((80, 95), "?", font=mg.font(F_XB, 60), fill=WHITE, anchor="mm")
        bd.text((160, 30), "Írd kommentbe:", font=mg.font(F_SB, 40), fill=(110, 110, 110))
        word = CT.get("word", "OLDAL"); nch = int(mg.clamp((lt - tk) / 0.45) * len(word))
        bd.text((160, 80), word[:nch] + ("|" if nch < len(word) else ""), font=mg.font(F_XB, 76), fill=(17, 17, 17))
        mg.paste_scaled(ov, bub, W_ / 2, H_ * 0.63, kb)
    wk = at(CT.get("big_at", "oldal")) - sc.a
    if lt > wk:
        big = pill_text(CT.get("word", "OLDAL"), size=190, fill=BLACK, bg=YEL, fpath=F_XB, padx=60, pady=10, radius=50).rotate(-3, expand=True, resample=Image.BICUBIC)
        mg.paste_scaled(ov, big, W_ / 2, H_ * 0.76, mg.back((lt - wk) / 0.3, 2.4))
    fk = at(CT.get("free_at", "ingyen")) - sc.a
    if lt > fk:
        fp = pill_text(CT.get("free", "INGYEN MEGNÉZEM"), size=62, fill=WHITE, bg=GREEN, fpath=F_XB, padx=32, pady=12, radius=34)
        mg.paste_scaled(ov, fp, W_ / 2, H_ * 0.875, mg.back((lt - fk) / 0.28))
    o = np.asarray(ov, np.float32); a = o[..., 3:4] / 255.0
    return sc._bg * (1 - a) + o[..., :3] * a

# --- render loop --------------------------------------------------------------------------------------------------
def hblur(img, amt):
    k = int(amt) | 1
    return cv2.blur(img, (k, 1)) if k > 2 else img
vtmp = J.W("final_v.mp4")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p", vtmp], stdin=subprocess.PIPE)
SCENE_STARTS = [s.a for s in scenes]
cur, held, last_base = None, None, None
for i in range(NF):
    t = i / FPS; sc = scene_at(t)
    base = sc.render(t).astype(np.float32)
    if sc is not cur: held, cur = last_base, sc          # frozen last frame of the outgoing scene
    out = base
    if sc.a > 0 and t - sc.a < 0.24 and held is not None:   # whip: old frame slides out left, new one slides in, motion blur
        k = mg.ease_in_out((t - sc.a) / 0.24); sh = int(W_ * k); bl = 90 * math.sin(math.pi * k)
        comb = np.empty_like(out); comb[:, :W_ - sh] = held[:, sh:]; comb[:, W_ - sh:] = base[:, :sh]
        out = hblur(comb, bl)
    else:
        for w in WHIPS:
            if 0 <= t - w < 0.18 and w not in SCENE_STARTS:   # hard cut inside a flow: blur + small shove
                k = (t - w) / 0.18; out = hblur(np.roll(out, int(-80 * (1 - k)), axis=1), 70 * (1 - k))
    last_base = base
    ov = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    c_ = None
    if not (hook is not None and t < HOOK_B) and not any(n["a"] <= t < n["b"] and n.get("hide_captions") for n in notes):
        c_ = caption(t)
    cap_box = (W_ / 2 - c_[0].width / 2, c_[1] - c_[0].height / 2, W_ / 2 + c_[0].width / 2, c_[1] + c_[0].height / 2) if c_ else None
    for n in notes:
        if n["a"] <= t < n["b"]: draw_note(ov, n, t, sc, cap_box)
    if sc.c.get("label") and t - sc.a < sc.c.get("label_dur", 1.6):
        good = sc.c.get("good"); lb = pill_text(sc.c["label"], size=60, fill=BLACK if good else WHITE, bg=YEL if good else RED, fpath=F_XB, padx=30, pady=8, radius=28)
        lx, ly = sc.c.get("label_pos", [0.5, 0.44]); mg.paste_scaled(ov, lb, lx * W_, ly * H_, mg.back((t - sc.a - 0.15) / 0.25))
    if c_: mg.paste_scaled(ov, c_[0], W_ / 2, c_[1], c_[2])
    if hook is not None and t < HOOK_B:
        hs = 1.0 if t > 0.16 else (0.7 + 0.45 * t / 0.1 if t < 0.1 else 1.15 - 0.15 * (t - 0.1) / 0.06)
        mg.paste_scaled(ov, hook, W_ / 2, HOOK_Y * H_, hs)
    o = np.asarray(ov, dtype=np.float32); a = o[..., 3:4] / 255.0
    out = out * (1 - a) + o[..., :3] * a
    enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close()
if enc.wait() != 0: sys.exit("video encode failed")

# --- audio + mux + QA ------------------------------------------------------------------------------------------------
def synth_ring(p):      # phone ringback for the call screen (two-tone 425 Hz pulses, EU style)
    if os.path.exists(p): return
    import wave, struct
    sr = 48000; smp = [(0.35 * math.sin(2 * math.pi * 425 * i / sr) if (i / sr) % 1.4 < 1.0 else 0.0) * min(1, (i / sr) * 40) for i in range(int(sr * 2.4))]
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b"".join(struct.pack("<h", int(s * 32000)) for s in smp))
L.SFXF["ring"] = os.path.join(L.SYNTH, "ring425.wav"); L.SFXDB["ring"] = -26; synth_ring(L.SFXF["ring"])
ev = [("pop", 0.0)] if hook is not None else []
ev += [("whoosh", s.a - 0.1) for s in scenes[1:]] + [("whoosh2", w - 0.05) for w in WHIPS if w not in SCENE_STARTS]
for s in scenes:
    ev += [("whoosh2", k[0]) for k in s.keys if k[1] > 1.0]
    for k, v in s.c.get("events", {}).items():
        for x in (v if isinstance(v, list) else [v]):
            snd = s.c.get("sfx", {}).get(k)
            if snd: ev.append((snd, at(x)))
NSFX = {"circle": "scribble", "highlight": "scribble", "arrow": "whoosh2", "x": "hit", "sticker": "hit", "tag": "pop"}
for n in notes:
    if n.get("sfx", NSFX.get(n["kind"])): ev.append((n.get("sfx", NSFX[n["kind"]]), n["a"]))
ev += [(e["sfx"], at(e["at"])) for e in S.get("sfx", [])]
mix = J.W("mix.wav"); ev = J.mix_audio(voice, T, ev, mix)
L.run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", J.out])
sheet = J.out.replace(".mp4", "_contact.jpg"); J.contact_sheet(J.out, sheet, n=25)
I, pk = J.loudness(J.out)
changes = sorted(set([s.a for s in scenes] + [n["a"] for n in notes] + [k[0] for s in scenes for k in s.keys] + [p[0] for p in PUNCH] + WHIPS))
gaps = [round(b - a, 2) for a, b in zip([0.0] + changes, changes + [T])]
rep = [f"# Faceless build report\n\nOutput: `{J.out}`  \nContact sheet: `{sheet}`\n\n",
       f"Narration {VT:.1f}s + tail = **{T:.1f}s**; loudness I={I} LUFS, TP={pk} dBFS\n\n",
       f"Visual changes: {len(changes)} (scenes {len(scenes)}, notes {len(notes)}, zooms {sum(len(s.keys) for s in scenes)}, punches {len(PUNCH)}), "
       f"mean gap {T / max(1, len(changes) + 1):.2f}s, longest static {max(gaps):.2f}s; SFX {len(ev)}\n\n",
       "## Caption chunks\n\n" + " | ".join(" ".join(w["w"] for w in g_) for g_ in groups) + "\n\n## Words\n\n" + " ".join(f"{w['w']}({w['t0']:.2f})" for w in owords) + "\n\n## Timeline\n\n",
       "\n".join(f"- {s.a:6.2f}-{s.b:.2f}s {s.kind} {s.c.get('flow', '')} {s.c.get('label', '')}" for s in scenes) + "\n",
       "\n".join(f"- {n['a']:6.2f}-{n['b']:.2f}s {n['kind']} {n.get('label') or n.get('text') or n.get('emoji') or n.get('r', '')}" for n in notes) + "\n",
       "\n## Note visibility (off screen or under the caption)\n\n" + "\n".join(
           f"- {n['kind']} at {n['a']:.2f}s {n.get('label', n.get('r', ''))}: {'OK' if f <= 0.05 else 'HIDDEN %d %%' % (f * 100)}" for n, f in VIS.values()) + "\n"]
open(J.out.replace(".mp4", "_report.md"), "w").write("".join(rep))
for n, f in VIS.values():
    if f > 0.05: L.log(f"WARNING note {n['kind']} at {n['a']:.2f}s is {int(f * 100)} % hidden")
L.log("FINAL", J.out, f"{T:.2f}s | sheet", sheet)
