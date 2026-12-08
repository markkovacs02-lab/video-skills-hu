#!/usr/bin/env python3
"""Build a cartoon ad from an ad spec (JSON) -> frames -> mp4 with narration + SFX.
Usage: build.py ads/<name>/spec.json [--skip-render]
Spec:
{
 "name": "vk_tabla", "scene": "scene.html", "fps": 30, "duration": 24.0,
 "narration": [{"file": "audio/l01.mp3", "start": 0.6, "text": "...", "gain_db": 0}, ...],
 "captions": [{"t0": 0.6, "t1": 6.2, "html": "Én vagyok a <b>biztosítéktáblád</b>"}],   # optional, scene may hardcode
 "sfx": [{"file": "../../video-ajanlat-termek/sfx/mixkit_2908.mp3", "t": 0.0, "db": -8, "max": 1.2}],
 "ambience": {"file": "...", "db": -26},   # optional
 "loudnorm": "-16", "crf": 18
}
The narration mouth track is computed per line and placed at its start time into one
per-frame array (timeline.json) that the scene reads via window.TIMELINE.
"""
import sys, os, json, subprocess, shutil
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); from amplitude import envelope
def sh(cmd, **k): print("$", " ".join(str(c) for c in cmd)); subprocess.run(cmd, check=True, **k)
def dur(path): return float(subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path],capture_output=True,text=True).stdout.strip())
def main():
    spec_path = sys.argv[1]; skip = "--skip-render" in sys.argv; tl_only = "--timeline-only" in sys.argv
    spec = json.load(open(spec_path)); d = os.path.dirname(os.path.abspath(spec_path))
    fps = spec.get("fps", 30); D = spec["duration"]; n = int(round(D * fps))
    # 1) mouth track
    mouth = [0.0] * n; lines = []
    for L in spec["narration"]:
        p = os.path.join(d, L["file"]); m, ldur = envelope(p, fps); s = int(round(L["start"] * fps))
        for i, v in enumerate(m):
            if 0 <= s + i < n: mouth[s + i] = max(mouth[s + i], float(v))
        lines.append({**L, "dur": ldur, "end": L["start"] + ldur}); print(f"line {L['file']} {ldur:.2f}s @ {L['start']:.2f} -> {L['start']+ldur:.2f}")
    tl = {"fps": fps, "duration": D, "mouth": [round(v, 3) for v in mouth], "lines": lines, "captions": spec.get("captions", []), "sfx": spec.get("sfx", [])}
    tl_path = os.path.join(d, "timeline.json"); json.dump(tl, open(tl_path, "w"), ensure_ascii=False)
    # scene loads timeline.js (window.TIMELINE = ...) so file:// works without fetch
    open(os.path.join(d, "timeline.js"), "w").write("window.TIMELINE=" + json.dumps(tl, ensure_ascii=False) + ";")
    if tl_only: print("timeline written"); return
    # 2) render (parallel workers, each renders an interleaved-free contiguous chunk)
    frames = os.path.join(d, "frames")
    if not skip:
        shutil.rmtree(frames, ignore_errors=True); os.makedirs(frames)
        workers = int(os.environ.get("WORKERS", "6")); chunk = (n + workers - 1) // workers; procs = []
        for w in range(workers):
            a, b = w * chunk, min(n, (w + 1) * chunk)
            if a >= b: continue
            procs.append(subprocess.Popen(["node", os.path.join(HERE, "render.cjs"), os.path.join(d, spec["scene"]), frames, str(D), str(fps), "0", str(a), str(b)]))
        if any(p.wait() for p in procs): sys.exit("render failed")
    # 3) video from frames
    silent = os.path.join(d, "video_silent.mp4")
    if skip and os.path.exists(silent): print("reusing", silent)
    else: sh(["ffmpeg","-y","-loglevel","error","-framerate",str(fps),"-i",os.path.join(frames,"f%05d.png"),"-c:v","libx264","-preset","medium","-crf",str(spec.get("crf",18)),"-pix_fmt","yuv420p","-r",str(fps),silent])
    # 4) audio mix: narration lines + sfx + ambience -> loudnorm
    inputs = []; filters = []; mixes = []
    def add(path, start, db=0.0, maxlen=None):
        idx = len(inputs) // 2 + 1; inputs.extend(["-i", path])
        f = f"[{idx}:a]aresample=48000,aformat=channel_layouts=stereo"
        if maxlen: f += f",atrim=0:{maxlen},afade=t=out:st={max(0,maxlen-0.15)}:d=0.15"
        f += f",volume={db}dB,adelay={int(start*1000)}|{int(start*1000)}[a{idx}]"; filters.append(f); mixes.append(f"[a{idx}]")
    for L in lines: add(os.path.join(d, L["file"]), L["start"], L.get("gain_db", 0))
    for S in spec.get("sfx", []): add(os.path.join(d, S["file"]), S["t"], S.get("db", -10), S.get("max", 1.2))
    amb = spec.get("ambience")
    if amb: add(os.path.join(d, amb["file"]), 0, amb.get("db", -26), D)
    filters.append("".join(mixes) + f"amix=inputs={len(mixes)}:normalize=0:dropout_transition=0,apad,atrim=0:{D},loudnorm=I={spec.get('loudnorm','-16')}:TP=-1.5:LRA=11,aresample=48000,alimiter=limit=0.74:level=false:attack=3:release=60[aout]")
    out = os.path.join(d, "out", spec["name"] + ".mp4"); os.makedirs(os.path.dirname(out), exist_ok=True)
    sh(["ffmpeg","-y","-loglevel","error","-i",silent,*inputs,"-filter_complex",";".join(filters),"-map","0:v","-map","[aout]","-c:v","copy","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart","-shortest",out])
    # 4b) true-peak guard: AAC can overshoot a limiter on sharp transients -> re-encode audio a bit lower
    tp = subprocess.run(["ffmpeg","-i",out,"-af","ebur128=peak=true","-f","null","-"],capture_output=True,text=True).stderr
    pk = [float(x) for x in __import__("re").findall(r"Peak:\s+(-?[\d.]+) dBFS", tp)]
    if pk and pk[-1] > -1.0:
        g = -(pk[-1] + 1.3); tmp = out.replace(".mp4", "_tp.mp4")
        sh(["ffmpeg","-y","-loglevel","error","-i",out,"-c:v","copy","-af",f"volume={g:.2f}dB","-c:a","aac","-b:a","192k","-ar","48000","-movflags","+faststart",tmp]); os.replace(tmp, out)
        print(f"true-peak {pk[-1]:+.1f} dBFS -> lowered audio {g:.1f} dB")
    # 5) QA
    v = subprocess.run(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=width,height,r_frame_rate","-of","csv=p=0",out],capture_output=True,text=True).stdout.strip()
    ln = subprocess.run(["ffmpeg","-i",out,"-af","loudnorm=print_format=json","-f","null","-"],capture_output=True,text=True).stderr
    il = [l for l in ln.splitlines() if '"input_i"' in l]
    print(f"OUT {out}\n  video {v} dur {dur(out):.2f}s  loudness {il[0].strip() if il else '?'}")
if __name__ == "__main__": main()
