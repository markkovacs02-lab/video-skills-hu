import os
# Usage: f5_say.py "text" out.wav [ref.wav] [ref_text]
import sys, time, numpy as np, soundfile as sf, torch, torchaudio
def _load(fp, **kw):
    d, sr = sf.read(str(fp), dtype="float32"); d = d[np.newaxis, :] if d.ndim == 1 else d.T
    return torch.from_numpy(d), sr
torchaudio.load = _load
from f5_tts.api import F5TTS
M = os.path.expanduser("~/voice-tts/models/f5hu")
text, out = sys.argv[1], sys.argv[2]
ref = sys.argv[3] if len(sys.argv) > 3 else f"{M}/samples/ref_01.wav"
ref_text = sys.argv[4] if len(sys.argv) > 4 else "És a barakkok. Nedves, pállott levegőjű, légyrajoktól hemzsegő deszkaépületek, rohadt, férges gyékényekkel."
t0 = time.time()
tts = F5TTS(model="F5TTS_v1_Base", ckpt_file=f"{M}/model_last_final.safetensors", vocab_file=f"{M}/vocab.txt", device="cuda")
tts.ema_model = tts.ema_model.float()  # GTX 16xx: fp16 gives saturated noise
t1 = time.time()
wav, sr, _ = tts.infer(ref_file=ref, ref_text=ref_text, gen_text=text, nfe_step=32, seed=42, remove_silence=True)
# F5 warmup artifact at the very start: adaptive energy trim (from the model repo)
def trim_adaptive(a, sr, max_ms=400, win_ms=10, ratio=0.15):
    mx=int(sr*max_ms/1000); w=int(sr*win_ms/1000)
    if len(a) < mx: return a
    e=[float(np.sqrt(np.mean(a[i:i+w]**2))) for i in range(0, mx-w, w)]
    th=max(e)*ratio
    for i,v in enumerate(e):
        if v>th: return a[max(0,i*w-w):]
    return a
wav = trim_adaptive(wav, sr)
sf.write(out, wav, sr)
print(f"load {t1-t0:.1f}s, gen {time.time()-t1:.1f}s, audio {len(wav)/sr:.1f}s", file=sys.stderr)
