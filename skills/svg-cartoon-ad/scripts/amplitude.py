#!/usr/bin/env python3
"""Per-frame mouth-openness track from narration audio (RMS envelope).
Usage: amplitude.py <audio> <fps> [--out track.json]
Output: {"fps":30,"duration":s,"mouth":[0..1,...]}  (one value per video frame)
"""
import sys, json, subprocess, numpy as np
def envelope(path, fps, sr=16000):
    raw = subprocess.run(["ffmpeg","-v","error","-i",path,"-ac","1","-ar",str(sr),"-f","s16le","-"],capture_output=True,check=True).stdout
    x = np.frombuffer(raw, np.int16).astype(np.float32)/32768.0
    hop = sr/fps; n = int(np.ceil(len(x)/hop)); win = int(hop*1.6)
    rms = np.zeros(n)
    for i in range(n):
        a=int(i*hop); seg=x[max(0,a-win//4):a+win]
        rms[i]=np.sqrt(np.mean(seg**2)) if len(seg) else 0.0
    # noise floor + normalise to the 97th percentile so loud peaks saturate a bit
    floor=np.percentile(rms,10); peak=np.percentile(rms,97) or 1e-6
    m=np.clip((rms-floor)/(peak-floor+1e-9),0,1)
    m=np.power(m,0.7)                      # open the mouth earlier on soft syllables
    # attack fast, release a bit slower (cartoon mouths snap open, close smoother)
    out=np.zeros_like(m); v=0.0
    for i,val in enumerate(m):
        v = val if val>v else v*0.55+val*0.45
        out[i]=v
    return out, len(x)/sr
if __name__=="__main__":
    a=sys.argv; path=a[1]; fps=int(a[2]); out=a[a.index("--out")+1] if "--out" in a else None
    m,dur=envelope(path,fps); d={"fps":fps,"duration":dur,"mouth":[round(float(v),3) for v in m]}
    (open(out,"w") if out else sys.stdout).write(json.dumps(d))
