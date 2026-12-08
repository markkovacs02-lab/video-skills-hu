# Batch XTTS-v2 (CPU) for reel narration: one wav per line, model loaded once.
import os, sys, time
os.environ["COQUI_TOS_AGREED"] = "1"
import torch
torch.set_num_threads(6)
from TTS.api import TTS
lines = [l.strip() for l in open("lines.txt", encoding="utf-8") if l.strip()]
spk = os.path.expanduser("~/voice-tts/models/f5hu/samples/ref_01.wav")
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cpu")
for i, t in enumerate(lines, 1):
    for take in (1, 2):
        out = f"tts/l{i:02d}_t{take}.wav"
        if os.path.exists(out):
            continue
        t0 = time.time()
        tts.tts_to_file(text=t, speaker_wav=spk, language="hu", file_path=out,
                        temperature=0.6, speed=1.0)
        print(f"{out} {time.time()-t0:.1f}s", flush=True)
