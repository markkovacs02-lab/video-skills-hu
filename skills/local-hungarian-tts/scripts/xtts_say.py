# Usage: xtts_say.py "text" out.wav [speaker.wav]
import sys, time, os
os.environ["COQUI_TOS_AGREED"] = "1"
from TTS.api import TTS
text, out = sys.argv[1], sys.argv[2]
spk = sys.argv[3] if len(sys.argv) > 3 else os.path.expanduser("~/voice-tts/models/f5hu/samples/ref_01.wav")
t0 = time.time()
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cuda")
t1 = time.time()
tts.tts_to_file(text=text, speaker_wav=spk, language="hu", file_path=out)
print(f"load {t1-t0:.1f}s, gen {time.time()-t1:.1f}s", file=sys.stderr)
