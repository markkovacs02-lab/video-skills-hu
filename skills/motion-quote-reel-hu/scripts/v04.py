import os
import sys, math
sys.path.insert(0, os.path.expanduser("~/.claude/skills/motion-quote-reel-hu/scripts"))
from engine import *

COLS, N = 25, 365
SP, R = 38, 11
X0 = (W - (COLS - 1) * SP) / 2
Y0 = 585
BIG = [33, 192, 327]
DIM = (46, 46, 46)

def heart(S, x, y, sz, col, a):
    c = tuple(col) + (int(255 * clamp01(a)),)
    r = sz * 0.28
    S.o.ellipse([x - 2 * r + r * 0.15, y - r, x + r * 0.15, y + r], fill=c)
    S.o.ellipse([x - r * 0.15, y - r, x + 2 * r - r * 0.15, y + r], fill=c)
    S.o.polygon([(x - 2 * r + r * 0.3, y + r * 0.35), (x + 2 * r - r * 0.3, y + r * 0.35), (x, y + sz * 0.95)], fill=c)

def cmix(a, b, k): return tuple(int(lerp(a[i], b[i], clamp01(k))) for i in range(3))

def scene(S, t, tl):
    s = tl.starts
    n_green = 0
    for i in range(N):
        cx = X0 + (i % COLS) * SP; cy = Y0 + (i // COLS) * SP
        ap = seg(t, s[0] + 0.1 + i * 0.0028, s[0] + 0.55 + i * 0.0028)
        gone = seg(t, s[7] + 0.3 + max(0, i - 100) * 0.004, s[7] + 0.65 + max(0, i - 100) * 0.004) if i >= 100 else 0
        gk = seg(t, s[8] + 0.2 + i * 0.011, s[8] + 0.5 + i * 0.011)
        if gk > 0.5: n_green += 1
        sc = ap * (1 - gone * (1 - gk))
        if sc < 0.02: continue
        col = DIM
        # shimmer sweep over the "before" dots
        if i < BIG[0] and s[2] <= t <= s[2] + 3:
            col = cmix(DIM, (150, 150, 150), 1.4 * max(0, 1 - abs(t - (s[2] + 0.2 + i / BIG[0] * 1.8)) / 0.35))
        r = R * sc
        if i in BIG:
            k = BIG.index(i)
            lit = seg(t, s[1] + 0.3 + k * 0.55, s[1] + 0.75 + k * 0.55) * (1 - 0.6 * seg(t, s[5], s[5] + 0.9))
            col = cmix(col, (245, 245, 245), lit)
            if lit > 0.05:
                r *= 1 + 0.5 * lit * (1 - gk); S.gcircle(cx, cy, 40 * lit, tuple(int(v * 0.5) for v in (255, 255, 255)))
        if gk > 0:
            col = cmix(col, GREEN, gk)
            S.gcircle(cx, cy, 16, tuple(int(v * 0.35 * gk) for v in GREEN))
        S.circle(cx, cy, r, fill=col)
    # hearts / claps above the big days
    for k, bi in enumerate(BIG):
        cx = X0 + (bi % COLS) * SP; cy = Y0 + (bi // COLS) * SP
        t0 = s[1] + 0.5 + k * 0.55
        for j in range(3):
            u = (t - t0 - j * 0.28) / 1.5
            if 0 < u < 1:
                heart(S, cx + (j - 1) * 26 + 8 * math.sin(u * 6 + j), cy - 34 - 90 * u, 34, (255, 110, 130), 1 - u)
    # chips
    fo = 1 - seg(t, s[7], s[7] + 0.5)
    a3 = seg(t, s[3] + 0.7, s[3] + 1.3) * fo
    if a3 > 0: S.chip(W // 2 - 190, 530, "3 nagy nap", font("bold", 34), WHITE, alpha=a3)
    a4 = seg(t, s[4] + 0.9, s[4] + 1.5) * fo
    if a4 > 0: S.chip(W // 2 + 170, 530, "362 csendes nap", font("bold", 34), GREY, alpha=a4)
    a5 = seg(t, s[5] + 0.6, s[5] + 1.2) * fo
    if a5 > 0: S.chip(W // 2 - 60, 1180, "0 taps  ·  0 üzenet  ·  0 kérdés", font("med", 30), GREY, alpha=a5)
    # person
    gfrac = n_green / N
    pk = clamp01(gfrac)
    person(S, 900, BASE, 230, fill=cmix((10, 10, 10), (150, 245, 160), pk), outline=WHITE if pk < 0.5 else None, width=3,
           glow=GREEN if pk > 0.02 else None, alpha=seg(t, s[0], s[0] + 0.8), label="TE")
    if n_green > 0:
        S.text((300, BASE + 70), f"{n_green} / 365 nap", font("black", 44), fill=GREEN, alpha=1)

if __name__ == "__main__":
    vdir = os.path.expanduser("~/video-projects/motion-quote/v04")
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render_video(vdir, scene, f"{vdir}/pv", preview=[float(x) for x in sys.argv[2:]])
    else:
        tl = render_video(vdir, scene, f"{vdir}/v04.mp4"); print("done", round(tl.total, 1), "s")
