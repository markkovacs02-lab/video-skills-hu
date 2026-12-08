#!/usr/bin/env python3
"""Swap the temporary TTS narration of a faceless job for Gazda's own recording.

Usage: voice_swap.py <spec.json> <recording> [<recording> ...] [--build]
  One recording with all sentences (retakes allowed, the later take wins) or one recording per sentence.
  Writes <job>/voice_host/sN.wav (cleaned, trimmed) and <spec>_host.json (voice.files -> those, tempo 1.0, out *_mark.mp4).
  --build runs the job's builder on the new spec (build_motion.py if the spec has "stage", else build_faceless.py).
Sentences = the spec "script" split at . ? ! ; Whisper word times + script alignment find each sentence in the recording.
"""
import os, sys, re, json, difflib, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shortlib as L

args = [a for a in sys.argv[1:] if not a.startswith("--")]
spec_path, recs = os.path.abspath(args[0]), [os.path.abspath(a) for a in args[1:]]
S = json.load(open(spec_path)); R = os.path.dirname(spec_path); outdir = os.path.join(R, "voice_host"); os.makedirs(outdir, exist_ok=True)
sentences = [s.strip() for s in re.findall(r"[^.?!]+[.?!]?", S["script"]) if s.strip()]
# the faceless scripts use two sentences per narration line in places: group them back to the voice files count
n_files = len(S["voice"]["files"])
if len(sentences) != n_files:
    words_per = [len(s.split()) for s in sentences]; lines = []
    # greedy: match each TTS line's word count from the original lines.json if present, else merge pairs
    lj = os.path.join(R, "tts", "lines.json")
    targets = [len(x.split()) for x in json.load(open(lj))] if os.path.exists(lj) else None
    if targets and len(targets) == n_files:
        i = 0
        for tw in targets:
            cur, c = [], 0
            while i < len(sentences) and c < tw - 1: cur.append(sentences[i]); c += words_per[i]; i += 1
            lines.append(" ".join(cur))
        sentences = lines
    else:
        sys.exit(f"script has {len(sentences)} sentences but the spec has {n_files} voice files; split the script to match")
CLEAN = "aresample=48000,pan=stereo|c0=c0|c1=c0,highpass=f=80,afftdn=nf=-28,acompressor=threshold=-22dB:ratio=2.5:attack=5:release=120"
files = []
if len(recs) == len(sentences):          # one recording per sentence: trim silence and clean
    for i, r in enumerate(recs):
        o = os.path.join(outdir, f"s{i + 1}.wav"); files.append(o)
        L.run(["ffmpeg", "-v", "error", "-y", "-i", r, "-af", "silenceremove=start_periods=1:start_threshold=-42dB,areverse,silenceremove=start_periods=1:start_threshold=-42dB,areverse," + CLEAN, o])
else:                                    # one long take: Whisper, drop retakes, align to the script, cut per sentence
    src = os.path.join(outdir, "all.wav")
    if len(recs) > 1:
        lst = os.path.join(outdir, "parts.txt"); open(lst, "w").write("".join(f"file '{r}'\n" for r in recs))
        L.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", lst, "-ar", "48000", "-ac", "1", src])
    else:
        L.run(["ffmpeg", "-v", "error", "-y", "-i", recs[0], "-ar", "48000", "-ac", "1", src])
    tmp = os.path.join(outdir, "_job.json"); json.dump({**S, "out": "voice_host/_work/x.mp4", "script": S["script"]}, open(tmp, "w"), ensure_ascii=False)
    J = L.Job(tmp); J.R = R
    words = J.transcribe(src); segs, status = J.auto_edit(words)
    keep = [w for w, s in zip(words, status) if s == "keep"]
    toks = [L.norm(w["w"]) for w in keep]; pos = 0; spans = []
    for i, sent in enumerate(sentences):
        st = [L.norm(x) for x in sent.split()]
        best = None
        for a in range(pos, len(toks)):              # best matching window starting at or after pos
            b = min(len(toks), a + len(st) + 3)
            m = difflib.SequenceMatcher(None, st, toks[a:b], autojunk=False)
            r = m.ratio()
            if best is None or r > best[0] + 1e-9: blk = [x for x in m.get_matching_blocks() if x.size]; best = (r, a + blk[0].b if blk else a, a + (blk[-1].b + blk[-1].size if blk else 1))
            if a > pos + 40: break
        r, a, b = best
        if r < 0.5: L.log(f"WARNING sentence {i + 1} weak match ({r:.2f}): {sent}")
        spans.append((keep[a]["s"], keep[b - 1]["e"], r)); pos = b
    for i, (ws, we, r) in enumerate(spans):      # pad, but never into the neighbouring sentence
        # a sentence runs until the next one starts (words Whisper missed stay in); trailing silence is trimmed
        t0 = max(0.0, ws - 0.08, spans[i - 1][1] + 0.03 if i else 0.0); t1 = spans[i + 1][0] - 0.1 if i + 1 < len(spans) else we + 0.4
        o = os.path.join(outdir, f"s{i + 1}.wav"); files.append(o)
        L.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{t0:.3f}", "-to", f"{t1:.3f}", "-i", src, "-af",
               "areverse,silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.12,areverse," + CLEAN, o])
        L.log(f"s{i + 1}: {t0:.2f}-{t1:.2f}s match {r:.2f}  {sentences[i]}")
new = {**S, "voice": {**S["voice"], "files": [os.path.relpath(f, R) for f in files], "tempo": 1.0}, "out": S["out"].replace(".mp4", "_mark.mp4")}
new_path = spec_path.replace(".json", "_host.json"); json.dump(new, open(new_path, "w"), ensure_ascii=False, indent=1)
L.log("spec ->", new_path)
if "--build" in sys.argv:
    tool = "build_motion.py" if S.get("stage") else "build_faceless.py"
    subprocess.run([os.path.join(os.path.dirname(os.path.abspath(__file__)), tool), new_path], check=True)
