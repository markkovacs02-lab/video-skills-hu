# Whisper large-v3 (GPU) word timestamps for each ElevenLabs take, one file per call -> asr.json
import json, sys, glob, os
from faster_whisper import WhisperModel
import os as _o
m = WhisperModel("large-v3", device=_o.environ.get("WDEV", "cuda"), compute_type=_o.environ.get("WCT", "int8_float16"), cpu_threads=8)
out = json.load(open("asr.json")) if os.path.exists("asr.json") else {}
for f in sys.argv[1:]:
    segs, _ = m.transcribe(f, language="hu", word_timestamps=True, beam_size=5, vad_filter=False)
    words = [dict(w=w.word.strip(), s=round(w.start, 3), e=round(w.end, 3), p=round(w.probability, 3)) for s in segs for w in s.words]
    out[os.path.basename(f)] = words
    print(os.path.basename(f), "|", " ".join(w["w"] for w in words), flush=True)
json.dump(out, open("asr.json", "w"), ensure_ascii=False, indent=1)
