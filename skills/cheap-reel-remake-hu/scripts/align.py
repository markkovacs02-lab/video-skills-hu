# Pick the best TTS take per line (Whisper back-transcription vs. target) and store word timings.
import json, re, glob, difflib, sys
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=6)
lines = [l.strip() for l in open("lines.txt", encoding="utf-8") if l.strip()]
norm = lambda s: re.sub(r"[^\wáéíóöőúüű ]", "", s.lower()).split()
res = {}
for i, target in enumerate(lines, 1):
    best = None
    for f in sorted(glob.glob(f"tts/l{i:02d}_t*.wav")):
        segs, _ = m.transcribe(f, language="hu", word_timestamps=True, beam_size=5)
        words = [dict(w=w.word.strip(), s=w.start, e=w.end) for s in segs for w in s.words]
        hyp = " ".join(w["w"] for w in words)
        score = difflib.SequenceMatcher(None, norm(target), norm(hyp)).ratio()
        print(f"{f} {score:.2f} | {hyp}", flush=True)
        if not best or score > best["score"]:
            best = dict(file=f, score=score, hyp=hyp, words=words)
    res[i] = best
json.dump(res, open("align.json", "w"), ensure_ascii=False, indent=1)
