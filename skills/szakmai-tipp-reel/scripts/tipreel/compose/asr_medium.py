# Whisper MEDIUM word starts (CPU) for each take -> compose/asr_medium.json; render.py uses the earlier of large/medium starts
import json, os, sys
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=4)
out = json.load(open("compose/asr_medium.json")) if os.path.exists("compose/asr_medium.json") else {}
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="hu", word_timestamps=True, beam_size=5)
    out[os.path.basename(f)] = [dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3)) for s in segs for w in s.words]
    print(os.path.basename(f), len(out[os.path.basename(f)]), flush=True)
    json.dump(out, open("compose/asr_medium.json", "w"), ensure_ascii=False, indent=1)
