"""Shared steps for the short-video builders (talking-head clean-up, Whisper timing, audio mix, QA).
build_greenscreen.py uses it; build_short.py still carries its own copy of the same steps (same behaviour)."""
import json, os, re, subprocess, hashlib, unicodedata, math, wave, struct, random
from PIL import Image, ImageDraw, ImageFont

VENV = os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python")
MIXKIT = os.path.expanduser("~/video-assets/sfx")
SYNTH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sfx")
FONT_SB = os.path.expanduser("~/video-assets/fonts/Poppins-SemiBold.ttf")
W_, H_, FPS = 1080, 1920, 30

def run(c, **kw): return subprocess.run(c, check=True, **kw)
def dur(p): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p]).decode())
def norm(w): return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", w.lower()))
def log(*a): print("[short]", *a, flush=True)

class Job:
    def __init__(self, spec_path):
        self.spec_path = os.path.abspath(spec_path); self.spec = json.load(open(self.spec_path)); self.R = os.path.dirname(self.spec_path)
        self.out = self.P(self.spec["out"]); os.makedirs(os.path.dirname(self.out), exist_ok=True)
        self.wk = os.path.join(os.path.dirname(self.out), "work_" + os.path.splitext(os.path.basename(self.out))[0]); os.makedirs(self.wk, exist_ok=True)
        self.cut = {"max_gap": 0.3, "retake_words": 2, "fillers": ["öö", "ööö", "ömm", "hmm", "izé", "ee", "eee"], "drop": [],
                    "pad_in": 0.06, "pad_out": 0.14, "phrase_gap": 0.6, **self.spec.get("cut", {})}
    def P(self, p): return p if os.path.isabs(p) else os.path.join(self.R, p)
    def W(self, name): return os.path.join(self.wk, name)

    def normalize_faces(self):
        out = self.W("face_all.mkv"); srcs = [self.P(f) for f in self.spec["face"]]
        key = hashlib.md5("|".join(f"{s}:{os.path.getmtime(s)}" for s in srcs).encode()).hexdigest()
        if os.path.exists(out) and open(out + ".key").read() == key: return out
        parts = []
        for i, s in enumerate(srcs):
            o = self.W(f"face_{i:02d}.mkv"); parts.append(o)
            vf = f"scale={W_}:{H_}:force_original_aspect_ratio=increase:flags=lanczos,crop={W_}:{H_},setsar=1,fps={FPS},format=yuv420p"
            af = "aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=80,afftdn=nf=-28"   # phone mic: mono->stereo, rumble cut, light denoise
            run(["ffmpeg", "-v", "error", "-y", "-i", s, "-vf", vf, "-af", af, "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-c:a", "pcm_s16le", "-ar", "48000", "-shortest", o])
        lst = self.W("faces.txt"); open(lst, "w").write("".join(f"file '{p}'\n" for p in parts))
        run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", out])
        open(out + ".key", "w").write(key); return out

    def transcribe(self, media):
        js = self.W("words.json")
        if os.path.exists(js) and os.path.getmtime(js) > os.path.getmtime(media): return json.load(open(js))
        wav = self.W("stt.wav"); run(["ffmpeg", "-v", "error", "-y", "-i", media, "-vn", "-ac", "1", "-ar", "16000", wav])
        code = r'''
import json, sys
from faster_whisper import WhisperModel
wav, out = sys.argv[1], sys.argv[2]
for dev, model, ct in (("cuda", "large-v3", "int8_float16"), ("cuda", "medium", "int8_float16"), ("cpu", "small", "int8")):
    try:
        m = WhisperModel(model, device=dev, compute_type=ct)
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

    def apply_script(self, words, status=None):
        import difflib
        fix = {norm(k): v for k, v in self.spec.get("fix", {}).items()}
        for w in words: w["t"] = fix.get(norm(w["w"]), w["w"])
        if not self.spec.get("script"): return words
        # align only the words that survive the edit (retakes would otherwise double the script and break the match)
        idx = [i for i in range(len(words)) if status is None or status[i] == "keep"]
        st = self.spec.get("script").split(); a = [norm(words[i]["w"]) for i in idx]; b = [norm(x) for x in st]
        for op, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
            n, m = i2 - i1, j2 - j1
            if op == "equal" or (op == "replace" and n == m):
                for k in range(n): words[idx[i1 + k]]["t"] = st[j1 + k]
            elif op == "replace":     # Whisper merged or split words: spread the script words over its tokens
                for k in range(n):
                    part = st[j1 + k * m // n: j1 + (k + 1) * m // n]
                    words[idx[i1 + k]]["t"] = " ".join(part)
        return words

    def auto_edit(self, words):
        CUT = self.cut; status = ["keep"] * len(words); toks = [norm(w["w"]) for w in words]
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

    def render_face_cut(self, src, segs):
        out = self.W("face_cut.mkv"); fc = []; tl = []; t = 0.0; wmap = {}; jumps = []
        for k, (s, e, idx) in enumerate(segs):
            fc.append(f"[0:v]trim=start={s}:end={e},setpts=PTS-STARTPTS[v{k}]")
            d = e - s; fd = min(0.02, d / 4)
            fc.append(f"[0:a]atrim=start={s}:end={e},asetpts=PTS-STARTPTS,afade=t=in:d={fd},afade=t=out:st={d - fd:.3f}:d={fd}[a{k}]")
            tl.append(f"[v{k}][a{k}]")
            for i in idx: wmap[i] = t - s
            if k: jumps.append(t)
            t += d
        fc.append("".join(tl) + f"concat=n={len(segs)}:v=1:a=1[v][a]")
        fcs = self.W("face_cut.fc"); open(fcs, "w").write(";\n".join(fc))
        run(["ffmpeg", "-v", "error", "-y", "-i", src, "-filter_complex_script", fcs, "-map", "[v]", "-map", "[a]",
             "-c:v", "libx264", "-crf", "16", "-preset", "fast", "-r", str(FPS), "-c:a", "pcm_s16le", out])
        return out, wmap, t, jumps

    def find_phrase(self, owords, phrase, after=0.0, end=False):
        pt = [norm(x) for x in phrase.split()]; toks = [norm(w["w"]) for w in owords]
        for i in range(len(toks) - len(pt) + 1):
            if all(toks[i + j].startswith(pt[j]) for j in range(len(pt))) and owords[i]["t0"] >= after - 1e-3:
                return owords[i + len(pt) - 1]["t1"] if end else owords[i]["t0"]
        # fallback: Whisper merged or split words ("egy AI-asszisztenssel" as one token) -> match the joined letters from a token start
        joined, starts = "", []
        for k, tk in enumerate(toks): starts.append(len(joined)); joined += tk
        ph = "".join(pt)
        for k, c0 in enumerate(starts):
            if owords[k]["t0"] >= after - 1e-3 and joined.startswith(ph, c0):
                last = max(j for j, c in enumerate(starts) if c < c0 + len(ph))
                return owords[last]["t1"] if end else owords[k]["t0"]
        return None

    def anchor(self, owords, c, total, default_dur=2.0):
        """(a, b) for an item anchored by "at" (phrase or seconds) and "until" (phrase) or "dur"."""
        a = c["at"] if isinstance(c["at"], (int, float)) else self.find_phrase(owords, c["at"])
        if a is None: log(f"WARNING phrase not found: {c['at']!r}"); return None
        a = max(0.0, a + c.get("offset", -0.05))
        b = (self.find_phrase(owords, c["until"], after=a, end=True) if "until" in c else None) or a + c.get("dur", default_dur)
        return round(a, 3), round(min(total, b + c.get("tail", 0.0)), 3)

    def mix_audio(self, speech, T, events, out):
        """Speech + ducked music + SFX events [(name, t)] -> wav, loudnorm -16 LUFS. Own ffmpeg (no pipe inputs: avoids deadlock)."""
        synth_sfx()
        ain = ["-i", speech]; fc = [f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,acompressor=threshold=-20dB:ratio=3:attack=5:release=120,apad=whole_dur={T:.3f},asplit[sp][sc]"]
        mix = ["[sp]"]; idx = 2; m = self.spec.get("music")
        if m:
            ain += ["-stream_loop", "-1", "-i", self.P(m["file"])]
            fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=start={m.get('start', 0)},asetpts=PTS-STARTPTS,volume={m.get('db', -22)}dB,atrim=duration={T:.3f},afade=t=in:d=0.4,afade=t=out:st={T - 1.2:.3f}:d=1.2[mu0]")
            fc.append("[mu0][sc]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[mu]"); mix.append("[mu]"); idx += 1
        else: fc.append("[sc]anullsink")
        thin = []
        for n, t in sorted(((n, max(0.0, t)) for n, t in events), key=lambda x: x[1]):   # no two sounds closer than 0.12 s
            if not thin or t - thin[-1][1] >= 0.12: thin.append((n, t))
        for nm, at in thin:
            ain += ["-i", SFXF[nm]]
            fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration=1.2,afade=t=out:st=0.9:d=0.3,volume={SFXDB[nm]}dB,adelay={int(at * 1000)}|{int(at * 1000)}[x{idx}]")
            mix.append(f"[x{idx}]"); idx += 1
        fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,atrim=duration={T:.3f},loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.84:level=false[a]")
        fcs = self.W("audio.fc"); open(fcs, "w").write(";\n".join(fc))
        run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", *ain, "-filter_complex_script", fcs, "-map", "[a]", "-t", f"{T:.3f}", "-c:a", "pcm_s16le", out])
        return thin

    # --- TTS narration (faceless templates): one wav per sentence -> voice.wav, word times, phrase clock -------------
    def narration(self):
        """spec.voice {files, tempo, gap, lead}: trim each sentence, tempo, join with gaps; Whisper words aligned to the script.
        Returns (voice.wav, [sentence start s], owords [{w, t0, t1}])."""
        v = self.spec["voice"]; files = [self.P(f) for f in v["files"]]; tempo = v.get("tempo", 1.0); gap = v.get("gap", 0.2)
        out = self.W("voice.wav"); key = hashlib.md5(json.dumps([files, tempo, gap, [os.path.getmtime(f) for f in files]]).encode()).hexdigest()
        fresh = os.path.exists(out) and open(out + ".key").read() == key
        starts, t, parts = [], v.get("lead", 0.15), []
        for i, f in enumerate(files):
            o = self.W(f"v{i}.wav"); parts.append(o)
            if not fresh:
                af = ("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02,areverse,"
                      "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.06,areverse,"
                      f"atempo={tempo},aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=70")
                run(["ffmpeg", "-v", "error", "-y", "-i", f, "-af", af, "-c:a", "pcm_s16le", o])
            starts.append(round(t, 3)); t += dur(o) + gap
        if not fresh:
            fc = "".join(f"[{i}:a]adelay={int(s * 1000)}|{int(s * 1000)}[d{i}];" for i, s in enumerate(starts))
            fc += "".join(f"[d{i}]" for i in range(len(parts))) + f"amix=inputs={len(parts)}:normalize=0:duration=longest[a]"
            run(["ffmpeg", "-v", "error", "-y", *sum((["-i", p] for p in parts), []), "-filter_complex", fc, "-map", "[a]", "-c:a", "pcm_s16le", out])
            open(out + ".key", "w").write(key)
        words = self.transcribe(out); self.apply_script(words)
        self._starts = starts; self._owords = [{"w": w["t"], "t0": w["s"], "t1": w["e"]} for w in words if w["t"]]
        return out, starts, self._owords

    def when(self, x, after=0.0, end=False):
        """Seconds for a number, "s4" (sentence 4 start) or a script phrase, with an optional "+0.2" / "-0.1" offset; "$" = phrase end."""
        if isinstance(x, (int, float)): return float(x)
        m = re.match(r"^(.*?)([+-]\d+(\.\d+)?)?$", x.strip()); ph, off = m.group(1).strip(), float(m.group(2) or 0)
        if ph.startswith("s") and ph[1:].isdigit(): return self._starts[int(ph[1:]) - 1] + off
        v = self.find_phrase(self._owords, ph.rstrip("$"), after=after, end=end or ph.endswith("$"))
        if v is None: raise SystemExit(f"phrase not found: {x!r}")
        return v + off

    def contact_sheet(self, video, out, n=20, cols=5):
        d = dur(video); tw, th = 216, 384
        sheet = Image.new("RGB", (cols * tw, ((n + cols - 1) // cols) * (th + 28)), (20, 20, 20)); dr = ImageDraw.Draw(sheet); f = ImageFont.truetype(FONT_SB, 20)
        for i in range(n):
            t = d * (i + 0.5) / n; png = self.W(f"cs_{i:02d}.png")
            run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t:.2f}", "-i", video, "-frames:v", "1", "-vf", f"scale={tw}:{th}", png])
            x, y = (i % cols) * tw, (i // cols) * (th + 28); sheet.paste(Image.open(png), (x, y)); dr.text((x + 6, y + th + 2), f"{t:5.1f}s", font=f, fill=(255, 212, 0))
        sheet.save(out, quality=88)

    def loudness(self, path):
        loud = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
        I = re.findall(r"I:\s+(-?[\d.]+) LUFS", loud)[-1:]; pk = re.findall(r"Peak:\s+(-?[\d.]+) dBFS", loud)[-1:]
        return (I[0] if I else "?"), (pk[0] if pk else "?")

def synth_sfx():
    os.makedirs(SYNTH, exist_ok=True); sr = 48000; rnd = random.Random(3)
    def write(name, samples):
        p = os.path.join(SYNTH, name)
        if os.path.exists(p): return
        with wave.open(p, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
            w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32000)) for s in samples))
    write("ding.wav", [0.5 * math.exp(-i / sr * 5) * (math.sin(2 * math.pi * 1568 * i / sr) + 0.5 * math.sin(2 * math.pi * 2093 * i / sr) * (i > sr * 0.07)) for i in range(int(sr * 0.9))])
    write("tick.wav", [0.6 * math.exp(-i / sr * 90) * math.sin(2 * math.pi * 2400 * i / sr) for i in range(int(sr * 0.08))])
    write("hit.wav", [0.9 * math.exp(-i / sr * 14) * (math.sin(2 * math.pi * (110 - 60 * i / sr / 0.3) * i / sr) * 0.8 + rnd.uniform(-1, 1) * 0.25 * math.exp(-i / sr * 40)) for i in range(int(sr * 0.35))])
    # marker scribble: band-limited noise in short strokes
    prev = 0.0; out = []
    for i in range(int(sr * 0.55)):
        t = i / sr; env = 0.5 * (0.6 + 0.4 * math.sin(2 * math.pi * 7 * t)) * min(1, t / 0.03) * min(1, (0.55 - t) / 0.08)
        prev = 0.85 * prev + 0.15 * rnd.uniform(-1, 1); out.append(env * prev * 3)
    write("scribble.wav", out)

# "click" used to be mixkit_2531.mp3, a 19.6 s typing take (not one click): each use laid a 19 s noise bed (reel2 bug, 2026-11-03).
# "whoosh2" used to be mixkit_2350.mp3: sustained tonal partials, heard as a "stuck sound" in every SajatBrand reel -> plain whoosh.
SFXF = {"whoosh": f"{MIXKIT}/mixkit_1491.mp3", "whoosh2": f"{MIXKIT}/mixkit_1491.mp3", "pop": f"{MIXKIT}/mixkit_1485.mp3",
        "click": f"{SYNTH}/tick.wav", "impact": f"{MIXKIT}/mixkit_2908.mp3",
        "ding": f"{SYNTH}/ding.wav", "tick": f"{SYNTH}/tick.wav", "hit": f"{SYNTH}/hit.wav", "scribble": f"{SYNTH}/scribble.wav"}
SFXDB = {"whoosh": -19, "whoosh2": -21, "pop": -17, "click": -20, "impact": -16, "ding": -20, "tick": -18, "hit": -15, "scribble": -14}
