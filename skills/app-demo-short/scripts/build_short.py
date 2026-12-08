#!/usr/bin/env python3
"""Talking-head short builder: Gazda's raw selfie clips -> fast-paced 9:16 short with B-roll inserts.

Usage: build_short.py spec.json [--transcribe-only]

 1. join + normalise clips, local faster-whisper word timestamps (GPU large-v3, CPU fallback), cached
 2. auto-edit: retakes (phrase restarted with the same first words), fillers, "drop" phrases and pauses > max_gap are cut
 3. rhythm: the face track is split into 1.2-3 s chunks (jump cuts + extra splits on word starts); every chunk gets a
    different zoom (100-115 %) with a slow push, and the chunk start is a hard punch, a whip (slide + motion blur)
    or a shake
 4. B-roll inserts anchored to spoken phrases: procedural motion graphics (tools/mg.py: phone + notifications,
    counter, chart, search #1, map, icons, slam text) full screen or as a card under the face, or an external
    clip (stock / Higgsfield / Kling) full screen
 5. word-by-word captions, key words as big standalone words, emoji pop-ups on chosen words, big hook caption
 6. beat music ducked under speech, SFX on every visual event (whoosh, pop, ding, tick, hit), CTA card, -16 LUFS
 7. outputs: MP4, contact sheet, density timeline PNG, report.md (cut transcript, event list, cut-density stats)

Spec (paths relative to the spec file): see tools/short_template.json
"""
import json, os, re, subprocess, sys, hashlib, unicodedata, math, wave, struct, random
sys.path.insert(0, os.path.expanduser("~/.claude/skills/ai-promo-video-pipeline/scripts"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ovl import pill_text, cta_card, F_XB, F_SB, YEL, WHITE, BLACK
from PIL import Image, ImageDraw, ImageFont
import mg

VENV = os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python")
FXDIR = os.path.expanduser("~/.claude/skills/effects")      # vetted @vibha.in.progress effects pack (VETTING.md)
MIXKIT = os.path.expanduser("~/video-assets/sfx")
SYNTH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx")
W_, H_, FPS = 1080, 1920, 30

spec_path = os.path.abspath(sys.argv[1]); spec = json.load(open(spec_path)); R = os.path.dirname(spec_path)
def P(p): return p if os.path.isabs(p) else os.path.join(R, p)
OUT = P(spec["out"]); os.makedirs(os.path.dirname(OUT), exist_ok=True)
WK = os.path.join(os.path.dirname(OUT), "work_" + os.path.splitext(os.path.basename(OUT))[0]); os.makedirs(WK, exist_ok=True)
CUT = {"max_gap": 0.3, "retake_words": 2, "fillers": ["öö", "ööö", "ömm", "hmm", "izé", "ee", "eee"], "drop": [],
       "pad_in": 0.06, "pad_out": 0.14, "phrase_gap": 0.6, **spec.get("cut", {})}
RHY = {"min": 1.2, "max": 3.0, "zooms": [1.0, 1.15, 1.06, 1.12, 1.03, 1.15], "push": 0.03, "whip_every": 3, "shake_every": 4, **spec.get("rhythm", {})}
FX, FY = spec.get("face_focus", [0.5, 0.40])

def run(c, **kw): return subprocess.run(c, check=True, **kw)
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
def norm(w): return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", w.lower()))
def log(*a): print("[short]", *a, flush=True)

# --- synthetic SFX (own, licence-free) --------------------------------------------------------------
def synth_sfx():
    os.makedirs(SYNTH, exist_ok=True)
    def write(name, samples):
        p = os.path.join(SYNTH, name)
        if os.path.exists(p): return
        with wave.open(p, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
            w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32000)) for s in samples))
    sr = 48000
    write("ding.wav", [0.5 * math.exp(-i / sr * 5) * (math.sin(2 * math.pi * 1568 * i / sr) + 0.5 * math.sin(2 * math.pi * 2093 * i / sr) * (i > sr * 0.07)) for i in range(int(sr * 0.9))])
    write("tick.wav", [0.6 * math.exp(-i / sr * 90) * math.sin(2 * math.pi * 2400 * i / sr) for i in range(int(sr * 0.08))])
    rnd = random.Random(3)
    write("hit.wav", [0.9 * math.exp(-i / sr * 14) * (math.sin(2 * math.pi * (110 - 60 * i / sr / 0.3) * i / sr) * 0.8 + rnd.uniform(-1, 1) * 0.25 * math.exp(-i / sr * 40)) for i in range(int(sr * 0.35))])
SFXF = {"whoosh": f"{MIXKIT}/mixkit_1491.mp3", "whoosh2": f"{MIXKIT}/mixkit_1491.mp3", "pop": f"{MIXKIT}/mixkit_1485.mp3",
        "click": f"{SYNTH}/tick.wav", "impact": f"{MIXKIT}/mixkit_2908.mp3",
        "ding": f"{SYNTH}/ding.wav", "tick": f"{SYNTH}/tick.wav", "hit": f"{SYNTH}/hit.wav"}
SFXDB = {"whoosh": -19, "whoosh2": -21, "pop": -17, "click": -20, "impact": -16, "ding": -20, "tick": -18, "hit": -15}

# --- 1. clips + transcription ---------------------------------------------------------------------
def normalize_faces():
    out = os.path.join(WK, "face_all.mkv"); srcs = [P(f) for f in spec["face"]]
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
    open(out + ".key", "w").write(key); return out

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

def apply_script(words, status=None):
    """Caption spelling from spec "script" (difflib-aligned on kept words; Whisper keeps the timing). spec "fix" patches single words."""
    import difflib
    fix = {norm(k): v for k, v in spec.get("fix", {}).items()}
    for w in words: w["t"] = fix.get(norm(w["w"]), w["w"])
    if not spec.get("script"): return words
    # align only the words that survive the edit (retakes would otherwise double the script and break the match)
    idx = [i for i in range(len(words)) if status is None or status[i] == "keep"]
    st = spec.get("script").split(); a = [norm(words[i]["w"]) for i in idx]; b = [norm(x) for x in st]
    for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        n, m = i2 - i1, j2 - j1
        if op == "equal" or (op == "replace" and n == m):
            for k in range(n): words[idx[i1 + k]]["t"] = st[j1 + k]
        elif op == "replace":     # Whisper merged or split words: spread the script words over its tokens
            for k in range(n):
                part = st[j1 + k * m // n: j1 + (k + 1) * m // n]
                words[idx[i1 + k]]["t"] = " ".join(part)
    return words

# --- 2. auto-edit ----------------------------------------------------------------------------------
def auto_edit(words):
    status = ["keep"] * len(words); toks = [norm(w["w"]) for w in words]
    fill = set(norm(f) for f in CUT["fillers"])
    for i in range(len(words)):
        if toks[i] in fill: status[i] = "filler"
    for ph in CUT["drop"]:
        pt = [norm(x) for x in ph.split()]
        for i in range(len(toks) - len(pt) + 1):
            if toks[i:i + len(pt)] == pt:
                for j in range(i, i + len(pt)): status[j] = "drop"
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
            if head(b) == h and len(b) >= len(ph) * 0.8:     # the later, complete take wins
                for i in ph: status[i] = "retake"
                break
    segs = []
    for i, w in enumerate(words):
        if status[i] != "keep": continue
        if segs and w["s"] - words[segs[-1][2][-1]]["e"] <= CUT["max_gap"]: segs[-1][1] = w["e"]; segs[-1][2].append(i)
        else: segs.append([w["s"], w["e"], [i]])
    out = []
    for s, e, idx in segs:
        s = max(0.0, s - CUT["pad_in"]); e = e + CUT["pad_out"]
        if out and s < out[-1][1]: s = out[-1][1]
        out.append((round(s, 3), round(e, 3), idx))
    return out, status

def render_face_cut(src, segs):
    out = os.path.join(WK, "face_cut.mkv"); fc = []; tl = []; t = 0.0; wmap = {}; jumps = []
    for k, (s, e, idx) in enumerate(segs):
        fc.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS[v{k}]")
        d = e - s; fd = min(0.02, d / 4)
        fc.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,afade=t=in:d={fd},afade=t=out:st={d - fd:.3f}:d={fd}[a{k}]")
        tl.append(f"[v{k}][a{k}]")
        for i in idx: wmap[i] = t - s
        if k: jumps.append(t)
        t += d
    fc.append("".join(tl) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
    fcs = os.path.join(WK, "face_cut.fc"); open(fcs, "w").write(";\n".join(fc))
    run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex_script", fcs, "-map", "[v]", "-map", "[a]",
         "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-r", str(FPS), "-c:a", "pcm_s16le", out])
    return out, wmap, t, jumps

# --- 3. rhythm: chunks with zoom / whip / shake -------------------------------------------------------
def plan_chunks(owords, jumps, nfr):
    """Frame boundaries: every jump cut, plus extra splits on word starts so no chunk is longer than RHY.max."""
    b = sorted(set([0, nfr] + [round(j * FPS) for j in jumps]))
    starts = [round(w["t0"] * FPS) for w in owords]
    mn, mx = round(RHY["min"] * FPS), round(RHY["max"] * FPS)
    out = [b[0]]
    for nxt in b[1:]:
        while nxt - out[-1] > mx:
            target = out[-1] + (mx + mn) // 2
            cands = [s for s in starts if out[-1] + mn <= s <= out[-1] + mx and nxt - s >= mn]
            out.append(min(cands, key=lambda s: abs(s - target)) if cands else out[-1] + min(mx, (nxt - out[-1]) // 2))
        if nxt - out[-1] < mn // 2 and nxt != nfr: continue      # jump cut right after a split: keep the split only
        out.append(nxt)
    if out[-1] != nfr: out[-1] = nfr
    chunks = []
    jf = set(round(j * FPS) for j in jumps)
    for k in range(len(out) - 1):
        tr = "cut" if k == 0 else ("whip" if k % RHY["whip_every"] == 0 else ("shake" if k % RHY["shake_every"] == 1 else "punch"))
        chunks.append({"f0": out[k], "f1": out[k + 1], "zoom": RHY["zooms"][k % len(RHY["zooms"])], "tr": tr, "jump": out[k] in jf})
    return chunks

def render_chunks(face_cut, chunks):
    files = []
    for k, c in enumerate(chunks):
        o = os.path.join(WK, f"ch_{k:03d}.mp4"); files.append(o); n = c["f1"] - c["f0"]; Z = c["zoom"]
        sx = "0"; vf_extra = ""
        if c["tr"] == "whip":
            sgn = 1 if k % 2 else -1
            sx = f"{sgn * 320}*pow(1-min(on/6\\,1)\\,2)"; vf_extra = ",avgblur=sizeX=48:sizeY=1:enable='lt(t,0.17)'"
        elif c["tr"] == "shake":
            sx = "16*exp(-on/5)*sin(on*2.9)"
        sy = "12*exp(-on/5)*cos(on*3.3)" if c["tr"] == "shake" else "0"
        z = f"{Z}*(1+{RHY['push']}*on/{max(n, 1)})"
        x = f"max(0\\,min(iw-iw/zoom\\,{FX}*iw-iw/zoom/2+{sx}))"; y = f"max(0\\,min(ih-ih/zoom\\,{FY}*ih-ih/zoom/2+{sy}))"
        vf = (f"trim=start_frame={c['f0']}:end_frame={c['f1']},setpts=PTS-STARTPTS,"
              f"zoompan=z='{z}':x='{x}':y='{y}':d=1:s={W_}x{H_}:fps={FPS}{vf_extra},setsar=1,format=yuv420p")
        run(["ffmpeg", "-v", "error", "-y", "-i", face_cut, "-an", "-vf", vf, "-frames:v", str(n), "-c:v", "libx264", "-crf", "16", "-preset", "fast", o])
    return files

# --- 4. inserts -------------------------------------------------------------------------------------
def find_phrase(owords, phrase, after=0.0, end=False):
    pt = [norm(x) for x in phrase.split()]; toks = [norm(w["w"]) for w in owords]
    for i in range(len(toks) - len(pt) + 1):
        if all(toks[i + j].startswith(pt[j]) for j in range(len(pt))) and owords[i]["t0"] >= after - 1e-3:
            return owords[i + len(pt) - 1]["t1"] if end else owords[i]["t0"]
    return None

def resolve_inserts(owords, total):
    out = []
    for c in spec.get("broll", []):
        a = c["at"] if isinstance(c["at"], (int, float)) else find_phrase(owords, c["at"])
        if a is None: log(f"WARNING broll phrase not found, skipped: {c['at']!r}"); continue
        a = max(0.0, a + c.get("offset", -0.05))
        b = (find_phrase(owords, c["until"], after=a, end=True) if "until" in c else None) or a + c.get("dur", 2.0)
        b = min(total, b)
        if out and a < out[-1]["b"]: log(f"WARNING broll {c['at']!r} overlaps the previous one, shifted"); a = out[-1]["b"]
        if b - a >= 0.6: out.append({**c, "a": round(a, 3), "b": round(b, 3), "mode": c.get("mode", "full")})
    return out

def resolve_effects(owords, total, inserts):
    """spec "effects": vetted effects-pack windows anchored to phrases; ticks_at phrases -> absolute tick times."""
    out = []
    for c in spec.get("effects", []):
        a = c["at"] if isinstance(c["at"], (int, float)) else find_phrase(owords, c["at"])
        if a is None: log(f"WARNING effect phrase not found, skipped: {c['at']!r}"); continue
        a = max(0.0, a + c.get("offset", -0.05))
        b = (find_phrase(owords, c["until"], after=a, end=True) if "until" in c else None) or a + c.get("dur", 2.5)
        b = min(total, b + c.get("tail", 0.1))
        if any(i["mode"] == "full" and i["a"] < b and a < i["b"] for i in inserts): log(f"WARNING effect {c['fx']} overlaps a full-screen B-roll, skipped"); continue
        if out and a < out[-1]["b"]: a = out[-1]["b"]
        if b - a < 0.6: continue
        d = {k: v for k, v in c.items() if k not in ("at", "until", "dur", "offset", "tail", "hide_captions", "ticks_at", "sfx")}
        if c.get("ticks_at"):
            # fx.py compares ticks with the effect-local time (c.lt), despite its docs saying "video seconds"
            d["ticks"] = "|".join(f"{max(0.2, (find_phrase(owords, ph, after=a) or a + 0.5 * (i + 1)) - a):.2f}" for i, ph in enumerate(c["ticks_at"]))
        d["start"], d["end"] = round(a, 3), round(b, 3)
        out.append({"plan": d, "a": d["start"], "b": d["end"], "fx": c["fx"], "hide_captions": c.get("hide_captions", False), "sfx": c.get("sfx", [])})
    return out

HU_STOP = set("a az egy és is hogy de ha van már meg csak így ez ezt azt az mi mint minden még te én neki akkor sem vagy mert pedig nem ami amit aki egy úgy itt ott most nálad neked".split())
def salient(ws, used):
    """1 word for word-effects: a caption key word if spoken, else the longest content word (<= 12 letters), not reused."""
    keys = set(norm(k) for k in spec.get("captions", {}).get("keys", []))
    cand = [re.sub(r"[.,?!;:]", "", w["w"]) for w in ws if w["w"]]
    cand = [w for w in cand if norm(w) not in HU_STOP and 3 <= len(w) <= 12]
    for w in cand:
        if norm(w) in keys and norm(w) not in used: return w.upper()
    cand = sorted((w for w in cand if norm(w) not in used), key=len, reverse=True)
    return cand[0].upper() if cand else None

def auto_effects(owords, total, busy):
    """spec "auto_fx": fill every free stretch with a DIFFERENT pack effect every 1.2-2.2 s (ref1/ref2 rhythm).
    Text effects get one salient spoken word, list effects the spoken phrase; captions hide under text-heavy ones."""
    A = {"every": [1.2, 2.2], "start": 1.9, "gap": 0.15, "seed": 7,
         "pool": ["lean-in", "backdrop-word", "orbit", "swipe", "locked-on", "split-headline", "pastel-word", "glass-widgets",
                  "scribble", "match-cut", "phone-fan", "red-collage", "comment-box", "dot-reveal", "carousel-spin", "spotlight", "slow-push"],
         **spec["auto_fx"]}
    cards = P(A["cards"]) if A.get("cards") else None
    who = {"name": A.get("name", "Gazda"), "handle": A.get("handle", "")}
    def opts(fx_, ws, word):
        phrase = " ".join(re.sub(r"[.,?!;:]", "", w["w"]) for w in ws if w["w"])
        pw = phrase.split(); third = max(1, len(pw) // 3)
        lines3 = "|".join(" ".join(pw[i:i + third]) for i in range(0, len(pw), third))[:80]
        o = {"backdrop-word": {"text": word, "color": "#FFD400"}, "led-sign": {"text": word}, "spotlight": {"text": word},
             "match-cut": {"text": word}, "pastel-word": {"text": word, **who}, "scribble": {"text": word.lower()},
             "comment-box": {"text": word}, "locked-on": {"text": word},
             "split-headline": {"text": lines3, "hl": pw[min(len(pw) - 1, third)] if pw else "", "pill": A.get("pill", "mesterséges intelligenciával ↗")},
             "red-collage": {"text": word, "lines": "|".join(x.upper() + "." for x in pw[-3:]), "tag": "REC"},
             "phone-fan": {"text": (" ".join(pw[:3]) + "|" + " ".join(pw[3:6])).strip("|") or word, "images": cards},
             "orbit": {"images": cards, "count": 6, "size": "0.28"}, "carousel-spin": {"images": cards, "text": word},
             "glass-widgets": {"text": A.get("number", "24/7"), "title": A.get("app", "AI asszisztens"), "event": A.get("event", "Új ügyfél · ma 14:00"),
                               "song": "", "day": "SZE", "date": "26", "sub": A.get("sub", "hívás|foglalás"), "pill": A.get("pill2", "AI |asszisztens"), **who},
             "swipe": {"grade": "pop"}, "moody": {"grade": "bw"}}.get(fx_, {})
        return {k: v for k, v in o.items() if v is not None}
    needs_word = {"backdrop-word", "led-sign", "spotlight", "match-cut", "pastel-word", "scribble", "comment-box", "locked-on", "red-collage", "carousel-spin"}
    hide = {"split-headline", "red-collage", "phone-fan", "pastel-word", "glass-widgets"}
    rnd = random.Random(A["seed"]); pool = list(A["pool"]); out = []; used = set(); recent = []
    t = A["start"]; starts = [w["t0"] for w in owords]
    while t < total - 1.0:
        ln = rnd.uniform(*A["every"]); a = t; b = min(total - 0.2, a + ln)
        nxt = [s0 for s0 in starts if a + A["every"][0] <= s0 <= b + 0.4]             # end on a word start when possible
        if nxt: b = min(nxt, key=lambda s0: abs(s0 - (a + ln)))
        if any(x < b and a < y for x, y in busy): t = min(y for x, y in busy if x < b and a < y) + A["gap"]; continue
        ws = [w for w in owords if a - 0.1 <= w["t0"] < b]
        word = salient(ws, used)
        for _ in range(len(pool)):
            fx_ = pool[rnd.randrange(len(pool))]
            if fx_ in recent: continue
            if fx_ in needs_word and not word: continue
            if fx_ in ("orbit", "carousel-spin", "phone-fan") and not cards: continue
            break
        else: t = b + A["gap"]; continue
        if fx_ in needs_word: used.add(norm(word))
        if fx_ == "slow-push": recent = recent + ["lean-in"]       # two pure camera moves in a row read as "nothing happened"
        recent = (recent + [fx_])[-5:]
        d = {"fx": fx_, **opts(fx_, ws, word or ""), "start": round(a, 3), "end": round(b, 3)}
        out.append({"plan": d, "a": d["start"], "b": d["end"], "fx": fx_, "hide_captions": fx_ in hide, "sfx": [], "auto": True})
        t = b + A["gap"]
    return out

def run_effects(src, fxw):
    if not fxw: return src
    plan = os.path.join(WK, "fx_plan.json"); json.dump({"effects": [f["plan"] for f in fxw]}, open(plan, "w"), ensure_ascii=False, indent=1)
    out = os.path.join(WK, "face_fx.mp4")
    res = subprocess.run([f"{FXDIR}/.venv/bin/python", f"{FXDIR}/scripts/fx.py", "--plan", plan, src, out], capture_output=True, text=True)
    if res.returncode != 0: sys.exit("effects pass failed:\n" + res.stderr[-2000:])
    FXQA.extend(l for l in res.stdout.splitlines() if l.startswith("QA "))
    for l in FXQA: log(l)
    return out
FXQA = []

class ClipReader:
    """Sequential RGBA frames of an external clip (stock / AI), cover-cropped to 9:16."""
    def __init__(self, path, start, n):
        vf = f"scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_},fps={FPS},format=rgba"
        self.p = subprocess.Popen(["ffmpeg", "-v", "error", "-ss", str(start), "-i", path, "-vf", vf, "-frames:v", str(n), "-f", "rawvideo", "-"], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)   # leftover frames -> harmless broken pipe
        self.last = Image.new("RGBA", (W_, H_), (0, 0, 0, 255))
    def next(self):
        b = self.p.stdout.read(W_ * H_ * 4)
        if len(b) == W_ * H_ * 4: self.last = Image.frombytes("RGBA", (W_, H_), b)
        return self.last

# --- 5. overlay -------------------------------------------------------------------------------------
class Overlay:
    def __init__(self, owords, inserts, cta_t, cta_img, fxw=()):
        cs = spec.get("captions", {}); self.upper = cs.get("upper", True); n = cs.get("words_per_line", 3)
        self.keys = set(norm(k) for k in cs.get("keys", [])); self.inserts = inserts; self.cta_t = cta_t; self.cta = cta_img
        self.cache = {}; self.clips = {}; self.ow = owords; self.nocap = [(f["a"], f["b"]) for f in fxw if f["hide_captions"]]
        self.groups = []; g = []; cw_ = [w for w in owords if w["w"]]     # merged-word tokens carry no caption text
        for i, w in enumerate(cw_):
            g.append(w); nxt = cw_[i + 1] if i + 1 < len(cw_) else None
            if len(g) == n or re.search(r"[.,?!]$", w["w"]) or not nxt or nxt["t0"] - w["t1"] > 0.25: self.groups.append(g); g = []
        # emoji pops on words
        self.pops = []; pm = {norm(k): v for k, v in spec.get("pops", {}).items()}; side = 0
        for w in owords:
            for k, e in pm.items():
                if norm(w["w"]).startswith(k): self.pops.append((w["t0"], e, side)); side ^= 1; break
        hk = spec.get("hook"); self.hook = None
        if hk:
            words = hk["text"].split(); half = (len(words) + 1) // 2
            lines = [" ".join(words[:half]), " ".join(words[half:])] if len(words) > 3 else [hk["text"]]
            imgs = [pill_text(l, size=90, fill=BLACK, bg=YEL, fpath=F_XB, padx=34, pady=10, radius=26, max_w=980) for l in lines]
            Wm = max(i.width for i in imgs); Hm = sum(i.height for i in imgs) - 20 * (len(imgs) - 1)
            im = Image.new("RGBA", (Wm, Hm), (0, 0, 0, 0)); y = 0
            for i in imgs: im.alpha_composite(i, ((Wm - i.width) // 2, y)); y += i.height - 20
            self.hook = (im, hk.get("dur", 1.8), hk.get("y", 0.11))
    def active_insert(self, t):
        for c in self.inserts:
            if c["a"] <= t < c["b"]: return c
        return None
    def cap(self, gi, wi):
        if (gi, wi) not in self.cache:
            g = self.groups[gi]; txt = " ".join(re.sub(r"[.,?!;:]", "", w["w"]) for w in g); txt = txt.upper() if self.upper else txt
            self.cache[(gi, wi)] = pill_text(txt, size=68, fill=WHITE, bg=(0, 0, 0, 165), fpath=F_XB, highlight=wi, hl_color=YEL, max_w=980)
        return self.cache[(gi, wi)]
    def bigword(self, w):
        k = ("big", w)
        if k not in self.cache:
            txt = re.sub(r"[.,?!;:]", "", w).upper()
            im = pill_text(txt, size=128, fill=BLACK, bg=(34, 197, 94, 255), fpath=F_XB, padx=40, pady=8, radius=34, max_w=1000)
            self.cache[k] = im.rotate(-3, resample=Image.BICUBIC, expand=True)
        return self.cache[k]
    def frame(self, fi):
        t = fi / FPS
        if t >= self.cta_t: return self.cta
        im = Image.new("RGBA", (W_, H_), (0, 0, 0, 0)); ins = self.active_insert(t); mode = ins["mode"] if ins else "face"
        if ins:
            lt = t - ins["a"]
            if ins["kind"] == "clip":
                key = id(ins)
                if key not in self.clips: self.clips[key] = ClipReader(P(ins["src"]), ins.get("src_in", 0.0), int((ins["b"] - ins["a"]) * FPS) + 2)
                im.alpha_composite(self.clips[key].next())
            else:
                im.alpha_composite(mg.render(ins["kind"], lt, {**ins.get("params", {}), "_dur": ins["b"] - ins["a"]}, mode))
        # captions
        gi = None
        for k, g in enumerate(self.groups):
            if g[0]["t0"] <= t + 0.02: gi = k
            else: break
        cy = {"face": 0.62 * H_, "full": 0.80 * H_, "card": 0.47 * H_}[mode]
        if gi is not None and t < self.groups[gi][-1]["t1"] + 0.5 and not any(a <= t < b for a, b in self.nocap):
            g = self.groups[gi]; wi = max(j for j, w in enumerate(g) if w["t0"] <= t + 0.02); cw = g[wi]
            if norm(cw["w"]) in self.keys and t < cw["t1"] + 0.25:
                src = self.bigword(cw["w"]); age = t - cw["t0"]
            else:
                src = self.cap(gi, wi); age = t - g[0]["t0"]
            sc = 1.0 if age > 0.12 else (0.8 + 0.3 * age / 0.08 if age < 0.08 else 1.1 - 0.1 * (age - 0.08) / 0.04)
            mg.paste_scaled(im, src, W_ / 2, cy, sc)
        # emoji pops near the caption
        for (t0, e, side) in self.pops:
            age = t - t0
            if 0 <= age < 1.1:
                a = mg.back(age / 0.25, 2.4); fade = 1 - mg.clamp((age - 0.9) / 0.2)
                em = mg.emoji(e, 210).rotate(math.sin(age * 14) * 10 * (1 - mg.clamp(age / 0.6)), resample=Image.BICUBIC, expand=True)
                mg.paste_scaled(im, em, W_ * (0.18 if side else 0.82), cy - 190 - 40 * mg.ease_out(age / 0.4), a, fade)
        if self.hook and t < self.hook[1]:
            hsc = 1.0 if t > 0.16 else (0.7 + 0.45 * t / 0.1 if t < 0.1 else 1.15 - 0.15 * (t - 0.1) / 0.06)
            mg.paste_scaled(im, self.hook[0], W_ / 2, self.hook[2] * H_ + self.hook[0].height / 2, hsc)
        return im

# --- 6. QA -------------------------------------------------------------------------------------------
def contact_sheet(video, out, n=20, cols=5):
    d = dur(video); tw, th = 216, 384
    sheet = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * (th + 28)), (20, 20, 20)); dr = ImageDraw.Draw(sheet); f = ImageFont.truetype(F_SB, 20)
    for i in range(n):
        t = d * (i + 0.5) / n; png = os.path.join(WK, f"cs_{i:02d}.png")
        run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={tw}:{th}", png])
        x, y = (i % cols) * tw, (i // cols) * (th + 28); sheet.paste(Image.open(png), (x, y)); dr.text((x + 6, y + th + 2), f"{t:5.1f}s", font=f, fill=(255, 212, 0))
    sheet.save(out, quality=88)

def density_png(out, T, chunks, inserts, pops, sfx_ev, cta_t):
    """One horizontal strip per layer, so the cut density is visible at a glance."""
    Wp, lane = 1800, 54; pad = 150; img = Image.new("RGB", (Wp + pad + 30, lane * 5 + 90), (18, 18, 22)); d = ImageDraw.Draw(img)
    f = ImageFont.truetype(F_SB, 22); X = lambda t: pad + int(t / T * Wp)
    for s in range(0, int(T) + 1):
        d.line([(X(s), 20), (X(s), lane * 5 + 30)], fill=(45, 45, 52)); d.text((X(s) - 8, lane * 5 + 34), str(s), font=f, fill=(150, 150, 160)) if s % 5 == 0 else None
    names = ["face zoom", "B-roll / fx", "emoji pop", "SFX", "hook / CTA"]
    for i, nme in enumerate(names): d.text((10, 30 + i * lane + 12), nme, font=f, fill=(220, 220, 220))
    zc = {1.0: (90, 90, 110), 1.03: (110, 110, 140), 1.06: (130, 130, 170), 1.12: (160, 160, 210), 1.15: (190, 190, 250)}
    for c in chunks:
        a, b = c["f0"] / FPS, c["f1"] / FPS; col = zc.get(c["zoom"], (150, 150, 200))
        d.rectangle((X(a), 30, X(b) - 2, 30 + lane - 10), fill=col)
        if c["tr"] in ("whip", "shake"): d.text((X(a) + 3, 32), "W" if c["tr"] == "whip" else "S", font=f, fill=(255, 80, 80))
    for c in inserts:
        d.rectangle((X(c["a"]), 30 + lane, X(c["b"]), 30 + 2 * lane - 10), fill={"full": (255, 212, 0), "card": (34, 197, 94), "fx": (196, 120, 255)}[c["mode"]])
        d.text((X(c["a"]) + 4, 30 + lane + 2), c["kind"][:12], font=ImageFont.truetype(F_SB, 17), fill=(0, 0, 0))
    for (t0, e, s) in pops: d.ellipse((X(t0) - 7, 30 + 2 * lane + 14, X(t0) + 7, 30 + 2 * lane + 28), fill=(255, 140, 0))
    for (nm, t0) in sfx_ev: d.line([(X(t0), 30 + 3 * lane), (X(t0), 30 + 4 * lane - 12)], fill=(120, 200, 255), width=3)
    if spec.get("hook"): d.rectangle((X(0), 30 + 4 * lane, X(spec["hook"].get("dur", 1.8)), 30 + 5 * lane - 10), fill=(255, 212, 0))
    d.rectangle((X(cta_t), 30 + 4 * lane, X(T), 30 + 5 * lane - 10), fill=(29, 78, 216))
    img.save(out)

# --- main -----------------------------------------------------------------------------------------------
synth_sfx()
face = normalize_faces(); log("face joined", f"{dur(face):.1f}s")
words = transcribe(face); log("words", len(words))
segs, status = auto_edit(words); apply_script(words, status)
if "--transcribe-only" in sys.argv:
    for w, s in zip(words, status): print(f"{w['s']:7.2f} {w['e']:7.2f} {s:7s} {w['w']:22s} -> {w['t']}")
    sys.exit(0)
face_cut, wmap, total, jumps = render_face_cut(face, segs)
nfr = int(round(dur(face_cut) * FPS)); total = nfr / FPS
log(f"cut: {dur(face):.1f}s -> {total:.1f}s, {len(segs)} segments, {len(jumps)} jump cuts")
owords = [{"w": words[i]["t"], "t0": round(words[i]["s"] + wmap[i], 3), "t1": round(words[i]["e"] + wmap[i], 3)} for i in sorted(wmap)]
chunks = plan_chunks(owords, jumps, nfr); inserts = resolve_inserts(owords, total)
for c in inserts: log(f"broll {c['kind']:7s} {c['mode']:4s} {c['a']:6.2f}-{c['b']:6.2f}s  ({c['at']!r})")
fxw = resolve_effects(owords, total, inserts)
if spec.get("auto_fx"):
    busy = [(f["a"], f["b"]) for f in fxw] + [(c["a"], c["b"]) for c in inserts if c["mode"] == "full"]
    fxw = sorted(fxw + auto_effects(owords, total, busy), key=lambda f: f["a"])
for f in fxw: log(f"effect {f['fx']:14s} {f['a']:6.2f}-{f['b']:6.2f}s")
chf = render_chunks(face_cut, chunks)
lst = os.path.join(WK, "chunks.txt"); open(lst, "w").write("".join(f"file '{s}'\n" for s in chf))
cta = spec.get("cta"); cta_d = cta.get("dur", 3.0) if cta else 0.0; T = total + cta_d
facev = os.path.join(WK, "face_v.mp4")
run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-vf", f"tpad=stop_mode=clone:stop_duration={cta_d + 0.2}",
     "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-t", f"{T:.3f}", facev])
facev = run_effects(facev, fxw)
cta_img = cta_card(cta["lines"], spec.get("logo") and P(spec["logo"])) if cta else None
ov = Overlay(owords, inserts, total, cta_img, fxw)

# SFX events: every visual event gets a sound
ev = []
if spec.get("hook"): ev.append(("pop", 0.0))
for c in chunks[1:]:
    if c["tr"] == "whip": ev.append(("whoosh2", c["f0"] / FPS - 0.12))
    elif c["tr"] == "shake": ev.append(("hit", c["f0"] / FPS))
for c in inserts:
    ev.append(("whoosh" if c["mode"] == "full" else "pop", c["a"] - 0.12))
    if c["kind"] != "clip": ev += [(nm, c["a"] + lt) for lt, nm in mg.sfx_times(c["kind"], c.get("params", {})) if c["a"] + lt < c["b"]]
    if c["mode"] == "full": ev.append(("whoosh2", c["b"] - 0.1))
FXSFX = {"red-collage": [(0.0, "hit"), (0.5, "hit"), (0.9, "hit")], "headline-wall": [(0.0, "whoosh"), (1.6, "impact")], "orbit": [(0.0, "whoosh")],
         "rabbit-hole": [(0.0, "whoosh2")], "backdrop-word": [(0.0, "hit")], "apple-toggles": [(0.0, "pop")]}
for f in fxw:
    ev += [(nm, f["a"] + lt) for lt, nm in (f["sfx"] or FXSFX.get(f["fx"], [(0.0, "whoosh")])) if f["a"] + lt < f["b"]]
    ev += [("click", f["a"] + float(x)) for x in f["plan"].get("ticks", "").split("|") if x]
for (t0, e, s) in ov.pops: ev.append(("pop", t0))
for nm, w in ((n_, w_) for w_ in owords for n_ in ["click"] if norm(w_["w"]) in ov.keys): ev.append((nm, w["t0"]))
if cta: ev.append(("impact", total))
ev = sorted((n, max(0.0, t)) for n, t in ev)
thin = []
for n, t in sorted(ev, key=lambda x: x[1]):          # no two sounds closer than 0.12 s (keeps it from turning into noise)
    if not thin or t - thin[-1][1] >= 0.12: thin.append((n, t))
ev = thin

# audio pass (own ffmpeg: a pipe-fed encode with looped audio inputs can deadlock)
ain = ["-i", face_cut]; fc = [f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,apad=whole_dur={T:.3f},asplit[sp][sc]"]
mix = ["[sp]"]; idx = 2; m = spec.get("music")
if m:
    ain += ["-stream_loop", "-1", "-i", P(m["file"])]
    fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=start={m.get('start', 0)},asetpts=PTS-STARTPTS,volume={m.get('db', -22)}dB,atrim=duration={T:.3f},afade=t=in:d=0.4,afade=t=out:st={T - 1.2:.3f}:d=1.2[mu0]")
    fc.append("[mu0][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mu]"); mix.append("[mu]"); idx += 1
else: fc.append("[sc]anullsink")
for nm, at in ev:
    ain += ["-i", SFXF[nm]]
    fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration=1.2,afade=t=out:st=0.9:d=0.3,volume={SFXDB[nm]}dB,adelay={int(at * 1000)}|{int(at * 1000)}[x{idx}]")
    mix.append(f"[x{idx}]"); idx += 1
fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,atrim=duration={T:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000[a]")
fcs = os.path.join(WK, "audio.fc"); open(fcs, "w").write(";\n".join(fc))
mixwav = os.path.join(WK, "mix.wav")
run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", *ain, "-filter_complex_script", fcs, "-map", "[a]", "-t", f"{T:.3f}", "-c:a", "pcm_s16le", mixwav])

# overlay pipe -> video, then mux
vtmp = os.path.join(WK, "final_v.mp4")
proc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-i", facev, "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W_}x{H_}", "-r", str(FPS), "-i", "pipe:0",
                         "-filter_complex", "[0:v][1:v]overlay=0:0:format=auto,format=yuv420p[v]", "-map", "[v]", "-c:v", "libx264", "-crf", "20",
                         "-preset", "medium", "-profile:v", "high", "-pix_fmt", "yuv420p", "-t", f"{T:.3f}", vtmp], stdin=subprocess.PIPE)
for fi in range(int(round(T * FPS))): proc.stdin.write(ov.frame(fi).tobytes())
proc.stdin.close()
if proc.wait() != 0: sys.exit("overlay encode failed")
run(["ffmpeg", "-v", "error", "-y", "-i", vtmp, "-i", mixwav, "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT])

# QA + report
sheet = OUT.replace(".mp4", "_contact.jpg"); contact_sheet(OUT, sheet)
dens = OUT.replace(".mp4", "_density.png"); density_png(dens, T, chunks, inserts + [{"a": f["a"], "b": f["b"], "kind": f["fx"], "mode": "fx"} for f in fxw], ov.pops, ev, total)
hidden = lambda t: any(c["mode"] == "full" and c["a"] < t < c["b"] for c in inserts)
changes = sorted(set([c["f0"] / FPS for c in chunks[1:] if not hidden(c["f0"] / FPS)] + [c["a"] for c in inserts] + [c["b"] for c in inserts if c["b"] < total]
                     + [f["a"] for f in fxw] + [f["b"] for f in fxw if f["b"] < total]))
gaps = [b - a for a, b in zip([0.0] + changes, changes + [total])]
probe = subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,r_frame_rate,sample_rate:format=duration,size", "-of", "compact", OUT]).decode()
loud = subprocess.run(["ffmpeg", "-hide_banner", "-i", OUT, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
I = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1:]; pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", loud)[-1:]
rep = [f"# Short build report\n\nOutput: `{OUT}`  \nContact sheet: `{sheet}`  \nDensity timeline: `{dens}`\n\n",
       f"Raw: {dur(face):.1f}s -> cut {total:.1f}s ({len(jumps)} jump cuts) + CTA {cta_d:.1f}s = **{T:.1f}s** (limit {spec.get('max_len', 45)}s)  \n",
       f"Loudness: I={I[0] if I else '?'} LUFS, true peak={pk[0] if pk else '?'} dBFS\n\n",
       f"## Cut density\n\n- visual changes (zoom/whip/shake + B-roll in/out): **{len(changes)}** in {total:.1f}s -> one every **{total / (len(changes) + 1):.2f}s** on average, longest stretch without a change {max(gaps):.2f}s\n",
       f"- effects (vetted pack): {len(fxw)} ({', '.join(f['fx'] for f in fxw) or '-'})\n- face chunks: {len(chunks)} (whip {sum(c['tr'] == 'whip' for c in chunks)}, shake {sum(c['tr'] == 'shake' for c in chunks)}), B-roll inserts: {len(inserts)} ({sum(c['b'] - c['a'] for c in inserts):.1f}s = {100 * sum(c['b'] - c['a'] for c in inserts) / total:.0f}% of the talk), emoji pops: {len(ov.pops)}, SFX: {len(ev)}\n\n",
       f"```\n{probe}```\n\n## Transcript (~~struck~~ = cut)\n\n" + " ".join(w["t"] if s == "keep" else f"~~{w['t']}~~[{s}]" for w, s in zip(words, status)) + "\n\n## Timeline\n\n",
       "\n".join(f"- {c['f0'] / FPS:6.2f}s face zoom {int(c['zoom'] * 100)}% {c['tr']}" for c in chunks) + "\n",
       "\n".join(f"- {c['a']:6.2f}-{c['b']:.2f}s B-roll {c['kind']} ({c['mode']}) at {c['at']!r}" for c in inserts) + "\n",
       "\n".join(f"- {f['a']:6.2f}-{f['b']:.2f}s effect {f['fx']}{' (auto)' if f.get('auto') else ''} {f['plan'].get('text', '')}" for f in fxw) + "\n",
       "\n## Text readability (effects pack, max 30 % hidden behind the person)\n\n" + ("\n".join(f"- {q}" for q in FXQA) or "- no text-behind effects") + "\n"]
if T > spec.get("max_len", 45): rep.append(f"\n**WARNING: {T:.1f}s is over max_len.**\n")
open(OUT.replace(".mp4", "_report.md"), "w").write("".join(rep))
log("FINAL", OUT, f"{T:.2f}s | changes every {total / (len(changes) + 1):.2f}s | sheet", sheet)
