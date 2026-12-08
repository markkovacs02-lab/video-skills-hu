# Re-synthesize weak lines inside longer context (XTTS mangles very short inputs); CPU.
import os, time
os.environ["COQUI_TOS_AGREED"] = "1"
import torch; torch.set_num_threads(8)
from TTS.api import TTS
P = {
 "p123": "Ezt hallgasd meg. Posztolsz? Ciki vagy. Nem posztolsz? Láthatatlan vagy.",
 "p67": "Maradsz a munkahelyeden? Elpazarolod magad. Kilépsz? Nincs jövőd.",
 "p89": "Gyorsan lépsz? Vakmerő vagy. Óvatosan lépsz? Gyáva vagy.",
 "p11": "Hanem arról, hogy az embereknek úgyis lesz véleményük rólad, bármit csinálsz.",
}
spk = os.path.expanduser("~/voice-tts/models/f5hu/samples/ref_01.wav")
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2").to("cpu")
for take, temp in [(1, 0.5), (2, 0.65), (3, 0.75)]:
    for k, t in P.items():
        out = f"tts2/{k}_t{take}.wav"
        if os.path.exists(out): continue
        t0 = time.time()
        tts.tts_to_file(text=t, speaker_wav=spk, language="hu", file_path=out, temperature=temp)
        print(out, f"{time.time()-t0:.1f}s", flush=True)
