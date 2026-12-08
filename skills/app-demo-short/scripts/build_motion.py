#!/usr/bin/env python3
"""Template 3b, motion-design faceless short (nexus 3237): the whole picture is an HTML stage (3D phone mockup + camera,
kinetic word-synced type, notification fly-out, counter, CTA) recorded frame by frame; Python only does the narration
timing, the timeline, SFX + music and QA.

Usage: build_motion.py jobs/<slug>/spec_v2.json
Spec: "stage" (html next to the spec), "voice" (as build_faceless), "phone" (screen events; "phone_flow", "phone_page"), "cam" (camera keys),
"extra" (any nested phrase times the stage reads as TL.extra),
"kw" (kinetic lines; "*word" = accent), "notif", "cta", "sfx" [{at, sfx}]. Times are script phrases ("számot+0.1"), "sN" or seconds.
The stage is served over a local http server (iframe scripting needs one origin), root = store/ so /fonts/ resolves.
"""
import os, sys, re, json, hashlib, math, subprocess, socket, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shortlib as L

TOOLS = os.path.dirname(os.path.abspath(__file__)); STORE = os.path.abspath(os.path.join(TOOLS, "..", ".."))
J = L.Job(sys.argv[1]); S = J.spec
voice, starts, owords = J.narration(); at = J.when
VT = L.dur(voice); T = round(VT + S.get("tail", 0.7), 3)
L.log(f"narration {VT:.2f}s, sentences at {starts}, total {T:.2f}s")

def resolve(v):
    return [round(at(x), 3) for x in v] if isinstance(v, list) else round(at(v), 3)
phone = {**({"flow": S.get("phone_flow", "M")} if S.get("phone_flow", "M") else {}), **{k: resolve(v) for k, v in S["phone"].items()}}
NOTIME = {"img", "kind", "dir", "label", "text", "name", "state", "tag"}   # extra keys holding plain values, not times
def resolve_all(v, key=""):     # "extra": any nested times for stage-specific animations
    if key in NOTIME: return v
    if isinstance(v, dict): return {k: resolve_all(x, k) for k, x in v.items()}
    if isinstance(v, list): return [resolve_all(x, key) for x in v]
    return round(at(v), 3) if isinstance(v, (str, int, float)) and not isinstance(v, bool) else v
extra = resolve_all(S.get("extra", {}))

cam = []
for k in S["cam"]:
    c = {**k, "t": round(at(k["at"]), 3)}; c.pop("at"); cam.append(c)
cam.sort(key=lambda c: c["t"])

def word_times(t0, lines):
    """Spoken time of each kinetic word: walk the narration from t0 and match words in order."""
    toks = [L.norm(w.lstrip("*!")) for ln in lines for w in ln.split()]
    i = next(j for j, w in enumerate(owords) if w["t0"] >= t0 - 0.02); out = []
    for tk in toks:
        j = next((j for j in range(i, min(i + 4, len(owords))) if L.norm(owords[j]["w"]) == tk), None)
        if j is None: out.append(out[-1] + 0.12 if out else t0); continue
        out.append(round(owords[j]["t0"], 3)); i = j + 1
    return out
kw = []
for k in S["kw"]:
    t0 = at(k["at"]); t1 = at(k["until"], after=t0, end=True) if "until" in k else t0 + k.get("dur", 1.5)
    wt = [round(at(x), 3) for x in k["wt"]] if "wt" in k else word_times(t0, k["lines"])   # "wt": manual word times when Whisper misaligns
    kw.append({"t0": round(t0, 3), "t1": round(t1, 3), "lines": k["lines"], "wt": wt, "size": k.get("size")})

N = S.get("notif"); C = S["cta"]
tl = {"T": T, "phone": phone, "cam": cam, "kw": kw,
      "words": owords, "chunks": [], "capFrom": 0, "capUntil": 0,
      "phonePage": os.path.relpath(J.P(S.get("phone_page", "site/phone_v2.html")), os.path.dirname(J.P(S["stage"]))), "extra": extra,
      "notif": {"t": round(at(N["at"]), 3), "count": round(at(N["count"]), 3), "t1": round(at(N["until"]), 3)} if N else None,
      "cta": {"t0": round(at(C["at"]), 3), "screenT": round(at(C.get("screen_t", 1.0)), 3), "bubble": round(at(C["bubble"]), 3),
              "type": round(at(C["type"]), 3), "word": C.get("word"), "big": round(at(C["big"]), 3), "free": round(at(C["free"]), 3)}}
stage = J.P(S["stage"]); tl_path = os.path.join(os.path.dirname(stage), "timeline.json")
json.dump(tl, open(tl_path, "w"), ensure_ascii=False, indent=1)

# --- record the stage ------------------------------------------------------------------------------------------------
pages = [stage, J.P(S.get("phone_page", "site/phone_v2.html"))]
key = hashlib.md5((json.dumps(tl, sort_keys=True) + "".join(str(os.path.getmtime(p)) for p in pages + [os.path.join(TOOLS, "record_flow.cjs")])).encode()).hexdigest()[:10]
raw = J.W(f"stage_{key}.mp4")
if not os.path.exists(raw):
    s_ = socket.socket(); s_.bind(("127.0.0.1", 0)); port = s_.getsockname()[1]; s_.close()
    srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", STORE],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        time.sleep(0.8)
        url = f"http://127.0.0.1:{port}/" + os.path.relpath(stage, STORE)
        L.log(f"recording stage {T}s -> {raw}")
        L.run(["node", os.path.join(TOOLS, "record_flow.cjs"), url, raw, str(T)],
              env={**os.environ, "NODE_PATH": os.path.expanduser("~/nexus_ai/node_modules"), "VIEWPORT": "540x960"})
    finally:
        srv.terminate()

# --- audio: narration + ducked music + SFX ----------------------------------------------------------------------------
def synth(name, fn, secs):
    p = os.path.join(L.SYNTH, name)
    if os.path.exists(p): return p
    import wave, struct, random
    sr = 48000; rnd = random.Random(7); smp = [fn(i / sr, rnd) for i in range(int(sr * secs))]
    with wave.open(p, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(b"".join(struct.pack("<h", int(max(-1, min(1, s)) * 32000)) for s in smp))
    return p
os.makedirs(L.SYNTH, exist_ok=True)
L.SFXF["ring"] = synth("ring425.wav", lambda t, r: (0.35 * math.sin(2 * math.pi * 425 * t) if t % 1.4 < 1.0 else 0.0) * min(1, t * 40), 2.4); L.SFXDB["ring"] = -26
# error buzz: low square wave, short
L.SFXF["buzz"] = synth("buzz.wav", lambda t, r: 0.5 * (1 if math.sin(2 * math.pi * 120 * t) > 0 else -1) * min(1, t * 200) * max(0, 1 - t / 0.28), 0.3); L.SFXDB["buzz"] = -24
# digital glitch: chopped, bit-crushed noise bursts
L.SFXF["glitch"] = synth("glitch.wav", lambda t, r: (round(r.uniform(-1, 1) * 4) / 4) * 0.55 * (1 if (int(t * 37) % 3) else 0) * max(0, 1 - t / 0.5), 0.5); L.SFXDB["glitch"] = -24
# incoming-call ringtone: two-note chime, three times
L.SFXF["ringtone"] = synth("ringtone.wav", lambda t, r: 0.45 * math.exp(-((t % 0.26) * 9)) * (math.sin(2 * math.pi * (1319 if int(t / 0.13) % 2 == 0 else 988) * t)
                             + 0.3 * math.sin(2 * math.pi * 2 * (1319 if int(t / 0.13) % 2 == 0 else 988) * t)) * (t % 0.78 < 0.52), 1.6); L.SFXDB["ringtone"] = -21
# tape rewind: falling sweep + hiss
L.SFXF["rewind"] = synth("rewind.wav", lambda t, r: (0.35 * math.sin(2 * math.pi * (2400 * math.exp(-t * 1.6)) * t) + 0.15 * r.uniform(-1, 1)) * (0.6 + 0.4 * math.sin(t * 60)) * min(1, t * 20) * max(0, 1 - t / 1.3), 1.3); L.SFXDB["rewind"] = -22
ev = [(e["sfx"], at(e["at"])) for e in S.get("sfx", [])]
mix = J.W("mix.wav"); ev = J.mix_audio(voice, T, ev, mix)
L.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-crf", "19", "-preset", "medium", "-pix_fmt", "yuv420p",
       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", J.out])
sheet = J.out.replace(".mp4", "_contact.jpg"); J.contact_sheet(J.out, sheet, n=25)
I, pk = J.loudness(J.out)
rep = [f"# Motion build report\n\nOutput: `{J.out}`  \nContact sheet: `{sheet}`\n\n",
       f"Narration {VT:.1f}s + tail = **{T:.1f}s**; loudness I={I} LUFS, TP={pk} dBFS; SFX {len(ev)}\n\n",
       "## Phone events\n\n" + json.dumps(phone, ensure_ascii=False) + "\n\n## Camera\n\n" + "\n".join(f"- {c['t']:6.2f}s {json.dumps({k: v for k, v in c.items() if k != 't'}, ensure_ascii=False)}" for c in cam) + "\n",
       "\n## Kinetic type\n\n" + "\n".join(f"- {k['t0']:6.2f}-{k['t1']:.2f}s {' / '.join(k['lines'])}  words at {k['wt']}" for k in kw) + "\n"]
open(J.out.replace(".mp4", "_report.md"), "w").write("".join(rep))
L.log("FINAL", J.out, f"{T:.2f}s | sheet", sheet)
