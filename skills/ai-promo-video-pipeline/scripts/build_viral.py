#!/usr/bin/env python3
"""Viral-style assembler: fast cuts, punch-zooms, jitter, flash, word-by-word kinetic captions (Whisper timing),
badges, SFX on cuts, pulsing CTA. No music unless spec["music"] is set. Usage: build_viral.py spec.json
spec = {"out":..., "logo": path|null, "fps":24, "music": null|{"file":..,"db":-28},
        "caption_style": {"size":72,"key_size":96,"key_color":"#FFD400","color":"white"},
        "shots":[{"src":clip,"in":0.0,"dur":1.2,"crop":[cx,cy,scale] or null,"zoom":"punch|push|none","jitter":0|px,"flash":false,
                  "narration":{"file":mp3,"text":"...","keys":["SZÓ"]} | null,
                  "captions":[{"text":"KIVERTE A","t":0.0,"key":true}]  (optional static/timed captions),
                  "badges":[{"text":"5 ÉV GARANCIA","t":0.3}], "sfx":[{"file":..,"t":0.0,"db":-14}]}, ...],
        "cta":{"lines":[...],"bg":"#0B1F3A","accent":"#FFD400","dur":3.5,"sfx":[...]}}
Word timing: if narration given and faster-whisper venv exists, words are aligned by count to the given text."""
import json, os, sys, subprocess, shutil, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ovl import pill_text, stack, logo_pill, cta_card, F_XB, F_B, F_SB, YEL, WHITE, BLACK
FONT="/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"
VENV=os.path.expanduser("~/.local/share/nexus-voice/venv/bin/python")
spec=json.load(open(sys.argv[1])); R=os.path.dirname(os.path.abspath(sys.argv[1])); FPS=spec.get("fps",24)
CS=spec.get("caption_style",{}); SZ=CS.get("size",72); KSZ=CS.get("key_size",96); KCOL=CS.get("key_color","#FFD400"); COL=CS.get("color","white")
def P(p): return p if os.path.isabs(p) else os.path.join(R,p)
def run(c): subprocess.run(c,check=True)
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",p]).decode())
def esc(s): return s.replace("\\","\\\\").replace(":","\\:").replace("'","\\\\'").replace("%","\\%")
W=os.path.join(R,"work_"+os.path.splitext(os.path.basename(spec["out"]))[0]); shutil.rmtree(W,ignore_errors=True); os.makedirs(W)
logo=None
if spec.get("logo"): logo=os.path.join(W,"logo.png"); logo_pill(P(spec["logo"]),width=300).save(logo)

def word_times(mp3, text):
    """Return [(word, start, end)] aligned to the given text (by word count) using local faster-whisper on CPU."""
    words=text.split(); n=len(words)
    try:
        code=f'''
from faster_whisper import WhisperModel
m=WhisperModel("small",device="cpu",compute_type="int8")
segs,_=m.transcribe({mp3!r},language="hu",word_timestamps=True,beam_size=5)
import json; print(json.dumps([[w.start,w.end] for s in segs for w in s.words]))'''
        out=subprocess.check_output([VENV,"-c",code],stderr=subprocess.DEVNULL).decode().strip().splitlines()[-1]
        ts=json.loads(out)
    except Exception as e:
        ts=[]
    if len(ts)!=n:
        d=dur(mp3); ts=[[d*i/n, d*(i+1)/n] for i in range(n)]   # fallback: even split
    return [(words[i], ts[i][0], ts[i][1]) for i in range(n)]

def drawtext(text, size, color, x, y, enable=None, box=False, extra=""):
    t=os.path.join(W,f"t{abs(hash((text,size,color,x,y,enable)))%10**9}.txt"); open(t,"w").write(text)
    s=f"drawtext=expansion=none:fontfile={FONT}:textfile={t}:fontsize={size}:fontcolor={color}:borderw=7:bordercolor=black:shadowcolor=black@0.5:shadowx=3:shadowy=3:x={x}:y={y}"
    if box: s+=":box=1:boxcolor=black@0.55:boxborderw=18"
    if enable: s+=f":enable='{enable}'"
    return s+extra

segs=[]; sfx_events=[]; tcur=0.0
for k,sh in enumerate(spec["shots"]):
    src=P(sh["src"]); d=sh["dur"]; t0=sh.get("in",0.0)
    if sh.get("narration"):
        need=sh["narration"].get("lead",0.1)+dur(P(sh["narration"]["file"]))+0.3
        if need>d: print(f"shot {k}: extended {d:.2f}s -> {need:.2f}s to fit narration"); d=round(need,2)
        srcd=dur(src)
        if t0+d>srcd: t0=max(0.0, srcd-d); print(f"shot {k}: in moved to {t0:.2f}s (clip {srcd:.2f}s)")
    vf=[f"trim=start={t0}:duration={d}","setpts=PTS-STARTPTS","scale=1080:1920:flags=lanczos","setsar=1",f"fps={FPS}"]
    # crop/zoom via zoompan on the 1080x1920 frame
    cx,cy,sc=(sh.get("crop") or [540,960,1.0])
    z=sh.get("zoom","none"); nf=int(d*FPS)
    if z=="punch":   zexpr=f"'{sc}*(1+0.14*(1-min(on/4,1)))'"        # start 14% tighter, snap out over 4 frames
    elif z=="push":  zexpr=f"'{sc}*(1+0.10*on/{max(nf,1)})'"          # slow push 10% over the shot
    elif z=="pull":  zexpr=f"'{sc}*(1.10-0.10*on/{max(nf,1)})'"
    else:            zexpr=f"'{sc}'"
    jit=sh.get("jitter",0)
    jx=f"+{jit}*sin(on*7.3)" if jit else ""; jy=f"+{jit}*cos(on*5.1)" if jit else ""
    vf.append(f"zoompan=z={zexpr}:x='{cx}-(iw/zoom)/2{jx}':y='{cy}-(ih/zoom)/2{jy}':d=1:s=1080x1920:fps={FPS}")
    if sh.get("flash"): vf.append("fade=t=in:st=0:d=0.12:color=white")
    # overlays: (png, x, y, t0, t1); x/y may be "c" for centered
    ovs=[]; oi=[0]
    def add(img, y, t0, t1, x="c"):
        p=os.path.join(W,f"o{k:02d}_{oi[0]:03d}.png"); oi[0]+=1; img.save(p); ovs.append((p,x,y,t0,t1))
    nar=sh.get("narration"); afile=None
    if nar:
        afile=P(nar["file"]); keys=set(w.upper() for w in nar.get("keys",[]))
        wt=word_times(afile, nar["text"]); lead=nar.get("lead",0.1)
        line=[]; groups=[]
        for w in wt:
            line.append(w)
            if len(line)==4 or w[0].endswith((".",",","?","!")): groups.append(line); line=[]
        if line: groups.append(line)
        flat=[w for g in groups for w in g]
        for gi,g in enumerate(groups):
            txt=" ".join(re.sub(r"[.,?!]","",w[0]) for w in g)
            for wi,(w,st,en) in enumerate(g):
                gidx=flat.index((w,st,en)); wend=(flat[gidx+1][1]+lead) if gidx+1<len(flat) else en+lead+0.35
                img=pill_text(txt,size=CS.get("size",58),fill=WHITE,bg=(0,0,0,150),fpath=F_SB,highlight=wi,hl_color=YEL)
                add(img, int(1920*0.60), st+lead, wend)
    for c in sh.get("captions",[]):
        big=c.get("key",False)
        img=pill_text(c["text"],size=(88 if big else 56),fill=(BLACK if big else WHITE),bg=(YEL if big else (0,0,0,150)),fpath=(F_XB if big else F_SB),padx=(36 if big else 28),pady=(10 if big else 14),radius=30)
        yfrac=c.get("yf",0.40); add(img, int(1920*yfrac), c.get("t",0), 99)
    for b in sh.get("badges",[]):
        img=pill_text(b["text"].strip(),size=50,fill=BLACK,bg=YEL,fpath=F_B,padx=32,pady=12,radius=34)
        add(img, int(1920*b.get("yf",0.24)), b.get("t",0), 99)
    if logo: ovs.append((logo,48,140,0,99))
    vf_str="[0:v]"+",".join(vf)+"[b0]"; cur="b0"
    for i,(p,x,y,t0,t1) in enumerate(ovs):
        xs="(W-w)/2" if x=="c" else str(x)
        vf_str+=f";movie={esc(p)}[m{i}];[{cur}][m{i}]overlay=x={xs}:y={y}:enable='between(t,{t0:.2f},{t1:.2f})'[b{i+1}]"; cur=f"b{i+1}"
    vf_str+=f";[{cur}]null[v]"
    out=os.path.join(W,f"s{k:02d}.mp4")
    run(["ffmpeg","-v","error","-y","-i",src,"-filter_complex",vf_str,"-map","[v]","-an","-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-t",str(d),out])
    segs.append((out,d,afile,nar.get("lead",0.1) if nar else 0))
    for s in sh.get("sfx",[]): sfx_events.append((P(s["file"]), tcur+s.get("t",0), s.get("db",-14)))
    tcur+=d
# CTA
c=spec.get("cta")
if c:
    d=c.get("dur",3.5)
    card=os.path.join(W,"cta.png"); cta_card(c["lines"], P(spec["logo"]) if spec.get("logo") else None).save(card)
    out=os.path.join(W,"cta.mp4")
    run(["ffmpeg","-v","error","-y","-loop","1","-t",str(d),"-i",card,"-vf",f"fps={FPS},format=yuv420p,fade=t=in:st=0:d=0.12:color=white,fade=t=out:st={d-0.6}:d=0.6","-an","-c:v","libx264","-crf","16","-pix_fmt","yuv420p","-t",str(d),out])
    segs.append((out,d,None,0))
    for s_ in c.get("sfx",[]): sfx_events.append((P(s_["file"]), tcur+s_.get("t",0), s_.get("db",-12)))
    tcur+=d
total=tcur
# video concat + optional finish (grain / soften / LUT) to unify AI clips and kill the "too clean" look
lst=os.path.join(W,"concat.txt"); open(lst,"w").write("".join(f"file '{s[0]}'\n" for s in segs))
vjoin=os.path.join(W,"video.mkv"); run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",vjoin])
fin=spec.get("finish")
if fin:
    vf=[]
    if fin.get("lut"): vf.append(f"lut3d=file={esc(P(fin['lut']))}:interp=tetrahedral")
    if fin.get("lut_mix") and fin.get("lut"): pass  # ffmpeg lut3d has no strength; pre-bake a 50-70% LUT instead
    if fin.get("soften",0): vf.append(f"gblur=sigma={fin['soften']}")
    if fin.get("grain",0): vf.append(f"noise=c0s={int(fin['grain'])}:c0f=t+u:allf=t")
    if vf:
        vfin=os.path.join(W,"video_fin.mkv"); run(["ffmpeg","-v","error","-y","-i",vjoin,"-vf",",".join(vf),"-c:v","libx264","-preset","medium","-crf",str(fin.get("crf",19)),"-pix_fmt","yuv420p",vfin]); vjoin=vfin
# audio: narration placed at segment starts, sfx at events, optional music
inputs=[]; fc=[]; mix=[]; idx=1; t=0.0   # input 0 = video.mkv
for (out,d,afile,lead) in segs:
    if afile:
        inputs+=["-i",afile]; fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,adelay={int((t+lead)*1000)}|{int((t+lead)*1000)}[n{idx}]"); mix.append(f"[n{idx}]"); idx+=1
    t+=d
for (f,at,db) in sfx_events:
    inputs+=["-i",f]; fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,atrim=duration=1.2,afade=t=out:st=0.9:d=0.3,volume={db}dB,adelay={int(at*1000)}|{int(at*1000)}[x{idx}]"); mix.append(f"[x{idx}]"); idx+=1
amb=spec.get("ambience")
if amb:
    inputs+=["-stream_loop","-1","-i",P(amb["file"])]; fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={amb.get('db',-24)}dB,afade=t=in:st=0:d=0.5,afade=t=out:st={total-1.0:.2f}:d=1.0,atrim=duration={total:.3f}[amb]"); mix.append("[amb]"); idx+=1
m=spec.get("music")
if m:
    inputs+=["-stream_loop","-1","-i",P(m["file"])]; fc.append(f"[{idx}:a]aformat=sample_rates=48000:channel_layouts=stereo,volume={m.get('db',-28)}dB,afade=t=out:st={total-1.5:.2f}:d=1.5,atrim=duration={total:.3f}[mu]"); mix.append("[mu]"); idx+=1
fc.append("".join(mix)+f"amix=inputs={len(mix)}:duration=longest:normalize=0,atrim=duration={total:.3f},apad=whole_dur={total:.3f},loudnorm=I=-16:TP=-1.5:LRA=11[a]")
final=P(spec["out"])
run(["ffmpeg","-v","error","-y","-i",vjoin,*inputs,"-filter_complex",";".join(fc),"-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-ar","48000","-b:a","192k","-movflags","+faststart","-shortest",final])
print("FINAL",final,f"{dur(final):.2f}s")
