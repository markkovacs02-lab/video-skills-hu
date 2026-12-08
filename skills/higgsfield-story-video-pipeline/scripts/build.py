#!/usr/bin/env python3
"""Assemble story-01 (Odorono) short: 14 Kling clips + 14 seed_audio narration lines
-> 1080x1920 H.264 MP4 with burned captions. Deterministic, logs every step."""
import json, os, subprocess, sys, textwrap, shutil

ROOT = os.path.dirname(os.path.abspath(__file__))
FONT = "/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
LINES = {
 1: "1919. Nobody was afraid of their own sweat.",
 2: "A little sweat was just... life.",
 3: "Then a small deodorant company had a problem.",
 4: "Nobody thought they needed the product.",
 5: "So they hired an ad man.",
 6: "And he did not sell a product. He sold a fear.",
 7: "So they gave a smell a name.",
 8: "B.O. Body Odor.",
 9: "Even your best friend won't tell you.",
 10: "Readers were furious. Two hundred cancelled their magazine.",
 11: "But the fear had already been planted.",
 12: "Within a year, sales rose 112 percent.",
 13: "A hundred years later, we still check.",
 14: "Someone plants the feeling. Someone profits.",
}
PAD_AFTER = 0.45      # seconds of picture after the voice line ends
LEAD_IN = 0.15        # voice starts this long after the cut
MIN_SEG, MAX_SEG = 2.0, 6.5   # clips are 5.04s; anything longer is a mild slow-motion stretch
MUSIC = sys.argv[1] if len(sys.argv) > 1 else None
MUSIC_DB = -22

def run(cmd):
    print("+", " ".join(cmd), flush=True)
    subprocess.run(cmd, check=True)

def dur(path):
    out = subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",path])
    return float(out.decode().strip())

work = os.path.join(ROOT, "work"); shutil.rmtree(work, ignore_errors=True); os.makedirs(work)
plan = []
for i in range(1, 15):
    clip = os.path.join(ROOT, "clips", f"c{i:02d}.mp4")
    wav = os.path.join(ROOT, "audio", f"l{i:02d}.wav")
    for p in (clip, wav):
        if not os.path.exists(p): sys.exit(f"missing {p}")
    vd, ad = dur(clip), dur(wav)
    seg = min(MAX_SEG, max(MIN_SEG, LEAD_IN + ad + PAD_AFTER))
    if i == 14: seg = LEAD_IN + ad + 1.3   # hold on the final wink for the fade-out
    stretch = 1.0
    if seg > vd:                            # clip shorter than needed -> slow it slightly (video only)
        stretch = seg / vd
    plan.append(dict(i=i, clip=clip, wav=wav, clip_dur=vd, voice_dur=ad, seg=round(seg,3), stretch=round(stretch,4)))

json.dump(plan, open(os.path.join(work,"plan.json"),"w"), indent=1)
total = sum(p["seg"] for p in plan)
print(f"planned total = {total:.2f}s over {len(plan)} segments")

seg_files = []
for p in plan:
    i = p["i"]; seg = p["seg"]
    lines = textwrap.wrap(LINES[i], 24)
    FS, LH = 66, 82                      # font size, line height (px at 1080x1920)
    draws = []
    for k, ln in enumerate(lines):
        txt = os.path.join(work, f"cap{i:02d}_{k}.txt")
        with open(txt, "w") as f: f.write(ln)   # one line per file: no newline glyphs in drawtext
        y = f"h*0.72-{len(lines)*LH/2:.0f}+{k*LH}"
        draws.append(f"drawtext=fontfile={FONT}:textfile={txt}:fontsize={FS}:fontcolor=white:borderw=6:bordercolor=black:"
                     f"shadowcolor=black@0.6:shadowx=3:shadowy=3:x=(w-text_w)/2:y={y}")
    vf = [f"setpts={p['stretch']}*PTS" if p["stretch"] != 1.0 else None,
          "scale=1080:1920:flags=lanczos", "setsar=1", "fps=24", *draws,
          "fade=t=in:st=0:d=0.3" if i == 1 else None,
          f"fade=t=out:st={seg-0.9:.2f}:d=0.9" if i == 14 else None,
          f"trim=duration={seg}"]
    vf = ",".join(v for v in vf if v)
    af = f"adelay={int(LEAD_IN*1000)}|{int(LEAD_IN*1000)},apad,atrim=duration={seg},aformat=sample_rates=48000:channel_layouts=stereo"
    out = os.path.join(work, f"seg{i:02d}.mp4")
    run(["ffmpeg","-v","error","-y","-i",p["clip"],"-i",p["wav"],
         "-filter_complex", f"[0:v]{vf}[v];[1:a]{af}[a]", "-map","[v]","-map","[a]",
         "-c:v","libx264","-preset","medium","-crf","16","-pix_fmt","yuv420p",
         "-c:a","pcm_s16le","-t",str(seg), out])
    seg_files.append(out)

lst = os.path.join(work, "concat.txt")
with open(lst,"w") as f:
    for s in seg_files: f.write(f"file '{s}'\n")
joined = os.path.join(work, "joined.mkv")
run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",joined])

final = os.path.join(ROOT, "story01_odorono_final.mp4")
if MUSIC:
    fc = (f"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice];"
          f"[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={MUSIC_DB}dB,afade=t=in:st=0:d=1,afade=t=out:st={total-2.5:.2f}:d=2.5,atrim=duration={total:.3f}[music];"
          f"[voice][music]amix=inputs=2:duration=first:normalize=0[a]")
    run(["ffmpeg","-v","error","-y","-i",joined,"-stream_loop","-1","-i",MUSIC,"-filter_complex",fc,
         "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart","-shortest",final])
else:
    run(["ffmpeg","-v","error","-y","-i",joined,"-af","loudnorm=I=-16:TP=-1.5:LRA=11",
         "-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart",final])
print("FINAL:", final, f"{dur(final):.2f}s")
