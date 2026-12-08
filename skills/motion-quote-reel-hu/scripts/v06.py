import os
import sys, math
sys.path.insert(0, os.path.expanduser("~/.claude/skills/motion-quote-reel-hu/scripts"))
from engine import *

COLS, ROWS = 73, 50          # 73 x 50 = 3650 days
SP = 10
X0 = (W - (COLS - 1) * SP) / 2
Y0 = 545
AX, FX = 150, 930            # today / future figure
SX0, SX1 = 300, 780          # stepping stones
SY = BASE - 70
RED2 = (255, 90, 90)

def cmix(a, b, k): return tuple(int(lerp(a[i], b[i], clamp01(k))) for i in range(3))

def packet(S, x, y, col, a):
    S.rrect(x - 16, y - 11, x + 16, y + 11, 4, fill=mix(col, a * 0.35), outline=mix(col, a), width=2)
    S.line([(x - 16, y - 11), (x, y + 2), (x + 16, y - 11)], fill=mix(col, a), width=2)

def scene(S, t, tl):
    s = tl.starts
    ent = seg(t, s[0] + 0.1, s[0] + 0.9)
    # stones
    stones_a = seg(t, s[1] + 0.2, s[1] + 0.8) * (1 - seg(t, s[6], s[6] + 0.5))
    deeds = [(s[2], RED2), (s[3], GREEN), (s[4], GREEN)]
    lvl = 0.0
    for i in range(10):
        x = lerp(SX0, SX1, i / 9)
        col = (70, 70, 70); k = 0.0
        if i < 3:
            ts, c = deeds[i]
            k = seg(t, ts + 0.5, ts + 1.1)
            col = cmix((70, 70, 70), c, k)
            if c == GREEN: lvl += k
            else: lvl -= 0.5 * k
        if stones_a > 0.02:
            if k > 0.05: S.gcircle(x, SY, 26, tuple(int(v * 0.4 * k * stones_a) for v in col))
            S.circle(x, SY, 13 * stones_a, fill=col)
    if stones_a > 0.02:
        S.text((SX0, SY + 40), "ma", font("bold", 26), fill=GREY, alpha=stones_a)
        S.text((SX1, SY + 40), "+10 év", font("bold", 26), fill=GREY, alpha=stones_a)
    # reasons (chips)
    for idx, txt, c in ((2, "ma nem mész sétálni", RED2), (3, "ma félreteszel", GREEN), (4, "ma tanulsz", GREEN)):
        a = seg(t, s[idx] + 0.3, s[idx] + 0.8) * (1 - seg(t, s[idx + 1], s[idx + 1] + 0.4))
        if a > 0.02: S.chip(W // 2, 640, txt, font("bold", 34), c, alpha=a)
    # day grid (3650)
    ga = seg(t, s[6] + 0.1, s[6] + 0.4)
    if ga > 0.02:
        fin = seg(t, s[11], s[11] + 2.2)
        for i in range(COLS * ROWS):
            c, r = i % COLS, i // COLS
            ap = seg(t, s[6] + 0.2 + (i / (COLS * ROWS)) * 1.8, s[6] + 0.5 + (i / (COLS * ROWS)) * 1.8)
            if ap < 0.02: continue
            col = (110, 110, 110)
            # wave through the grid (messages sent)
            if s[7] <= t <= s[7] + 3:
                col = cmix(col, (235, 235, 235), 0.9 * max(0, 1 - abs(t - (s[7] + 0.2 + c / COLS * 2.0)) / 0.3))
            dim = 1 - 0.5 * seg(t, s[8], s[8] + 0.5) * (1 - fin)
            col = tuple(int(v * dim) for v in col)
            gk = seg(t, s[11] + 0.1 + (c / COLS) * 1.6, s[11] + 0.4 + (c / COLS) * 1.6)
            col = cmix(col, GREEN, gk)
            if i == 0 and s[10] <= t < s[11] + 0.1:
                col = cmix(col, WHITE, 0.5 + 0.5 * math.sin(t * 8)); S.gcircle(X0, Y0, 20, (80, 80, 80))
            S.circle(X0 + c * SP, Y0 + r * SP, 3.6 * ap, fill=col)
        a = seg(t, s[6] + 1.2, s[6] + 1.8) * (1 - seg(t, s[7], s[7] + 0.4))
        if a > 0.02: S.chip(W // 2, 1100, "3 650 nap", font("black", 44), WHITE, alpha=a)
    # message packets today -> future (s7..s9, and final)
    def flow(t0, t1, period, col):
        if t < t0 or t > t1 + 1.6: return
        k0 = int((t - t0) / period)
        for k in range(max(0, k0 - 6), k0 + 1):
            ts = t0 + k * period
            if ts > t1: continue
            u = (t - ts) / 1.5
            if not 0 <= u <= 1: continue
            x = lerp(AX + 60, FX - 60, easeio(u)); y = BASE - 200 - 260 * math.sin(u * math.pi) * 0.6
            packet(S, x, y, col, 1 - clamp01((u - 0.85) / 0.15) * 1.0)
    flow(s[7] + 0.6, s[8] + 1.0, 0.45, (235, 235, 235))
    flow(s[11] + 0.3, s[11] + 3.0, 0.3, GREEN)
    # chips on later lines
    a5 = seg(t, s[5] + 0.3, s[5] + 0.8) * (1 - seg(t, s[6], s[6] + 0.4))
    if a5 > 0.02:
        S.chip(AX + 20, BASE - 300, "1 nap", font("bold", 30), GREY, alpha=a5)
        S.chip(FX - 20, BASE - 340, "végeredmény", font("bold", 30), GREEN, alpha=a5)
    a9 = seg(t, s[9] + 0.3, s[9] + 0.9) * (1 - seg(t, s[10], s[10] + 0.4))
    if a9 > 0.02: S.chip(W // 2, 1100, "ne hagyd cserben", font("bold", 36), AMBER, alpha=a9)
    a10 = seg(t, s[10] + 0.3, s[10] + 0.9) * (1 - seg(t, s[11], s[11] + 0.4))
    if a10 > 0.02: S.chip(W // 2, 1100, "ma?", font("black", 56), WHITE, alpha=a10)
    # figures
    fin2 = seg(t, s[11] + 0.2, s[11] + 1.4)
    fl = clamp01(0.30 + 0.12 * lvl) if t < s[11] else 1.0
    fh = 250 + 20 * fl
    futg = cmix((60, 70, 60), (150, 245, 160), fl)
    person(S, FX, BASE, fh, fill=cmix((20, 20, 20), futg, 1.0), outline=None if fl > 0.8 else GREY, width=3,
           glow=GREEN if fl > 0.52 else None, alpha=ent, label="10 ÉV MÚLVA")
    today_fill = cmix((12, 12, 12), (150, 245, 160), fin2)
    person(S, AX, BASE, 235, fill=today_fill, outline=WHITE if fin2 < 0.5 else None, width=3,
           glow=GREEN if fin2 > 0.02 else None, alpha=ent, label="MA")

if __name__ == "__main__":
    vdir = os.path.expanduser("~/video-projects/motion-quote/v06")
    if len(sys.argv) > 1 and sys.argv[1] == "preview":
        render_video(vdir, scene, f"{vdir}/pv", preview=[float(x) for x in sys.argv[2:]])
    else:
        tl = render_video(vdir, scene, f"{vdir}/v06.mp4"); print("done", round(tl.total, 1), "s")
