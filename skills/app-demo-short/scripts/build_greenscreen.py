#!/usr/bin/env python3
"""Template 2, "green screen over screen recording" (ref3 @vibha.in.progress style) for website leads.

Gazda is cut out (MediaPipe person segmentation from the vetted effects pack) and stands at the bottom of the frame;
behind him runs a real phone screen recording (old site -> new site) with a drawn browser bar ("Nem biztonságos" / lock),
hand-drawn red circles, marker highlights, a "NEM GYORSÍTVA!" tag, emoji stickers, a big number and zooms onto details.
Same clean-up as build_short.py (Whisper cut, retakes, word captions, ducked music, SFX, CTA).

Usage: build_greenscreen.py spec.json [--transcribe-only]   (runs on the effects-pack venv: mediapipe, cv2)
Spec: see tools/greenscreen_template.json. Boxes are fractions of the screen recording frame (x, y, w, h);
"space": "out" = fractions of the 1080x1920 output instead.
"""
import os, sys, math, re, random, subprocess
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/ai-promo-video-pipeline/scripts"))
sys.path.insert(0, os.path.expanduser("~/.claude/skills/effects/scripts"))
from PIL import Image, ImageDraw, ImageFont
import shortlib as L, mg
from ovl import pill_text, cta_card, F_XB, F_SB, YEL, WHITE, BLACK
import fx   # vetted effects pack: Tracker (selfie segmenter + YuNet face), read_frames

W_, H_, FPS = L.W_, L.H_, L.FPS
BAR = 150                     # drawn phone status + URL bar height
RED = (232, 34, 34, 255)
J = L.Job(sys.argv[1]); S = J.spec
# nexus 3228 / ref3: the speaker is small and in a corner, the site keeps the top ~62 % at full width
PERSON = {"scale": 0.38, "outline": 6, "corner": "right", "margin": 18, **S.get("person", {})}
SITE_H = 0.62                                   # notes must land above this line and outside the person box
_pw, _ph = int(W_ * PERSON["scale"]), int(H_ * PERSON["scale"])
PX = W_ - _pw - PERSON["margin"] if PERSON["corner"] == "right" else PERSON["margin"]
PBOX = (PX, H_ - _ph, PX + _pw, H_)             # person layer rectangle in the output
ZONE_X = (PERSON["margin"] + PX) / 2 if PERSON["corner"] == "right" else (PX + _pw + W_) / 2   # free bottom area centre
ZONE_W = W_ - _pw - 3 * PERSON["margin"]

# --- clean-up + timing ------------------------------------------------------------------------------
face = J.normalize_faces(); words = J.transcribe(face); segs, status = J.auto_edit(words); J.apply_script(words, status)
if "--transcribe-only" in sys.argv:
    for w, s in zip(words, status): print(f"{w['s']:7.2f} {w['e']:7.2f} {s:7s} {w['w']:22s} -> {w['t']}")
    sys.exit(0)
face_cut, wmap, total, jumps = J.render_face_cut(face, segs)
nfr = int(round(L.dur(face_cut) * FPS)); total = nfr / FPS
owords = [{"w": words[i]["t"], "t0": round(words[i]["s"] + wmap[i], 3), "t1": round(words[i]["e"] + wmap[i], 3)} for i in sorted(wmap)]
L.log(f"cut: {L.dur(face):.1f}s -> {total:.1f}s, {len(segs)} segments")
cta = S.get("cta"); cta_d = cta.get("dur", 3.0) if cta else 0.0; T = total + cta_d; NF = int(round(T * FPS))

# --- scenes (screen recordings) ---------------------------------------------------------------------
class Scene:
    def __init__(self, c, a, b):
        self.c, self.a, self.b = c, a, b; self.src = J.P(c["src"])
        self.sw, self.sh = [int(x) for x in subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", self.src]).decode().strip().split("x")[:2]]
        self.k0 = W_ / self.sw; self.n = int(round((b - a) * FPS)) + 2; self.reader = None; self.last = None
        self.bar = browser_bar(c.get("bar", {}))
        self.keys = []                          # absolute-time zoom keys: (t, z, cx, cy)
        for z in c.get("zoom", []):
            t = z["at"] if isinstance(z["at"], (int, float)) else J.find_phrase(owords, z["at"], after=a)
            if t is not None: self.keys.append((t + z.get("offset", -0.1), z.get("z", 1.0), z.get("cx", 0.5), z.get("cy", None)))
        self.keys.sort()
    def frame(self):
        if self.reader is None:
            vf = f"fps={FPS},scale={self.sw}:{self.sh},format=rgb24"
            self.reader = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(self.c.get("src_in", 0.0)), "-i", self.src, "-vf", vf,
                                            "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        b = self.reader.stdout.read(self.sw * self.sh * 3)
        if len(b) == self.sw * self.sh * 3: self.last = np.frombuffer(b, np.uint8).reshape(self.sh, self.sw, 3)
        return self.last                    # past the end of the clip: hold the last frame
    def view(self, t):
        """Current (z, cx_px, cy_px) of the content: identity = full width, top anchored under the bar."""
        hc = H_ - BAR; ident = (1.0, self.sw / 2, hc / 2 / self.k0)
        cur = ident; prev = ident; t_prev = self.a
        for (tk, z, cx, cy) in self.keys:
            if t < tk: break
            prev, t_prev = cur, tk
            cur = ident if z <= 1.0 else (z, cx * self.sw, (cy if cy is not None else 0.5) * self.sh)
        k = mg.ease_in_out((t - t_prev) / 0.45) if t_prev > self.a else 1.0
        z = prev[0] + (cur[0] - prev[0]) * k; cx = prev[1] + (cur[1] - prev[1]) * k; cy = prev[2] + (cur[2] - prev[2]) * k
        sc = self.k0 * z; half_w, half_h = W_ / 2 / sc, hc / 2 / sc        # clamp the view inside the content
        cx = min(max(cx, half_w), self.sw - half_w); cy = min(max(cy, half_h), max(half_h, self.sh - half_h))
        return sc, cx, cy
    def to_out(self, t, u, v):
        sc, cx, cy = self.view(t); return W_ / 2 + (u * self.sw - cx) * sc, BAR + (H_ - BAR) / 2 + (v * self.sh - cy) * sc
    def render(self, t):
        fr = self.frame(); sc, cx, cy = self.view(t); hc = H_ - BAR
        M = np.float32([[sc, 0, W_ / 2 - cx * sc], [0, sc, hc / 2 - cy * sc]])
        content = cv2.warpAffine(fr, M, (W_, hc), flags=cv2.INTER_LINEAR if sc < 1.6 else cv2.INTER_CUBIC, borderValue=(245, 245, 245))
        out = np.empty((H_, W_, 3), np.uint8); out[:BAR] = self.bar; out[BAR:] = content
        return out

def browser_bar(cfg):
    im = Image.new("RGB", (W_, BAR), (246, 246, 248)); d = ImageDraw.Draw(im)
    d.text((54, 14), "9:41", font=mg.font(mg.F_B, 34), fill=(17, 17, 17))
    d.rounded_rectangle((W_ - 120, 24, W_ - 62, 50), radius=8, outline=(17, 17, 17), width=3); d.rectangle((W_ - 116, 28, W_ - 80, 46), fill=(17, 17, 17))
    d.rounded_rectangle((40, 66, W_ - 40, 136), radius=35, fill=(229, 229, 234))
    url = cfg.get("url", "")
    if cfg.get("secure", True):
        lk = mg.emoji("🔒", 34); im.paste(lk, (70, 84), lk); d.text((116, 78), url, font=mg.font(mg.F_SB, 36), fill=(30, 30, 30))
    else:
        wr = mg.emoji("⚠️", 36); im.paste(wr, (66, 83), wr)
        d.text((112, 78), "Nem biztonságos", font=mg.font(mg.F_B, 36), fill=(200, 30, 30))
        x = 112 + mg.font(mg.F_B, 36).getlength("Nem biztonságos") + 18; d.text((x, 78), "|  " + url, font=mg.font(mg.F_SB, 36), fill=(90, 90, 90))
    return np.asarray(im)

scenes = []
sc_cfg = S.get("scenes", [])
for i, c in enumerate(sc_cfg):
    a = c["at"] if isinstance(c["at"], (int, float)) else J.find_phrase(owords, c["at"])
    if a is None: L.log(f"WARNING scene phrase not found: {c['at']!r}"); continue
    scenes.append([max(0.0, a - 0.1), c])
scenes = [Scene(c, a, (scenes[k + 1][0] if k + 1 < len(scenes) else total)) for k, (a, c) in enumerate(scenes)]
for s in scenes: L.log(f"scene {s.a:6.2f}-{s.b:6.2f}s {os.path.basename(s.src)} zoom keys {len(s.keys)}")
def scene_at(t):
    for s in scenes:
        if s.a <= t < s.b: return s
    return None

# --- notes (annotations) ---------------------------------------------------------------------------
notes = []
for c in S.get("notes", []):
    ab = J.anchor(owords, c, total, c.get("dur", 1.8))
    if ab: notes.append({**c, "a": ab[0], "b": ab[1]})
for n in notes: L.log(f"note {n['kind']:9s} {n['a']:6.2f}-{n['b']:6.2f}s")

def wobble_ellipse(x0, y0, x1, y1, seed, turns=1.12, n=90):
    rnd = random.Random(seed); cx, cy = (x0 + x1) / 2, (y0 + y1) / 2; rx, ry = (x1 - x0) / 2 * 1.12, (y1 - y0) / 2 * 1.3
    ph = rnd.uniform(0, 2 * math.pi); pts = []
    for i in range(n + 1):
        a = ph + 2 * math.pi * turns * i / n; j = 1 + 0.05 * math.sin(3 * a + seed) + 0.03 * (i / n)
        pts.append((cx + rx * j * math.cos(a), cy + ry * j * math.sin(a) * (1 - 0.06 * i / n)))
    return pts

def draw_note(im, n, t, sc):
    lt = t - n["a"]; d = ImageDraw.Draw(im); k = n["kind"]
    def box_out():
        x, y, w, h = n["box"]
        if n.get("space") == "out" or sc is None: return x * W_, y * H_, (x + w) * W_, (y + h) * H_
        (X0, Y0), (X1, Y1) = sc.to_out(t, x, y), sc.to_out(t, x + w, y + h); return X0, Y0, X1, Y1
    if k == "circle":
        x0, y0, x1, y1 = box_out(); check_visible(n, x0, y0, x1, y1); pts = wobble_ellipse(x0, y0, x1, y1, seed=int(n["a"] * 100))
        m = max(2, int(len(pts) * mg.clamp(lt / 0.38)))
        d.line(pts[:m], fill=RED, width=n.get("width", 11), joint="curve")
        if n.get("label") and lt > 0.35:
            lb = pill_text(n["label"], size=50, fill=WHITE, bg=RED, fpath=F_XB, padx=24, pady=8, radius=24).rotate(-4, expand=True, resample=Image.BICUBIC)
            lx = min(max((x0 + x1) / 2, lb.width / 2 + 20), W_ - lb.width / 2 - 20); ly = y1 + 50 if y1 + 120 < H_ * 0.62 else y0 - 60
            mg.paste_scaled(im, lb, lx, ly, mg.back((lt - 0.35) / 0.25))
    elif k == "highlight":
        x0, y0, x1, y1 = box_out(); check_visible(n, x0, y0, x1, y1); xe = x0 + (x1 - x0) * mg.ease_out(lt / 0.3)
        hl = Image.new("RGBA", im.size, (0, 0, 0, 0)); ImageDraw.Draw(hl).rounded_rectangle((x0, y0, xe, y1), radius=10, fill=(255, 214, 0, 110)); im.alpha_composite(hl)
    elif k == "tag":
        tg = pill_text(n["text"], size=54, fill=(20, 220, 90, 255), bg=(0, 0, 0, 200), fpath=F_XB, padx=26, pady=10, radius=30, max_w=ZONE_W)
        mg.paste_scaled(im, tg, ZONE_X, n.get("y", 0.69) * H_, mg.back(lt / 0.25))
    elif k == "sticker":
        em = mg.emoji(n.get("emoji", "😱"), n.get("size", 230)).rotate(math.sin(lt * 12) * 8 * (1 - mg.clamp(lt / 0.8)), resample=Image.BICUBIC, expand=True)
        x, y = n.get("pos", [0.8, 0.3]); mg.paste_scaled(im, em, x * W_, y * H_, mg.back(lt / 0.25, 2.6))
        if n.get("text") and lt > 0.15:
            tx = pill_text(n["text"], size=54, fill=BLACK, bg=YEL, fpath=F_XB, padx=24, pady=6, radius=22).rotate(6, expand=True, resample=Image.BICUBIC)
            mg.paste_scaled(im, tx, x * W_, y * H_ + 150, mg.back((lt - 0.15) / 0.25))
    elif k == "bignum":
        m_ = re.match(r"(\d+)(.*)", n["text"]); txt = n["text"]
        if m_: txt = f"{int(round(int(m_.group(1)) * mg.ease_out(lt / 0.6)))}{m_.group(2)}"
        f = mg.font(F_XB, n.get("size", 150)); tw = f.getlength(txt); asc, des = f.getmetrics()
        card = Image.new("RGBA", (int(tw + 120), asc + des + 60), (0, 0, 0, 0)); cd = ImageDraw.Draw(card)
        cd.rounded_rectangle((0, 0, card.width - 1, card.height - 1), radius=40, fill=(255, 214, 0, 255)); cd.text((60, 20), txt, font=f, fill=(17, 17, 17))
        cx = n.get("x", ZONE_X / W_) * W_; cy = n.get("y", 0.70) * H_; mg.paste_scaled(im, card, cx, cy, mg.back(lt / 0.3, 2.2))
        if n.get("sub") and lt > 0.3:
            sb = pill_text(n["sub"], size=54, fill=WHITE, bg=(0, 0, 0, 200), fpath=F_XB, padx=26, pady=10, radius=30, max_w=ZONE_W)
            mg.paste_scaled(im, sb, cx, cy + card.height / 2 + 55, mg.back((lt - 0.3) / 0.25))

# --- captions + hook --------------------------------------------------------------------------------
cs = S.get("captions", {}); NW = cs.get("words_per_line", 3); KEYS = set(L.norm(k) for k in cs.get("keys", []))
groups, g = [], []
cwords = [w for w in owords if w["w"]]
for i, w in enumerate(cwords):
    g.append(w); nxt = cwords[i + 1] if i + 1 < len(cwords) else None
    if len(g) == NW or re.search(r"[.,?!:]$", w["w"]) or not nxt or nxt["t0"] - w["t1"] > 0.25: groups.append(g); g = []
capcache = {}
def caption(t, y):
    gi = None
    for k_, g_ in enumerate(groups):
        if g_[0]["t0"] <= t + 0.02: gi = k_
        else: break
    if gi is None or t > groups[gi][-1]["t1"] + 0.5: return None
    g_ = groups[gi]; wi = max(j for j, w in enumerate(g_) if w["t0"] <= t + 0.02)
    if (gi, wi, y > H_ * 0.7) not in capcache:
        txt = " ".join(re.sub(r"[.,?!;:]", "", w["w"]) for w in g_).upper()
        capcache[(gi, wi, y > H_ * 0.7)] = pill_text(txt, size=60 if y > H_ * 0.7 else 64, fill=WHITE, bg=(0, 0, 0, 175), fpath=F_XB, highlight=wi,
                                       hl_color=((34, 197, 94, 255) if L.norm(g_[wi]["w"]) in KEYS else YEL), max_w=ZONE_W if y > H_ * 0.7 else 980)
    age = t - g_[0]["t0"]; s = 1.0 if age > 0.12 else (0.8 + 0.3 * age / 0.08 if age < 0.08 else 1.1 - 0.1 * (age - 0.08) / 0.04)
    return capcache[(gi, wi, y > H_ * 0.7)], y, s
hook = None
if S.get("hook"):
    wds = S["hook"]["text"].split(); half = (len(wds) + 1) // 2
    lines = [" ".join(wds[:half]), " ".join(wds[half:])] if len(wds) > 3 else [S["hook"]["text"]]
    imgs = [pill_text(l, size=90, fill=BLACK, bg=YEL, fpath=F_XB, padx=34, pady=10, radius=26, max_w=980) for l in lines]
    hook = Image.new("RGBA", (max(i.width for i in imgs), sum(i.height for i in imgs) - 20 * (len(imgs) - 1)), (0, 0, 0, 0)); y = 0
    for i in imgs: hook.alpha_composite(i, ((hook.width - i.width) // 2, y)); y += i.height - 20
HOOK_D = S.get("hook", {}).get("dur", scenes[0].a if scenes else 2.0)

# --- person cut-out ---------------------------------------------------------------------------------
AW, AH = 540, 960
trk = fx.Tracker(AW, AH)
def person_layer(frame, i):
    small = cv2.resize(frame, (AW, AH), interpolation=cv2.INTER_AREA); m, _ = trk(small, int(i * 1000 / FPS))
    m = cv2.resize(m, (W_, H_), interpolation=cv2.INTER_LINEAR).astype(np.float32) / 255.0
    s = PERSON["scale"]; pw, ph = int(W_ * s), int(H_ * s)
    fr_s = cv2.resize(frame, (pw, ph), interpolation=cv2.INTER_AREA); m_s = cv2.resize(m, (pw, ph), interpolation=cv2.INTER_AREA)
    ring = cv2.dilate((m_s > 0.5).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (PERSON["outline"] * 2 + 1,) * 2)).astype(np.float32)
    ring = cv2.GaussianBlur(ring, (0, 0), 1.2)
    shadow = cv2.GaussianBlur(ring, (0, 0), 18) * 0.45
    return fr_s, m_s, ring, shadow, (PX, H_ - ph)
def composite(bg, layer):
    fr_s, m_s, ring, shadow, (x, y) = layer; ph, pw = m_s.shape; out = bg.astype(np.float32)
    reg = out[y:y + ph, x:x + pw]
    reg *= (1 - shadow[..., None]); reg[:] = reg * (1 - ring[..., None]) + 255 * ring[..., None]
    reg[:] = reg * (1 - m_s[..., None]) + fr_s.astype(np.float32) * m_s[..., None]
    return out

# --- render loop -------------------------------------------------------------------------------------
_r = np.clip((np.arange(H_ - int(H_ * SITE_H) + 60) - 60) / 140.0, 0, 1)
SHADE = (1 - 0.72 * _r)[:, None, None].astype(np.float32)
VIS = {}                                         # note visibility QA: id -> worst overlap with the person / the panel
def check_visible(n, x0, y0, x1, y1):
    ox = max(0, min(x1, PBOX[2]) - max(x0, PBOX[0])) * max(0, min(y1, PBOX[3]) - max(y0, PBOX[1]))
    below = max(0, y1 - H_ * SITE_H) * (x1 - x0)
    frac = (ox + below) / max(1, (x1 - x0) * (y1 - y0)); k_ = id(n); VIS[k_] = (n, max(frac, VIS.get(k_, (n, 0))[1]))
cta_img = np.asarray(cta_card(cta["lines"]).convert("RGB")) if cta else None
vtmp = J.W("final_v.mp4")
enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W_}x{H_}", "-r", str(FPS), "-i", "-",
                        "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-pix_fmt", "yuv420p", vtmp], stdin=subprocess.PIPE)
faces = fx.read_frames(face_cut, W_, H_, str(FPS))
for i in range(NF):
    t = i / FPS
    if t >= total:
        enc.stdin.write(cta_img.tobytes()); continue
    frame = next(faces, None)
    if frame is None: frame = last_face
    last_face = frame
    sc = scene_at(t)
    if sc is None:
        out = frame.astype(np.float32); cap_y = 0.62 * H_
    else:
        bg = sc.render(t).astype(np.float32); bg[int(H_ * SITE_H) - 60:] *= SHADE      # dark panel: captions + info read over it
        out = composite(bg, person_layer(frame, i)); cap_y = 0.86 * H_
        if t - sc.a < 0.12: out = out * (1 - 0.6 * (1 - (t - sc.a) / 0.12)) + 255 * 0.6 * (1 - (t - sc.a) / 0.12)   # white flash on scene cut
    ov = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
    for n in notes:
        if n["a"] <= t < n["b"]: draw_note(ov, n, t, sc)
    if sc is not None and sc.c.get("label") and t - sc.a < 1.8:
        lb = pill_text(sc.c["label"], size=56, fill=WHITE if sc.c.get("bad") else BLACK, bg=RED if sc.c.get("bad") else YEL, fpath=F_XB, padx=28, pady=8, radius=26, max_w=ZONE_W)
        mg.paste_scaled(ov, lb, ZONE_X, 0.69 * H_, mg.back((t - sc.a) / 0.25))
    c_ = None if any(n['a'] <= t < n['b'] and n.get('hide_captions') for n in notes) else caption(t, cap_y)
    if c_: mg.paste_scaled(ov, c_[0], W_ / 2, c_[1], c_[2])
    if hook is not None and t < HOOK_D:
        hs = 1.0 if t > 0.16 else (0.7 + 0.45 * t / 0.1 if t < 0.1 else 1.15 - 0.15 * (t - 0.1) / 0.06)
        mg.paste_scaled(ov, hook, W_ / 2, 0.11 * H_ + hook.height / 2, hs)
    o = np.asarray(ov, dtype=np.float32); a = o[..., 3:4] / 255.0
    out = out * (1 - a) + o[..., :3] * a
    enc.stdin.write(np.clip(out, 0, 255).astype(np.uint8).tobytes())
enc.stdin.close()
if enc.wait() != 0: sys.exit("video encode failed")

# --- audio + mux + QA ------------------------------------------------------------------------------------
ev = [("pop", 0.0)] if hook is not None else []
for s in scenes:
    ev.append(("whoosh", s.a - 0.12))
    if s.c.get("label"): ev.append(("click", s.a + 0.1))
    ev += [("whoosh2", tk) for (tk, z, cx, cy) in s.keys]
NSFX = {"circle": "scribble", "highlight": "scribble", "tag": "pop", "sticker": "hit", "bignum": "ding"}
for n in notes:
    ev.append((NSFX[n["kind"]], n["a"]))
    if n["kind"] == "sticker": ev.append(("pop", n["a"] + 0.15))
if cta: ev.append(("impact", total))
mix = J.W("mix.wav"); ev = J.mix_audio(face_cut, T, ev, mix)
L.run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", J.out])
sheet = J.out.replace(".mp4", "_contact.jpg"); J.contact_sheet(J.out, sheet)
I, pk = J.loudness(J.out)
changes = sorted(set([s.a for s in scenes] + [n["a"] for n in notes] + [tk for s in scenes for (tk, *_ ) in s.keys]))
rep = [f"# Green-screen build report\n\nOutput: `{J.out}`  \nContact sheet: `{sheet}`\n\n",
       f"Raw {L.dur(face):.1f}s -> cut {total:.1f}s + CTA {cta_d:.1f}s = **{T:.1f}s** (limit {S.get('max_len', 45)}s); loudness I={I} LUFS, TP={pk} dBFS\n\n",
       f"Visual events: {len(changes)} (scenes {len(scenes)}, notes {len(notes)}, zooms {sum(len(s.keys) for s in scenes)}), SFX {len(ev)}\n\n",
       "## Transcript (~~struck~~ = cut)\n\n" + " ".join(w["t"] if s_ == "keep" else f"~~{w['t']}~~[{s_}]" for w, s_ in zip(words, status)) + "\n\n## Timeline\n\n",
       "\n".join(f"- {s.a:6.2f}-{s.b:.2f}s scene {os.path.basename(s.src)} ({s.c.get('label', '')})" for s in scenes) + "\n",
       "\n".join(f"- {n['a']:6.2f}-{n['b']:.2f}s {n['kind']} {n.get('label') or n.get('text') or n.get('emoji') or ''}" for n in notes) + "\n"]
rep.append("\n## Note visibility (circle / highlight vs. person box + bottom panel)\n\n" + "\n".join(
    f"- {n['kind']} at {n['a']:.2f}s {n.get('label', '')}: {'OK' if f <= 0.05 else 'BLOCKED %d %%' % (f * 100)}" for n, f in VIS.values()) + "\n")
open(J.out.replace(".mp4", "_report.md"), "w").write("".join(rep))
for n, f in VIS.values():
    if f > 0.05: L.log(f"WARNING note {n['kind']} at {n['a']:.2f}s is {int(f * 100)} % hidden")
L.log("FINAL", J.out, f"{T:.2f}s | sheet", sheet)
