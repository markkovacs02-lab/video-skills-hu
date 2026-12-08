#!/usr/bin/env python3
"""Story-01 v3 assembly: 12 shots (A = Fox to camera by a TV, B = cutaways), TV-zoom gateway A->B,
per-line captions, narration per line, music bed. Output 1080x1920 H.264."""
import json, os, subprocess, sys, textwrap, shutil
ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
M = json.load(open(os.path.join(ROOT, "manifest.json")))
LINES = {
 1: "1919. Nobody was afraid of their own sweat. Then... they met me.",
 2: "A little sweat was just... life.",
 3: "A tiny deodorant company had a problem. Nobody wanted the stuff.",
 4: "So they hired me. And I didn't sell them a product. I sold them a fear.",
 5: "I gave a smell a name. B.O.",
 6: "Body Odor. Two little letters in every magazine in America.",
 7: "Even your best friend won't tell you.",
 8: "Readers were furious. Two hundred cancelled their subscription.",
 9: "I didn't care. The fear was already planted.",
 10: "Within a year, sales went up 112 percent.",
 11: "A hundred years later? You still check.",
 12: "Someone plants the feeling. Someone profits. You're welcome.",
}
# TV screen centre + height in 1080x1920 output coords for the gateway A-shots (measured from the images)
TV = M.get("tv_screen", {})   # {"1": [cx, cy, h], ...}
ZOOM_T = 0.6
PAD_AFTER, LEAD_IN, MIN_SEG, MAX_SEG = 0.40, 0.15, 2.0, 9.5
MAX_STRETCH = 1.3   # beyond this, hold the last frame instead of slowing further
MUSIC = sys.argv[1] if len(sys.argv) > 1 else None
MUSIC_DB = -23
def run(c): print("+", " ".join(c), flush=True); subprocess.run(c, check=True)
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode().strip())
def afile(i):
    for ext in ("wav","mp3"):
        p = os.path.join(ROOT,"audio",f"l{i:02d}.{ext}")
        if os.path.exists(p): return p
    sys.exit(f"missing audio {i}")
work = os.path.join(ROOT,"work"); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
plan = []
for i in range(1, 13):
    clip = os.path.join(ROOT,"clips",f"c{i:02d}.mp4"); wav = afile(i)
    if not os.path.exists(clip): sys.exit(f"missing {clip}")
    vd, ad = dur(clip), dur(wav)
    gateway = str(i) in TV
    seg = LEAD_IN + ad + PAD_AFTER + (ZOOM_T if gateway else 0.0)
    if i == 12: seg = LEAD_IN + ad + 1.15
    seg = min(MAX_SEG, max(MIN_SEG, seg))
    stretch = min(seg / vd, MAX_STRETCH) if seg > vd else 1.0
    hold = max(0.0, seg - vd * stretch)
    plan.append(dict(i=i, clip=clip, wav=wav, clip_dur=vd, voice_dur=ad, seg=round(seg,3), stretch=round(stretch,4), hold=round(hold,3), gateway=gateway))
json.dump(plan, open(os.path.join(work,"plan.json"),"w"), indent=1)
total = sum(p["seg"] for p in plan); print(f"planned total = {total:.2f}s")
segs = []
for p in plan:
    i, seg = p["i"], p["seg"]
    lines = textwrap.wrap(LINES[i], 24); FS, LH = 64, 80
    draws = []
    for k, ln in enumerate(lines):
        txt = os.path.join(work, f"cap{i:02d}_{k}.txt"); open(txt,"w").write(ln)
        draws.append(f"drawtext=expansion=none:fontfile={FONT}:textfile={txt}:fontsize={FS}:fontcolor=white:borderw=6:bordercolor=black:"
                     f"shadowcolor=black@0.6:shadowx=3:shadowy=3:x=(w-text_w)/2:y=h*0.74-{len(lines)*LH/2:.0f}+{k*LH}")
    vf = [f"setpts={p['stretch']}*PTS" if p["stretch"] != 1.0 else None,
          "scale=1080:1920:flags=lanczos", "setsar=1", "fps=24",
          f"tpad=stop_mode=clone:stop_duration={p['hold']+0.2:.2f}" if p["hold"] > 0 else None]
    if p["gateway"]:
        cx, cy, th = TV[str(i)]; zf = 1920.0 / th
        f0 = (seg - ZOOM_T) * 24; nf = ZOOM_T * 24
        P = f"min(max((in-{f0:.1f})/{nf:.1f},0),1)"
        vf.append(f"zoompan=z='1+({zf:.3f}-1)*pow({P},2)':x='(540+({cx}-540)*{P})-(iw/zoom)/2':y='(960+({cy}-960)*{P})-(ih/zoom)/2':d=1:s=1080x1920:fps=24")
    vf += draws
    if i == 1: vf.append("fade=t=in:st=0:d=0.3")
    if i == 12: vf.append(f"fade=t=out:st={seg-0.9:.2f}:d=0.9")
    vf.append(f"trim=duration={seg}")
    vf = ",".join(v for v in vf if v)
    af = f"adelay={int(LEAD_IN*1000)}|{int(LEAD_IN*1000)},apad,atrim=duration={seg},aformat=sample_rates=48000:channel_layouts=stereo"
    out = os.path.join(work, f"seg{i:02d}.mp4")
    run(["ffmpeg","-v","error","-y","-i",p["clip"],"-i",p["wav"],"-filter_complex",f"[0:v]{vf}[v];[1:a]{af}[a]",
         "-map","[v]","-map","[a]","-c:v","libx264","-preset","medium","-crf","16","-pix_fmt","yuv420p","-c:a","pcm_s16le","-t",str(seg),out])
    segs.append(out)
lst = os.path.join(work,"concat.txt"); open(lst,"w").write("".join(f"file '{s}'\n" for s in segs))
joined = os.path.join(work,"joined.mkv"); run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",joined])
final = os.path.join(ROOT,"story01_v3_final.mp4")
if MUSIC:
    fc = (f"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={MUSIC_DB}dB,"
          f"afade=t=in:st=0:d=1,afade=t=out:st={total-2.5:.2f}:d=2.5,atrim=duration={total:.3f}[music];[voice][music]amix=inputs=2:duration=first:normalize=0[a]")
    run(["ffmpeg","-v","error","-y","-i",joined,"-stream_loop","-1","-i",MUSIC,"-filter_complex",fc,"-map","0:v","-map","[a]",
         "-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart","-shortest",final])
else:
    run(["ffmpeg","-v","error","-y","-i",joined,"-af","loudnorm=I=-16:TP=-1.5:LRA=11","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart",final])
print("FINAL:", final, f"{dur(final):.2f}s")
