# Usage: tts_batch.py script.json outdir  (one XTTS model load, one wav per sentence)
import sys, os, json
os.environ["COQUI_TOS_AGREED"] = "1"
from TTS.api import TTS
spec = json.load(open(sys.argv[1])); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
ref = os.path.expanduser("~/voice-tts/models/f5hu/samples/ref_01.wav")
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")
for i, s in enumerate(spec["sentences"]):
    tts.tts_to_file(text=s["say"], speaker_wav=ref, language="hu", file_path=f"{out}/s{i:02d}.wav")
    print("ok", i, flush=True)
