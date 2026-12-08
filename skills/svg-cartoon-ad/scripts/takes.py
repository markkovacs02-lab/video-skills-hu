#!/usr/bin/env python3
"""Real voice recording -> per-line narration files for plan.py.

Usage:
  takes.py <plan.json> <rec1> [<rec2> ...] --list                 # show speech chunks (R.C labels) + transcript
  takes.py <plan.json> <rec1> [...] [--map "l01=0.0-0.1,l02=0.3"]  # write audio/<id>.mp3 (auto-match if no --map)
Options: --pitch 1.05 (character pitch, formant-preserving rubberband if available)  --noise -35  --min-sil 0.45
         --fx "aecho=0.8:0.7:40:0.25" (extra ffmpeg filter per line, e.g. trailer reverb)   --dry
         --tighten 0.25 (shorten pauses inside a line to ~0.25 s; slow real reads get too long otherwise)

Pipeline: highpass 80 Hz + lowpass 12 kHz + afftdn denoise + gentle compressor -> split at silences into chunks
(labelled R.C = recording.chunk) -> faster-whisper transcript of each chunk (on the UN-pitched audio: better
recognition) -> mapping to plan lines. A map value "0.0-0.1" takes the span from the start of chunk 0.0 to the
end of chunk 0.1 in the same recording (joins a line that was said with a pause inside); several lines may also
live in ONE chunk: then merge those lines into one plan line (beats/captions are word-based, so that is fine).
Auto mode: best text similarity per chunk, later takes overwrite earlier ones (retakes). Unmatched chunks are
listed, never guessed. Afterwards run: plan.py <plan.json>  (WITHOUT --tts) -> build.py spec.json
"""
import sys, os, re, json, subprocess, difflib, unicodedata, tempfile
WHISPER_PY = os.path.expanduser(os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python"))
def arg(k, d): return type(d)(sys.argv[sys.argv.index(k) + 1]) if k in sys.argv else d
def norm(s): return re.sub(r"[^\w ]", "", unicodedata.normalize("NFC", s.lower())).strip()
def has_rubberband(): return "rubberband" in subprocess.run(["ffmpeg", "-hide_banner", "-filters"], capture_output=True, text=True).stdout
def ff(*a): subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *a], check=True)

def clean(src, dst):
    ff("-i", src, "-ac", "1", "-ar", "48000", "-af", "highpass=f=80,lowpass=f=12000,afftdn=nf=-25,acompressor=threshold=-20dB:ratio=3:attack=5:release=120", dst)

def chunks(wav, noise, min_sil):
    out = subprocess.run(["ffmpeg", "-i", wav, "-af", f"silencedetect=noise={noise}dB:d={min_sil}", "-f", "null", "-"], capture_output=True, text=True).stderr
    starts = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]; ends = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", wav], capture_output=True, text=True).stdout)
    segs, t = [], 0.0
    for s, e in zip(starts, ends + [total]):
        if s - t > .25: segs.append((max(0, t - .06), min(total, s + .08)))
        t = e
    if total - t > .25: segs.append((max(0, t - .06), total))
    return segs

def tighten(src, maxgap, noise):
    """Shorten every pause longer than maxgap inside a line to maxgap (keeps half before / half after)."""
    out = subprocess.run(["ffmpeg", "-i", src, "-af", f"silencedetect=noise={noise}dB:d={maxgap}", "-f", "null", "-"], capture_output=True, text=True).stderr
    st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", out)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", out)]
    total = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", src], capture_output=True, text=True).stdout)
    keep, t = [], 0.0
    for a, b in zip(st, en):
        if a <= .05 or b >= total - .05: continue          # leading/trailing silence is handled by the chunk cut
        keep.append((t, a + maxgap / 2)); t = b - maxgap / 2
    keep.append((t, total))
    if len(keep) == 1: return src
    dst = src.replace(".wav", "_t.wav"); fc = "".join(f"[0:a]atrim={a:.3f}:{b:.3f},asetpts=PTS-STARTPTS[s{i}];" for i, (a, b) in enumerate(keep))
    ff("-i", src, "-filter_complex", fc + "".join(f"[s{i}]" for i in range(len(keep))) + f"concat=n={len(keep)}:v=0:a=1", dst)
    return dst

def transcribe(files):
    code = r'''
import sys, json
from faster_whisper import WhisperModel
m = WhisperModel("small", device="cpu", compute_type="int8"); r = {}
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="hu", beam_size=5); r[f] = " ".join(s.text.strip() for s in segs)
print(json.dumps(r, ensure_ascii=False))'''
    return json.loads(subprocess.run([WHISPER_PY, "-c", code, *files], capture_output=True, text=True, check=True).stdout.strip().splitlines()[-1])

def main():
    plan_path = sys.argv[1]; d = os.path.dirname(os.path.abspath(plan_path)); P = json.load(open(plan_path))
    opts_with_val = {"--pitch", "--noise", "--min-sil", "--map", "--fx", "--tighten"}
    recs, skip = [], False
    for a in sys.argv[2:]:
        if skip: skip = False; continue
        if a in opts_with_val: skip = True; continue
        if a.startswith("--"): continue
        recs.append(a)
    pitch, noise, min_sil, fx = arg("--pitch", 1.0), arg("--noise", -35), arg("--min-sil", .45), arg("--fx", "")
    tmp = tempfile.mkdtemp(); cleaned = []; pieces = {}
    for i, r in enumerate(recs):
        w = os.path.join(tmp, f"rec{i}.wav"); clean(r, w); cleaned.append(w)
        for j, (a, b) in enumerate(chunks(w, noise, min_sil)):
            f = os.path.join(tmp, f"c{i}_{j:02d}.wav"); ff("-i", w, "-ss", f"{a:.3f}", "-to", f"{b:.3f}", f)
            pieces[f"{i}.{j}"] = (f, i, a, b)
    txt = transcribe([v[0] for v in pieces.values()])
    if "--list" in sys.argv:
        for k, (f, i, a, b) in pieces.items(): print(f"{k:>5}  {a:6.2f}-{b:6.2f}  '{txt[f]}'")
        return
    chosen = {}
    if "--map" in sys.argv:
        for item in arg("--map", "").split(","):
            lid, span = item.split("="); a_, _, b_ = span.partition("-"); b_ = b_ or a_
            _, i, s, _ = pieces[a_]; _, i2, _, e = pieces[b_]
            assert i == i2, f"{lid}: span must stay inside one recording"
            chosen[lid.strip()] = (i, s, e, " + ".join(txt[pieces[k][0]] for k in pieces if pieces[k][1] == i and s <= pieces[k][2] < e), 1.0)
    else:
        for k, (f, i, a, b) in pieces.items():
            heard = norm(txt[f]); best, score = None, 0
            for L in P["lines"]:
                sc = difflib.SequenceMatcher(None, heard, norm(L["text"])).ratio()
                if sc > score: best, score = L, sc
            if best and score >= .55: chosen[best["id"]] = (i, a, b, txt[f], score)
            else: print(f"???  {k}  {score:.2f}  '{txt[f]}'")
    rb = has_rubberband(); chain = "afade=t=in:d=0.03,areverse,afade=t=in:d=0.05,areverse"
    if abs(pitch - 1) > 1e-3: chain += f",rubberband=pitch={pitch}:formant=preserved" if rb else f",asetrate=48000*{pitch},aresample=48000,atempo={1 / pitch:.4f}"
    tight = arg("--tighten", 0.0)
    if fx: chain += "," + fx
    chain += ",loudnorm=I=-18:TP=-2:LRA=9"
    os.makedirs(os.path.join(d, "audio"), exist_ok=True)
    for L in P["lines"]:
        if L["id"] in chosen:
            i, s, e, heard, sc = chosen[L["id"]]
            if "--dry" not in sys.argv:
                src = os.path.join(tmp, L["id"] + "_raw.wav"); ff("-i", cleaned[i], "-ss", f"{s:.3f}", "-to", f"{e:.3f}", src)
                if tight > 0: src = tighten(src, tight, noise)
                ff("-i", src, "-af", chain, "-ar", "44100", "-b:a", "192k", os.path.join(d, "audio", L["id"] + ".mp3"))
            print(f"OK   {L['id']:<7} {sc:.2f}  {s:6.2f}-{e:6.2f}  '{heard}'")
        else: print(f"MISS {L['id']:<7}  '{L['text']}'")

if __name__ == "__main__": main()
