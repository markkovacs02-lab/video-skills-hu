# Build narration track + per-word caption timeline + scene cuts from align.json.
import json, re, difflib, subprocess, wave, numpy as np
GAP = 0.28          # silence between lines (s)
LEAD = 0.35         # silence before first line
lines = [l.strip() for l in open("lines.txt", encoding="utf-8") if l.strip()]
al = json.load(open("align.json"))
norm = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())

def load(f):
    with wave.open(f) as w:
        sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
    return sr, a

def trim(a, sr, thr=0.012):
    # keep from first to last frame above threshold (20 ms windows), with small pads
    win = int(sr * 0.02); e = np.array([np.abs(a[i:i + win]).max() for i in range(0, len(a) - win, win)])
    idx = np.where(e > thr)[0]
    s = max(0, idx[0] * win - int(sr * 0.03)); t = min(len(a), (idx[-1] + 1) * win + int(sr * 0.08))
    return a[s:t], s / sr

track = []; t = LEAD; words_out = []; line_spans = []
sr0 = None
for i, text in enumerate(lines, 1):
    b = al[str(i)]; sr, a = load(b["file"]); sr0 = sr
    a, off = trim(a, sr)
    tw = text.split()
    hw = b["words"]
    A = [norm(w) for w in tw]; B = [norm(w["w"]) for w in hw]
    times = [None] * len(tw)
    for blk in difflib.SequenceMatcher(None, A, B).get_matching_blocks():
        for k in range(blk.size):
            times[blk.a + k] = (hw[blk.b + k]["s"] - off, hw[blk.b + k]["e"] - off)
    # interpolate unmatched words
    dur = len(a) / sr
    for k in range(len(tw)):
        if times[k] is None:
            prev = next((times[j][1] for j in range(k - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(k + 1, len(tw)) if times[j]), dur)
            gaps = [j for j in range(k, len(tw)) if times[j] is None]
            run = len([j for j in gaps if j < next((j for j in range(k, len(tw)) if times[j]), len(tw))])
            step = (nxt - prev) / max(run, 1)
            times[k] = (prev, prev + step)
    for k, w in enumerate(tw):
        s, e = times[k]
        words_out.append(dict(line=i, idx=k, w=w, s=round(t + max(0, s), 3), e=round(t + min(dur, e), 3)))
    line_spans.append(dict(line=i, s=round(t, 3), e=round(t + dur, 3)))
    track.append(np.zeros(int(sr * (t - sum(len(x) for x in track) / sr))))
    track.append(a); t += dur + GAP
total = t + 1.6  # hold closing card
voice = np.concatenate(track); voice = np.concatenate([voice, np.zeros(int(sr0 * total) - len(voice))])
with wave.open("voice.wav", "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr0); w.writeframes((np.clip(voice, -1, 1) * 32767).astype(np.int16).tobytes())
json.dump(dict(total=round(total, 3), words=words_out, lines=line_spans), open("timeline.json", "w"), ensure_ascii=False, indent=1)
print("total", round(total, 2))
