# QA on the FINAL mp4: ffprobe, loudness, Whisper large-v3 (take part / twist / CTA) vs the voiced text, pop/caption checks -> qa/<NAME>-qa.txt
import json, re, sys, difflib, subprocess, os
import numpy as np
from faster_whisper import WhisperModel
V, NAME = sys.argv[1:3]; F = f"out/{NAME}.mp4"; M = json.load(open(f"tmp/{V}_meta.json")); G = json.load(open("groups.json"))
out = []
pr = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", F], capture_output=True, text=True).stdout)
v = next(s for s in pr["streams"] if s["codec_type"] == "video"); a = next(s for s in pr["streams"] if s["codec_type"] == "audio")
dur = float(pr["format"]["duration"])
out.append(f"video {v['width']}x{v['height']} {v['r_frame_rate']} | audio {a['sample_rate']} Hz | duration {dur:.2f} s (main {M['end']:.2f} + card {dur - M['end']:.2f})")
lu = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", F, "-af", "ebur128=framelog=quiet:peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
out.append("loudness " + " | ".join(re.findall(r"(I:\s+-?[\d.]+ LUFS|Peak:\s+-?[\d.]+ dBFS)", lu)))
m = WhisperModel("large-v3", device="cuda", compute_type="int8_float16")
norm = lambda s: re.sub(r"[^\wáéíóöőúüű ]", " ", s.lower()).split()
tc_ref = G["TC"]; tw_ref, cta_ref = tc_ref.split(" Írd")[0], "Írd" + tc_ref.split(" Írd")[1]
PARTS = (("take", 0, M["tc0"] - 0.1, G[V]), ("twist", M["tc0"] - 0.1, M["end"] + 0.05, tw_ref), ("cta", M["end"], dur, cta_ref))
if f"{V}_CTA" in G: PARTS = (("take", 0, M["end"], G[V]), ("cta", M["end"], dur, G[f"{V}_CTA"]))   # self-CTA take, no twist
for k, s, e, ref in PARTS:
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-i", F, "-ac", "1", "-ar", "16000", f"tmp/qa_{V}.wav"], check=True)
    segs, _ = m.transcribe(f"tmp/qa_{V}.wav", language="hu", beam_size=5)
    hyp = " ".join(x.text.strip() for x in segs)
    sm = difflib.SequenceMatcher(None, norm(ref), norm(hyp)); diff = [(norm(ref)[a1:a2], norm(hyp)[b1:b2]) for op, a1, a2, b1, b2 in sm.get_opcodes() if op != "equal"]
    out.append(f"{k:5s} {sm.ratio():.3f} | {hyp}\n      diff: {diff}")
# last audible sample vs file end (nothing cut off)
import numpy as np
x = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", F, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
lv = [20 * np.log10(np.sqrt((x[i:i + 2400] ** 2).mean()) + 1e-9) for i in range(0, len(x) - 2400, 2400)]
last = max(i for i, l in enumerate(lv) if l > -40) * 0.05
out.append(f"last audible audio at {last:.2f} s, file ends {dur:.2f} s (tail {dur - last:.2f} s)")
# freezes / low motion are measured on the DRAWING PANEL only (caption and pop changes must not hide a frozen drawing)
fz = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", F, "-t", f"{M['end']:.3f}", "-vf", "crop=880:900:60:300,freezedetect=n=0.001:d=0.7", "-map", "0:v", "-f", "null", "-"], capture_output=True, text=True).stderr
out.append("freezes >0.7 s (drawing panel): " + (", ".join(re.findall(r"freeze_start: ([\d.]+)", fz)) or "none"))
# low-motion: stretches > 1.0 s (main part only) where under 0.5 % of pixels change between consecutive frames
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", F, "-t", f"{M['end']:.3f}", "-vf", "scale=270:480,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
fr_ = np.frombuffer(raw, np.uint8).reshape(-1, 480, 270).astype(np.int16)
fr_ = fr_[:, 75:300, 15:235]       # drawing panel only (PX0..PX1, PY0..PY1 at quarter scale)
chg = [(np.abs(fr_[i] - fr_[i - 1]) > 3).mean() for i in range(1, len(fr_))]
low, run0 = [], None
for i, c in enumerate(chg + [1.0]):
    if c < 0.005:
        run0 = i if run0 is None else run0
    else:
        if run0 is not None and (i - run0) / 30 > 1.0: low.append((round(run0 / 30, 2), round((i - run0) / 30, 2)))
        run0 = None
out.append(f"low-motion stretches > 1.0 s (<0.5 % of drawing-panel pixels changing): {low or 'none'}")
_ds = M.get("draw_static") or {}
out.append(f"drawing-space (camera removed) freezes > 0.7 s: {_ds.get('freeze') or 'none'}; low-motion > 1.0 s: {_ds.get('low') or 'none'}")
# LATE/EARLY captions and cuts vs an independent timing (Whisper MEDIUM word starts on the final audio + RMS onset after pauses)
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", F, "-t", f"{M['end']:.3f}", "-ac", "1", "-ar", "16000", f"tmp/qa_{V}_main.wav"], check=True)
mm = WhisperModel("medium", device="cuda", compute_type="int8_float16")
segs, _ = mm.transcribe(f"tmp/qa_{V}_main.wav", language="hu", beam_size=5, word_timestamps=True)
ww = [(w.word.strip(), w.start) for s in segs for w in s.words]
xm = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f"tmp/qa_{V}_main.wav", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
hop = 160; rms = np.array([20 * np.log10(np.sqrt((xm[i:i + hop] ** 2).mean()) + 1e-9) for i in range(0, len(xm) - hop, hop)])
def onset(t):
    """measured voice onset near a Whisper start: forward over silence, or back to the end of a preceding pause"""
    i0 = int(t * 100)
    if i0 + 12 < len(rms) and rms[i0:i0 + 30].min() < -55:
        j = i0 + int(np.argmin(rms[i0:i0 + 30]))
        while j < len(rms) and rms[j] < -42: j += 1
        return j / 100
    lo = max(0, i0 - 60); sil = np.where(rms[lo:i0 + 1] < -50)[0]
    if len(sil):
        j = lo + sil[-1] + 1
        while j < i0 and rms[j] < -42: j += 1
        return min(t, j / 100)
    return t
nz_ = lambda s: re.sub(r"[^\wáéíóöőúüű]", "", s.lower())
FN = {"a", "az", "és", "de", "hogy", "ha", "meg", "is", "el", "mert", "majd", "ezért", "amíg", "most", "csak", "nem", "már", "van", "így", "pedig", "vagy", "ne", "egy"}
late = []
# each caption chunk is compared with ITS OWN first word: the Whisper-medium word with the same text nearest to the caption,
# refined by energy (a start inside silence moves forward to the onset; a start just after a pause snaps to the pause end).
# Breaths (around -45..-35 dB) are not onsets: the onset threshold is -30 dB.
def own_onset(ws):
    i0 = int(ws * 100)
    if i0 + 12 < len(rms) and rms[i0:i0 + 25].min() < -55:
        j = i0 + int(np.argmin(rms[i0:i0 + 25]))
        while j < len(rms) and rms[j] < -30: j += 1
        return j / 100
    lo = max(0, i0 - 15); seg = rms[lo:i0 + 1]; sil = np.where(seg < -55)[0]
    if len(sil):
        j = lo + sil[-1] + 1
        while j < i0 and rms[j] < -30: j += 1
        return j / 100
    return ws
segs_l, _ = m.transcribe(f"tmp/qa_{V}_main.wav", language="hu", beam_size=5, word_timestamps=True)
wl = [(w.word.strip(), w.start) for s in segs_l for w in s.words]           # large-v3 word starts on the same final audio
def pause_onset(t, win=0.5):
    """end of a real pause (>= 0.1 s under -55 dB) near t, as the -30 dB onset after it; None inside continuous speech"""
    lo, hi = max(0, int((t - win) * 100)), min(len(rms), int((t + win) * 100)); q_ = rms[lo:hi] < -55; best = None; k = 0
    while k < len(q_):
        if q_[k]:
            j = k
            while j < len(q_) and q_[j]: j += 1
            if j - k >= 10:
                jj = lo + j
                while jj < len(rms) and rms[jj] < -30: jj += 1
                if best is None or abs(jj / 100 - t) < abs(best - t): best = jj / 100
            k = j
        else: k += 1
    return best
unmatched = 0; fallback = 0
for c in M["chunks"]:
    if c["s"] >= M["end"] or c["s"] < 0.3: continue
    words = c.get("words") or [dict(w=x, r=c["s"] + 0.05) for x in c["txt"].split()]
    key = next((x for x in words if len(nz_(x["w"])) >= 3 and nz_(x["w"]) not in FN and not nz_(x["w"]).isdigit()), None)
    est = []
    if key:
        for lst in (ww, wl):
            cand = [(abs(s_ - key["r"]), s_) for w_, s_ in lst if nz_(w_)[:4] == nz_(key["w"])[:4] and abs(s_ - key["r"]) < 1.0]
            if cand: est.append(own_onset(min(cand)[1]))
    if est:
        shown = key["r"] - 0.05
        if shown - max(est) > 0.25: late.append(dict(txt=c["txt"], word=key["w"], caption=round(shown, 2), voice=round(max(est), 2)))
        elif min(est) - shown > 0.45: late.append(dict(txt=c["txt"], word=key["w"], caption=round(shown, 2), voice=round(min(est), 2), early=True))
        continue
    po = pause_onset(c["s"])         # fallback: the audio onset after a pause near this chunk
    if po is None: unmatched += 1; continue
    fallback += 1
    if c["s"] - po > 0.25: late.append(dict(txt=c["txt"], caption=round(c["s"], 2), voice=round(po, 2), by="audio onset"))
    elif po - c["s"] > 0.45: late.append(dict(txt=c["txt"], caption=round(c["s"], 2), voice=round(po, 2), early=True, by="audio onset"))
cut_late = []          # a scene cut must not trail its own first caption (whose timing is checked above)
for b_ in M["beats"][1:]:
    first = [c for c in M["chunks"] if c["s"] >= b_["t0"] - 0.45][:1]
    if first and b_["t0"] - first[0]["s"] > 0.1: cut_late.append(dict(beat=b_["key"], cut=b_["t0"], caption=first[0]["s"]))
out.append(f"caption timing: {fallback} chunks timed by audio onset (no Whisper match), {unmatched} inside continuous speech with no match")
out.append(f"LATE captions (> 0.25 s after voice onset): {late or 'none'}")
out.append(f"LATE scene cuts: {cut_late or 'none'}")
out.append(f"lone small words > 0.30 s: {M.get('lone') or 'none'}")
out.append(f"caption words shown < 0.3 s: {M.get('short') or 'none'}")
out.append(f"leader lines through other labels: {M.get('leader_cross') or 'none'}")
out.append(f"labels outside the panel safe area (any zoom state): {M.get('label_clip') or 'none'}")
# captions starting over silence in the final audio (= early caption)
xa = np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", F, "-ac", "1", "-ar", "48000", "-f", "f32le", "-"], capture_output=True).stdout, np.float32)
def loud(t0, t1):
    a_ = xa[int(t0 * 48000):int(t1 * 48000)]
    return 20 * np.log10(np.sqrt((a_ ** 2).mean()) + 1e-9) if len(a_) else -99
early = [c for c in M["chunks"] if c["s"] < M["end"] and loud(c["s"] + 0.05, c["s"] + 0.4) < -40]
out.append(f"captions starting over silence (early): {early or 'none'}")
over = [p for p in M["pops"] if any(p2 is not p and p2["t0"] < p["t1"] and p["t0"] < p2["t1"] for p2 in M["pops"])]
out.append(f"overlapping pops: {over or 'none'}; captions after main end: {[c for c in M['chunks'] if c['e'] > M['end'] + 0.01] or 'none'}")
dash = [c["txt"] for c in M["chunks"] if re.search("[\u2013\u2014]", c["txt"])] + [p["txt"] for p in M["pops"] if re.search("[\u2013\u2014]", p["txt"])]
out.append(f"dashes in captions/pops: {dash or 'none'}")
out.append("beats: " + ", ".join(f"{b['key']} {b['t0']:.2f}-{b['t1']:.2f}" for b in M["beats"]))
out.append("pops: " + ", ".join(f"{p['txt']} {p['t0']:.2f}-{p['t1']:.2f}" for p in M["pops"]))
open(f"qa/{NAME}-qa.txt", "w").write("\n".join(out) + "\n"); print("\n".join(out))
