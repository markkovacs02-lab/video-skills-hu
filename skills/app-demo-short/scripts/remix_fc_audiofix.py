"""Audio-only SFX fix for finished shortlib/build_short videos (2026-11-03, nexus 3797).
Re-runs the saved work/audio.fc graph: each SFX input is identified by matched filtering at its adelay in work/mix.wav,
the graph is rebuilt with the original files (validation vs. the published mp4), then with
mixkit_2531 (19.6 s typing take used as "click") -> tick.wav and mixkit_2350 (tonal "whoosh2") -> mixkit_1491 whoosh.
Video stream is copied from the published mp4. Usage: remix_fc_audiofix.py <work_dir> <published.mp4> <out.mp4>"""
import glob, os, re, subprocess, sys, numpy as np
WK, PUB, OUT = sys.argv[1:4]
SR = 48000; APP = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MK = os.path.expanduser("~/video-assets/sfx")
CAND = sorted(glob.glob(f"{MK}/*.mp3") + glob.glob(f"{APP}/sfx/*.wav"))
FIX = {f"{MK}/mixkit_2531.mp3": f"{APP}/sfx/tick.wav", f"{MK}/mixkit_2350.mp3": f"{MK}/mixkit_1491.mp3"}
MUSIC = f"{APP}/music/mixkit-738.mp3"
def rd(f, extra=()):
    b = subprocess.run(["ffmpeg", "-v", "error", "-i", f, *extra, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(b, np.float32).astype(np.float64)
fc = open(f"{WK}/audio.fc").read()
sfx = [(int(i), int(v), int(d)) for i, v, d in re.findall(r"\[(\d+):a\]aformat=[^;]*?atrim=duration=1\.2[^;]*?volume=(-?\d+)dB,adelay=(\d+)\|", fc)]
# SFXDB at build time (shortlib + build_motion/build_faceless extras): the per-input volume narrows the file down
S = f"{APP}/sfx"
VOL = {-19: [f"{MK}/mixkit_1491.mp3"], -21: [f"{MK}/mixkit_2350.mp3", f"{S}/ringtone.wav"], -17: [f"{MK}/mixkit_1485.mp3"],
       -20: [f"{MK}/mixkit_2531.mp3", f"{S}/ding.wav"], -16: [f"{MK}/mixkit_2908.mp3"], -18: [f"{S}/tick.wav"], -15: [f"{S}/hit.wav"],
       -14: [f"{S}/scribble.wav"], -26: [f"{S}/ring425.wav"], -24: [f"{S}/buzz.wav", f"{S}/glitch.wav"], -22: [f"{S}/rewind.wav"]}
has_music = "[2:a]" in fc and "[mu0]" in fc
mix = rd(f"{WK}/mix.wav")
tpl = {}
for c in CAND:
    t = rd(c)[: int(1.2 * SR)]
    if len(t) < 100: continue
    f = np.ones(len(t)); n3 = int(0.3 * SR)
    if len(t) > int(0.9 * SR): f[int(0.9 * SR):] = np.linspace(1, 0, len(t) - int(0.9 * SR))
    tpl[c] = t * f
files = {}
for idx, v, d in sfx:
    p = int(d / 1000 * SR); best = None
    for c, t in ((c, tpl[c]) for c in VOL[v]):
        lo, hi = max(0, p - 240), p + 240
        seg = mix[lo: hi + len(t)]
        if len(seg) < len(t): continue
        cc = np.correlate(seg, t, "valid"); e = np.sqrt(np.convolve(seg ** 2, np.ones(len(t)), "valid")) + 1e-12
        ncc = (cc / (np.linalg.norm(t) * e)).max()
        if not best or ncc > best[0]: best = (ncc, c)
    if best is None: best = (0.0, VOL[v][0])
    files[idx] = best[1]; print(f"  sfx in{idx:<3} @{d/1000:6.2f}s -> {os.path.basename(best[1]):16s} ncc {best[0]:.2f}")
def build(mapping, out):
    n = max([i for i, _, _ in sfx] + [2]); ain = ["-f", "lavfi", "-i", "anullsrc=r=48000:cl=stereo", "-i", f"{WK}/voice.wav"]
    for k in range(2, n + 1):
        ain += (["-stream_loop", "-1", "-i", MUSIC] if (k == 2 and has_music) else ["-i", mapping(files[k])])
    fcs = f"{WK}/audio_fix.fc"; open(fcs, "w").write(fc)
    T = re.search(r"whole_dur=([\d.]+)", fc).group(1)
    subprocess.run(["ffmpeg", "-v", "error", "-y", *ain, "-filter_complex_script", fcs, "-map", "[a]", "-t", T, "-c:a", "pcm_s16le", out], check=True)
build(lambda f: f, f"{WK}/mix_rebuilt_orig.wav")
a, b = rd(PUB), rd(f"{WK}/mix_rebuilt_orig.wav"); n = min(len(a), len(b)); a, b = a[:n], b[:n]
r = np.corrcoef(a, b)[0, 1]; print(f"  validation: rebuilt original vs published corr {r:.4f}")
if r < 0.995: sys.exit("  ABORT: reconstruction does not match the published audio")
bad = [k for k, f in files.items() if f in FIX]
print(f"  faulty SFX instances: {len(bad)} ({', '.join(sorted(set(os.path.basename(files[k]) for k in bad)))})")
build(lambda f: FIX.get(f, f), f"{WK}/mix_v2.wav")
subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", PUB, "-i", f"{WK}/mix_v2.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-movflags", "+faststart", "-shortest", OUT], check=True)
print("  OK", OUT)
