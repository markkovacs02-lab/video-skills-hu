"""SajatBrand tip reels: flat 2D cairo diagrams bound to Whisper word timings + approved-text captions + pops.
Usage: render.py K|R|B            -> tmp/<V>_main.mp4, tmp/<V>_cta.wav, tmp/<V>_meta.json
       render.py K --stills [fr]  -> qa/<V>_beats.jpg (each beat at a few fractions, full-res PNGs in qa/)
The OLDAL end card is appended by kit-v2 add_comment_cta_logo.py (build.sh)."""
import json, math, os, re, subprocess, sys, wave, difflib
from multiprocessing import Pool
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from lib import *
import lib
os.chdir(lib.H0); os.makedirs("tmp", exist_ok=True); os.makedirs("qa", exist_ok=True)
V = sys.argv[1]; FPS, SR = 30, 48000
FD = os.path.expanduser("~/video-assets/fonts"); FB, FX = f"{FD}/Poppins-Bold.ttf", f"{FD}/Poppins-ExtraBold.ttf"
SFXD = os.path.expanduser("~/video-assets/sfx")
ASR = json.load(open("compose/asr.json")); TXD = json.load(open("script_display.json"))
CX, CAP_Y, POP_Y, GAP, T0, TRANS = 500, 1250, 200, 0.3, 0.15, 0.24
import scenes
VID = scenes.VIDEOS[V]
TOPIC = VID["topic"]
scenes.TRADE = VID.get("trade", "szerelő"); scenes.ICON = VID.get("icon", "drop"); scenes.BIZ = VID["biz"]


def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f], capture_output=True, text=True).stdout)


def pcm(f): return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout, np.float32)


def nbsp(s):
    """non-breaking joins: number groups, 'Google Cégprofil', adjective + noun ('külső falon') and verb + preverb ('jelenik meg')."""
    s = re.sub(r"(?<![\w,])(\d+(?:,\d+)?) ", "\\1\u00a0", s).replace("Google Cégprofil", "Google\u00a0Cégprofil")
    s = re.sub(r"(?<=\w) (melletti|alatti|feletti|mögötti|előtti|közötti)\b", "\u00a0\\1", s)     # "fal melletti" stays together
    s = re.sub(r"(?i)\b(kész) (az?) (?=\w)", "\\1\u00a0\\2\u00a0", s)     # "kész az erkély" reads as one phrase
    s = re.sub(r"(?i)\b(külső|belső|hideg|meleg|fekete|friss|száraz|kerti|föld alatti) (?!(?:a|az|és|is|de|meg|el|nem|nagy|kis|része|egy)\b)(?=[a-záéíóöőúüű])", lambda m: m.group(1) + "\u00a0", s)
    s = re.sub(r"(?<=[a-záéíóöőúüű]) (meg|le|el|fel|ki|be)(?=[.,?!:]|$| az? )", "\u00a0\\1", s)
    return s


NUMW = {"egy": "1", "kettő": "2", "két": "2", "három": "3", "négy": "4", "öt": "5", "hat": "6", "hét": "7", "nyolc": "8", "kilenc": "9",
        "tíz": "10", "húsz": "20", "harminc": "30", "másfél": "1,5", "tizenöt": "15", "tizennyolc": "18", "száz": "100",
        "hetvenöt": "75", "negyvenöt": "45", "centis": "cm"}


def subtoks(x):
    """sub-tokens used for matching: digit groups and letter runs; spoken number words map to digits (both sides, consistently)."""
    out = []
    for m in re.findall(r"\d+(?:,\d+)?|[^\W\d_]+", x.lower()):
        out.append(NUMW.get(m, m))
    return out


def align(take, keys):
    """approved display words (per sentence key) with Whisper timings. Matching runs on sub-tokens (nbsp groups, hyphenated
    compounds and digits split; '1'/'egy', '1,5'/'másfél' equivalent), so '1 hét' never inherits the time of 'Cégprofil'."""
    asr = ASR[take]; per = [nbsp(TXD[k]).split(" ") for k in keys]; sw = [x for p in per for x in p]
    A_ = []                       # asr sub-tokens with times (a word with n sub-tokens is split evenly)
    for w in asr:
        st = subtoks(w["w"]); n = len(st)
        for k, s in enumerate(st): A_.append((s, w["s"] + (w["e"] - w["s"]) * k / n, w["s"] + (w["e"] - w["s"]) * (k + 1) / n))
    D_ = [(s, j) for j, x in enumerate(sw) for s in (subtoks(x) or ["_"])]
    sm = difflib.SequenceMatcher(None, [a[0] for a in A_], [d[0] for d in D_], autojunk=False)
    T = [None] * len(D_)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1): T[j1 + k] = (A_[i1 + k][1], A_[i1 + k][2])
        elif j2 > j1:
            s0 = A_[i1][1] if i1 < len(A_) else A_[-1][2]; e0 = A_[i2 - 1][2] if i2 > i1 else s0 + 0.3
            n = j2 - j1
            for k in range(n): T[j1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
    out = []
    for j, x in enumerate(sw):
        ts = [T[i] for i, (_, jj) in enumerate(D_) if jj == j]
        out.append(dict(w=x, s=ts[0][0], e=ts[-1][1]))
    res, i = {}, 0
    for k, p in zip(keys, per): res[k] = out[i:i + len(p)]; i += len(p)
    return res


def onsets(f, words, thr_db=-42.0, win=0.01):
    """Whisper often starts a sentence-initial word inside the preceding pause. Move a word's start to the real energy onset
    when the audio right after its Whisper start is silent."""
    x = pcm(f); hop = int(win * SR)
    rms = np.array([20 * np.log10(np.sqrt((x[i:i + hop] ** 2).mean()) + 1e-9) for i in range(0, len(x) - hop, hop)])
    ws0 = [w["s"] for w in words]          # Whisper's own starts: the "next word" guards below compare against these
    for k_, w in enumerate(words):        # LATE starts: Whisper often puts a word after a pause too late; pull it back to the onset
        i0 = int(w["s"] / win); lo = max(0, i0 - 60)
        if k_ > 0: lo = max(lo, int(words[k_ - 1]["e"] / win) - 5)
        seg = rms[lo:i0 + 1]
        sil = np.where(seg < -50)[0]
        if len(sil):
            j = lo + sil[-1] + 1
            while j < i0 and rms[j] < thr_db: j += 1
            if j * win < w["s"] - 0.06: w["s"] = j * win
    for wi, w in enumerate(words):
        i0 = int(w["s"] / win); i1 = min(len(rms), i0 + 30)
        if i1 - i0 < 5: continue
        nxt = ws0[wi + 1] if wi + 1 < len(words) else 1e9
        seg = rms[i0:i1]
        if seg.min() < -55:          # a real pause inside the first 0.3 s: the word starts after it
            j = i0 + int(np.argmin(seg))
            jl = i0 + int(np.where(seg < -55)[0][-1])        # the LAST silent frame, if only breath/quiet lies before it
            if rms[i0:jl + 1].max() < -30: j = jl
            jf = i0 + int(np.where(seg < -55)[0][0])
            jr = jf
            while jr < len(rms) and rms[jr] < -55: jr += 1
            if jf - i0 > 18 and rms[i0:jf].max() > -30 and jr - jf < 5: continue    # a very short dip after speech: a stop closure INSIDE the word
            while j < len(rms) and rms[j] < thr_db: j += 1
            if j * win >= nxt + 0.03: continue                 # the next word clearly starts before that onset: the pause is AFTER this word
            if j * win < w["e"] - 0.05: w["s"] = j * win
            elif j * win < w["e"] + 1.0 and seg.min() < -60:   # Whisper stretched the word over the whole pause ("Ha" 24.94-25.80)
                w["s"] = j * win; w["e"] = max(w["e"], w["s"] + 0.12)
    for wi, w in enumerate(words):         # a quiet gap (>= 0.08 s under -42 dB: pause or breath) early in the word: it starts after it
        i0 = int(w["s"] / win); hi = min(len(rms), i0 + 45, int(w["e"] / win) + 5)
        nxt = ws0[wi + 1] if wi + 1 < len(words) else 1e9
        q = rms[i0:hi] < -42; runs, k = [], 0
        while k < len(q):
            if q[k]:
                j = k
                while j < len(q) and q[j]: j += 1
                if j - k >= 8 and k <= 35: runs.append((k, j))
                k = j
            else: k += 1
        runs = [r_ for r_ in runs if (i0 + r_[1]) * win < nxt + 0.03]    # a gap the NEXT word clearly starts before lies AFTER this word
        if runs:
            j = i0 + runs[-1][1]
            while j < len(rms) and rms[j] < -35: j += 1
            voiced = (rms[j:j + 15] > -30).sum() >= 6                     # real speech follows the gap (not a trailing breath)
            if voiced and j * win < w["e"] + 0.2: w["s"] = j * win; w["e"] = max(w["e"], w["s"] + 0.1)
    for w in words:                        # a start sitting on an inhale (breath, quieter than -36 dB) moves to the voiced onset
        i0 = int(w["s"] / win); hi = min(len(rms), i0 + 60)
        loud = np.where(rms[i0:hi] > -30)[0]
        if len(loud) and loud[0] >= 12 and rms[i0:i0 + max(1, loud[0] - 3)].max() < -34 and (i0 + loud[0]) * win < w["e"] + 0.3:
            w["s"] = (i0 + loud[0]) * win - 0.02; w["e"] = max(w["e"], w["s"] + 0.1)
    for a_, b_ in zip(words, words[1:]):    # keep word starts in order after the corrections
        if b_["s"] < a_["s"] + 0.06: b_["s"] = a_["s"] + 0.06; b_["e"] = max(b_["e"], b_["s"] + 0.06)
    return words


# ---------------------------------------------------------------- timeline
TKEY = VID.get("take", f"{V}_har.mp3")          # a reel can point at a patched take (e.g. V_har_v2.mp3)
SELF = bool(VID.get("selfcta"))   # the take ends with its own CTA ("Írd kommentbe: ..."): no twist, that part plays over the card
TAKE = f"el/{TKEY}"; TC = TAKE if SELF else "el/TC_har.mp3"
d_take = dur(TAKE)
A = align(TKEY, VID["keys"]); ATC = {"tw": [], "cta": []} if SELF else align("TC_har.mp3", ["tw", "cta"])
ASRM = json.load(open("compose/asr_medium.json")) if os.path.exists("compose/asr_medium.json") else {}


def medium_starts(take, words):
    """large-v3 word starts often lag; where Whisper-medium has the same word nearby with an EARLIER start, use it."""
    mw = ASRM.get(take)
    if not mw: return words
    nz = lambda x: re.sub(r"[^\wáéíóöőúüű]", "", x.lower())
    for w in words:
        key = nz(w["w"].split("\u00a0")[0])[:5]
        if not key or key.isdigit(): continue
        c = [m["s"] for m in mw if nz(m["w"])[:5] == key and -0.6 < m["s"] - w["s"] < 0.1]
        if c and min(c) < w["s"] - 0.05: w["s"] = max(min(c), w["s"] - 0.45)
    return words


for k in VID["keys"]: medium_starts(TKEY, A[k])
if not SELF: medium_starts("TC_har.mp3", ATC["tw"])
onsets(TAKE, [w for k in VID["keys"] for w in A[k]])     # whole take, so a sentence start is bounded by the previous word
for (_k, _i), _s in VID.get("wfix", {}).items():   # per-reel word-start fixes (take time, s), checked against Whisper-medium + energy
    A[_k][_i]["s"] = _s
if not SELF: onsets(TC, ATC["tw"])


def crowd_fix(take, words, gap=0.2):
    """large-v3 sometimes starts a word inside the previous (short) word. If a start is within `gap` of the previous
    word's start, take Whisper-medium's later start for it (same word, within 0.5 s)."""
    mw = ASRM.get(take)
    if not mw: return words
    nz = lambda x: re.sub(r"[^\wáéíóöőúüű]", "", x.lower())
    for i in range(1, len(words)):
        w, pw = words[i], words[i - 1]
        if w["s"] - pw["s"] >= gap: continue
        key = nz(w["w"].split("\u00a0")[0])[:5]
        c = [m["s"] for m in mw if key and nz(m["w"])[:5] == key and 0 < m["s"] - w["s"] < 0.5]
        if c: w["s"] = min(min(c), w["e"] - 0.1)
    return words


crowd_fix(TKEY, [w for k in VID["keys"] for w in A[k]])
if SELF:                       # cut the take in the pause before "Írd": main video before, CTA card after
    _ia = next(i for i, w in enumerate(ASR[TKEY]) if w["w"].lower().startswith("írd"))
    CUT = (ASR[TKEY][_ia - 1]["e"] + ASR[TKEY][_ia]["s"]) / 2
    TC0 = T0 + CUT
else:
    CUT = next(w["s"] for w in ASR["TC_har.mp3"] if w["w"].lower().startswith("ír"))      # Whisper start of "Írd"
    TC0 = T0 + d_take + GAP
_xt = pcm(TAKE); TAKE_RMS = np.array([20 * np.log10(np.sqrt((_xt[i:i + SR // 100] ** 2).mean()) + 1e-9) for i in range(0, len(_xt) - SR // 100, SR // 100)])
END = (TC0 if SELF else TC0 + CUT) + 0.1          # +0.1 s silent clean hold
CLEAN = END - 0.25              # last frames carry no caption/pop: the CTA card blurs the last frame
WORDS = []
for k in VID["keys"]:
    for w in A[k]: WORDS.append(dict(w=w["w"], s=T0 + w["s"], e=T0 + w["e"], l=k))
for w in ATC["tw"]: WORDS.append(dict(w=w["w"], s=TC0 + w["s"], e=TC0 + w["e"], l="tw"))
FUNC = {"túl", "a", "az", "és", "de", "hogy", "ha", "meg", "is", "el", "mert", "majd", "ezért", "amíg", "utána", "most", "csak", "nem", "már", "van", "így", "ez", "ezt", "azt", "ahol", "ott", "soha", "pedig", "vagy", "mint", "még", "sem", "se", "ne", "egy"}
BEATS = []
for i, k in enumerate(VID["keys"] + ([] if SELF else ["tw"])):
    ws = [w for w in WORDS if w["l"] == k]
    lead = next((x for x in ws if re.sub(r"[^\wáéíóöőúüű]", "", x["w"].lower()) not in FUNC), ws[0])   # cut on the first content word
    b0 = 0.0 if i == 0 else (TC0 - 0.15 if k == "tw" else ws[0]["s"] - 0.15)      # cut just before the first (onset-corrected) word
    if 0 < i and k != "tw":     # never cut more than 0.25 s before the first word's (onset-corrected) start, nor before the previous sentence ends
        prev_e = max(x["e"] for x in WORDS if x["l"] == VID["keys"][i - 1])
        b0 = max(b0, ws[0]["s"] - 0.25, min(prev_e + 0.05, ws[0]["s"] - 0.05))
        # never cut before the previous word's last syllable has finished sounding (measured on the take's energy)
        # (walk forward from the previous word's start to the first real pause, >= 0.15 s under -50 dB)
        pw = max((x for x in WORDS if x["l"] == VID["keys"][i - 1]), key=lambda x: x["s"])
        j = int((pw["s"] - T0) * 100); j_end = min(len(TAKE_RMS), j + 250); quiet = 0
        while j < j_end:
            quiet = quiet + 1 if TAKE_RMS[j] < -50 else 0
            if quiet >= 15: break
            j += 1
        pend = T0 + (j - quiet + 1) / 100
        if pend + 0.03 > ws[0]["s"] - 0.05:
            print(f"cut guard {k}: previous sentence sounds until {pend:.2f}, first word at {ws[0]['s']:.2f}", file=sys.stderr)
        b0 = max(b0, min(pend + 0.03, ws[0]["s"] - 0.05))
    BEATS.append(dict(key=k, t0=b0, ws=ws, fn=VID["beats"].get(k, scenes.SHARED.get(k)), pops=VID["pops"].get(k, scenes.SHARED_POPS.get(k, [])),
                      sfx=VID["sfx"].get(k, scenes.SHARED_SFX.get(k, []))))
for i, b in enumerate(BEATS): b["t1"] = BEATS[i + 1]["t0"] if i + 1 < len(BEATS) else END


def nzw(x): return re.sub(r"[^\wáéíóöőúüű²/]", "", x.lower())


def wfun(b):
    def w(sub, n=0, end=False):
        hits = [x for x in b["ws"] if nzw(sub) in nzw(x["w"])]
        if len(hits) <= n: raise KeyError(f"{b['key']}: word '{sub}' #{n} not found in {[x['w'] for x in b['ws']]}")
        return (hits[n]["e"] if end else hits[n]["s"]) - b["t0"]
    return w


for b in BEATS: b["w"] = wfun(b); b["d"] = b["t1"] - b["t0"]

# ---------------------------------------------------------------- audio
aud = np.zeros(int((END + 1) * SR), np.float32)
def put(x, at, g=1.0): i = int(at * SR); aud[i:i + len(x)] += g * x[: max(0, len(aud) - i)]
_tk = pcm(TAKE).copy()
if VID.get("softstart"):         # voice starts at -8 dB and rises to 0 dB over the first ~4 s (about -5 dB in second 1)
    _n = min(len(_tk), int(4.0 * SR)); _tk[:_n] *= 10 ** (np.linspace(-8.0, 0.0, _n) / 20)     # linear in dB
if SELF:
    ci = int(CUT * SR); fl = int(0.015 * SR); p0 = _tk[:ci].copy(); p0[-fl:] *= np.linspace(1, 0, fl); put(p0, T0)
    cta = _tk[ci:].copy(); cta[:fl] *= np.linspace(0, 1, fl)
else:
    put(_tk, T0)
    tc = pcm(TC); ci = int(CUT * SR); p1 = tc[:ci].copy(); fl = int(0.015 * SR); p1[-fl:] *= np.linspace(1, 0, fl); put(p1, TC0)
    cta = tc[ci:].copy(); cta[:fl] *= np.linspace(0, 1, fl)
with wave.open(f"tmp/{V}_cta.wav", "wb") as w_:
    w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(cta, -1, 1) * 32767).astype(np.int16).tobytes())
POPWAV = pcm(f"{SFXD}/pop.wav")
for b in BEATS:
    for pp in b["pops"]: put(POPWAV, b["t0"] + b["w"](pp[1]), 0.2)
    for nm, ws_, off, g in b["sfx"]: put(pcm(f"{SFXD}/{nm}.wav"), b["t0"] + b["w"](ws_) + off, g)
with wave.open(f"tmp/{V}_audio.wav", "wb") as w_:
    w_.setnchannels(1); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((np.clip(aud[: int(END * SR)], -1, 1) * 32767).astype(np.int16).tobytes())
if VID.get("softstart") and "--stills" not in sys.argv:
    # pre-level main + CTA voice by the same gain to about -14 LUFS with a gentle limiter, so finalize.py's two-pass
    # loudnorm stays in linear mode (its dynamic fallback would flatten the -8 dB soft start). Same method as tip3d.
    _r = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", f"tmp/{V}_audio.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    _gdb = -14.2 - float(re.findall(r"I:\s+(-?[\d.]+) LUFS", _r)[-1])
    for _f in (f"tmp/{V}_audio.wav", f"tmp/{V}_cta.wav"):
        os.replace(_f, _f[:-4] + "_raw.wav")
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", _f[:-4] + "_raw.wav", "-af", f"volume={_gdb:.2f}dB,alimiter=limit=0.76:attack=2:release=60:level=disabled",
                        "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", _f], check=True)
    print("pre-level gain", round(_gdb, 2), "dB", flush=True)

# ---------------------------------------------------------------- captions (screenreel convention)
def disp(w): return (re.sub(r"[.,:;!?]+$", "", w) if not re.search(r"\?$", w) else w).replace("\u00a0", " ")
CF = ImageFont.truetype(FB, 74)
CFB = ImageFont.truetype(FB, 66)
CHF, CHW = (CFB, 780) if VID.get("capstyle") == "box" else (CF, 780)      # chunk width is measured in the caption font in use
CH, cur = [], []
for j, w in enumerate(WORDS):
    cur.append(w); nx = WORDS[j + 1] if j + 1 < len(WORDS) else None
    too_wide = nx is not None and CHF.getlength(" ".join(disp(x["w"]) for x in cur + [nx])) + 22 * len(cur) > CHW   # never auto-shrink
    nn = WORDS[j + 2] if j + 2 < len(WORDS) else None
    # do not leave one short word stranded as its own chunk at the end of a phrase ("soha ne takard | el")
    strand = (nx is not None and nx["l"] == w["l"] and not re.search(r"[.!?:,]$", w["w"]) and (re.search(r"[.!?:,]$", nx["w"]) or nn is None or nn["l"] != nx["l"])
              and len(re.sub(r"[^\wáéíóöőúüű]", "", nx["w"])) <= 4 and not too_wide and len(cur) == 3
              and CHF.getlength(" ".join(disp(x["w"]) for x in cur + [nx])) + 22 * len(cur) <= CHW)
    if (len(cur) >= 3 and not strand) or re.search(r"[.!?:,]$", w["w"]) or nx is None or nx["l"] != w["l"] or too_wide:
        # a trailing article/conjunction would flash for ~0.1 s before the next chunk: carry it over to the next chunk
        k = len(cur)
        if nx is not None and nx["l"] == w["l"] and not re.search(r"[.!?:,]$", w["w"]):
            while k > 1 and re.sub(r"[^\wáéíóöőúüű]", "", cur[k - 1]["w"].lower()) in FUNC: k -= 1
            if all(re.sub(r"[^\wáéíóöőúüű]", "", x["w"].lower()) in FUNC for x in cur[:k]): k = len(cur)   # all function words: keep together
        if k < len(cur):
            CH.append(cur[:k]); cur = cur[k:]
        else:
            CH.append(cur); cur = []
def _fits(ws_): return CHF.getlength(" ".join(disp(x["w"]) for x in ws_)) + 22 * (len(ws_) - 1) <= CHW
def _fn(x): return re.sub(r"[^\wáéíóöőúüű]", "", x["w"].lower()) in FUNC
i = 0
while i < len(CH):           # post-pass: no stranded short single word, no function-word-only chunk before a lone word
    c = CH[i]
    if len(c) == 1 and i > 0 and CH[i - 1][0]["l"] == c[0]["l"] and len(re.sub(r"[^\wáéíóöőúüű]", "", c[0]["w"])) <= 4 and len(CH[i - 1]) >= 2 \
            and not re.search(r"[.!?:,]$", CH[i - 1][-1]["w"]):
        if _fits(CH[i - 1] + c) and len(CH[i - 1]) < 4: CH[i - 1] = CH[i - 1] + c; CH.pop(i); continue
        CH[i] = [CH[i - 1][-1]] + c; CH[i - 1] = CH[i - 1][:-1]; c = CH[i]
    if all(_fn(x) for x in c) and i + 1 < len(CH) and CH[i + 1][0]["l"] == c[0]["l"] and _fits(c + CH[i + 1]) and len(c) + len(CH[i + 1]) <= 4:
        CH[i] = c + CH[i + 1]; CH.pop(i + 1); continue
    i += 1
assert [x["w"] for c in CH for x in c] == [x["w"] for x in WORDS], "chunking lost words"
_allfn = lambda c: all(re.sub(r"[^\wáéíóöőúüű]", "", x["w"].lower()) in FUNC for x in c)
# a chunk that opens with a short function word waits until just before the next word, so the word never sits alone > 0.3 s
for c in CH:
    c[0]["r"] = c[0]["s"]
    if len(c) > 1 and re.sub(r"[^\wáéíóöőúüű]", "", c[0]["w"].lower()) in FUNC and len(re.sub(r"[^\wáéíóöőúüű]", "", c[0]["w"])) <= 3 and c[1]["s"] - c[0]["s"] > 0.12:
        c[0]["r"] = c[1]["s"] - 0.12          # a short opener is spoken right before the next word; never shown over a breath
    for x in c[1:]: x["r"] = x["s"]
# each chunk stays up until the next one starts (no empty caption gaps inside the spoken part), at most 1.6 s after its last word
for i in range(len(CH) - 1):    # function-word-only chunks ("és a", "pedig") sit alone for at most 0.28 s
    if _allfn(CH[i]) and len(CH[i]) <= 2 and CH[i + 1][0]["l"] == CH[i][0]["l"]:
        CH[i][0]["r"] = max(CH[i][0]["r"], CH[i + 1][0]["r"] - 0.28)
        for x in CH[i][1:]: x["r"] = max(x["r"], CH[i][0]["r"])
for i in range(1, len(CH)):    # the previous chunk's last word gets >= 0.3 s on screen (next chunk may start up to 0.25 s late)
    if CH[i][0]["l"] == CH[i - 1][0]["l"] and not (_allfn(CH[i - 1]) and len(CH[i - 1]) <= 2):
        need = CH[i - 1][-1]["r"] + 0.3
        if CH[i][0]["r"] < need:
            CH[i][0]["r"] = min(need, CH[i][0]["s"] + 0.1)
            for x in CH[i][1:]: x["r"] = max(x["r"], CH[i][0]["r"])
for i in range(1, len(CH)):    # every chunk stays up at least 0.3 s (e.g. the hook's "Van" before a long compound); never push > 0.12 s
    if CH[i][0]["l"] == CH[i - 1][0]["l"] and CH[i][0]["r"] < CH[i - 1][0]["r"] + 0.3 and not (_allfn(CH[i - 1]) and len(CH[i - 1]) <= 2):
        CH[i][0]["r"] = min(CH[i - 1][0]["r"] + 0.3, CH[i][0]["s"] + 0.12)
        for x in CH[i][1:]: x["r"] = max(x["r"], CH[i][0]["r"])
for i in range(len(CH) - 1):    # final pass: a 1-2 word function-only chunk appears as one unit, 0.28 s before the next chunk
    if _allfn(CH[i]) and len(CH[i]) <= 2 and CH[i + 1][0]["l"] == CH[i][0]["l"]:
        r0 = CH[i + 1][0]["r"] - 0.28
        if i > 0: r0 = max(r0, CH[i - 1][-1]["r"] + 0.3)
        if i == 0 or CH[i - 1][0]["l"] != CH[i][0]["l"]: r0 = max(r0, CH[i][0]["s"])     # sentence-initial ("Ha"): never over silence
        for x in CH[i]: x["r"] = r0
BEND = {b["key"]: b["t1"] for b in BEATS}     # captions end at their own scene change
if VID.get("continuous"):                      # a continuous scene has no visual cut between lines: only the twist cuts
    BEND = {k: (TC0 - 0.15 if k != "tw" else v) for k, v in BEND.items()}
CHK = [dict(words=c, s=c[0]["r"] - 0.05, e=min(CH[i + 1][0]["r"] - 0.05 if i + 1 < len(CH) else END, c[-1]["e"] + 1.6, BEND[c[0]["l"]] - 0.02, CLEAN))
       for i, c in enumerate(CH)]


def cap_layer_box(ws_, t):
    """caption style 'box': the short phrase in white inside a dark rounded box, the word being spoken in blue."""
    txts = [disp(w["w"]) for w in ws_]; sp = 20; f = CFB
    tw = sum(f.getlength(x) for x in txts) + sp * (len(txts) - 1)
    if tw > 760: f = ImageFont.truetype(FB, int(66 * 760 / tw)); tw = sum(f.getlength(x) for x in txts) + sp * (len(txts) - 1)
    lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    asc, desc = f.getmetrics(); hh = asc + desc
    x0 = CX - tw / 2 - 34; x1 = CX + tw / 2 + 34; y0 = 100 - hh / 2 - 22; y1 = 100 + hh / 2 + 18
    d.rounded_rectangle((x0 + 4, y0 + 8, x1 + 4, y1 + 8), radius=30, fill=(0, 0, 0, 70))
    d.rounded_rectangle((x0, y0, x1, y1), radius=30, fill=(17, 20, 24, 235))
    cur = max([i for i, w in enumerate(ws_) if t >= w["r"] - 0.05], default=-1)
    x = CX - tw / 2
    for i, (w, tx) in enumerate(zip(ws_, txts)):
        d.text((x, 100 - hh / 2), tx, font=f, fill=(77, 163, 255, 255) if i == cur else (255, 255, 255, 255))
        x += f.getlength(tx) + sp
    return lay


def cap_layer(ws_, t):
    if VID.get("capstyle") == "box": return cap_layer_box(ws_, t)
    txts = [disp(w["w"]) for w in ws_]; sp = 22; f = CF
    tw = sum(f.getlength(x) for x in txts) + sp * (len(txts) - 1)
    if tw > 780: f = ImageFont.truetype(FB, int(74 * 780 / tw)); tw = sum(f.getlength(x) for x in txts) + sp * (len(txts) - 1)
    lay = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); sh = Image.new("RGBA", (W, 200), (0, 0, 0, 0)); d, ds = ImageDraw.Draw(lay), ImageDraw.Draw(sh); x = CX - tw / 2
    cur = max([i for i, w in enumerate(ws_) if t >= w["r"] - 0.05], default=-1)
    for i, (w, tx) in enumerate(zip(ws_, txts)):
        if t >= w["r"] - 0.05:
            ds.text((x, 60), tx, font=f, fill=(0, 0, 0, 200), stroke_width=9, stroke_fill=(0, 0, 0, 200))
            d.text((x, 50), tx, font=f, fill=(255, 214, 0, 255) if i == cur else (255, 255, 255, 255), stroke_width=7, stroke_fill=(20, 20, 24, 255))
        x += f.getlength(tx) + sp
    sh = sh.filter(ImageFilter.GaussianBlur(9)); sh.alpha_composite(lay); return sh


def pop_img(txt):
    size = 112; f = ImageFont.truetype(FX, size)
    while f.getlength(txt) > 740: size -= 6; f = ImageFont.truetype(FX, size)
    bb = f.getbbox(txt, stroke_width=8); w, h = bb[2] - bb[0] + 60, bb[3] - bb[1] + 70
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); ox, oy = 20 - bb[0], 20 - bb[1]
    for k in range(12, 0, -1): d.text((ox + k * 0.6, oy + k), txt, font=f, fill=(196, 120, 0), stroke_width=8, stroke_fill=(15, 12, 10))
    d.text((ox, oy), txt, font=f, fill=(255, 214, 0), stroke_width=8, stroke_fill=(15, 12, 10)); return im.rotate(-3, resample=Image.BICUBIC, expand=True)


POPS = []
ALLP = sorted(b["t0"] + b["w"](pp[1]) for b in BEATS for pp in b["pops"])
for b in BEATS:
    ps = sorted((b["t0"] + b["w"](pp[1]), pp[0], (b["t0"] + b["w"](pp[2]) if len(pp) > 2 else 1e9)) for pp in b["pops"])
    for i, (t0, tx, tend) in enumerate(ps):
        t1 = min(t0 + 1.7, b["t1"] - 0.02, ps[i + 1][0] - 0.05 if i + 1 < len(ps) else 1e9, CLEAN, tend - 0.05)
        t1 = min(t1, min([x for x in ALLP if x > t0 + 0.01], default=1e9) - 0.05, END - 0.05)
        POPS.append(dict(txt=tx, img=pop_img(tx), t0=t0, t1=t1, beat=b["key"]))

# ---------------------------------------------------------------- static layers
def build_bg():
    g = np.linspace(0, 1, H)[:, None]; top, bot = np.array(rgb("eef2fc")), np.array(rgb("dfe6f7"))
    arr = (top[None, None, :] * (1 - g[..., None]) + bot[None, None, :] * g[..., None]) * np.ones((1, W, 1))
    bg = Image.fromarray(arr.astype(np.uint8)).convert("RGBA")
    cv = Canvas(clip=False)
    for yy in range(40, H, 46):           # faint dot grid
        for xx in range(30, W, 46): cv.circle(xx, yy, 2.2, fill=BLUE + (0.10,), stroke=None)
    cv.rrect(PX0, PY0, PX1 - PX0, PY1 - PY0, PR, fill=WHITE, stroke=None, shadow=18)
    cv.c.new_path(); bg.alpha_composite(cv.to_pil(blur=9))
    ov = Canvas(clip=False)                # header tab
    x0, y0 = PX0 + 28, PY0 + 28
    TAG = VID.get("tag", "PRO TIPP")
    ov.rrect(x0 - 6, y0 - 6, ov.tw(TAG, 30, "x") + ov.tw(TOPIC, 30, "s") + 96, 64, 32, fill=(255, 255, 255, 0.92), stroke=None)   # readable on night skies too
    ov.rrect(x0, y0, ov.tw(TAG, 30, "x") + 40, 52, 26, fill=BLUE, stroke=None)
    ov.text(x0 + 20, y0 + 26, TAG, 30, WHITE, "x", "l")
    ov.text(x0 + ov.tw(TAG, 30, "x") + 60, y0 + 26, TOPIC, 30, MUT, "s", "l")
    return bg, ov.to_pil()


BG, HDR = build_bg()
DOTS = []
for i in range(len(BEATS)):
    cv = Canvas(clip=False); n = len(BEATS); x0 = CX - (n - 1) * 15
    for k in range(n):
        if k == i: cv.rrect(x0 + k * 30 - 14, PY1 - 32, 28, 12, 6, fill=BLUE, stroke=None)
        else: cv.circle(x0 + k * 30, PY1 - 26, 5, fill=(35, 70, 168, 0.25 if k > i else 0.55), stroke=None)
    DOTS.append(cv.to_pil())


CONT = bool(VID.get("continuous"))


def GW(sub, n=0, end=False, key=None):
    """global video time of a word (continuous scenes): n-th match of `sub` in the take, optionally within one line key."""
    hits = [x for x in WORDS if (key is None or x["l"] == key) and x["l"] != "tw" and nzw(sub) in nzw(x["w"])]
    if len(hits) <= n: raise KeyError(f"word '{sub}' #{n} not found")
    return hits[n]["e"] if end else hits[n]["s"]


def draw_beat(cv, b, lt, cam=True):
    """the beat drawing under its Ken Burns transform. Continuous videos draw ONE scene on the global clock instead."""
    if not cam:                            # drawing space: no camera move at all (motion QA)
        if CONT and b["key"] != "tw": VID["scene"](cv, b["t0"] + lt, GW)
        else: b["fn"](cv, lt, b["d"], b["w"])
        return
    if CONT and b["key"] != "tw":
        tt = b["t0"] + lt
        with cv.tr(s=1 + 0.04 * ease(tt / max(1.0, TC0)), x=10 * math.sin(tt * 2 * math.pi / 7.0), y=8 * math.sin(tt * 2 * math.pi / 9.0 + 1.0), ox=CX, oy=760):
            VID["scene"](cv, tt, GW)
    else:
        # slow push-in plus a gentle drift (Ken Burns), so no beat ever sits visually frozen
        with cv.tr(s=1 + 0.04 * ease(lt / b["d"]), x=10 * math.sin(lt * 2 * math.pi / 7.0), y=8 * math.sin(lt * 2 * math.pi / 9.0 + 1.0), ox=CX, oy=760):
            b["fn"](cv, lt, b["d"], b["w"])


def scene_img(b, lt):
    cv = Canvas(); draw_beat(cv, b, lt)
    return cv.to_pil()


def frame(n, tt=None, caps=True):
    tt = n / FPS if tt is None else tt
    i = max(k for k, b in enumerate(BEATS) if tt >= b["t0"]); b = BEATS[i]; lt = tt - b["t0"]
    fr = BG.copy()
    if i > 0 and lt < TRANS and not (CONT and b["key"] != "tw"):   # quick direct crossfade old -> new (none inside a continuous scene)
        p = BEATS[i - 1]; f1 = BG.copy(); f1.alpha_composite(scene_img(p, tt - p["t0"]))
        fr.alpha_composite(scene_img(b, lt)); fr = Image.blend(f1, fr, ease(lt / TRANS))
    else:
        fr.alpha_composite(scene_img(b, lt))
    fr.alpha_composite(HDR); fr.alpha_composite(DOTS[i])
    for p in POPS:
        if p["t0"] <= tt < p["t1"]:
            s = back((tt - p["t0"]) / 0.28, 2.0); fade = min(1, (p["t1"] - tt) / 0.15)
            im = p["img"].resize((max(1, int(p["img"].width * s)), max(1, int(p["img"].height * s))))
            if fade < 1: im.putalpha(im.getchannel("A").point(lambda v: int(v * fade)))
            fr.alpha_composite(im, (int(CX - im.width / 2), int(POP_Y - im.height / 2)))
    if caps:
        for c in CHK:
            if c["s"] <= tt < c["e"]: fr.alpha_composite(cap_layer(c["words"], tt), (0, CAP_Y))
    return fr.convert("RGB")


def frame_bytes(n): return frame(n).tobytes()


CLIPS = []


def _nocam(tt):
    i = max(k for k, b in enumerate(BEATS) if tt >= b["t0"]); b = BEATS[i]
    cv = Canvas(); draw_beat(cv, b, tt - b["t0"], cam=False)
    im = cv.to_pil().convert("L").crop((PX0, PY0, PX1, PY1)).resize(((PX1 - PX0) // 4, (PY1 - PY0) // 4))
    return np.asarray(im, dtype=np.int16)


def draw_static(fps=15):
    """motion of the DRAWING itself (camera excluded): stretches > 1.0 s where < 0.5 % of panel pixels change, and > 0.7 s
    where nothing changes at all (freeze)."""
    ts = [k / fps for k in range(int(TC0 * fps))]
    with Pool(6) as pool: frs = pool.map(_nocam, ts, chunksize=8)
    chg = [(np.abs(frs[i] - frs[i - 1]) > 3).mean() for i in range(1, len(frs))]
    low, frz, r0, f0 = [], [], None, None
    for i, c in enumerate(chg + [1.0]):
        if c < 0.005: r0 = i if r0 is None else r0
        else:
            if r0 is not None and (i - r0) / fps > 1.0: low.append((round(ts[r0], 2), round((i - r0) / fps, 2)))
            r0 = None
        if c == 0: f0 = i if f0 is None else f0
        else:
            if f0 is not None and (i - f0) / fps > 0.7: frz.append((round(ts[f0], 2), round((i - f0) / fps, 2)))
            f0 = None
    return dict(low=low, freeze=frz)


def leader_crossings(step=0.25):
    """sample every beat: a callout leader must not pass through another label's box."""
    out = []
    for b in BEATS:
        lt = 0.0
        while lt < b["d"]:
            cv = Canvas()
            draw_beat(cv, b, lt)
            for (x0, y0, x1, y1, lab) in cv.boxes:         # every label stays inside the panel safe area at every zoom/drift state
                if x0 < PX0 + 12 or x1 > PX1 - 12 or y0 < PY0 + 12 or y1 > PY1 - 12:
                    CLIPS.append(dict(t=round(b["t0"] + lt, 2), label=lab, box=[round(x0), round(y0), round(x1), round(y1)]))
            for (p0, p1, name) in cv.leaders:
                for (x0, y0, x1, y1, lab) in cv.boxes:
                    if lab == name: continue
                    for k in range(1, 40):
                        u = k / 40; x = p0[0] + (p1[0] - p0[0]) * u; y = p0[1] + (p1[1] - p0[1]) * u
                        if x0 + 3 < x < x1 - 3 and y0 + 3 < y < y1 - 3:
                            out.append(dict(t=round(b["t0"] + lt, 2), leader=name, through=lab)); break
            lt += step
    seen, res = set(), []
    for o in out:
        k = (o["leader"], o["through"])
        if k not in seen: seen.add(k); res.append(o)
    return res


def meta():
    return dict(end=END, tc0=TC0, cut=CUT, take_dur=d_take,
                beats=[dict(key=b["key"], t0=round(b["t0"], 3), t1=round(b["t1"], 3)) for b in BEATS],
                pops=[dict(txt=p["txt"], t0=round(p["t0"], 3), t1=round(p["t1"], 3), beat=p["beat"]) for p in POPS],
                short=[dict(w=w_["w"], t=round(w_["r"], 2), vis=round(c["e"] - w_["r"] + 0.05, 2)) for c in CHK for w_ in c["words"] if c["e"] - w_["r"] + 0.05 < (0.25 if all(re.sub(r"[^\wáéíóöőúüű]", "", x["w"].lower()) in FUNC for x in c["words"]) else 0.3)],
                lone=[dict(w=c["words"][0]["w"], t=round(c["s"], 2), dur=round(c["words"][1]["r"] - c["words"][0]["r"], 2)) for c in CHK
                      if VID.get("capstyle") != "box" and len(c["words"]) > 1 and (re.sub(r"[^\wáéíóöőúüű]", "", c["words"][0]["w"].lower()) in FUNC or len(re.sub(r"[^\wáéíóöőúüű]", "", c["words"][0]["w"])) <= 3)
                      and c["words"][1]["r"] - c["words"][0]["r"] > 0.30]
                     + [dict(w=" ".join(x["w"] for x in c["words"]), t=round(c["s"], 2), dur=round(c["e"] - c["s"], 2), fnchunk=True) for c in CHK
                        if len(c["words"]) == 2 and _allfn(c["words"]) and c["e"] - c["s"] > 0.33]
                     + [dict(w=c["words"][0]["w"], t=round(c["s"], 2), dur=round(c["e"] - c["s"], 2), single=True) for c in CHK
                        if len(c["words"]) == 1 and (re.sub(r"[^\wáéíóöőúüű]", "", c["words"][0]["w"].lower()) in FUNC or len(re.sub(r"[^\wáéíóöőúüű]", "", c["words"][0]["w"])) <= 3)
                        and c["e"] - c["s"] > 0.30],
                chunks=[dict(txt=" ".join(disp(w["w"]) for w in c["words"]), s=round(c["s"], 3), e=round(c["e"], 3),
                             words=[dict(w=disp(w["w"]), r=round(w["r"], 3)) for w in c["words"]]) for c in CHK])


if __name__ == "__main__":
    M_ = meta(); M_["leader_cross"] = leader_crossings(); M_["draw_static"] = draw_static()
    _seen = set(); M_["label_clip"] = [c for c in CLIPS if not (c["label"] in _seen or _seen.add(c["label"]))]
    json.dump(M_, open(f"tmp/{V}_meta.json", "w"), ensure_ascii=False, indent=1)
    if "--stills" in sys.argv:
        fr = [float(x) for x in os.environ.get("STILLS_FR", "0.2,0.55,0.92").split(",")]; only = sys.argv[sys.argv.index("--stills") + 1:] or None
        tiles = []
        for b in BEATS:
            if only and b["key"] not in only: continue
            for f in fr:
                tt = b["t0"] + TRANS + 0.02 + (b["d"] - TRANS - 0.06) * f; im = frame(0, tt)
                im.save(f"qa/{V}_{b['key']}_{int(f * 100):02d}.png"); tiles.append(im.resize((360, 640)))
        S = Image.new("RGB", (360 * len(fr), 640 * math.ceil(len(tiles) / len(fr))), (0, 0, 0))
        for i, t in enumerate(tiles): S.paste(t, ((i % len(fr)) * 360, (i // len(fr)) * 640))
        S.save(f"qa/{V}_beats.jpg", quality=86); print("stills", len(tiles)); sys.exit()
    N = int(END * FPS)
    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", f"tmp/{V}_audio.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
                            "-shortest", f"tmp/{V}_main.mp4"], stdin=subprocess.PIPE)
    with Pool(6) as pool:
        for k, by in enumerate(pool.imap(frame_bytes, range(N), chunksize=4)):
            enc.stdin.write(by)
            if k % 300 == 0: print("frame", k, "/", N, flush=True)
    enc.stdin.close(); enc.wait(); print("done", V, round(END, 2), "s", N, "frames")
