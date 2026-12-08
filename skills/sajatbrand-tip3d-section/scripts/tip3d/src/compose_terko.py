"""tip3d compositor for the 'Kocsibeálló térkőből' reel: Blender frames (frames_terko/) + the template's yellow plates, red fault
rings and KÉSZ badge (tipreel/tipkit.py, drawn with the shared cairo Canvas over the 3D frame) + the shared box captions + the
shared 2D twist + audio (voice -8 dB -> 0 dB, linear in dB over 4 s; SFX ducked >= 8 dB under the voice; pre-levelled).
  python3 src/compose_terko.py --stills A     overlay test on qa/terko_still_A_*.png -> qa/terko_comp_A.jpg
  python3 src/compose_terko.py                -> tmp/W4_main.mp4, tmp/W4_cta.wav, tmp/W4_meta.json
"""
import json, math, os, sys, subprocess, wave, re
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFont
os.environ["TIP3D_REEL"] = "terko"
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import rcore
R = rcore.R; V = rcore.V
os.chdir(rcore.HERE)
import tipkit
from lib import Canvas
FPS, SR = 30, 48000
REEL = "terko"; FD, AD = f"frames_{REEL}", f"tmp/anch_{REEL}"
TM = json.load(open(f"tmp/timing_{REEL}.json")); BK = {b["key"]: b for b in TM["beats"]}
BTW = next(b for b in R.BEATS if b["key"] == "tw")
T3 = BK["k3"]["t0"]; TRANS = R.TRANS; END = R.END
def nz(s): return re.sub(r"[^\w%/]", "", s.lower())
def W(k, sub, n=0, end=False):
    hits = [w for w in BK[k]["words"] if nz(sub) in nz(w["w"])]
    return hits[n]["e" if end else "s"]
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def win(t, t0, t1, fin=0.3, fout=0.25): return clamp((t - t0) / fin) * clamp((t1 - t) / fout)

def fix_short():
    """a chunk's last word must stay >= 0.3 s on screen: when the next chunk opens with a function word ("a terhelés"),
    that opener waits (never past the following word)."""
    fn = lambda w: re.sub(r"[^\wáéíóöőúüű]", "", w["w"].lower()) in R.FUNC
    for i in range(len(R.CHK) - 1):
        c, n_ = R.CHK[i], R.CHK[i + 1]; last = c["words"][-1]
        vis = c["e"] - last["r"] + 0.05
        if vis < 0.3 and fn(n_["words"][0]) and n_["words"][0]["l"] == last["l"] and len(n_["words"]) > 1:
            nr = min(n_["words"][0]["r"] + 0.3 - vis + 0.01, n_["words"][1]["r"] - 0.06)
            n_["words"][0]["r"] = nr; n_["s"] = nr - 0.05; c["e"] = n_["s"]
fix_short()
SAFE = (40, 230, 950, 1235)
T_OUT4 = W("k4", "kimozdulnak") + 0.8
PLATES = [  # text, kind, anchors, t0, t1, plate centre rule
    dict(txt="FAGYVÉDŐ RÉTEG", a="frost", t0=W("k3", "fagyvédő") - 0.05, t1=W("k3", "20 centinként") - 0.1, y=560, dx=40),
    dict(txt="MAX 20 CM / RÉTEG", a="l2_bot", b="l2_top", t0=W("k3", "20 centinként") - 0.05, t1=W("k3", "rá") - 0.05, y=560, dx=110, bracket=True),
    dict(txt="10-20 CM", a="b_bot", b="b_top", t0=W("k3", "10-20") - 0.05, t1=W("k3", "2-2,5%") - 0.12, y=640, dx=-60, bracket=True),
    dict(txt="TEHERHORDÓ ZÚZOTTKŐ", a="base", t0=W("k3", "teherhordó") - 0.05, t1=W("k3", "2-2,5%") - 0.12, y=440, dx=-30),
    dict(txt="2-2,5% LEJTÉS", a="sl_r", b="sl_l", t0=W("k3", "2-2,5%") - 0.05, t1=BK["k4"]["t0"] - 0.05, y=600, dx=0, slope=True),
    dict(txt="SZEGÉLY", a="kerbL", t0=W("k5", "szegély") - 0.05, t1=BK["k6"]["t0"] - 0.05, y=560, dx=90),
    dict(txt="3-6 CM ÁGYAZAT", a="bedc", t0=W("k6", "3-6") - 0.05, t1=W("k6", "gumilappal") - 0.15, y=560, dx=60),
    dict(txt="GUMILAP", a="mat", t0=W("k6", "gumilappal") - 0.05, t1=BK["k7"]["t0"] - 0.05, y=560, dx=-40),
]
RINGS = [dict(a=a, t0=W("k2", "besüllyed") - 0.1, t1=T3 - 0.05, r=62) for a in ("rutL", "rutR")] + \
        [dict(a=a, t0=W("k2", "szétcsúsznak") - 0.1, t1=T3 - 0.05, r=62) for a in ("edgeL", "edgeR")] + \
        [dict(a=a, t0=W("k4", "nincs") - 0.05, t1=BK["k5"]["t0"] - 0.03, r=70) for a in ("edgeL", "edgeR")]
KESZ_T = W("k8", "kész") - 0.05
PSIZE = 40
YEL, INK = tipkit.YEL, (17, 20, 24)


def fit_x(cx, w): return min(max(cx, SAFE[0] + w / 2), SAFE[2] - w / 2)


def overlays(t, a, log=None):
    """one cairo layer with everything that is on screen at t (plates + leaders, brackets, slope arrow, rings, KÉSZ)."""
    cv = Canvas(clip=False); any_ = False
    for P in PLATES:
        f = win(t, P["t0"], P["t1"])
        if f <= 0 or P["a"] not in a: continue
        ax, ay = a[P["a"]][:2]; any_ = True
        if P.get("bracket") and P["b"] in a:
            bx, by = a[P["b"]][:2]; grow = ease((t - P["t0"]) / 0.3)
            mx, my = ax + (bx - ax) * grow, ay + (by - ay) * grow
            with cv.tr(a=f):
                cv.line([(ax, ay), (mx, my)], INK, 13); cv.line([(ax, ay), (mx, my)], YEL, 7)
                for (qx, qy) in ((ax, ay),) + (((bx, by),) if grow > 0.98 else ()):
                    cv.line([(qx - 20, qy), (qx + 20, qy)], INK, 13); cv.line([(qx - 20, qy), (qx + 20, qy)], YEL, 7)
            ax, ay = (ax + bx) / 2, (ay + by) / 2
        if P.get("slope") and P["b"] in a:
            (x1, y1), (x2, y2) = a[P["a"]][:2], a[P["b"]][:2]
            lx1, ly1 = a["lvl_l"][:2]; lx2, ly2 = a["lvl_r"][:2]
            with cv.tr(a=f):          # dashed level reference at the high edge, and the fall arrow along the base top
                n = 14
                for k in range(n):
                    u0, u1 = k / n, (k + 0.55) / n
                    p0 = (lx1 + (lx2 - lx1) * u0, ly1 + (ly2 - ly1) * u0); p1 = (lx1 + (lx2 - lx1) * u1, ly1 + (ly2 - ly1) * u1)
                    cv.line([p0, p1], INK, 9); cv.line([p0, p1], (255, 255, 255), 4)
                grow = ease((t - P["t0"] - 0.3) / 0.6); ex, ey = x1 + (x2 - x1) * grow, y1 + (y2 - y1) * grow - 18
                cv.line([(x1, y1 - 18), (ex, ey)], INK, 13); cv.line([(x1, y1 - 18), (ex, ey)], YEL, 7)
                if grow > 0.9:
                    vx, vy = x2 - x1, y2 - y1; nn = math.hypot(vx, vy) or 1; ux, uy = vx / nn, vy / nn
                    tip = (ex, ey); b1 = (ex - ux * 34 - uy * 18, ey - uy * 34 + ux * 18); b2 = (ex - ux * 34 + uy * 18, ey - uy * 34 - ux * 18)
                    cv.poly([tip, b1, b2], fill=YEL, stroke=INK, sw=4)
            ax, ay = (x1 + x2) / 2, (y1 + y2) / 2 - 22
        w = cv.tw(P["txt"], PSIZE) + 48
        px = fit_x(ax + P["dx"], w)
        tipkit.plate(cv, px, P["y"], P["txt"], ax, ay, f, "c", PSIZE)
    for Rg in RINGS:
        f = win(t, Rg["t0"], Rg["t1"])
        if f > 0 and Rg["a"] in a:
            x, y = a[Rg["a"]][:2]; tipkit.ring(cv, x, y, Rg["r"], f, t); any_ = True
    if t >= KESZ_T:
        tipkit.kesz(cv, 930, 300, ease((t - KESZ_T) / 0.35), t); any_ = True
    if log is not None: log.append(dict(t=round(t, 2), boxes=list(cv.boxes), leaders=list(cv.leaders)))
    return cv.to_pil() if any_ else None


HDR3 = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); HDR3.alpha_composite(R.HDR, (0, 0), (0, 200))


def cap(fr, t):
    for c in R.CHK:
        if c["s"] <= t < c["e"]: fr.alpha_composite(R.cap_layer(c["words"], t), (0, R.CAP_Y))
    return fr


def load3d(n):
    a = json.load(open(f"{AD}/f_{n:05d}.json"))["a"]; im = Image.open(f"{FD}/f_{n:05d}.png").convert("RGBA"); t = n / FPS
    if T3 <= t < T3 + TRANS and os.path.exists(f"{FD}/x_{n:05d}.png"):
        ax_ = json.load(open(f"{AD}/x_{n:05d}.json"))["a"]
        im = Image.blend(Image.open(f"{FD}/x_{n:05d}.png").convert("RGBA"), im, ease((t - T3) / TRANS)); a = {**ax_, **a}
    return im, a


def frame(n):
    t = n / FPS
    if t < BTW["t0"]:
        im, a = load3d(n); ov = overlays(t, a)
        if ov is not None: im.alpha_composite(ov)
        im.alpha_composite(HDR3); fr = im
    else:
        lt = t - BTW["t0"]
        fr = R.BG.copy(); fr.alpha_composite(R.scene_img(BTW, lt)); fr.alpha_composite(R.HDR); fr.alpha_composite(R.DOTS[-1])
        if lt < TRANS and os.path.exists(f"{FD}/f_{n:05d}.png"):
            im, a = load3d(n); ov = overlays(t, a)
            if ov is not None: im.alpha_composite(ov)
            f2 = R.BG.copy(); f2.alpha_composite(R.scene_img(BTW, lt)); f2.alpha_composite(R.DOTS[-1])
            fr = Image.blend(im, f2, ease(lt / TRANS))
            hd = Image.new("RGBA", (1080, 1920), (0, 0, 0, 0)); hd.alpha_composite(R.HDR, (0, 0), (0, int(200 * (1 - ease(lt / TRANS))))); fr.alpha_composite(hd)
    return cap(fr, t)


def frame_bytes(n): return frame(n).convert("RGB").tobytes()


def check(logs):
    over, clip, cross = [], [], []
    for e in logs:
        bx = e["boxes"]
        for i in range(len(bx)):
            x0, y0, x1, y1, tx = bx[i]
            if tx != "KÉSZ" and (x0 < SAFE[0] - 1 or y0 < SAFE[1] - 1 or x1 > SAFE[2] + 1 or y1 > SAFE[3] + 1): clip.append(dict(t=e["t"], label=tx, box=[round(v) for v in (x0, y0, x1, y1)]))
            if tx == "KÉSZ" and (x0 < SAFE[0] or x1 > SAFE[2] or y0 < 120): clip.append(dict(t=e["t"], label=tx))
            for j in range(i + 1, len(bx)):
                b = bx[j]
                if x0 < b[2] and b[0] < x1 and y0 < b[3] and b[1] < y1: over.append(dict(t=e["t"], a=tx, b=b[4]))
        for (p, q, name) in e["leaders"]:
            for (x0, y0, x1, y1, tx) in bx:
                if tx == name: continue
                for k in range(1, 40):
                    u = k / 40; x = p[0] + (q[0] - p[0]) * u; y = p[1] + (q[1] - p[1]) * u
                    if x0 + 3 < x < x1 - 3 and y0 + 3 < y < y1 - 3: cross.append(dict(t=e["t"], leader=name, through=tx)); break
    dd = lambda L: list({(d.get("label") or d.get("a") or d.get("leader"), d.get("b") or d.get("through")): d for d in L}.values())
    return dd(over), dd(clip), dd(cross)


# ---------------------------------------------------------------- audio
def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)


def synth():
    rng = np.random.default_rng(11); n = int((END + 1) * SR); bus = np.zeros(n, np.float32)
    def put(x, at, g):
        i = int(at * SR)
        if 0 <= i < n: bus[i:i + len(x)] += g * x[: n - i]
    def env(L, a=0.4, r=0.6):
        e = np.ones(L, np.float32); ia, ir = min(int(a * SR), L // 2), min(int(r * SR), L // 2)
        e[:ia] = np.linspace(0, 1, ia); e[L - ir:] = np.linspace(1, 0, ir); return e
    def lp(x, k): return np.convolve(x, np.ones(k, np.float32) / k, mode="same").astype(np.float32)
    EV = json.load(open(f"tmp/events_{REEL}.json"))
    for t in EV["thud"]:
        L = int(0.22 * SR); tt = np.arange(L) / SR
        put((np.sin(2 * np.pi * 75 * tt) * np.exp(-tt * 24) + 0.3 * lp(rng.standard_normal(L).astype(np.float32), 30) * np.exp(-tt * 30)).astype(np.float32), t, 0.14)
    for a, b in EV["car"]:             # petrol idle + tyre roll
        L = int((b - a) * SR); tt = np.arange(L) / SR
        x = 0.5 * np.sin(2 * np.pi * 52 * tt) + 0.25 * np.sin(2 * np.pi * 104 * tt + 0.3) + 0.4 * lp(rng.standard_normal(L).astype(np.float32), 25)
        put((x * env(L, 0.3, 0.4)).astype(np.float32), a, 0.045)
    for a, b in EV["compactor"]:
        L = int((b - a) * SR); tt = np.arange(L) / SR
        x = (np.maximum(0, np.sin(2 * np.pi * 24 * tt)) ** 4) * np.sin(2 * np.pi * 70 * tt) + 0.25 * lp(rng.standard_normal(L).astype(np.float32), 40)
        put((x * env(L, 0.12, 0.15)).astype(np.float32), a, 0.07)
    for a, b in EV["rain"]:
        L = int((b - a) * SR); x = rng.standard_normal(L).astype(np.float32); x = x - lp(x, 9)
        put((x * env(L, 0.2, 0.25)).astype(np.float32), a, 0.022)
    for t in EV["pour"][::3]:
        L = int(0.18 * SR); x = (rng.random(L) > 0.995).astype(np.float32) * rng.standard_normal(L).astype(np.float32)
        put(lp(x, 4) * env(L, 0.02, 0.1), t, 0.25)
    for a, b in EV["scrape"]:
        L = int((b - a) * SR); x = rng.standard_normal(L).astype(np.float32); x = lp(x, 3) - lp(x, 30)
        put((x * env(L, 0.2, 0.3)).astype(np.float32), a, 0.03)
    for t in EV["turf"]:
        L = int(0.25 * SR); x = lp(rng.standard_normal(L).astype(np.float32), 8) * env(L, 0.02, 0.2); put(x, t, 0.06)
    crunch = pcm(f"{R.SFXD}/crunch.wav")
    for t in EV["crack"]: put(crunch, t, 0.07)
    return bus


def build_audio():
    take = pcm(f"{R.lib.H0}/{R.TAKE}").copy()
    nn = min(len(take), int(4.0 * SR)); take[:nn] *= 10 ** (np.linspace(-8.0, 0.0, nn) / 20)     # soft start, linear in dB
    aud = np.zeros(int((END + 1) * SR), np.float32)
    def put(x, at, g=1.0): i = int(at * SR); aud[i:i + len(x)] += g * x[: max(0, len(aud) - i)]
    put(take, R.T0)
    tc = pcm(f"{R.lib.H0}/{R.TC}"); ci = int(R.CUT * SR); p1 = tc[:ci].copy(); fl = int(0.015 * SR); p1[-fl:] *= np.linspace(1, 0, fl); put(p1, R.TC0)
    cta = tc[ci:].copy(); cta[:fl] *= np.linspace(0, 1, fl)
    with wave.open(f"tmp/{V}_cta_raw.wav", "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(cta, -1, 1) * 32767).astype(np.int16).tobytes())
    pop = pcm(f"{R.SFXD}/pop.wav")
    for P in PLATES: put(pop, P["t0"], 0.18)
    put(pcm(f"{R.SFXD}/ding.wav"), KESZ_T + 0.05, 0.12)
    for b in R.BEATS:
        for nm, ws_, off, g in b["sfx"]: put(pcm(f"{R.SFXD}/{nm}.wav"), b["t0"] + b["w"](ws_) + off, g)
    sfx = synth()[: len(aud)]
    hop = SR // 100; nfr = len(aud) // hop
    def envd(x): return 10 * np.log10((x[: nfr * hop].reshape(nfr, hop) ** 2).mean(1) + 1e-10)
    lv = np.maximum.reduce([np.roll(envd(aud), k) for k in range(-3, 4)]); ls = np.maximum.reduce([np.roll(envd(sfx), k) for k in range(-3, 4)])
    need = np.where(lv > -45, np.minimum(0.0, (lv - 8.0) - ls), 0.0)
    need = np.minimum.reduce([np.roll(need, k) for k in range(-8, 9)])
    aud += sfx * np.interp(np.arange(len(aud)) / hop, np.arange(nfr), 10 ** (need / 20)).astype(np.float32)
    np.save(f"tmp/{V}_duck_db.npy", need.astype(np.float32))
    with wave.open(f"tmp/{V}_audio_raw.wav", "wb") as w_:
        w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(aud[: int(END * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f"tmp/{V}_audio_raw.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    gdb = -14.2 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", r)[-1])
    for a_, b_ in ((f"tmp/{V}_audio_raw.wav", f"tmp/{V}_audio.wav"), (f"tmp/{V}_cta_raw.wav", f"tmp/{V}_cta.wav")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a_, "-af", f"volume={gdb:.2f}dB,alimiter=limit=0.76:attack=2:release=60:level=disabled",
                        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", b_], check=True)
    print("pre-level gain", round(gdb, 2), "dB", flush=True)


if __name__ == "__main__":
    if "--stills" in sys.argv:
        tag = sys.argv[sys.argv.index("--stills") + 1]; an = json.load(open(f"qa/{REEL}_anch_{tag}.json")); tiles = []; logs = []
        for ts, a in an.items():
            t = float(ts); im = Image.open(f"qa/{REEL}_still_{tag}_{t:06.2f}.png").convert("RGBA").resize((1080, 1920))
            if t < BTW["t0"]:
                ov = overlays(t, a, logs)
                if ov is not None: im.alpha_composite(ov)
                im.alpha_composite(HDR3)
            cap(im, t); ImageDraw.Draw(im).text((20, 1850), f"{t:.2f}", fill=(255, 0, 255), font=ImageFont.truetype(R.FB, 50))
            im.convert("RGB").save(f"qa/{REEL}_comp_{tag}_{t:06.2f}.jpg", quality=88); tiles.append(im.convert("RGB").resize((360, 640)))
        C = 6; S_ = Image.new("RGB", (360 * C, 640 * math.ceil(len(tiles) / C)))
        for i, im in enumerate(tiles): S_.paste(im, ((i % C) * 360, (i // C) * 640))
        S_.save(f"qa/{REEL}_comp_{tag}.jpg", quality=85); print("plates (overlap, clip, cross):", check(logs)); sys.exit()
    N = int(END * FPS)
    missing = [n for n in range(N) if n / FPS < BTW["t0"] + TRANS and not os.path.exists(f"{FD}/f_{n:05d}.png")]
    assert not missing, f"missing 3D frames: {missing[:5]}... ({len(missing)})"
    logs = []
    for n in range(N):
        t = n / FPS
        if t < BTW["t0"] + TRANS:
            a = json.load(open(f"{AD}/f_{n:05d}.json"))["a"]; overlays(t, a, logs)
    over, clip, cross = check(logs)
    build_audio()
    M_ = R.meta()
    M_["pops"] = [dict(txt=P["txt"], t0=round(P["t0"], 3), t1=round(P["t1"], 3), beat="k") for P in PLATES]
    M_["leader_cross"] = cross; M_["label_clip"] = clip; M_["label_overlap"] = over
    if os.path.exists(f"tmp/motion_{REEL}.json"):       # drawing space = the 3D scene with the camera removed (scene_terko.py --motion)
        mo = json.load(open(f"tmp/motion_{REEL}.json"))
        def runs(pred, minlen):
            out, r0 = [], None
            for row in mo + [[mo[-1][0] + 1 / 30, 9, 9, 9, 1]]:
                if pred(row): r0 = row[0] if r0 is None else r0
                else:
                    if r0 is not None and row[0] - r0 > minlen: out.append((round(r0, 2), round(row[0] - r0, 2)))
                    r0 = None
            return out
        M_["draw_static"] = dict(freeze=runs(lambda r: r[1] < 1e-6 and r[2] == 0 and r[3] == 0 and r[4] == 0, 0.7),
                                 low=runs(lambda r: r[1] < 0.002 and r[2] == 0 and r[3] == 0 and r[4] == 0, 1.0))
    json.dump(M_, open(f"tmp/{V}_meta.json", "w"), ensure_ascii=False, indent=1)
    print("plate overlap", over[:4], "clip", clip[:4], "cross", cross[:4], flush=True)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1080x1920", "-r", str(FPS), "-i", "-",
                            "-i", f"tmp/{V}_audio.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", f"tmp/{V}_main.mp4"], stdin=subprocess.PIPE)
    with Pool(5) as pool:
        for k, by in enumerate(pool.imap(frame_bytes, range(N), chunksize=4)):
            enc.stdin.write(by)
            if k % 300 == 0: print("frame", k, "/", N, flush=True)
    enc.stdin.close(); enc.wait(); print("done", round(END, 2), "s", N, "frames")
