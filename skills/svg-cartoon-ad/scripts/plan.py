#!/usr/bin/env python3
"""Narration -> timeline planner. Turns an ad's plan.json into audio + beats.js + spec.json.

Usage:  plan.py ads/<name>/plan.json [--tts] [--whisper-python PY]

plan.json:
{
 "name": "vk_hosszabbito", "scene": "scene.html", "fps": 30,
 "voice": {"engine": "edge", "voice": "hu-HU-TamasNeural", "rate": "+0%", "pitch": "+0Hz"},
 "lead": 0.35, "tail": 3.0,                      # silence before line 1, end-card hold after last line
 "lines": [ {"id": "l01", "text": "...", "gap": 0.3, "gain": 0, "voice": {...optional override}}, ... ],   # gain = dB for this line in the mix
 "captions": [ {"line": "l01", "from": 0, "to": 3, "key": [2], "br": 2}, ... ],   # word index ranges, key = highlighted words
 "beats": { "kettle": ["l01", "vízforralót", 0.0], "end": ["l04", -1, 0.4, "end"] },  # [line, word text|index, offset s, "start"|"end"]
 "sfx": [ {"file": "...", "beat": "kettle", "off": -0.05, "db": -10, "max": 0.6}, {"file": "...", "t": 0.3, ...} ],
 "loudnorm": "-16", "crf": 18
}
--tts regenerates audio/<id>.mp3 with the configured engine (edge-tts). Without it existing audio files
are used (e.g. a real voice recording split into lines with takes.py). Word timings come from
faster-whisper and are mapped back onto the script's own words (so captions keep the correct spelling).
Writes: audio/*.mp3, words.json, beats.js (window.BEATS + window.CAPS), spec.json (for build.py).
"""
import sys, os, json, re, subprocess, difflib, unicodedata
HERE = os.path.dirname(os.path.abspath(__file__))
import shutil
EDGE = os.environ.get("EDGE_TTS") or shutil.which("edge-tts") or os.path.join(HERE, "..", ".ttsenv", "bin", "edge-tts")
WHISPER_PY = os.path.expanduser(os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python"))

def dur(p): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p], capture_output=True, text=True).stdout.strip())
def norm(w): return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", w.lower()))

def tts(line, voice, out):
    v = {**voice, **line.get("voice", {})}
    if v.get("engine", "edge") != "edge": sys.exit("only engine=edge is automated; put recorded files into audio/ and run without --tts")
    subprocess.run([EDGE, "--voice", v["voice"], f"--rate={v.get('rate', '+0%')}", f"--pitch={v.get('pitch', '+0Hz')}", "--text", line["text"], "--write-media", out], check=True, capture_output=True)
    # trim leading/trailing silence so gaps are fully controlled by the plan
    tmp = out + ".trim.mp3"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out, "-af", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.08,areverse", "-ar", "44100", "-b:a", "192k", tmp], check=True)
    os.replace(tmp, out)

def whisper_words(files, py):
    code = r'''
import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8"); res = {}
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="hu", word_timestamps=True, beam_size=5)
    res[f] = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)} for s in segs for w in s.words]
print(json.dumps(res, ensure_ascii=False))'''
    out = subprocess.run([py, "-c", code, *files], capture_output=True, text=True)
    if out.returncode: sys.exit(out.stderr[-2000:])
    return json.loads(out.stdout.strip().splitlines()[-1])

def align(script_words, heard, total):
    """Map each script word to (start, end) using whisper words; unmatched words are interpolated."""
    a = [norm(w) for w in script_words]; b = [norm(h["w"]) for h in heard]
    times = [None] * len(a)
    if len(a) == len(b):
        times = [(h["s"], h["e"]) for h in heard]
    else:
        sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
        for op, i1, i2, j1, j2 in sm.get_opcodes():
            if op == "equal" or (op == "replace" and i2 - i1 == j2 - j1):
                for k in range(i2 - i1): times[i1 + k] = (heard[j1 + k]["s"], heard[j1 + k]["e"])
            elif op == "replace" and j2 > j1:  # spread the heard span over the script words
                s0, e0 = heard[j1]["s"], heard[j2 - 1]["e"]; n = i2 - i1
                for k in range(n): times[i1 + k] = (s0 + (e0 - s0) * k / n, s0 + (e0 - s0) * (k + 1) / n)
        # interpolate gaps
        for i in range(len(times)):
            if times[i] is None:
                prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
                nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), total)
                times[i] = (prev, max(prev, nxt))
    return [{"w": w, "s": round(t[0], 3), "e": round(t[1], 3)} for w, t in zip(script_words, times)]

def main():
    plan_path = sys.argv[1]; d = os.path.dirname(os.path.abspath(plan_path)); P = json.load(open(plan_path))
    py = sys.argv[sys.argv.index("--whisper-python") + 1] if "--whisper-python" in sys.argv else WHISPER_PY
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    files = []
    for L in P["lines"]:
        f = os.path.join(d, "audio", L["id"] + ".mp3")
        if "--tts" in sys.argv or not os.path.exists(f): tts(L, P["voice"], f); print("tts", L["id"])
        files.append(f)
    heard = whisper_words(files, py)
    t = P.get("lead", .35); lines = {}; words = {}
    for L, f in zip(P["lines"], files):
        t += L.get("gap", .3) if L is not P["lines"][0] else 0
        D = dur(f); sw = L["text"].split(); al = align(sw, heard[f], D)
        lines[L["id"]] = {"start": round(t, 3), "dur": D, "file": os.path.relpath(f, d), "text": L["text"], "gain": L.get("gain", 0)}
        words[L["id"]] = [{**w, "s": round(t + w["s"], 3), "e": round(t + w["e"], 3)} for w in al]
        print(f"{L['id']} @{t:.2f}-{t + D:.2f}  " + " ".join(f"{w['w']}@{w['s']:.2f}" for w in words[L['id']]))
        t += D
    last_end = t; D_total = round(last_end + P.get("tail", 3.0), 2)
    def find(line, w):
        ws = words[line]
        if isinstance(w, int): return ws[w]
        nw = norm(w); return next((x for x in ws if norm(x["w"]).startswith(nw) or nw.startswith(norm(x["w"]))), ws[0])
    beats = {}
    for k, spec in P.get("beats", {}).items():
        line, w = spec[0], spec[1]; off = spec[2] if len(spec) > 2 else 0; edge = spec[3] if len(spec) > 3 else "start"
        x = find(line, w); beats[k] = round((x["e"] if edge == "end" else x["s"]) + off, 3)
    beats["_duration"] = D_total
    caps = []
    for c in P.get("captions", []):
        ws = words[c["line"]]; a, b = c.get("from", 0), c.get("to", len(ws) - 1)
        parts = []
        for i in range(a, b + 1):
            txt = ws[i]["w"]
            if i in c.get("key", []): txt = f'<b data-t="{ws[i]["s"]:.2f}">{txt}</b>'
            parts.append(txt + ("<br>" if c.get("br") == i else ""))
        html = " ".join(parts).replace("<br> ", "<br>")
        html = re.sub(r"^((?:<[^>]+>)*)(\w)", lambda mm: mm.group(1) + mm.group(2).upper(), html, count=1)  # caption starts capitalised
        html = re.sub(r"</b> <b data-t=\"[0-9.]+\">", " ", html)  # merge adjacent keywords into one highlight
        t1 = c.get("t1") or min(ws[b]["e"] + .25, D_total)
        caps.append({"t0": round(ws[a]["s"] - .05, 3), "t1": round(t1 if isinstance(t1, float) else beats.get(t1, ws[b]["e"] + .25), 3), "html": html})
    # captions must not overlap: cut each at the next one's start
    for i in range(len(caps) - 1): caps[i]["t1"] = min(caps[i]["t1"], caps[i + 1]["t0"] - .02)
    open(os.path.join(d, "beats.js"), "w").write("// generated by plan.py - do not edit, edit plan.json\nwindow.BEATS = " + json.dumps(beats) + ";\nwindow.CAPS = " + json.dumps(caps, ensure_ascii=False, indent=0) + ";\n")
    json.dump(words, open(os.path.join(d, "words.json"), "w"), ensure_ascii=False, indent=0)
    sfx = []
    for s in P.get("sfx", []):
        tt = beats[s["beat"]] + s.get("off", 0) if "beat" in s else s["t"]
        sfx.append({"file": s["file"], "t": round(max(0, tt), 3), "db": s.get("db", -10), "max": s.get("max", 1.2)})
    spec = {"name": P["name"], "scene": P.get("scene", "scene.html"), "fps": P.get("fps", 30), "duration": D_total,
            "narration": [{"file": v["file"], "start": v["start"], "text": v["text"], "gain_db": v.get("gain", 0)} for v in lines.values()],
            "sfx": sfx, "loudnorm": P.get("loudnorm", "-16"), "crf": P.get("crf", 18)}
    json.dump(spec, open(os.path.join(d, "spec.json"), "w"), ensure_ascii=False, indent=1)
    print("beats", json.dumps(beats)); print("duration", D_total)

if __name__ == "__main__": main()
