#!/usr/bin/env python3
"""App-demo short builder: Gazda's raw talking-head clips + an app/site screen recording -> 9:16 short.

Usage: build_appdemo.py spec.json [--transcribe-only]

Pipeline
 1. normalize face clips (cover-crop to 1080x1920, 30 fps, 48 kHz) and join them
 2. local faster-whisper word timestamps (GPU large-v3, falls back to CPU small); cached in work dir
 3. auto-edit: drop retakes (a phrase restarted with the same first words), fillers, "drop" phrases,
    cut every pause longer than cut.max_gap; alternate a slight punch-in on each jump cut
 4. layout timeline: face full screen, or screen cues ("split" = Gazda top / app bottom, "full" = app + face PiP)
    anchored to spoken phrases
 5. kinetic captions (word by word, current word highlighted), big hook caption in the first seconds,
    CTA card at the end, quiet music ducked under speech, whoosh/pop SFX, loudnorm -16 LUFS
 6. outputs: MP4, contact sheet JPG, report.md (kept/cut transcript, cue times, tech check)

Spec (paths relative to the spec file):
{
 "out": "out/demo.mp4",
 "face": ["raw/mark1.mp4", "raw/mark2.mp4"],
 "screen": "screen/app.mp4",
 "face_focus": [0.5, 0.36],                 # face centre as fraction of the 1080x1920 frame (split/PiP crop)
 "hook": {"text": "MEGÉPÍTETTEM AZ APPJUKAT, MIELŐTT FELHÍVTAM ŐKET", "dur": 2.4, "y": 0.11},
 "cut": {"max_gap": 0.3, "retake_words": 2, "fillers": ["öö","ööö","ömm","hmm","izé"], "drop": [], "jumpzoom": 1.08},
 "script": "the planned text, word for word",   # optional: captions use this spelling, Whisper only gives timing
 "fix": {"ugyfel-a": "UgyfelA"},           # optional: per-word caption corrections
 "screen_cues": [{"at": "ez itt a", "until": "pár óra alatt", "mode": "split", "fit": "fill", "screen_in": 0.0},
                 {"at": "nézd", "dur": 4.0, "mode": "full", "screen_in": 8.0}],
 "captions": {"words_per_line": 3, "keys": ["APP", "INGYEN"], "upper": true},
 "music": {"file": "/abs/or/rel.mp3", "db": -24},   # or null
 "sfx": true,
 "cta": {"lines": ["Írj üzenetet", "kommenteld: APP"], "dur": 3.0},
 "max_len": 45
}
"""
import json, os, re, subprocess, sys, shutil, hashlib, unicodedata
sys.path.insert(0, os.path.expanduser("~/.claude/skills/ai-promo-video-pipeline/scripts"))
from ovl import pill_text, cta_card, F_XB, F_SB, F_B, YEL, WHITE, BLACK
from PIL import Image, ImageDraw, ImageFilter, ImageFont

VENV = os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python")
SFX = os.path.expanduser("~/video-assets/sfx")
W_, H_, FPS = 1080, 1920, 30
SPLIT_Y = 860            # split mode: face 1080x860 on top, app 1080x1060 below

spec_path = os.path.abspath(sys.argv[1]); spec = json.load(open(spec_path)); R = os.path.dirname(spec_path)
def P(p): return p if os.path.isabs(p) else os.path.join(R, p)
OUT = P(spec["out"]); os.makedirs(os.path.dirname(OUT), exist_ok=True)
WK = os.path.join(os.path.dirname(OUT), "work_" + os.path.splitext(os.path.basename(OUT))[0]); os.makedirs(WK, exist_ok=True)
CUT = {"max_gap": 0.3, "retake_words": 2, "fillers": ["öö", "ööö", "ömm", "hmm", "izé", "ee", "eee"], "drop": [], "jumpzoom": 1.08,
       "pad_in": 0.06, "pad_out": 0.14, "phrase_gap": 0.6, **spec.get("cut", {})}
FX, FY = spec.get("face_focus", [0.5, 0.36])

def run(c, **kw): return subprocess.run(c, check=True, **kw)
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
def vsize(p): return tuple(int(x) for x in subprocess.check_output(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height", "-of", "csv=p=0:s=x", p]).decode().strip().split("x")[:2])
def norm(w): return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", w.lower()))
def log(*a): print("[appdemo]", *a, flush=True)

# 1. normalize + join face clips -------------------------------------------------------------
def normalize_faces():
    out = os.path.join(WK, "face_all.mkv")
    srcs = [P(f) for f in spec["face"]]
    key = hashlib.md5("|".join(f"{s}:{os.path.getmtime(s)}" for s in srcs).encode()).hexdigest()
    if os.path.exists(out) and open(out + ".key").read() == key: return out
    parts = []
    for i, s in enumerate(srcs):
        o = os.path.join(WK, f"face_{i:02d}.mkv"); parts.append(o)
        vf = f"scale={W_}:{H_}:force_original_aspect_ratio=increase:flags=lanczos,crop={W_}:{H_},setsar=1,fps={FPS},format=yuv420p"
        af = "aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=80,afftdn=nf=-28"   # phone mic: mono->stereo, rumble cut, light denoise
        run(["ffmpeg", "-v", "error", "-y", "-i", s, "-vf", vf, "-af", af, "-c:v", "libx264", "-crf", "16", "-preset", "fast",
             "-c:a", "pcm_s16le", "-ar", "48000", "-shortest", o])
    lst = os.path.join(WK, "faces.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
    run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
    open(out + ".key", "w").write(key)
    return out

# 2. transcription -----------------------------------------------------------------------------
def transcribe(media):
    js = os.path.join(WK, "words.json")
    if os.path.exists(js) and os.path.getmtime(js) > os.path.getmtime(media): return json.load(open(js))
    wav = os.path.join(WK, "stt.wav"); run(["ffmpeg", "-v", "error", "-y", "-i", media, "-vn", "-ac", "1", "-ar", "16000", wav])
    code = r'''
import json, sys
from faster_whisper import WhisperModel
wav, out = sys.argv[1], sys.argv[2]
for dev, model, ct in (("cuda", "large-v3", "int8_float16"), ("cuda", "medium", "int8_float16"), ("cpu", "small", "int8")):
    try:
        m = WhisperModel(model, device=dev, compute_type=ct)
        # condition_on_previous_text=False keeps retakes/repeats instead of "cleaning" them away
        segs, _ = m.transcribe(wav, language="hu", word_timestamps=True, beam_size=5, condition_on_previous_text=False, vad_filter=False)
        words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3), "p": round(w.probability, 3)} for s in segs for w in s.words]
        print(f"[stt] {dev}/{model}/{ct}", file=sys.stderr); break
    except Exception as e:
        print(f"[stt] {dev}/{model} failed: {e}", file=sys.stderr)
json.dump(words, open(out, "w"), ensure_ascii=False, indent=0)
'''
    # ctranslate2 dlopens libcublas/libcudnn at load time: LD_LIBRARY_PATH must point at the venv's nvidia wheels before start
    nv = os.path.expanduser("~/.local/share/nexus-voice/venv/lib/python3.14/site-packages/nvidia")
    env = {**os.environ, "LD_LIBRARY_PATH": ":".join([f"{nv}/cublas/lib", f"{nv}/cudnn/lib", os.environ.get("LD_LIBRARY_PATH", "")])}
    run([VENV, "-c", code, wav, js], env=env)
    return json.load(open(js))

def apply_script(words):
    """Caption text from the known script (spec "script") instead of raw Whisper spelling.
    Tokens are aligned with difflib; equal/replace blocks of the same length take the script word, timing stays Whisper's.
    spec "fix": {"whisperword": "Correct"} patches anything left over."""
    import difflib
    fix = {norm(k): v for k, v in spec.get("fix", {}).items()}
    for w in words:
        w["t"] = fix.get(norm(w["w"]), w["w"])
    sc = spec.get("script")
    if not sc: return words
    st = sc.split(); a = [norm(w["w"]) for w in words]; b = [norm(x) for x in st]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): words[i1 + k]["t"] = st[j1 + k]
    return words

# 3. auto-edit -----------------------------------------------------------------------------------
def auto_edit(words):
    """Return (kept segments in source time [(s,e,[word idx])], per-word status list)."""
    status = ["keep"] * len(words)
    fill = set(norm(f) for f in CUT["fillers"])
    for i, w in enumerate(words):
        if norm(w["w"]) in fill: status[i] = "filler"
    # explicit drop phrases
    toks = [norm(w["w"]) for w in words]
    for ph in CUT["drop"]:
        pt = [norm(x) for x in ph.split()]
        for i in range(len(toks) - len(pt) + 1):
            if toks[i:i + len(pt)] == pt:
                for j in range(i, i + len(pt)): status[j] = "drop"
    # phrases split at long pauses; a phrase whose first K words reappear as the start of one of the next two phrases = retake
    phrases, cur = [], [0] if words else []
    for i in range(1, len(words)):
        if words[i]["s"] - words[i - 1]["e"] > CUT["phrase_gap"] or re.search(r"[.?!]$", words[i - 1]["w"]): phrases.append(cur); cur = []
        cur.append(i)
    if cur: phrases.append(cur)
    K = CUT["retake_words"]
    def head(ph): return [toks[i] for i in ph if status[i] == "keep"][:K]
    for a, ph in enumerate(phrases):
        h = head(ph)
        if len(h) < K: continue
        for b in phrases[a + 1:a + 3]:
            if head(b) == h and len(b) >= len(ph) * 0.8:   # the later, complete take wins
                for i in ph: status[i] = "retake"
                break
    # merge kept words into segments, cutting pauses > max_gap
    segs = []
    for i, w in enumerate(words):
        if status[i] != "keep": continue
        if segs and w["s"] - words[segs[-1][2][-1]]["e"] <= CUT["max_gap"]:
            segs[-1][1] = w["e"]; segs[-1][2].append(i)
        else:
            segs.append([w["s"], w["e"], [i]])
    out = []
    for k, (s, e, idx) in enumerate(segs):
        s = max(0.0, s - CUT["pad_in"]); e = e + CUT["pad_out"]
        if out and s < out[-1][1]: s = out[-1][1]
        out.append((round(s, 3), round(e, 3), idx))
    return out, status

def render_face_cut(src, segs):
    """Trim+concat kept segments; alternate punch-in on jump cuts. Returns path and word->output-time map."""
    out = os.path.join(WK, "face_cut.mkv"); fc = []; tl = []; t = 0.0; wmap = {}
    for k, (s, e, idx) in enumerate(segs):
        z = CUT["jumpzoom"] if k % 2 else 1.0
        cw, ch = int(W_ / z) // 2 * 2, int(H_ / z) // 2 * 2
        cx = min(max(FX * W_ - cw / 2, 0), W_ - cw); cy = min(max(FY * H_ - ch / 2, 0), H_ - ch)
        fc.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS,crop={cw}:{ch}:{int(cx)}:{int(cy)},scale={W_}:{H_}:flags=lanczos,setsar=1[v{k}]")
        d = e - s; fd = min(0.02, d / 4)
        fc.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,afade=t=in:d={fd},afade=t=out:st={d - fd:.3f}:d={fd}[a{k}]")
        tl.append(f"[v{k}][a{k}]")
        for i in idx: wmap[i] = t - s
        t += d
    fc.append("".join(tl) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    fcs = os.path.join(WK, "face_cut.fc"); open(fcs, "w").write(";\n".join(fc))
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex_script", fcs, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-r", str(FPS), "-c:a", "pcm_s16le", out])
    return out, wmap, t

# 4. layout ----------------------------------------------------------------------------------------
def find_phrase(owords, phrase, after=0.0, end=False):
    pt = [norm(x) for x in phrase.split()]; toks = [norm(w["w"]) for w in owords]
    for i in range(len(toks) - len(pt) + 1):
        if toks[i:i + len(pt)] == pt and owords[i]["t0"] >= after - 1e-3:
            return owords[i + len(pt) - 1]["t1"] if end else owords[i]["t0"]
    return None

def resolve_cues(owords, total):
    cues = []
    for c in spec.get("screen_cues", []):
        a = c["at"] if isinstance(c["at"], (int, float)) else find_phrase(owords, c["at"])
        if a is None: log(f"WARNING cue phrase not found, skipped: {c['at']!r}"); continue
        if "until" in c:
            b = c["until"] if isinstance(c["until"], (int, float)) else find_phrase(owords, c["until"], after=a, end=True)
            if b is None: log(f"WARNING cue end phrase not found: {c['until']!r}, using dur"); b = a + c.get("dur", 4.0)
        else: b = a + c.get("dur", 4.0)
        a = max(0.0, a - c.get("lead", 0.15)); b = min(total, b + c.get("tail", 0.1))
        if cues and a < cues[-1]["b"]: a = cues[-1]["b"]
        if b - a >= 0.5: cues.append({**c, "a": round(a, 3), "b": round(b, 3)})
    return cues

def rounded_mask(w, h, r):
    m = Image.new("L", (w, h), 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, w - 1, h - 1), radius=r, fill=255); return m

def render_interval(face, screen, a, b, mode, screen_in, k, fit="fill"):
    """Render one timeline interval (no audio) into WK/seg_k.mp4."""
    out = os.path.join(WK, f"seg_{k:02d}.mp4"); d = b - a
    vtrim = f"[0:v]trim=start={a}:end={b},setpts=PTS-STARTPTS"
    if mode == "face":
        fc = f"{vtrim}[v]"; inputs = ["-i", face]
    else:
        sd = dur(screen); si = min(screen_in, max(0.0, sd - 0.5))
        strim = f"[1:v]trim=start={si}:duration={d},setpts=PTS-STARTPTS,fps={FPS},tpad=stop_mode=clone:stop_duration={d}"
        inputs = ["-i", face, "-i", screen]
        if mode == "split":
            bh = H_ - SPLIT_Y                                   # app panel height
            cy = int(min(max(FY * H_ - SPLIT_Y * 0.42, 0), H_ - SPLIT_Y))   # a bit more headroom than centred
            if fit == "fill":   # app fills the panel width (most legible on a phone), top-anchored crop
                fc = (f"{vtrim},crop={W_}:{SPLIT_Y}:0:{cy}[top];"
                      f"{strim},scale={W_}:-2:flags=lanczos,crop={W_}:{bh}:0:0[bot];"
                      f"[top][bot]vstack,drawbox=x=0:y={SPLIT_Y - 3}:w={W_}:h=6:color=0xFFD400:t=fill,setsar=1[v]")
                run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-t", f"{d:.3f}", "-r", str(FPS),
                     "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", out])
                return out
            fh = bh - 70; mask = os.path.join(WK, "mask_split.png")
            sw, shh = vsize(screen)
            fw = int(sw * fh / shh) // 2 * 2
            rounded_mask(fw, fh, 34).save(mask); inputs += ["-loop", "1", "-i", mask]
            fc = (f"{vtrim},crop={W_}:{SPLIT_Y}:0:{cy}[top];"
                  f"{strim},split[s1][s2];"
                  f"[s1]scale={W_}:{bh}:force_original_aspect_ratio=increase,crop={W_}:{bh},gblur=sigma=30,eq=brightness=-0.12:saturation=0.8[bg];"
                  f"[s2]scale={fw}:{fh}:flags=lanczos,format=rgba[fg0];[2:v]scale={fw}:{fh},format=gray[mk];[fg0][mk]alphamerge[fg];"
                  f"[bg][fg]overlay=(W-w)/2:(H-h)/2[bot];"
                  f"[top][bot]vstack,drawbox=x=0:y={SPLIT_Y - 3}:w={W_}:h=6:color=0xFFD400:t=fill,setsar=1[v]")
        else:  # full: app over blurred background + round face PiP top-right
            fh = H_ - 260; mask = os.path.join(WK, "mask_full.png"); pip = 300; pmask = os.path.join(WK, "mask_pip.png")
            sw, shh = vsize(screen)
            fw = min(int(sw * fh / shh) // 2 * 2, W_ - 80); fh = int(shh * fw / sw) // 2 * 2
            rounded_mask(fw, fh, 40).save(mask)
            pm = Image.new("L", (pip, pip), 0); ImageDraw.Draw(pm).ellipse((0, 0, pip - 1, pip - 1), fill=255); pm.save(pmask)
            inputs += ["-loop", "1", "-i", mask, "-loop", "1", "-i", pmask]
            side = 640; cx = int(min(max(FX * W_ - side / 2, 0), W_ - side)); cy = int(min(max(FY * H_ - side / 2, 0), H_ - side))
            fc = (f"{strim},split[s1][s2];"
                  f"[s1]scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_},gblur=sigma=34,eq=brightness=-0.15:saturation=0.8[bg];"
                  f"[s2]scale={fw}:{fh}:flags=lanczos,format=rgba[fg0];[2:v]scale={fw}:{fh},format=gray[mk];[fg0][mk]alphamerge[fg];"
                  f"[bg][fg]overlay=(W-w)/2:(H-h)/2[b1];"
                  f"{vtrim},crop={side}:{side}:{cx}:{cy},scale={pip}:{pip},format=rgba[p0];[3:v]format=gray[pmk];[p0][pmk]alphamerge[p];"
                  f"[b1][p]overlay=W-w-40:150,setsar=1[v]")
    run(["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", fc, "-map", "[v]", "-t", f"{d:.3f}", "-r", str(FPS),
         "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", out])
    return out

# 5. overlay frames (captions, hook) ---------------------------------------------------------------
class Overlay:
    def __init__(self, owords, cues, total, cta_t):
        cs = spec.get("captions", {}); self.upper = cs.get("upper", True); n = cs.get("words_per_line", 3)
        self.keys = set(norm(k) for k in cs.get("keys", []))
        self.cues = cues; self.total = total; self.cta_t = cta_t; self.cache = {}
        # caption groups: up to n words, break on punctuation or a pause
        self.groups = []; g = []
        for i, w in enumerate(owords):
            g.append(w)
            nxt = owords[i + 1] if i + 1 < len(owords) else None
            if len(g) == n or re.search(r"[.,?!]$", w["w"]) or not nxt or nxt["t0"] - w["t1"] > 0.25:
                self.groups.append(g); g = []
        hk = spec.get("hook")
        self.hook = None
        if hk:
            words = hk["text"].split(); half = (len(words) + 1) // 2
            lines = [" ".join(words[:half]), " ".join(words[half:])] if len(words) > 3 else [hk["text"]]
            imgs = [pill_text(l, size=86, fill=BLACK, bg=YEL, fpath=F_XB, padx=34, pady=10, radius=26, max_w=960) for l in lines]
            Wm = max(i.width for i in imgs); Hm = sum(i.height for i in imgs) - 20 * (len(imgs) - 1)
            im = Image.new("RGBA", (Wm, Hm), (0, 0, 0, 0)); y = 0
            for i in imgs: im.alpha_composite(i, ((Wm - i.width) // 2, y)); y += i.height - 20
            self.hook = (im, hk.get("dur", 2.4), hk.get("y", 0.11))
    def mode_at(self, t):
        for c in self.cues:
            if c["a"] <= t < c["b"]: return c["mode"]
        return "face"
    def cap_img(self, gi, wi):
        key = (gi, wi)
        if key not in self.cache:
            g = self.groups[gi]
            txt = " ".join(re.sub(r"[.,?!;:]", "", w["w"]) for w in g); txt = txt.upper() if self.upper else txt
            hl = YEL if norm(g[wi]["w"]) not in self.keys else (0, 230, 118, 255)
            self.cache[key] = pill_text(txt, size=68, fill=WHITE, bg=(0, 0, 0, 165), fpath=F_XB, highlight=wi, hl_color=hl, max_w=980)
        return self.cache[key]
    def frame(self, t):
        """Return (state key, RGBA image or None)."""
        if t >= self.cta_t: return ("cta", None)
        mode = self.mode_at(t); parts = []
        # active caption group = last group whose first word started; shown until the next group starts
        gi = None
        for k, g in enumerate(self.groups):
            if g[0]["t0"] <= t + 0.02: gi = k
            else: break
        if gi is not None and t < self.groups[gi][-1]["t1"] + 0.6:
            g = self.groups[gi]; wi = max(j for j, w in enumerate(g) if w["t0"] <= t + 0.02)
            age = t - g[0]["t0"]; sc = 1.0 if age > 0.12 else (0.82 + 0.28 * age / 0.08 if age < 0.08 else 1.1 - 0.1 * (age - 0.08) / 0.04)
            y = {"face": 0.64 * H_, "split": SPLIT_Y, "full": 0.80 * H_}[mode]
            parts.append(("cap", gi, wi, round(sc, 2), y))
        if self.hook and t < self.hook[1]:
            age = t; hsc = 1.0 if age > 0.16 else (0.7 + 0.45 * age / 0.1 if age < 0.1 else 1.15 - 0.15 * (age - 0.1) / 0.06)
            parts.append(("hook", round(hsc, 2)))
        key = tuple(parts) + (mode,)
        if not parts: return (key, None)
        im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0))
        for p in parts:
            src = self.cap_img(p[1], p[2]) if p[0] == "cap" else self.hook[0]
            sc = p[3] if p[0] == "cap" else p[1]
            if sc != 1.0: src = src.resize((max(1, int(src.width * sc)), max(1, int(src.height * sc))), Image.BICUBIC)
            if p[0] == "cap": im.alpha_composite(src, ((W_ - src.width) // 2, int(p[4] - src.height / 2)))
            else: im.alpha_composite(src, ((W_ - src.width) // 2, int(self.hook[2] * H_ - src.height / 2 + (0 if mode != "full" else 140))))
        return (key, im)

# 6. QA ----------------------------------------------------------------------------------------------
def contact_sheet(video, out, n=15, cols=5):
    d = dur(video); tw, th = 216, 384
    sheet = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * (th + 28)), (20, 20, 20)); dr = ImageDraw.Draw(sheet)
    f = ImageFont.truetype(F_SB, 20)
    for i in range(n):
        t = d * (i + 0.5) / n; png = os.path.join(WK, f"cs_{i:02d}.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={tw}:{th}", png])
        x, y = (i % cols) * tw, (i // cols) * (th + 28)
        sheet.paste(Image.open(png), (x, y)); dr.text((x + 6, y + th + 2), f"{t:5.1f}s", font=f, fill=(255, 212, 0))
    sheet.save(out, quality=88)

# main -----------------------------------------------------------------------------------------------
face = normalize_faces(); log("face joined", f"{dur(face):.1f}s")
words = apply_script(transcribe(face)); log("words", len(words))
segs, status = auto_edit(words)
if "--transcribe-only" in sys.argv:
    for w, s in zip(words, status): print(f"{w['s']:7.2f} {w['e']:7.2f} {s:7s} {w['w']:22s} -> {w['t']}")
    sys.exit(0)
face_cut, wmap, total = render_face_cut(face, segs); log(f"cut: {dur(face):.1f}s -> {total:.1f}s, {len(segs)} segments")
owords = [{"w": words[i]["t"], "t0": round(words[i]["s"] + wmap[i], 3), "t1": round(words[i]["e"] + wmap[i], 3)} for i in sorted(wmap)]
cues = resolve_cues(owords, total) if spec.get("screen") else []
for c in cues: log(f"cue {c['mode']:5s} {c['a']:6.2f}-{c['b']:6.2f}s  ({c.get('at')!r})")

# timeline intervals -> segment videos
iv, t = [], 0.0
for c in cues:
    if c["a"] > t + 0.01: iv.append((t, c["a"], "face", 0, None))
    iv.append((c["a"], c["b"], c["mode"], c.get("screen_in", 0.0), c.get("fit", "fill"))); t = c["b"]
if t < total - 0.01: iv.append((t, total, "face", 0, None))
seg_files = [render_interval(face_cut, P(spec["screen"]) if spec.get("screen") else None, a, b, m, si, k, ft) for k, (a, b, m, si, ft) in enumerate(iv)]
cta = spec.get("cta"); cta_d = cta.get("dur", 3.0) if cta else 0.0
if cta:
    card = os.path.join(WK, "cta.png"); cta_card(cta["lines"], spec.get("logo") and P(spec["logo"])).convert("RGB").save(card)
    cf = os.path.join(WK, "seg_cta.mp4")
    run(["ffmpeg", "-v", "error", "-y", "-loop", "1", "-t", f"{cta_d}", "-i", card, "-vf",
         f"fps={FPS},zoompan=z='1.0+0.04*on/({cta_d}*{FPS})':x='iw/2-(iw/zoom)/2':y='ih/2-(ih/zoom)/2':d=1:s={W_}x{H_}:fps={FPS},fade=t=in:st=0:d=0.15:color=white,format=yuv420p",
         "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-t", f"{cta_d}", cf])
    seg_files.append(cf)
lst = os.path.join(WK, "segs.txt"); open(lst, "w").write("".join(f"file '{s}'\n" for s in seg_files))
comp = os.path.join(WK, "comp.mp4"); run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", comp])
T = dur(comp)

# audio graph: speech (+pad for CTA), ducked music, sfx
ain = ["-i", face_cut]; fc = ["[1:a]aformat=sample_rates=48000:channel_layouts=stereo,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,apad=whole_dur=%.3f,asplit[sp][sc]" % T]
mix = ["[sp]"]; idx = 2
m = spec.get("music")
if m:
    ain += ["-stream_loop", "-1", "-i", P(m["file"])]
    fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={m.get('db', -24)}dB,atrim=duration={T:.3f},afade=t=in:d=0.6,afade=t=out:st={T - 1.2:.3f}:d=1.2[mu0]")
    fc.append("[mu0][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mu]"); mix.append("[mu]"); idx += 1
else:
    fc.append("[sc]anullsink")
ev = []
if spec.get("sfx", True):
    if spec.get("hook"): ev.append(("mixkit_1485.mp3", 0.0, -16))
    for c in cues: ev.append(("mixkit_1491.mp3", max(0, c["a"] - 0.15), -18)); ev.append(("mixkit_1491.mp3", max(0, c["b"] - 0.15), -20))  
    if cta: ev.append(("mixkit_2908.mp3", T - cta_d, -16))
for f, at, db in ev:
    ain += ["-i", os.path.join(SFX, f)]
    fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration=1.2,afade=t=out:st=0.9:d=0.3,volume={db}dB,adelay={int(at * 1000)}|{int(at * 1000)}[x{idx}]")
    mix.append(f"[x{idx}]"); idx += 1
fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,atrim=duration={T:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")

# audio pass (separate from the overlay pipe: one ffmpeg reading a pipe plus looped audio inputs can deadlock)
amix_wav = os.path.join(WK, "mix.wav")
run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", *ain, "-filter_complex", ";".join(fc),
     "-map", "[a]", "-t", f"{T:.3f}", "-c:a", "pcm_s16le", amix_wav])

# overlay pipe -> video, then mux
ov = Overlay(owords, cues, total, T - cta_d)
vtmp = os.path.join(WK, "final_v.mp4")
cmd = ["ffmpeg", "-v", "error", "-y", "-i", comp, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W_}x{H_}", "-r", str(FPS), "-i", "pipe:0",
       "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]", "-c:v", "libx264", "-crf", "20", "-preset", "medium",
       "-profile:v", "high", "-pix_fmt", "yuv420p", "-t", f"{T:.3f}", vtmp]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
blank = bytes(W_ * H_ * 4); last_key, last_bytes = None, blank
for fi in range(int(round(T * FPS))):
    key, im = ov.frame(fi / FPS)
    if key != last_key: last_bytes = im.tobytes() if im is not None else blank; last_key = key
    proc.stdin.write(last_bytes)
proc.stdin.close()
if proc.wait() != 0: sys.exit("overlay encode failed")
run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-i", amix_wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k",
     "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT])

# QA outputs
sheet = OUT.replace(".mp4", "_contact.jpg"); contact_sheet(OUT, sheet)
probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate:format=duration,size", "-of", "compact", OUT]).decode()
loud = subprocess.run(["ffmpeg", "-hide_banner", "-i", OUT, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1:]; pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", loud)[-1:]
rep = [f"# App-demo build report\n\nOutput: `{OUT}`  \nContact sheet: `{sheet}`\n",
       f"Raw face: {dur(face):.1f}s -> cut {total:.1f}s ({len(segs)} segments) + CTA {cta_d:.1f}s = **{T:.1f}s** (limit {spec.get('max_len', 45)}s)\n",
       f"Loudness: I={I[0] if I else '?'} LUFS, true peak={pk[0] if pk else '?'} dBFS\n\n```\n{probe}```\n",
       "## Transcript (~~struck~~ = cut: retake / filler / drop)\n\n" + " ".join(w["t"] if s == "keep" else f"~~{w['t']}~~[{s}]" for w, s in zip(words, status)) + "\n",
       "\n## Screen cues\n\n" + ("\n".join(f"- {c['mode']} {c['a']:.2f}-{c['b']:.2f}s at {c.get('at')!r}, screen_in {c.get('screen_in', 0)}" for c in cues) or "- none") + "\n",
       "\n## Segments kept (source time)\n\n" + "\n".join(f"- {s:.2f}-{e:.2f}" for s, e, _ in segs) + "\n"]
if T > spec.get("max_len", 45): rep.append(f"\n**WARNING: {T:.1f}s is over max_len.**\n")
open(OUT.replace(".mp4", "_report.md"), "w").write("".join(rep))
log("FINAL", OUT, f"{T:.2f}s", "| sheet", sheet)
