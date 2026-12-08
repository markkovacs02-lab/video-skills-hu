#!/usr/bin/env python3
"""Cinematic proof/episode builder (v2 style): photoreal stills or Wan clips + camera moves + whip transitions +
word-by-word captions (Whisper timings) + SFX + music. Spec = JSON list of shots.
Usage: python3 build_cinematic.py ep02v2/hook_proof.json"""
import json, os, subprocess, sys
spec = json.load(open(sys.argv[1])); ep = os.path.dirname(sys.argv[1]); work = f"{ep}/work"; os.makedirs(work, exist_ok=True)
W, H, FPS = 1080, 1920, 24
FONT = os.path.expanduser("~/video-assets/fonts/Poppins-ExtraBold.ttf"); FS = 78
words = json.load(open(f"{ep}/audio/words.json"))
def run(c): subprocess.run(c, check=True)
def dur(f): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",f]).decode())
def esc(s): return s.replace("\\","\\\\").replace("'", "’").replace(":", "\\:").replace("%","%%")
segs = []; t_cursor = 0.0; sfx_events = []; cap_events = []
for i, sh in enumerate(spec["shots"]):
    src = f"{ep}/clips/{sh['id']}.mp4" if os.path.exists(f"{ep}/clips/{sh['id']}.mp4") else f"{ep}/panels/{sh['id']}.png"
    wav = f"{ep}/audio/{sh['line']}.wav"; ad = dur(wav)
    seg = round(ad + sh.get("hold", 0.25), 3); nf = int(round(seg * FPS))
    mv = sh.get("move", "push"); z0, z1 = sh.get("zoom", [1.0, 1.10]); ax, ay = sh.get("anchor", [0.5, 0.5])
    X = f"(iw-iw/zoom)*{ax}"; Y = f"(ih-ih/zoom)*{ay}"   # anchor: which part of the still stays in frame (0=top/left, 1=bottom/right)
    if mv == "push":   zp = f"zoompan=z='{z0}+({z1}-{z0})*on/{nf}':x='{X}':y='{Y}':d={nf}:s={W}x{H}:fps={FPS}"
    elif mv == "pull": zp = f"zoompan=z='{z1}-({z1}-{z0})*on/{nf}':x='{X}':y='{Y}':d={nf}:s={W}x{H}:fps={FPS}"
    elif mv == "panr": zp = f"zoompan=z='{z1}':x='(iw-iw/zoom)*on/{nf}':y='{Y}':d={nf}:s={W}x{H}:fps={FPS}"
    elif mv == "tiltup": zp = f"zoompan=z='{z1}':x='{X}':y='(ih-ih/zoom)*(1-on/{nf})':d={nf}:s={W}x{H}:fps={FPS}"
    elif mv == "shake": zp = f"zoompan=z='{z0}+({z1}-{z0})*min(on/6,1)':x='{X}+8*sin(on*3.1)*exp(-on/8)':y='{Y}+8*cos(on*2.7)*exp(-on/8)':d={nf}:s={W}x{H}:fps={FPS}"
    out = f"{work}/s{i:02d}.mp4"
    if src.endswith(".mp4"):
        cm = sh.get("clip_max")  # use only the first N seconds of the clip, then freeze (hides late-clip morphing)
        pre = f"trim=duration={cm},setpts=PTS-STARTPTS," if cm else ""
        vf = f"{pre}scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},setsar=1,fps={FPS},tpad=stop_mode=clone:stop_duration=10,trim=duration={seg},setpts=PTS-STARTPTS"
        if (z0, z1) != (1.0, 1.0):  # camera move on a video clip too (crash zoom / push), per-frame zoompan with d=1
            vf += f",scale={W*2}:{H*2}:flags=lanczos,zoompan=z='{z0}+({z1}-{z0})*pow(min(on/{nf},1),{sh.get('zoom_pow', 1)})':x='{X}':y='{Y}':d=1:s={W}x{H}:fps={FPS}"
        run(["ffmpeg","-v","error","-y","-i",src,"-vf",vf,"-an","-t",str(seg),"-c:v","libx264","-crf","17","-pix_fmt","yuv420p",out])
    else:
        vf = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase:flags=lanczos,crop={W*2}:{H*2},{zp},trim=duration={seg},setpts=PTS-STARTPTS"
        run(["ffmpeg","-v","error","-y","-loop","1","-framerate",str(FPS),"-i",src,"-vf",vf,"-t",str(seg),"-c:v","libx264","-crf","17","-pix_fmt","yuv420p",out])
    # whip-in transition: 5 frames of directional blur on the first frames (except first shot)
    if i > 0 and sh.get("trans") == "whip":
        run(["ffmpeg","-v","error","-y","-i",out,"-vf",",".join(f"gblur=sigma={sg}:steps=1:enable='eq(n,{k})'" for k, sg in enumerate([16, 8, 3])),"-c:v","libx264","-crf","17","-pix_fmt","yuv420p",f"{work}/w{i:02d}.mp4"]); out = f"{work}/w{i:02d}.mp4"
        sfx_events.append(("whoosh", t_cursor - 0.12))
    for s in sh.get("sfx", []): sfx_events.append((s["name"], t_cursor + s.get("at", 0)))
    ws = words[sh["line"]]; script = sh.get("text", "").split()
    if script and len(script) == len(ws): ws = [dict(w, w=script[j]) for j, w in enumerate(ws)]  # script spelling, Whisper timing
    elif script and ws:  # token count differs: spread script words evenly over the spoken span
        t0, t1 = ws[0]["s"], ws[-1]["e"]; n = len(script); step = (t1 - t0) / n
        ws = [{"w": script[j], "s": round(t0 + j * step, 2), "e": round(t0 + (j + 1) * step, 2)} for j in range(n)]
    for j, w in enumerate(ws):  # word-by-word captions on the global timeline, never overlapping the next word
        e = max(w["e"], w["s"] + 0.25) + 0.05
        if j + 1 < len(ws): e = min(e, ws[j + 1]["s"] - 0.01)
        cap_events.append((w["w"], t_cursor + w["s"], t_cursor + max(e, w["s"] + 0.12), sh.get("pop", [])))
    segs.append((out, wav, seg)); t_cursor += seg
lst = f"{work}/list.txt"; open(lst, "w").write("".join(f"file '{os.path.abspath(o)}'\n" for o, _, _ in segs))
run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",f"{work}/video.mp4"])
# captions: animated word-by-word, rendered with PIL as a transparent PNG sequence (ffmpeg drawtext with
# per-frame fontsize expressions segfaults on long chains). Pop-in overshoot, keyword color + shake, pill background.
from PIL import Image, ImageDraw, ImageFont
CAP_Y = spec.get("cap_y", 0.70); KEY_COLOR = spec.get("key_color", "#FFD23F"); FS_BASE = spec.get("fontsize", FS)
capdir = f"{work}/cap"; os.makedirs(capdir, exist_ok=True)
for f in os.listdir(capdir): os.remove(os.path.join(capdir, f))
nframes = int(round(t_cursor * FPS)); fonts = {}
def font(sz):
    sz = int(sz)
    if sz not in fonts: fonts[sz] = ImageFont.truetype(FONT, sz)
    return fonts[sz]
import math
for fi in range(nframes):
    t = fi / FPS; im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); dr = ImageDraw.Draw(im)
    for (w, s, e, pop) in cap_events:
        if not (s <= t < e): continue
        key = w.strip('.,?!"').lower() in [p.strip('.,?!"').lower() for p in pop]
        base = FS_BASE + (18 if key else 0); age = t - s
        scale = 1 + 0.35 * math.exp(-age * 14); fnt = font(base * scale)
        text = w.upper(); bb = dr.textbbox((0, 0), text, font=fnt); tw, th = bb[2] - bb[0], bb[3] - bb[1]
        x = (W - tw) / 2; y = H * CAP_Y - th / 2
        if key and age < 0.25: x += 6 * math.sin(age * 90); y += 4 * math.cos(age * 70)
        pad = 22; dr.rounded_rectangle([x - pad, y - pad, x + tw + pad, y + th + pad], radius=18, fill=(0, 0, 0, 115))
        col = KEY_COLOR if key else "white"
        dr.text((x - bb[0], y - bb[1]), text, font=fnt, fill=col, stroke_width=6, stroke_fill="black")
    im.save(f"{capdir}/c{fi:05d}.png")
run(["ffmpeg","-v","error","-y","-i",f"{work}/video.mp4","-framerate",str(FPS),"-i",f"{capdir}/c%05d.png","-filter_complex","[0:v][1:v]overlay=0:0:format=auto[v]","-map","[v]","-c:v","libx264","-crf","17","-pix_fmt","yuv420p",f"{work}/video_cap.mp4"])
# audio: narration concat (with per-shot placement), sfx, music
total = t_cursor; inputs = []; fc = []; t0 = 0.0; k = 1
for o, wav, seg in segs:
    inputs += ["-i", wav]; fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int(t0*1000)}|{int(t0*1000)},apad=whole_dur={total:.3f}[n{k}]"); k += 1; t0 += seg
for name, at in sfx_events:
    f = f"{ep}/sfx/{name}.wav"; at = max(0, at)
    inputs += ["-i", f]; vol = spec.get("sfx_db", {}).get(name, -14); fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={vol}dB,adelay={int(at*1000)}|{int(at*1000)},apad=whole_dur={total:.3f}[n{k}]"); k += 1
if spec.get("music"):
    inputs += ["-stream_loop","-1","-i",spec["music"]]; fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={spec.get('music_db',-22)}dB,atrim=duration={total:.3f},afade=t=out:st={total-1.2:.2f}:d=1.2[n{k}]"); k += 1
if spec.get("bed"):
    inputs += ["-stream_loop","-1","-i",spec["bed"]]; fc.append(f"[{k}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={spec.get('bed_db',-30)}dB,atrim=duration={total:.3f}[n{k}]"); k += 1
fc.append("".join(f"[n{j}]" for j in range(1, k)) + f"amix=inputs={k-1}:normalize=0:duration=longest,loudnorm=I=-15:TP=-1.5:LRA=9[a]")
final = f"{ep}/{spec['name']}.mp4"
run(["ffmpeg","-v","error","-y","-i",f"{work}/video_cap.mp4"] + inputs + ["-filter_complex",";".join(fc),"-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart","-t",f"{total:.3f}",final])
print("FINAL", final, f"{dur(final):.2f}s")
