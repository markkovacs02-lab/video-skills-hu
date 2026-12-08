import os
import sys, math
sys.path.insert(0, os.path.expanduser("~/.claude/skills/motion-quote-reel-hu/scripts"))
from engine import *

TX, MX = 820, 220          # tomorrow / today figure x
BS = 46                    # block pitch
NB = 24
RED2 = (255, 90, 90)

def cmix(a, b, k): return tuple(int(lerp(a[i], b[i], clamp01(k))) for i in range(3))

def scene(S, t, tl):
    s = tl.starts
    ent = seg(t, s[0] + 0.1, s[0] + 0.9)
    # arrival / vanish times of blocks
    ta = []
    for k in range(NB):
        if k == 0: ta.append(s[1] + 0.35)
        elif k < 8: ta.append(s[4] + 0.12 * (k - 1))
        else: ta.append(s[5] + 0.7 + 0.09 * (k - 8))
    tv = [s[10] + 0.5 + 0.035 * k for k in range(NB)]
    # present count -> squash of tomorrow figure
    n_eff = 0.0
    for k in range(NB):
        arr = seg(t, ta[k] + 0.3, ta[k] + 0.6); gone = seg(t, tv[k], tv[k] + 0.5)
        n_eff += arr * (1 - gone)
    sq = clamp01(n_eff / NB)
    h_tom = 250 - 95 * sq
    interest = seg(t, s[7], s[7] + 0.6) * (1 - seg(t, s[10], s[10] + 0.4))
    final = seg(t, s[10] + 0.9, s[10] + 1.8)
    # figures
    shake = 3 * math.sin(t * 30) * seg(t, s[6], s[6] + 0.3) * (1 - seg(t, s[7], s[7] + 0.2))
    tom_col = cmix((190, 190, 190), (150, 245, 160), final)
    person(S, TX + shake, BASE, h_tom, fill=cmix((12, 12, 12), tom_col, final), outline=cmix(WHITE, RED, 0.7 * interest) if final < 0.5 else None,
           width=3, glow=GREEN if final > 0.02 else None, alpha=ent, label="HOLNAP")
    today_red = seg(t, s[8], s[8] + 0.4) * (1 - seg(t, s[9], s[9] + 0.5))
    person(S, MX, BASE, 250, fill=cmix(cmix((12, 12, 12), (40, 10, 10), today_red), (150, 245, 160), final),
           outline=(cmix(WHITE, RED, today_red) if final < 0.5 else None), width=3, glow=(GREEN if final > 0.02 else None), alpha=ent, label="MA")
    # blocks
    top0 = BASE - h_tom
    for k in range(NB):
        col, row = k % 3, k // 3
        tx_ = TX + (col - 1) * BS + shake
        ty_ = top0 - 28 - row * BS
        u = (t - ta[k]) / 0.6
        if u < 0: continue
        gone = seg(t, tv[k], tv[k] + 0.5)
        if gone >= 0.99: continue
        if u < 1:
            e = easeio(u)
            sx, sy = MX + 90, BASE - 330
            x = lerp(sx, tx_, e); y = lerp(sy, ty_, e) - 140 * math.sin(e * math.pi)
        else:
            x, y = tx_, ty_
        y -= 90 * gone
        a = 1 - gone
        oc = cmix((170, 170, 170), RED2, interest)
        oc = cmix(oc, GREEN, seg(t, s[10] + 0.2, s[10] + 0.7))
        fc = cmix((26, 26, 26), (60, 14, 14), interest)
        fc = cmix(fc, (14, 50, 22), seg(t, s[10] + 0.2, s[10] + 0.7))
        S.rrect(x - 21, y - 21, x + 21, y + 21, 6, fill=mix(fc, a), outline=mix(oc, a), width=3)
    # interest particles ("%") flowing from the pile toward the today figure
    if interest > 0.02:
        for j in range(9):
            ph = ((t * 0.55 + j / 9.0) % 1.0)
            if t < s[8]:
                px = TX + 10 * math.sin(j * 2.3 + t * 3) ; py = top0 - 60 - 220 * ph
            else:
                px = lerp(TX - 30, MX + 40, ph); py = lerp(top0 - 40, BASE - 260, ph) - 120 * math.sin(ph * math.pi)
            S.text((px, py), "%", font("black", 40), fill=RED2, alpha=interest * (1 - abs(ph - 0.5) * 1.2) * 0.9)
        S.chip(TX, top0 - 28 - 8 * BS - 60 if False else 560, "kamat", font("bold", 34), RED2, alpha=interest)
    # time chips
    fo = 1 - seg(t, s[7], s[7] + 0.4)
    for idx, txt, c in ((3, "ma", GREY), (4, "1 hét múlva", WHITE), (5, "1 hónap múlva", WHITE)):
        nxt = s[idx + 1] if idx + 1 < len(s) else s[idx] + 3
        a = seg(t, s[idx] + 0.1, s[idx] + 0.6) * (1 - seg(t, nxt, nxt + 0.4)) * fo
        if a > 0.02: S.chip(W // 2, 1150, txt, font("bold", 34), c, alpha=a)
    # hand-over arrow (s2)
    ar = seg(t, s[2] + 0.2, s[2] + 0.7) * (1 - seg(t, s[3], s[3] + 0.4))
    if ar > 0.02:
        S.chip(W // 2, 1150, "átadva neki", font("bold", 34), AMBER, alpha=ar)
    # final
    if final > 0.02:
        S.chip(W // 2, 1150, "könnyű lett", font("bold", 34), GREEN, alpha=final)
    # tomorrow-thanks hearts-free: glow pulse
    if final > 0.5:
        S.gcircle(TX, BASE - 250 * 0.85, 80 + 10 * math.sin(t * 5), tuple(int(v * 0.25 * final) for v in GREEN))

if __name__ == "__main__":
    vdir = os.path.expanduser("~/video-projects/motion-quote/v02")
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render_video(vdir, scene, f"{vdir}/pv", preview=[float(x) for x in sys.argv[2:]])
    else:
        tl = render_video(vdir, scene, f"{vdir}/v02.mp4"); print("done", round(tl.total, 1), "s")
