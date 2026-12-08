"""tip3d compositor: Blender section frames + anchored orange labels + the shared caption engine + the shared 2D twist
(tipreel/scenes.py tw) + audio (voice with a -6 dB -> 0 dB soft start, self-made SFX) -> tmp/W3_main.mp4, tmp/W3_cta.wav,
tmp/W3_meta.json.
  python3 src/compose3d.py                 full main part
  python3 src/compose3d.py --stills B      overlay test on qa/still_B_*.png -> qa/comp_B.jpg
"""
import json, math, os, sys, subprocess, wave, re, glob
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rcore
R = rcore.R; V = rcore.V
os.chdir(rcore.HERE)
FPS, SR = 30, 48000
TM = json.load(open("tmp/timing.json"))
BK = {b["key"]: b for b in TM["beats"]}
BTW = next(b for b in R.BEATS if b["key"] == "tw")
T4 = BK["w4"]["t0"]; TRANS = R.TRANS; END = R.END
def nz(s): return re.sub(r"[^\w%/]", "", s.lower())
def W(k, sub, n=0, end=False):
    hits = [w for w in BK[k]["words"] if nz(sub) in nz(w["w"])]
    return hits[n]["e" if end else "s"]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def back(x, k=1.8): x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2

ONSET = {"1 m": 19.66, "16/32-es": 30.58}       # measured voice onsets (10 ms energy map of T3b_har.mp3 + T0)
def fix_onsets():
    for i, c in enumerate(R.CHK):
        for j, w in enumerate(c["words"]):
            k = R.disp(w["w"])
            if k in ONSET and w["l"].startswith("w"):
                w["s"] = w["r"] = ONSET[k]
                if j == 0:
                    c["s"] = ONSET[k] - 0.05
                    if i > 0: R.CHK[i - 1]["e"] = c["s"]
fix_onsets()
SAFE = (40, 230, 950, 1235)            # labels live here: never in the right 12 %, never in the caption band / bottom 20 %
ORANGE, BLUEL, ICEL, INK = (255, 128, 0), (33, 96, 214), (24, 140, 205), (20, 18, 16)
LABELS = [
    dict(txt="víznyomás", kind="call", anchor="water", t0=W("w3", "víz") - 0.05, t1=T4 - 0.03, col=BLUEL, off=(-150, 330), size=60, beat="w3"),
    dict(txt="fagy", kind="call", anchor="ice", t0=W("w3", "megfagy") - 0.05, t1=T4 - 0.03, col=ICEL, off=(-200, -300), size=64, beat="w3"),
    dict(txt="1 m", kind="dim", a="d1_top", b="d1_bot", t0=W("w5", "1 m") - 0.1, t1=W("w5", "tömörített") - 0.1, col=ORANGE, side=1, size=76, beat="w5"),
    dict(txt="2%", kind="slope", a="pipe_hi", b="pipe_lo", t0=W("w6", "2%") - 0.1, t1=BK["w7"]["t0"] - 0.03, col=ORANGE, size=76, beat="w6"),
    dict(txt="16/32", kind="call", anchor="pkg", t0=ONSET["16/32-es"], t1=W("w7", "geotext") - 0.05, col=ORANGE, off=(-170, -330), size=76, beat="w7"),
    dict(txt="40 cm", kind="dim", a="l40_bot", b="l40_top", t0=W("w8", "40 cm") - 0.1, t1=W("w8", "mindegyiket") - 0.05, col=ORANGE, side=-1, size=72, beat="w8", lw=11),
]


def pill(txt, size, col):
    f = ImageFont.truetype(R.FX, size); bb = f.getbbox(txt, stroke_width=4)
    tw, th = bb[2] - bb[0], bb[3] - bb[1]; px, py = 30, 16
    w, h = tw + 2 * px, th + 2 * py
    im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((26, 28, 20 + w + 6, 20 + h + 8), radius=h // 2, fill=(0, 0, 0, 110))
    im = im.filter(ImageFilter.GaussianBlur(5)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((20, 20, 20 + w, 20 + h), radius=h // 2, fill=col + (255,), outline=INK + (255,), width=5)
    d.text((20 + px - bb[0], 20 + py - bb[1]), txt, font=f, fill=(255, 255, 255), stroke_width=4, stroke_fill=INK)
    return im


for L in LABELS: L["img"] = pill(L["txt"], L["size"], L["col"])


def fit(cx, cy, w, h):
    """clamp a box centre so the box stays inside SAFE"""
    cx = min(max(cx, SAFE[0] + w / 2), SAFE[2] - w / 2); cy = min(max(cy, SAFE[1] + h / 2), SAFE[3] - h / 2); return cx, cy


def thick_line(d, p, q, col, w):
    d.line([p, q], fill=INK + (255,), width=w + 6); d.line([p, q], fill=col + (255,), width=w)


def draw_labels(fr, anch, t, log=None):
    boxes = []; leaders = []
    for L in LABELS:
        if not (L["t0"] <= t < L["t1"]): continue
        lay = Image.new("RGBA", fr.size, (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
        s = back((t - L["t0"]) / 0.28); fade = clamp((L["t1"] - t) / 0.15); grow = ease((t - L["t0"]) / 0.3)
        im = L["img"]; w, h = im.width - 40, im.height - 40
        if L["kind"] == "call":
            if L["anchor"] not in anch: continue
            ax, ay = anch[L["anchor"]][:2]
            cx, cy = fit(ax + L["off"][0], ay + L["off"][1], w, h)
            # leader from the box edge towards the anchor
            vx, vy = ax - cx, ay - cy
            sc_ = min((w / 2) / max(abs(vx), 1e-6), (h / 2) / max(abs(vy), 1e-6), 1.0); ex, ey = cx + vx * sc_, cy + vy * sc_
            px_, py_ = ex + (ax - ex) * grow, ey + (ay - ey) * grow
            thick_line(d, (ex, ey), (px_, py_), L["col"], 6)
            d.ellipse((ax - 10, ay - 10, ax + 10, ay + 10), fill=L["col"] + (255,), outline=INK + (255,), width=3) if grow > 0.95 else None
            leaders.append(((ex, ey), (ax, ay), L["txt"]))
        elif L["kind"] == "dim":
            if L["a"] not in anch: continue
            (x1, y1), (x2, y2) = anch[L["a"]][:2], anch[L["b"]][:2]
            mx, my = x1 + (x2 - x1) * grow, y1 + (y2 - y1) * grow
            lw = L.get("lw", 7); thick_line(d, (x1, y1), (mx, my), L["col"], lw)
            vx, vy = x2 - x1, y2 - y1; n = math.hypot(vx, vy) or 1; tk = 22 + 2 * (lw - 7); px_, py_ = -vy / n * tk, vx / n * tk
            for (qx, qy) in ((x1, y1),) + (((x2, y2),) if grow > 0.98 else ()):
                thick_line(d, (qx - px_, qy - py_), (qx + px_, qy + py_), L["col"], lw)
            side = L["side"]
            cx, cy = fit((x1 + x2) / 2 + side * (34 + w / 2), (y1 + y2) / 2, w, h)
        else:  # slope arrow along the pipe, label above it
            if L["a"] not in anch: continue
            (x1, y1), (x2, y2) = anch[L["a"]][:2], anch[L["b"]][:2]
            y1 -= 26; y2 -= 26
            mx, my = x1 + (x2 - x1) * grow, y1 + (y2 - y1) * grow
            thick_line(d, (x1, y1), (mx, my), L["col"], 8)
            if grow > 0.9:
                vx, vy = x2 - x1, y2 - y1; n = math.hypot(vx, vy) or 1; ux, uy = vx / n, vy / n
                tip = (x2, y2); b1 = (x2 - ux * 34 - uy * 20, y2 - uy * 34 + ux * 20); b2 = (x2 - ux * 34 + uy * 20, y2 - uy * 34 - ux * 20)
                d.polygon([tip, b1, b2], fill=L["col"] + (255,), outline=INK + (255,))
            cx, cy = fit((x1 + x2) / 2, min(y1, y2) - 30 - h / 2, w, h)
        if fade < 1: lay.putalpha(lay.getchannel("A").point(lambda v: int(v * fade)))
        sim = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))))
        if fade < 1: sim.putalpha(sim.getchannel("A").point(lambda v: int(v * fade)))
        lay.alpha_composite(sim, (int(cx - sim.width / 2), int(cy - sim.height / 2)))
        boxes.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, L["txt"]))
        fr.alpha_composite(lay)
    if log is not None:
        log.append(dict(t=round(t, 2), boxes=boxes, leaders=leaders))
    return fr


HDR3 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); HDR3.alpha_composite(R.HDR, (0, 0), (0, 200))


def cap(fr, t):
    for c in R.CHK:
        if c["s"] <= t < c["e"]: fr.alpha_composite(R.cap_layer(c["words"], t), (0, R.CAP_Y))
    return fr


def load3d(n):
    f = f"frames/f_{n:05d}.png"; a = json.load(open(f"tmp/anch/f_{n:05d}.json"))["a"]
    im = Image.open(f).convert("RGBA")
    t = n / FPS
    if T4 <= t < T4 + TRANS and os.path.exists(f"frames/x_{n:05d}.png"):
        ax_ = json.load(open(f"tmp/anch/x_{n:05d}.json"))["a"]
        im = Image.blend(Image.open(f"frames/x_{n:05d}.png").convert("RGBA"), im, ease((t - T4) / TRANS))
        a = {**ax_, **a}
    return im, a


def frame(n, log=None):
    t = n / FPS
    if t < BTW["t0"]:
        im, a = load3d(n); draw_labels(im, a, t, log); im.alpha_composite(HDR3); fr = im
    else:
        lt = t - BTW["t0"]
        fr = R.BG.copy(); fr.alpha_composite(R.scene_img(BTW, lt)); fr.alpha_composite(R.HDR); fr.alpha_composite(R.DOTS[-1])
        if lt < TRANS and os.path.exists(f"frames/f_{n:05d}.png"):
            im, a = load3d(n)
            f2 = R.BG.copy(); f2.alpha_composite(R.scene_img(BTW, lt)); f2.alpha_composite(R.DOTS[-1])
            fr = Image.blend(im, f2, ease(lt / TRANS))
            hd = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); off = int(200 * (1 - ease(lt / TRANS)))
            hd.alpha_composite(R.HDR, (0, 0), (0, off)); fr.alpha_composite(hd)
    return cap(fr, t)


def frame_bytes(n): return frame(n).convert("RGB").tobytes()


def check_labels(logs):
    over, clip, cross = [], [], []
    for e in logs:
        bx = e["boxes"]
        for i in range(len(bx)):
            x0, y0, x1, y1, tx = bx[i]
            if x0 < SAFE[0] - 1 or y0 < SAFE[1] - 1 or x1 > SAFE[2] + 1 or y1 > SAFE[3] + 1: clip.append(dict(t=e["t"], label=tx))
            for j in range(i + 1, len(bx)):
                a = bx[j]
                if x0 < a[2] and a[0] < x1 and y0 < a[3] and a[1] < y1: over.append(dict(t=e["t"], a=tx, b=a[4]))
        for (p, q, name) in e["leaders"]:
            for (x0, y0, x1, y1, tx) in bx:
                if tx == name: continue
                for k in range(1, 40):
                    u = k / 40; x = p[0] + (q[0] - p[0]) * u; y = p[1] + (q[1] - p[1]) * u
                    if x0 + 3 < x < x1 - 3 and y0 + 3 < y < y1 - 3: cross.append(dict(t=e["t"], leader=name, through=tx)); break
    return over, clip, cross


# ---------------------------------------------------------------- audio
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)


def synth():
    rng = np.random.default_rng(7); n = int((END + 1) * SR); bus = np.zeros(n, np.float32)
    def put(x, at, g):
        i = int(at * SR)
        if i < 0 or i >= n: return
        bus[i:i + len(x)] += g * x[: n - i]
    def env(L, a=0.4, r=0.6):
        e = np.ones(L, np.float32); ia, ir = int(a * SR), int(r * SR); ia, ir = min(ia, L // 2), min(ir, L // 2)
        e[:ia] = np.linspace(0, 1, ia); e[L - ir:] = np.linspace(1, 0, ir); return e
    def lp(x, k): return np.convolve(x, np.ones(k, np.float32) / k, mode="same").astype(np.float32)
    EV = json.load(open("tmp/events.json"))
    for t in EV["thud"]:                       # concrete block set down: low thump
        L = int(0.25 * SR); tt = np.arange(L) / SR
        x = (np.sin(2 * np.pi * 62 * tt) * np.exp(-tt * 22) + 0.3 * lp(rng.standard_normal(L).astype(np.float32), 30) * np.exp(-tt * 30)).astype(np.float32)
        put(x, t - 0.01, 0.16)
    a, b = EV["excavator"]                     # diesel idle + work
    L = int((b - a) * SR); tt = np.arange(L) / SR
    x = (0.6 * np.sin(2 * np.pi * 41 * tt) + 0.3 * np.sin(2 * np.pi * 82 * tt + 0.4) + 0.2 * np.sin(2 * np.pi * 123 * tt)) * (0.8 + 0.2 * np.sin(2 * np.pi * 6.5 * tt))
    x = (x + 0.5 * lp(rng.standard_normal(L).astype(np.float32), 60)) * env(L, 0.5, 0.8)
    put(x.astype(np.float32), a, 0.05)
    for a, b in EV["compactor"]:               # plate compactor: fast thumps
        L = int((b - a) * SR); tt = np.arange(L) / SR
        x = (np.maximum(0, np.sin(2 * np.pi * 24 * tt)) ** 4) * np.sin(2 * np.pi * 70 * tt) + 0.25 * lp(rng.standard_normal(L).astype(np.float32), 40)
        put((x * env(L, 0.12, 0.15)).astype(np.float32), a, 0.07)
    for a, b in EV["rain"]:                    # rain: soft hiss
        L = int((b - a) * SR); x = rng.standard_normal(L).astype(np.float32); x = x - lp(x, 9)
        put((x * env(L, 0.5, 0.6)).astype(np.float32), a, 0.022)
    for t in EV["pour"][::3]:                  # gravel / soil: short crackle
        L = int(0.18 * SR); x = (rng.random(L) > 0.995).astype(np.float32) * rng.standard_normal(L).astype(np.float32)
        put(lp(x, 4) * env(L, 0.02, 0.1), t, 0.25)
    a, b = EV["water"]                         # trickle into the shaft
    L = int((b - a) * SR); tt = np.arange(L) / SR; x = rng.standard_normal(L).astype(np.float32); x = lp(x, 6) - lp(x, 40)
    put((x * (0.7 + 0.3 * np.sin(2 * np.pi * 3.1 * tt)) * env(L, 0.4, 0.4)).astype(np.float32), a, 0.05)
    crunch = pcm(f"{R.SFXD}/crunch.wav")
    for t in EV["crack"]: put(crunch, t, 0.07)
    return bus


def build_audio(labels):
    take = "tmp/take_ramp.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{R.lib.H0}/{R.TAKE}", "-af", "volume='if(lt(t,5),pow(10,(-6+6*t/5)/20),1)':eval=frame",
                    "-ac", "1", "-ar", str(SR), take], check=True)
    aud = np.zeros(int((END + 1) * SR), np.float32)
    def put(x, at, g=1.0): i = int(at * SR); aud[i:i + len(x)] += g * x[: max(0, len(aud) - i)]
    put(pcm(take), R.T0)
    tc = pcm(f"{R.lib.H0}/{R.TC}"); ci = int(R.CUT * SR); p1 = tc[:ci].copy(); fl = int(0.015 * SR); p1[-fl:] *= np.linspace(1, 0, fl); put(p1, R.TC0)
    cta = tc[ci:].copy(); cta[:fl] *= np.linspace(0, 1, fl)
    with wave.open(f"tmp/{V}_cta_raw.wav", "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(cta, -1, 1) * 32767).astype(np.int16).tobytes())
    pop = pcm(f"{R.SFXD}/pop.wav")
    for L in labels: put(pop, L["t0"], 0.2)
    for b in R.BEATS:                          # shared twist SFX (ding at "1 hét")
        for nm, ws_, off, g in b["sfx"]: put(pcm(f"{R.SFXD}/{nm}.wav"), b["t0"] + b["w"](ws_) + off, g)
    sfx = synth()[: len(aud)]
    hop = SR // 100; nfr = len(aud) // hop
    def env(x): return 10 * np.log10((x[: nfr * hop].reshape(nfr, hop) ** 2).mean(1) + 1e-10)
    lv, ls = env(aud), env(sfx)
    lv = np.maximum.reduce([np.roll(lv, k) for k in range(-3, 4)])                 # 70 ms smoothing of the voice level
    ls = np.maximum.reduce([np.roll(ls, k) for k in range(-3, 4)])
    need = np.where(lv > -45, np.minimum(0.0, (lv - 8.0) - ls), 0.0)               # dB cut so SFX stay >= 8 dB under the voice
    need = np.minimum.reduce([np.roll(need, k) for k in range(-8, 9)])             # 80 ms look-ahead / hold
    g = np.interp(np.arange(len(aud)) / hop, np.arange(nfr), 10 ** (need / 20)).astype(np.float32)
    aud += sfx * g
    np.save("tmp/duck_db.npy", need.astype(np.float32))
    with wave.open(f"tmp/{V}_audio_raw.wav", "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(aud[: int(END * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    # pre-level main + CTA voice by the same gain to about -14 LUFS with a gentle limiter, so finalize.py stays in linear
    # mode (a dynamic loudnorm fallback would flatten the -6 dB soft start)
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f"tmp/{V}_audio_raw.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1]); gdb = -14.2 - I
    for a_, b_ in ((f"tmp/{V}_audio_raw.wav", f"tmp/{V}_audio.wav"), (f"tmp/{V}_cta_raw.wav", f"tmp/{V}_cta.wav")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a_, "-af", f"volume={gdb:.2f}dB,alimiter=limit=0.76:attack=2:release=60:level=disabled",
                        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", b_], check=True)
    print("pre-level gain", round(gdb, 2), "dB", flush=True)


if __name__ == "__main__":
    if "--stills" in sys.argv:
        tag = sys.argv[sys.argv.index("--stills") + 1]; an = json.load(open(f"qa/anch_{tag}.json")); tiles = []; logs = []
        for ts, a in an.items():
            t = float(ts); f = f"qa/still_{tag}_{t:06.2f}.png"
            im = Image.open(f).convert("RGBA").resize((1080, 1920))
            if t < BTW["t0"]: draw_labels(im, a, t, logs); im.alpha_composite(HDR3)
            cap(im, t); d = ImageDraw.Draw(im); d.text((20, 1850), f"{t:.2f}", fill=(255, 0, 255), font=ImageFont.truetype(R.FB, 50))
            im.convert("RGB").save(f"qa/comp_{tag}_{t:06.2f}.jpg", quality=88); tiles.append(im.convert("RGB").resize((360, 640)))
        C = 6; S_ = Image.new("RGB", (360 * C, 640 * math.ceil(len(tiles) / C)))
        for i, im in enumerate(tiles): S_.paste(im, ((i % C) * 360, (i // C) * 640))
        S_.save(f"qa/comp_{tag}.jpg", quality=85); print("labels:", check_labels(logs)); sys.exit()
    N = int(END * FPS)
    missing = [n for n in range(N) if n / FPS < BTW["t0"] + TRANS and not os.path.exists(f"frames/f_{n:05d}.png")]
    assert not missing, f"missing 3D frames: {missing[:5]}... ({len(missing)})"
    logs = []
    for n in range(N):
        t = n / FPS
        if t < BTW["t0"]:
            a = json.load(open(f"tmp/anch/f_{n:05d}.json"))["a"]
            if T4 <= t < T4 + TRANS and os.path.exists(f"tmp/anch/x_{n:05d}.json"): a = {**json.load(open(f"tmp/anch/x_{n:05d}.json"))["a"], **a}
            draw_labels(Image.new("RGBA", (1080, 1920)), a, t, logs)
    over, clip, cross = check_labels(logs)
    build_audio(LABELS)
    M_ = R.meta()
    M_["pops"] = [dict(txt=L["txt"], t0=round(L["t0"], 3), t1=round(L["t1"], 3), beat=L["beat"]) for L in LABELS]
    M_["leader_cross"] = cross; M_["label_clip"] = clip; M_["label_overlap"] = over
    json.dump(M_, open(f"tmp/{V}_meta.json", "w"), ensure_ascii=False, indent=1)
    print("label overlap", over[:3], "clip", clip[:3], "cross", cross[:3], flush=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                            "-i", f"tmp/{V}_audio.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", f"tmp/{V}_main.mp4"], stdin=subprocess.PIPE)
    with Pool(5) as pool:
        for k, by in enumerate(pool.imap(frame_bytes, range(N), chunksize=4)):
            enc.stdin.write(by)
            if k % 300 == 0: print("frame", k, "/", N, flush=True)
    enc.stdin.close(); enc.wait(); print("done", round(END, 2), "s", N, "frames")
