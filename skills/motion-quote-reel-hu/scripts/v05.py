import os
import sys, math
sys.path.insert(0, os.path.expanduser("~/.claude/skills/motion-quote-reel-hu/scripts"))
from engine import *

COLS, ROWS = 15, 8          # 15 workdays x 8 hours = 120
SP = 60
X0 = (W - (COLS - 1) * SP) / 2
Y0 = 640
HALF = 22
AMB = (255, 190, 90)
PHX, PHY = 330, 1215

def cmix(a, b, k): return tuple(int(lerp(a[i], b[i], clamp01(k))) for i in range(3))

def phone(S, cx, cy, col, alpha=1.0, w=64, h=112, glow=0.0):
    S.rrect(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, 12, fill=mix((14, 14, 14), alpha), outline=mix(col, alpha), width=3)
    S.rrect(cx - w * 0.18, cy - h / 2 + 8, cx + w * 0.18, cy - h / 2 + 12, 2, fill=mix(col, alpha))
    S.rrect(cx - w / 2 + 7, cy - h / 2 + 20, cx + w / 2 - 7, cy + h / 2 - 12, 6, fill=cmix((14, 14, 14), col, 0.25 + glow * 0.3))

def clock(S, cx, cy, r, t, col, alpha):
    S.circle(cx, cy, r, fill=mix((14, 14, 14), alpha), outline=mix(col, alpha), width=4)
    a1 = t * 3.0; a2 = a1 / 12
    S.line([(cx, cy), (cx + r * 0.75 * math.sin(a1), cy - r * 0.75 * math.cos(a1))], fill=mix(col, alpha), width=4)
    S.line([(cx, cy), (cx + r * 0.5 * math.sin(a2), cy - r * 0.5 * math.cos(a2))], fill=mix(col, alpha), width=5)

def scene(S, t, tl):
    s = tl.starts
    # ---- grid of 120 hour blocks ----
    n_vis = 0
    for k in range(120):
        c, r = k // ROWS, k % ROWS            # column = one workday, filled top-to-bottom
        cx = X0 + c * SP; cy = Y0 + r * SP
        t0 = s[5] + 0.3 + (k / 120.0) ** 0.8 * 2.4
        ap = seg(t, t0, t0 + 0.35)
        if ap < 0.02: continue
        n_vis += 1 if ap > 0.5 else 0
        col = (225, 225, 225)
        # day sweep (s6)
        if s[6] <= t <= s[6] + 3.2:
            col = cmix(col, GREEN, 0.9 * max(0, 1 - abs(t - (s[6] + 0.2 + c * 0.17)) / 0.45))
        # mondays (s8)
        if c % 5 == 0:
            col = cmix(col, AMB, seg(t, s[8] + 0.2, s[8] + 0.7))
        if t >= s[8] + 0.2 and c % 5 != 0:
            col = cmix(col, (150, 150, 160), seg(t, s[8] + 0.6, s[8] + 1.2))
        # end: time is gone, nothing comes back (s11 second half)
        col = cmix(col, (60, 60, 64), seg(t, s[11] + 1.5, s[11] + 2.4))
        # hand-off glow at s10
        gl = seg(t, s[10], s[10] + 0.8) * (1 - seg(t, s[11], s[11] + 0.4))
        if gl > 0.05:
            S.gcircle(cx, cy, 20, tuple(int(v * 0.28 * gl) for v in AMB))
        S.rrect(cx - HALF * ap, cy - HALF * ap, cx + HALF * ap, cy + HALF * ap, 5, fill=col)
    # ---- price tag / clock (top) ----
    a_tag = seg(t, s[0] + 0.2, s[0] + 0.9) * (1 - seg(t, s[4], s[4] + 0.5))
    if a_tag > 0.02:
        flick = 1 + 0.04 * math.sin(t * 6) * seg(t, s[1], s[1] + 0.3)
        S.chip(W // 2, 700, "300 000 Ft", font("black", int(74 * flick)), WHITE, alpha=a_tag, pad=(40, 24))
        cross = seg(t, s[2] + 0.5, s[2] + 1.0)
        if cross > 0.01:
            S.ovline([(W // 2 - 200, 700), (W // 2 - 200 + 400 * cross, 700 - 0 * cross)], fill=RED, width=8, alpha=cross)
    a_clk = seg(t, s[3] + 0.1, s[3] + 0.8) * (1 - seg(t, s[4], s[4] + 0.5))
    if a_clk > 0.02:
        clock(S, W // 2, 890, 90, t, AMB, a_clk)
    # ---- phone (bottom) ----
    p_big = seg(t, s[0] + 0.1, s[0] + 0.8) * (1 - seg(t, s[4], s[4] + 0.6))
    if p_big > 0.02:
        phone(S, W // 2, 1100, WHITE, alpha=p_big, w=110, h=190)
    p_small = seg(t, s[4] + 0.2, s[4] + 0.9)
    if p_small > 0.02:
        phone(S, PHX, PHY, WHITE if t < s[11] else GREY, alpha=p_small)
    # ---- chips ----
    a4 = seg(t, s[4] + 0.4, s[4] + 1.0) * (1 - seg(t, s[5] + 0.1, s[5] + 0.5))
    if a4 > 0.02: S.chip(W // 2, 560, "1 óra = 2 500 Ft", font("bold", 36), WHITE, alpha=a4)
    # running counter
    if t > s[5] + 0.3:
        ac = seg(t, s[5] + 0.3, s[5] + 0.9) * (1 - seg(t, s[6], s[6] + 0.4))
        if ac > 0.02: S.chip(W // 2, 560, f"{n_vis} óra", font("black", 44), AMB, alpha=ac)
    a6 = seg(t, s[6] + 0.4, s[6] + 1.0) * (1 - seg(t, s[7], s[7] + 0.4))
    if a6 > 0.02: S.chip(W // 2, 560, "15 munkanap × 8 óra", font("bold", 36), GREEN, alpha=a6)
    # weeks brackets (s7)
    for w in range(3):
        a = seg(t, s[7] + 0.2 + 0.5 * w, s[7] + 0.7 + 0.5 * w) * (1 - seg(t, s[10], s[10] + 0.4))
        if a < 0.02: continue
        xa = X0 + w * 5 * SP - 24; xb = X0 + (w * 5 + 4) * SP + 24
        yb = Y0 + (ROWS - 1) * SP + 44
        S.ovline([(xa, yb), (xa, yb + 14), (xb, yb + 14), (xb, yb)], fill=GREEN, width=4, alpha=a)
        S.text(((xa + xb) / 2, yb + 44), f"{w + 1}. hét", font("bold", 28), fill=GREEN, alpha=a)
    # alarm / monday label (s8)
    a8 = seg(t, s[8] + 0.3, s[8] + 0.9) * (1 - seg(t, s[9], s[9] + 0.4))
    if a8 > 0.02: S.chip(W // 2, 560, "hétfő reggelek", font("bold", 34), AMB, alpha=a8)
    # s9-s10 link phone <-> grid
    a10 = seg(t, s[10] + 0.1, s[10] + 0.8) * (1 - seg(t, s[11], s[11] + 0.4))
    if a10 > 0.02:
        S.chip(W // 2, 560, "120 óra az életedből", font("bold", 36), AMB, alpha=a10)
        S.ovline([(PHX + 50, PHY), (W - 140, PHY)], fill=AMB, width=3, alpha=a10 * 0.6)
    # final: money returns, time does not
    a11 = seg(t, s[11] + 0.1, s[11] + 0.7)
    if a11 > 0.02:
        S.chip(W // 2 - 190, 560, "+ 300 000 Ft", font("black", 40), GREEN, alpha=a11 * (1 - seg(t, s[11] + 1.4, s[11] + 1.9)))
    a12 = seg(t, s[11] + 1.5, s[11] + 2.2)
    if a12 > 0.02:
        S.chip(W // 2 + 150, 560, "− 120 óra", font("black", 40), RED, alpha=a12)
    # person
    person(S, 960, BASE, 190, fill=(10, 10, 10), outline=WHITE, width=3, alpha=seg(t, s[0], s[0] + 0.8), label="TE")

if __name__ == "__main__":
    vdir = os.path.expanduser("~/video-projects/motion-quote/v05")
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render_video(vdir, scene, f"{vdir}/pv", preview=[float(x) for x in sys.argv[2:]])
    else:
        tl = render_video(vdir, scene, f"{vdir}/v05.mp4"); print("done", round(tl.total, 1), "s")
