#!/usr/bin/env python3
"""Word-level timestamps for Hungarian narration lines (faster-whisper, CPU). Usage: words.py out.json file1.mp3 [file2 ...]"""
import sys, json
from faster_whisper import WhisperModel
out=sys.argv[1]; files=sys.argv[2:]; m=WhisperModel("small",device="cpu",compute_type="int8"); res={}
for f in files:
    segs,_=m.transcribe(f,language="hu",word_timestamps=True,beam_size=5)
    res[f]=[{"w":w.word.strip(),"s":round(w.start,2),"e":round(w.end,2)} for s in segs for w in s.words]
    print(f, " ".join(f"{w['w']}@{w['s']}" for w in res[f]))
json.dump(res,open(out,"w"),ensure_ascii=False,indent=0)
