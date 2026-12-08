# Split paragraph takes into per-line wavs using Whisper word timings (cut at gap midpoints).
import re, glob, difflib, wave, numpy as np
from faster_whisper import WhisperModel
m = WhisperModel("medium", device="cpu", compute_type="int8", cpu_threads=8)
lines = [l.strip() for l in open("lines.txt", encoding="utf-8") if l.strip()]
MAP = {"p123": [1, 2, 3], "p67": [6, 7], "p89": [8, 9], "p11": [11]}
norm = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
for f in sorted(glob.glob("tts2/p*_t*.wav")):
    key, take = re.match(r"tts2/(p\d+)_t(\d)", f).groups()
    ln = MAP[key]
    with wave.open(f) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16)
    if len(ln) == 1:
        cuts = [0, len(a) / sr]
    else:
        segs, _ = m.transcribe(f, language="hu", word_timestamps=True, beam_size=5)
        hw = [x for s in segs for x in s.words]
        tw = " ".join(lines[i - 1] for i in ln).split()
        A = [norm(x) for x in tw]; B = [norm(x.word) for x in hw]
        mp = {}
        for b in difflib.SequenceMatcher(None, A, B).get_matching_blocks():
            for k in range(b.size): mp[b.a + k] = b.b + k
        cuts = [0]; pos = 0
        for i in ln[:-1]:
            pos += len(lines[i - 1].split())
            last, first = pos - 1, pos
            if last not in mp or first not in mp:
                print("SKIP", f, "boundary", i); cuts = None; break
            cuts.append((hw[mp[last]].end + hw[mp[first]].start) / 2)
        if cuts is None: continue
        cuts.append(len(a) / sr)
    for j, i in enumerate(ln):
        seg = a[int(cuts[j] * sr):int(cuts[j + 1] * sr)]
        out = f"tts/l{i:02d}_t{int(take) + 2}.wav"
        with wave.open(out, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(seg.tobytes())
        print(out)
