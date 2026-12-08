#!/usr/bin/env python3
"""Animatic / 2.5D build: panels (PNG) + per-line narration (WAV) -> 1080x1920 24 fps mp4.
Each line = one panel. Two framings per panel (viral rule: visual change every ~2 s):
first half slow push-in on the wide frame, second half a tighter crop that keeps moving.
Optional: ep/clips/<id>.mp4 (Wan clip) replaces the panel motion for that line.
Usage: python3 build_animatic.py ep02 [music.mp3]"""
import json, os, subprocess, sys, glob, re
ep = sys.argv[1]; music = sys.argv[2] if len(sys.argv) > 2 else None
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"; FS = 62
W, H, FPS = 1080, 1920, 24
LEAD, PAD, LAST_HOLD = 0.15, 0.35, 1.2
spec = json.load(open(f"{ep}/panels.json"))
lines = None
for f in sorted(glob.glob(f"{ep[-2:]}-*.md")):
    sec = open(f).read().split("## Narration")[1].split("## Facts")[0]
    lines = [re.sub(r"^\d+\. ", "", l).strip() for l in sec.splitlines() if re.match(r"^\d+\. ", l)]
assert lines, "narration lines not found"
def run(c): subprocess.run(c, check=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]).decode())
os.makedirs(f"{ep}/work", exist_ok=True); segs = []
for i, p in enumerate(spec["panels"]):
    n = i + 1; wav = f"{ep}/audio/ep{ep[-2:]}_l{n:02d}.wav"; png = f"{ep}/panels/{p['id']}.png"
    ad = dur(wav); seg = LEAD + ad + PAD + (LAST_HOLD if n == len(spec["panels"]) else 0)
    nf = int(round(seg * FPS)); half = nf // 2
    txt = f"{ep}/work/l{n:02d}.txt"; open(txt, "w").write(lines[i])
    cap = (f"drawtext=expansion=none:fontfile={FONT}:textfile={txt}:fontsize={FS}:fontcolor=white:borderw=6:bordercolor=black:"
           f"x=(w-text_w)/2:y=h*0.72:enable='between(t,{LEAD:.2f},{LEAD+ad+0.3:.2f})'")
    clip = f"{ep}/clips/{p['id']}.mp4"; out = f"{ep}/work/s{n:02d}.mp4"
    if os.path.exists(clip):
        vf = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},tpad=stop_mode=clone:stop_duration=10,trim=duration={seg:.3f},setpts=PTS-STARTPTS,{cap}"
        run(["ffmpeg","-v","error","-y","-i",clip,"-i",wav,"-filter_complex",f"[0:v]{vf}[v];[1:a]adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad=whole_dur={seg:.3f}[a]",
             "-map","[v]","-map","[a]","-r",str(FPS),"-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","pcm_s16le","-t",f"{seg:.3f}",out])
    else:
        # framing 1: wide, slow push 1.00->1.08 ; framing 2: tight (1.35->1.45) on upper-centre (faces) -> hard cut at half
        z = (f"zoompan=z='if(lt(on,{half}),1+0.08*on/{half},1.35+0.10*(on-{half})/{max(1,nf-half)})':"
             f"x='iw/2-(iw/zoom/2)':y='if(lt(on,{half}),ih/2-(ih/zoom/2),ih*0.42-(ih/zoom/2))':d={nf}:s={W}x{H}:fps={FPS}")
        vf = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase,crop={W*2}:{H*2},{z},{cap}"
        run(["ffmpeg","-v","error","-y","-loop","1","-framerate",str(FPS),"-i",png,"-i",wav,"-filter_complex",f"[0:v]{vf}[v];[1:a]adelay={int(LEAD*1000)}|{int(LEAD*1000)},apad=whole_dur={seg:.3f}[a]",
             "-map","[v]","-map","[a]","-t",f"{seg:.3f}","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-c:a","pcm_s16le",out])
    segs.append(out); print(f"seg {n:02d} {seg:.2f}s {'CLIP' if os.path.exists(clip) else '2.5D'}", flush=True)
lst = f"{ep}/work/list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(s)}'\n" for s in segs))
joined = f"{ep}/work/joined.mp4"; run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",joined])
final = f"{ep}/ep{ep[-2:]}_animatic.mp4"
if music:
    run(["ffmpeg","-v","error","-y","-i",joined,"-stream_loop","-1","-i",music,"-filter_complex",
         "[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[v];[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=-22dB[m];[v][m]amix=inputs=2:duration=first:dropout_transition=2[a]",
         "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart","-shortest",final])
else:
    run(["ffmpeg","-v","error","-y","-i",joined,"-af","loudnorm=I=-16:TP=-1.5:LRA=11","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart",final])
print("FINAL", final, f"{dur(final):.1f}s")
