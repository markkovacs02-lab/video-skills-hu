"""Beat scenes. Each beat fn(cv, t, d, w): t = local seconds, d = beat length, w('word') = local start of that word."""
import math, random
from lib import *

# ================================================================ shared drawing bits
def sky(cv, y1, col=None):
    cv.rrect(PX0, PY0, PX1 - PX0, y1 - PY0 + 4, 0, fill=("lin", 0, PY0, 0, y1, [(0, rgb("f7f9ff")), (1, rgb("e8effc"))]), stroke=None)


def soil(cv, y0, y1=PY1, grass=(PX0, PX1)):
    cv.rrect(PX0, y0, PX1 - PX0, y1 - y0, 0, fill=("lin", 0, y0, 0, y1, [(0, SOIL), (1, SOIL2)]), stroke=None)
    rnd = random.Random(7)
    for _ in range(int((PX1 - PX0) * (y1 - y0) / 9000)):
        x, y = rnd.uniform(PX0, PX1), rnd.uniform(y0 + 25, y1); r = rnd.uniform(4, 10)
        cv.shape(lambda c, x=x, y=y, r=r: (c.save(), c.translate(x, y), c.scale(1, 0.7), p_circle(c, 0, 0, r), c.restore()), fill=rgb("cdb894") + (0.7,), stroke=None)
    cv.line([(PX0, y0), (PX1, y0)], rgb("7a6a52"), 4)
    if grass:
        g0, g1 = grass; cv.rrect(g0, y0 - 10, g1 - g0, 14, 6, fill=rgb("6fb588"), stroke=None)
        for x in range(int(g0) + 8, int(g1) - 4, 26):
            cv.line([(x, y0 - 6), (x - 5, y0 - 22)], rgb("4f9a6c"), 4); cv.line([(x + 8, y0 - 6), (x + 12, y0 - 20)], rgb("4f9a6c"), 4)


def pipe(cv, pts, outer=34, wall=METAL, bore=14, bore_col=rgb("f4f6f9")):
    cv.c.set_line_join(1)
    cv.line(pts, INK, outer); cv.line(pts, wall, outer - 2 * SW); cv.line(pts, bore_col, bore)


def channel(cv, pts, f0, f1, col, w=14):
    q = ppart(pts, f0, f1)
    if len(q) > 1: cv.line(q, col, w, cap=0)


def ball_valve(cv, x, y, r, closed, col=None, label_rot=None):
    """ball valve in section: body circle + ball with bore; closed 0 (open, bore along flow) .. 1 (bore across)."""
    cv.circle(x, y, r, fill=("lin", x, y - r, x, y + r, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW, shadow=8)
    cv.circle(x, y, r * 0.66, fill=WHITE, stroke=INK, sw=SW2)
    a = (label_rot if label_rot is not None else closed * math.pi / 2)
    bc = col or mix(WATER, OK, closed)
    dx, dy = math.cos(a) * r * 0.6, math.sin(a) * r * 0.6; px, py = -math.sin(a) * r * 0.2, math.cos(a) * r * 0.2
    cv.poly([(x - dx - px, y - dy - py), (x + dx - px, y + dy - py), (x + dx + px, y + dy + py), (x - dx + px, y - dy + py)], fill=bc, stroke=INK, sw=SW2)


def ripple_drops(cv, t, x, y0, y1, rate=3.0, r=9, n=4, seed=1):
    """drops falling from (x, y0) to y1, looping."""
    for k in range(n):
        u = (t * rate / n * 1.0 + k / n) % 1.0
        yy = y0 + (y1 - y0) * u * u
        cv.drop(x + math.sin(k * 3.1) * 3, yy + r * 2, r * (0.8 + 0.2 * (1 - u)))


# ================================================================ K: kerti csap
GY = 790
SUP = [(PX0 - 10, 1030), (352, 1030)]
BR = [(408, 1030), (640, 1030), (640, 622), (602, 622)]
VX, VY = 380, 1030
NOZ = (404, 1068)


def tap(cv, x, y, opened, frost=0.0):
    """garden tap on the wall face at x (body to the left), axis y."""
    cv.rrect(x - 84, y - 22, 86, 44, 14, fill=("lin", 0, y - 22, 0, y + 22, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW, shadow=10)
    cv.rrect(x - 84, y + 8, 26, 48, 8, fill=("lin", x - 84, 0, x - 58, 0, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW)       # spout
    cv.rrect(x - 90, y + 50, 38, 14, 6, fill=METAL2, stroke=INK, sw=SW2)
    cv.line([(x - 40, y - 22), (x - 40, y - 44)], INK, 10)
    a = -opened * math.pi * 0.42
    with cv.tr(rot=a, ox=x - 40, oy=y - 46):
        cv.rrect(x - 40 - 74, y - 56, 84, 20, 10, fill=BLUE, stroke=INK, sw=SW2, shadow=6)
    cv.circle(x - 40, y - 46, 9, fill=WHITE, stroke=INK, sw=SW2)
    if frost > 0:
        with cv.tr(a=frost):
            cv.rrect(x - 88, y - 26, 94, 14, 7, fill=ICE + (0.95,), stroke=ICE2, sw=2)
            for k in range(3): cv.crystal(x - 72 + k * 28, y - 30, 9, k * 0.4, 1)


def k_world(cv, t, ice=0.0, water=1.0, valve=1.0, tap_open=0.0, crack=0.0, snow=1.0, leak=0.0, drip=0.0, therm=0.15):
    sky(cv, GY)
    if snow > 0: snowfall(cv, t, n=12, x0=110, x1=570, y0=PY0 + 110, y1=GY - 12, a=0.85 * snow)
    # house interior (right of wall) + wall section with cut-open chase
    cv.rrect(720, PY0, PX1 - 720, GY - PY0, 0, fill=("lin", 0, PY0, 0, GY, [(0, rgb("fbf6ee")), (1, rgb("f3ebdf"))]), stroke=None)
    soil(cv, GY, grass=(PX0, 600))
    cv.rrect(720, GY, PX1 - 720, 36, 0, fill=CONC, stroke=None); cv.line([(720, GY + 36), (PX1, GY + 36)], CONC2, 3)
    cv.rrect(600, PY0 - 10, 120, GY - PY0 + 10, 0, fill=rgb("efd9c4"), stroke=None)
    cv.hatch(600, PY0, 120, GY - PY0, 20, (150, 90, 50, 0.22), 2)
    cv.rrect(590, GY, 145, 170, 0, fill=CONC, stroke=None); cv.hatch(590, GY, 145, 170, 16, (0, 0, 0, 0.10), 2)
    cv.line([(600, PY0), (600, GY)], INK, SW); cv.line([(720, PY0), (720, GY)], INK, SW)
    cv.poly([(590, GY), (590, GY + 170), (735, GY + 170), (735, GY)], stroke=INK, sw=SW2, closed=False)
    cv.rrect(622, 600, 36, GY + 200 - 600, 10, fill=rgb("fbf4ea"), stroke=(17, 20, 24, 0.5), sw=2)          # opened chase
    # pipes
    pipe(cv, SUP, bore_col=WATER); pipe(cv, BR)
    channel(cv, SUP, 0, 1, WATER)
    if water > 0: channel(cv, BR, 0, water, WATER)
    if ice > 0:
        channel(cv, BR, 0, min(water, ice), ICE)
        L = plen(BR)
        for k in range(int(L / 46)):
            f = (k + 0.5) * 46 / L
            if f < min(water, ice): x, y = ppoint(BR, f); cv.crystal(x, y, 8, k * 0.5)
    # valve + stem + key box + drain nozzle
    cv.rrect(VX - 18, GY - 8, 36, VY - 40 - GY + 8, 6, fill=CONC, stroke=INK, sw=SW2)
    cv.line([(VX, GY - 30), (VX, VY - 30)], INK, 6)
    cv.rrect(VX - 34, GY - 40, 68, 16, 8, fill=BLUE, stroke=INK, sw=SW2)
    rnd = random.Random(12)
    for _ in range(18):
        cv.circle(NOZ[0] + rnd.uniform(-34, 44), NOZ[1] + 16 + rnd.uniform(0, 56), rnd.uniform(5, 9), fill=rgb("c4bcae"), stroke=rgb("9d968a"), sw=2)
    ball_valve(cv, VX, VY, 40, valve)
    cv.poly([(NOZ[0] - 9, VY + 22), (NOZ[0] + 9, VY + 22), (NOZ[0] + 7, NOZ[1]), (NOZ[0] - 7, NOZ[1])], fill=METAL2, stroke=INK, sw=SW2)   # drain stub (víztelenítő nyílás)
    if leak > 0:
        with cv.tr(a=leak): ripple_drops(cv, t, NOZ[0], NOZ[1] + 4, NOZ[1] + 62, rate=3.0, r=7)
    tap(cv, 602, 622, tap_open, frost=ice)
    if drip > 0:
        with cv.tr(a=drip): ripple_drops(cv, t, 532, 690, GY - 20, rate=3.6, r=10, n=5)
    if crack > 0:
        pts = [(640, 690), (628, 708), (652, 724), (630, 742), (650, 758), (636, 776)]
        cv.crack(pts, crack)
        for k in range(4):
            u = clamp(crack * 1.4 - 0.3 - k * 0.1)
            if u > 0: cv.crystal(640 + (-1) ** k * (24 + 26 * u), 700 + k * 22, 9 * u + 2, k)
    # thermometer
    cv.thermo(150, 560, 230, therm, col=mix(WARM2, ICE2, 1 - therm * 1.2))
    cv.snowflake(150, 418, 20, BLUE, 3)


def k1(cv, t, d, w):
    tz, tq, tp = w("Szétfagyott"), w("zárva"), w("pedig")
    k_world(cv, t, ice=1.0, crack=ease((t - tz - 0.2) / 0.9), valve=1.0)
    cv.callout(410, 470, "kerti csap", 545, 590, ap(t, tz + 0.3, 0.5))
    cv.callout(170, 1110, "elzáró", VX - 30, VY + 20, ap(t, tq - 0.2, 0.5), anchor="l", dot=OK)
    if t > tp:
        with cv.pop(760, 700, t, tp, 0.45): cv.circle(760, 700, 62, fill=RED, stroke=WHITE, sw=6, shadow=12); cv.text(760, 698, "?", 84, WHITE, "x")


def k2(cv, t, d, w):
    """section through the trapped water: valve closed, water -> ice -> pipe split."""
    tm, tj, tsz = w("megfagy"), w("jég"), w("szétfeszíti")
    frz = ease((t - tm) / 1.0); bul = ease((t - tsz) / 0.6); spl = ease((t - tsz - 0.35) / 0.6)
    sky(cv, PY1)
    y, h, x0, x1 = 780, 130, 200, 880
    yo = bul * 18
    # thermometer dropping
    cv.thermo(820, 520, 200, lerp(0.45, 0.08, frz), col=mix(WARM2, ICE2, frz)); cv.snowflake(820, 395, 18, BLUE, 3)
    # bore content
    def bore(c):
        c.move_to(x0, y - h / 2)
        for k in range(41):
            xx = x0 + (x1 - x0) * k / 40; c.line_to(xx, y - h / 2 - yo * math.sin(math.pi * k / 40))
        for k in range(40, -1, -1):
            xx = x0 + (x1 - x0) * k / 40; c.line_to(xx, y + h / 2 + yo * math.sin(math.pi * k / 40))
        c.close_path()
    cv.shape(bore, fill=("lin", 0, y - h / 2, 0, y + h / 2, [(0, mix(WATER, ICE, frz)), (1, mix(WATER2, ICE2, frz))]), stroke=None)
    if frz < 1:
        for k in range(6):   # moving shimmer
            xx = x0 + 40 + ((k * 120 + t * 60) % (x1 - x0 - 80)); cv.line([(xx, y - 20), (xx + 50, y - 20)], (255, 255, 255, 0.5 * (1 - frz)), 6)
    rnd = random.Random(5)
    for k in range(22):
        cx, cy = rnd.uniform(x0 + 30, x1 - 30), rnd.uniform(y - h / 2 + 22, y + h / 2 - 22); f = clamp(frz * 1.6 - (cx - x0) / (x1 - x0) * 0.6)
        if f > 0: cv.crystal(cx, cy, 6 + 14 * f + 6 * bul, k * 0.7, f)
    # pipe walls (top/bottom) following the bulge, split on top
    for sgn in (-1, 1):
        pts = [(x0 + (x1 - x0) * k / 40, y + sgn * (h / 2 + 14 + yo * math.sin(math.pi * k / 40))) for k in range(41)]
        if sgn < 0 and spl > 0:
            L, R = [p for p in pts if p[0] < 545], [p for p in pts if p[0] > 555]
            cv.line([(p[0] - spl * 10, p[1] - spl * 6) for p in L], INK, 36); cv.line([(p[0] - spl * 10, p[1] - spl * 6) for p in L], METAL, 26)
            cv.line([(p[0] + spl * 10, p[1] - spl * 6) for p in R], INK, 36); cv.line([(p[0] + spl * 10, p[1] - spl * 6) for p in R], METAL, 26)
            cv.crack([(550, y - h / 2 - 40), (538, y - h / 2 - 18), (560, y - h / 2 + 4), (546, y - h / 2 + 26)], spl, RED, 7)
        else:
            cv.line(pts, INK, 36); cv.line(pts, METAL, 26)
    # closed valve on the left end, closed tap on the right end
    cv.rrect(x1 - 6, y - h / 2 - 28, 40, h + 56, 12, fill=METAL2, stroke=INK, sw=SW)
    ball_valve(cv, 150, y, 72, ease((t - w("elzárás")) / 0.5))
    # expansion arrows
    if bul > 0:
        with cv.tr(a=bul):
            for xx in (360, 545, 730):
                cv.arrow(xx, y - h / 2 - 30, xx, y - h / 2 - 90 - 20 * bul, RED, 8, 22); cv.arrow(xx, y + h / 2 + 30, xx, y + h / 2 + 90 + 20 * bul, RED, 8, 22)
    cv.callout(150, 470, "elzáró", 150, y - 72, ap(t, 0.15, 0.5), dot=OK)
    cv.callout(420, 1080, "víz", 420, y + 30, ap(t, w("víz") - 0.1, 0.5), dot=WATER, fade=1 - ap(t, tm + 0.6, 0.2))
    cv.callout(420, 1080, "jég", 420, y + 30, ap(t, tm + 0.8, 0.4), dot=ICE2)
    if t > tsz + 0.4:
        with cv.pop(690, 1080, t, tsz + 0.5): cv.cross(690, 1080, 40)


def k3(cv, t, d, w):
    te, ta, tk, tl = w("elzárja"), w("ágat"), w("kinyitja"), w("leengedi")
    drain = ease((t - tl) / 1.9)
    k_world(cv, t, ice=0.0, water=1 - drain, valve=ease((t - te) / 0.6), tap_open=ease((t - tk) / 0.5), snow=0.35, therm=0.42,
            leak=clamp((t - tl) / 0.2) * (1 - clamp((t - tl - 1.9) / 0.4)))   # drains at the LOW point: drain hole of the underground valve
    cv.chip(300, 470, "fagy előtt", 34, icon=lambda cv, x, y, r: cv.snowflake(x, y, r, BLUE, 3), shadow=8)
    cv.callout(170, 1110, "elzáró", VX - 30, VY + 20, ap(t, te, 0.5), anchor="l")
    cv.callout(810, 880, "kerti ág", 655, 900, ap(t, ta - 0.1, 0.5))
    cv.callout(380, 560, "kerti csap", 520, 600, ap(t, tk, 0.5))
    cv.callout(905, 1110, "víztelenítő nyílás", NOZ[0] + 10, NOZ[1] + 4, ap(t, tl - 0.1, 0.5), anchor="r", dot=BLUE)
    if t > te + 0.5:
        with cv.pop(VX + 70, VY - 70, t, te + 0.5): cv.check(VX + 70, VY - 70, 28)
    if t > tl + 2.0:
        with cv.pop(470, 720, t, tl + 2.0): cv.check(470, 720, 34)


KX, KY, KG = 470, 870, 560        # k4 close-up valve


def k4(cv, t, d, w):
    tm, tt_, tk, tf = w("Megnézi"), w("teljesen"), w("különben"), w("folyamatosan")
    bad = ease((t - tk) / 0.5)
    sky(cv, KG); soil(cv, KG)
    # gravel pocket under the drain
    rnd = random.Random(11)
    for _ in range(40):
        x, y = KX + 70 + rnd.uniform(-60, 90), 1010 + rnd.uniform(0, 110); cv.circle(x, y, rnd.uniform(6, 12), fill=rgb("c4bcae"), stroke=rgb("9d968a"), sw=2)
    pipe(cv, [(PX0 - 10, KY), (KX - 80, KY)], outer=74, bore=40, bore_col=WATER)
    pipe(cv, [(KX + 80, KY), (PX1 + 10, KY)], outer=74, bore=40, bore_col=mix(rgb("f4f6f9"), WATER, bad * 0.7))
    # stem tube up to the surface + T key
    cv.rrect(KX - 22, KG - 6, 44, KY - 95 - KG + 6, 8, fill=CONC, stroke=INK, sw=SW2)
    cv.line([(KX, KG - 60), (KX, KY - 80)], INK, 8)
    cv.rrect(KX - 70, KG - 76, 140, 22, 11, fill=BLUE, stroke=INK, sw=SW2, shadow=6)
    # valve body
    cv.rrect(KX - 95, KY - 80, 190, 160, 34, fill=("lin", 0, KY - 80, 0, KY + 80, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW, shadow=12)
    # drain nozzle (downstream, bottom right)
    NX, NY = KX + 70, KY + 120
    cv.poly([(NX - 14, KY + 70), (NX + 14, KY + 70), (NX + 10, NY), (NX - 10, NY)], fill=METAL2, stroke=INK, sw=SW2)
    rot = math.pi / 2 - bad * math.pi * 0.17
    ball_valve(cv, KX, KY, 66, 1.0, col=mix(OK, RED, bad), label_rot=rot)
    if bad > 0:
        with cv.tr(a=bad):
            for k in range(5):   # leak flow through the gap and out of the drain
                u = (t * 0.9 + k / 5) % 1.0
                path = [(KX - 150, KY), (KX - 20, KY - 8), (KX + 20, KY + 8), (NX, KY + 70), (NX, NY)]
                x, y = ppoint(path, u); cv.circle(x, y, 7, fill=WATER, stroke=WATER2, sw=2)
            ripple_drops(cv, t, NX, NY + 4, NY + 110, rate=4.0, r=8, n=5)
            cv.shape(lambda c: (c.save(), c.translate(NX + 10, 1105), c.scale(1, 0.25), p_circle(c, 0, 0, 30 + 50 * clamp((t - tk) / 3)), c.restore()),
                     fill=WATER + (0.55,), stroke=WATER2, sw=2)
    cv.callout(220, 700, "föld alatti elzáró", KX - 60, KY - 70, ap(t, 0.1, 0.5))
    cv.callout(905, 1075, "víztelenítő nyílás", NX + 12, NY - 10, ap(t, tk - 0.1, 0.5), anchor="r", dot=RED)
    mx = lerp(760, KX + 10, ease((t - tm) / 0.8)); my = lerp(450, KY - 10, ease((t - tm) / 0.8))
    mag_a = ap(t, tm, 0.4) * (1 - ap(t, tk - 0.3, 0.3))
    if mag_a > 0: cv.magnifier(mx, my, 110, mag_a)
    if t > tt_:
        with cv.pop(760, 470, t, tt_, 0.4):
            cv.chip(760, 470, "teljesen zár?", 36, fg=WHITE, bg=BLUE, border=BLUE)
    if t > tf:
        with cv.pop(KX + 200, KY - 120, t, tf): cv.warn(KX + 200, KY - 120, 44, RED)


PG, PL, PR_ = 600, 270, 730        # k5 meter pit


def meter(cv, x, y, s=1.0, t=0.0, spin=True):
    cv.rrect(x - 90 * s, y - 40 * s, 180 * s, 84 * s, 18 * s, fill=("lin", 0, y - 40 * s, 0, y + 44 * s, [(0, rgb("5d7fd0")), (1, BLUE)]), stroke=INK, sw=SW, shadow=8)
    cv.circle(x, y - 46 * s, 54 * s, fill=("lin", 0, y - 100 * s, 0, y, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW)
    cv.circle(x, y - 46 * s, 40 * s, fill=WHITE, stroke=INK, sw=SW2)
    for k in range(8):
        a = k * math.pi / 4; cv.line([(x + 30 * s * math.cos(a), y - 46 * s + 30 * s * math.sin(a)), (x + 36 * s * math.cos(a), y - 46 * s + 36 * s * math.sin(a))], MUT, 2)
    a = t * 2.2 if spin else -0.6
    cv.line([(x, y - 46 * s), (x + 26 * s * math.cos(a), y - 46 * s + 26 * s * math.sin(a))], RED, 4); cv.circle(x, y - 46 * s, 5 * s, fill=INK, stroke=None)


def k5(cv, t, d, w):
    te, tf, th, tb = w("ellenőrzi"), w("fedelét"), w("hőszigeteli"), w("belülről")
    ins = ease((t - tb) / 0.8)
    sky(cv, PG); snowfall(cv, t, n=10, x0=110, x1=880, y0=PY0 + 110, y1=PG - 40, a=0.8)
    soil(cv, PG)
    cv.rrect(PL, PG, PR_ - PL, 1080 - PG, 0, fill=CONC, stroke=INK, sw=SW); cv.hatch(PL, PG, PR_ - PL, 1080 - PG, 16, (0, 0, 0, 0.1), 2)
    cv.rrect(PL + 30, PG + 8, PR_ - PL - 60, 1050 - PG - 8, 0, fill=("lin", 0, PG, 0, 1050, [(0, mix(rgb("eef3fb"), rgb("fff3dc"), ins)), (1, rgb("f6f7f9"))]), stroke=INK, sw=SW2)
    pipe(cv, [(PX0 - 10, 990), (PX1 + 10, 990)], outer=40, bore=16, bore_col=WATER)
    meter(cv, 500, 975, 1.0, t)
    # insulation under the lid (from inside)
    if ins > 0:
        y = lerp(800, PG + 6, ins)
        cv.rrect(PL + 34, y, PR_ - PL - 68, 56, 10, fill=("lin", 0, y, 0, y + 56, [(0, rgb("fbe3a2")), (1, rgb("f2c66a"))]), stroke=WARN, sw=SW2, shadow=6)
        for k in range(8): xx = PL + 64 + k * 46; cv.line([(xx, y + 10), (xx + 18, y + 46)], (178, 106, 0, 0.55), 3)
    cv.rrect(PL - 20, PG - 34, PR_ - PL + 40, 38, 10, fill=("lin", 0, PG - 34, 0, PG, [(0, CONC), (1, CONC2)]), stroke=INK, sw=SW, shadow=8)
    cv.rrect(480, PG - 52, 40, 20, 8, fill=METAL2, stroke=INK, sw=SW2)
    # cold arrows onto the lid
    for k, xx in enumerate((330, 500, 670)):
        u = (t * 0.8 + k * 0.33) % 1.0; y0 = 400 + 80 * u
        col = (35, 70, 168, 0.75 * clamp(u * 4) * clamp((1 - u) * 4))
        cv.arrow(xx, y0, xx, y0 + 70, col, 7, 20)
    if t > te:
        with cv.tr(a=ap(t, te, 0.3) * (1 - ap(t, th - 0.3, 0.3))): cv.magnifier(520, 925, 95)
    if t > tf: cv.rrect(PL - 26, PG - 40, PR_ - PL + 52, 50, 14, stroke=(31, 138, 76, 0.9 * (0.5 + 0.5 * math.sin((t - tf) * 7)) * (1 - ins)), sw=6)
    cv.callout(910, 860, "vízmérő akna", PR_ - 15, 900, ap(t, 0.15, 0.5), anchor="r")
    cv.callout(90, 1120, "vízmérő", 420, 960, ap(t, te, 0.5), anchor="l", dot=BLUE)
    cv.callout(910, 520, "hőszigetelés", PR_ - 60, PG + 34, ap(t, th, 0.5), anchor="r", dot=WARN)
    if t > th + 0.3:
        with cv.pop(PL + 40, PG - 80, t, th + 0.3): cv.check(PL + 40, PG - 80, 34)


def k6(cv, t, d, w):
    te, tc, tt_, tk = w("elfagy"), w("cseréjét"), w("felhasználó"), w("kifolyt")
    frz = ease((t - te) / 0.8)
    sky(cv, PY1)
    mx, my = 290, 820
    pipe(cv, [(PX0 - 10, my + 10), (mx - 120, my + 10)], outer=46, bore=20, bore_col=mix(WATER, ICE, frz))
    pipe(cv, [(mx + 120, my + 10), (470, my + 10)], outer=46, bore=20, bore_col=mix(WATER, ICE, frz))
    meter(cv, mx, my + 30, 1.6, t * (1 - frz), spin=True)
    if frz > 0:
        with cv.tr(a=frz):
            cv.rrect(mx - 150, my - 140, 300, 230, 40, fill=ICE + (0.55,), stroke=ICE2, sw=3)
            rnd = random.Random(2)
            for k in range(10): cv.crystal(mx + rnd.uniform(-125, 125), my + rnd.uniform(-115, 70), rnd.uniform(10, 18), k)
        cv.crack([(mx - 30, my - 80), (mx - 6, my - 58), (mx - 24, my - 36), (mx + 4, my - 14)], ease((t - te - 0.4) / 0.5), RED, 6)
    cv.callout(290, 500, "vízmérő", mx, my - 120, ap(t, 0.1, 0.5), dot=BLUE)
    # cost card
    a = ap(t, tc - 0.2, 0.45)
    if a > 0:
        with cv.tr(x=40 * (1 - a), a=a):
            x0, y0, x1, y1 = 520, 540, 900, 1070
            cv.rrect(x0, y0, x1 - x0, y1 - y0, 30, fill=WHITE, stroke=INK, sw=SW, shadow=16)
            cv.rrect(x0, y0, x1 - x0, 86, 30, fill=BLUE, stroke=None); cv.rrect(x0, y0 + 50, x1 - x0, 36, 0, fill=BLUE, stroke=None)
            cv.rrect(x0, y0, x1 - x0, y1 - y0, 30, stroke=INK, sw=SW)
            cv.text((x0 + x1) / 2, y0 + 44, "Számla", 38, WHITE, "x")
            for i, (lab, tt0) in enumerate((("vízmérő cseréje", tc), ("kifolyt víz", tk))):
                if t > tt0:
                    with cv.pop(x0 + 60, y0 + 150 + i * 110, t, tt0):
                        cv.coin(x0 + 60, y0 + 150 + i * 110, 32); cv.text(x0 + 108, y0 + 150 + i * 110, lab, 32, INK, "b", "l")
                    cv.line([(x0 + 30, y0 + 205 + i * 110), (x1 - 30, y0 + 205 + i * 110)], (74, 83, 97, 0.25), 2)
            if t > tt_:
                s = back((t - tt_) / 0.35, 2.5) if t - tt_ < 0.35 else 1
                with cv.tr(s=lerp(1.6, 1.0, s) if s < 1 else 1.0, rot=-0.12, a=clamp((t - tt_) / 0.15), ox=(x0 + x1) / 2, oy=y1 - 100):
                    cv.rrect((x0 + x1) / 2 - 165, y1 - 160, 330, 120, 18, fill=(192, 57, 43, 0.08), stroke=RED, sw=6)
                    cv.text((x0 + x1) / 2, y1 - 122, "A FELHASZNÁLÓ", 34, RED, "x"); cv.text((x0 + x1) / 2, y1 - 78, "FIZETI", 34, RED, "x")


# ================================================================ shared closing twist (phone + Cégprofil + 1 hét)
def phone_icon(cv, x, y, r, col=WHITE):
    c = cv.c; c.save(); c.translate(x, y); c.rotate(-0.6)
    c.restore()
    c.save(); c.translate(x, y)
    c.new_sub_path(); c.arc(r * 0.55, -r * 0.55, r * 1.05, math.radians(100), math.radians(170))
    cv.src(col); c.set_line_width(r * 0.42); c.set_line_cap(1); c.stroke()
    for a in (100, 170):
        aa = math.radians(a); p_circle(c, r * 0.55 + r * 1.05 * math.cos(aa), -r * 0.55 + r * 1.05 * math.sin(aa), r * 0.32); c.fill()
    c.restore()


TRADE = "szerelő"
BIZ = "Tóth Vízszerelés"
ICON = "drop"


def tw(cv, t, d, w):
    tw_, tg, th = w("weboldal"), w("Google"), w("1")
    sky(cv, PY1)
    a = ap(t, 0.0, 0.5)
    px, py, pw, ph = lerp(320, 120, ease((t - tw_ + 0.25) / 0.6)), 430, 360, 700
    with cv.tr(y=80 * (1 - a), a=a):
        cv.rrect(px, py, pw, ph, 54, fill=INK, stroke=INK, sw=SW, shadow=20)
        sx, sy, sw_, sh_ = px + 16, py + 16, pw - 32, ph - 32
        cv.rrect(sx, sy, sw_, sh_, 40, fill=WHITE, stroke=None)
        cv.rrect(px + pw / 2 - 50, py + 26, 100, 22, 11, fill=INK, stroke=None)
        sa = 1 - ap(t, tw_ - 0.3, 0.35)           # search screen first: the customer is looking for a tradesperson
        if sa > 0:
            with cv.tr(a=sa):
                cv.rrect(sx + 20, sy + 70, sw_ - 40, 64, 32, fill=WHITE, stroke=MUT, sw=SW2, shadow=6)
                cv.circle(sx + 56, sy + 100, 12, stroke=MUT, sw=4); cv.line([(sx + 65, sy + 109), (sx + 75, sy + 119)], MUT, 5)
                n = int(len(TRADE) * clamp((t - 0.35) / 0.9)); cv.text(sx + 86, sy + 102, TRADE[:n], 28, INK, "s", "l")
                if int(t * 2.5) % 2 == 0: cv.line([(sx + 90 + cv.tw(TRADE[:n], 28, "s"), sy + 86), (sx + 90 + cv.tw(TRADE[:n], 28, "s"), sy + 118)], BLUE, 3)
                scroll = 70 * max(0.0, t - 1.6)          # results keep scrolling while the customer looks
                cv.c.save(); cv.c.rectangle(sx, sy + 150, sw_, sh_ - 150); cv.c.clip()
                for k in range(9):
                    ra = ap(t, 1.2 + k * 0.15, 0.3)
                    yy = sy + 170 + k * 120 - scroll
                    if yy > sy + sh_ or yy < sy + 40: continue
                    with cv.tr(a=ra):
                        cv.rrect(sx + 20, yy, sw_ - 40, 100, 18, fill=rgb("f3f5f9"), stroke=None)
                        cv.rrect(sx + 40, yy + 22, 150, 16, 8, fill=rgb("c9d1de"), stroke=None)
                        cv.rrect(sx + 40, yy + 54, 220, 12, 6, fill=rgb("dde3ee"), stroke=None)
                cv.c.restore()
                tm_ = w("megtaláljon")
                if t > tm_:
                    pq = 1 + 0.1 * math.sin((t - tm_) * 7)
                    with cv.pop(sx + sw_ - 50, sy + 180, t, tm_):
                        with cv.tr(s=pq, ox=sx + sw_ - 50, oy=sy + 180):
                            cv.circle(sx + sw_ - 50, sy + 180, 34, fill=BLUE, stroke=WHITE, sw=5, shadow=8); cv.text(sx + sw_ - 50, sy + 178, "?", 44, WHITE, "x")
        def el(k, t0):
            return ap(t, tw_ - 0.25 + k * 0.15, 0.35)
        f = el(0, 0)
        with cv.tr(a=f):
            cv.c.save(); p_rrect(cv.c, sx, sy, sw_, sh_, 40); cv.c.clip(); cv.rrect(sx, sy, sw_, 140, 0, fill=BLUE, stroke=None); cv.c.restore()
            bs = 30
            while bs > 18 and cv.tw(BIZ, bs, "x") > sw_ - 40: bs -= 1      # long business names shrink to fit the phone screen
            cv.text(px + pw / 2, sy + 95, BIZ, bs, WHITE, "x")
        with cv.tr(a=el(1, 0)):
            cv.rrect(sx + 24, sy + 170, sw_ - 48, 150, 20, fill=("lin", 0, sy + 170, 0, sy + 320, [(0, SOFT), (1, rgb("d5def5"))]), stroke=None)
            hx, hy = sx + sw_ / 2, sy + 250
            cv.poly([(hx - 70, hy - 5), (hx, hy - 62), (hx + 70, hy - 5)], stroke=BLUE, sw=12, closed=False)
            cv.poly([(hx - 50, hy - 18), (hx - 50, hy + 50), (hx + 50, hy + 50), (hx + 50, hy - 18)], stroke=BLUE, sw=12, closed=False)
            if ICON == "flame":
                from scenes_r import flame
                flame(cv, hx, hy + 20, 24)
            elif ICON == "wall":
                for k, (bx, by) in enumerate(((-24, 32), (8, 32), (-8, 12))): cv.rrect(hx + bx - 14, hy + by - 8, 30, 16, 3, fill=WARM2, stroke=None)
            elif ICON == "bolt":        # lightning bolt (electrician)
                cv.poly([(hx + 6, hy - 6), (hx - 18, hy + 26), (hx - 2, hy + 26), (hx - 8, hy + 50), (hx + 18, hy + 14), (hx + 2, hy + 14)], fill=rgb("f2c400"), stroke=INK, sw=2)
            elif ICON == "roof":        # roof tiles over the house outline
                for k in range(4):
                    cv.circle(hx - 33 + k * 22, hy - 20 - (k % 2) * 0, 11, fill=WARM2, stroke=None)
                cv.rrect(hx - 24, hy + 14, 48, 10, 4, fill=WARM2, stroke=None)
            elif ICON == "window":      # small window grid
                cv.rrect(hx - 22, hy - 2, 44, 44, 4, fill=WHITE, stroke=BLUE, sw=5)
                cv.line([(hx, hy - 2), (hx, hy + 42)], BLUE, 4); cv.line([(hx - 22, hy + 20), (hx + 22, hy + 20)], BLUE, 4)
            else:
                cv.drop(hx, hy + 20, 15)
        with cv.tr(a=el(2, 0)):
            for k, ww in enumerate((0.8, 0.62, 0.7)): cv.rrect(sx + 24, sy + 350 + k * 34, (sw_ - 48) * ww, 16, 8, fill=rgb("dde3ee"), stroke=None)
        th_ = w("hívásgombbal")
        bf = ap(t, th_ - 0.15, 0.4)
        if bf > 0:
            pul = 1 + 0.04 * math.sin(max(0, t - th_) * 8) * clamp((t - th_) / 0.3)
            with cv.pop(px + pw / 2, sy + 520, t, th_ - 0.15):
                with cv.tr(s=pul, ox=px + pw / 2, oy=sy + 520):
                    cv.rrect(sx + 30, sy + 475, sw_ - 60, 92, 46, fill=("lin", 0, sy + 475, 0, sy + 567, [(0, rgb("27a35c")), (1, OK)]), stroke=INK, sw=SW2, shadow=10)
                    phone_icon(cv, sx + 92, sy + 521, 24); cv.text(sx + 130, sy + 521, "Hívás", 40, WHITE, "x", "l")
            ra = t - th_ - 0.35
            if 0 < ra < 0.7:
                r = 20 + 90 * ra; cv.circle(px + pw / 2 + 40, sy + 530, r, fill=(35, 70, 168, 0.25 * (1 - ra / 0.7)), stroke=(35, 70, 168, 0.8 * (1 - ra / 0.7)), sw=5)
    # Google Cégprofil card
    if t > tg - 0.15:
        with cv.pop(715, 640, t, tg - 0.15, 0.45):
            x0, y0, x1, y1 = 530, 470, 900, 850
            cv.rrect(x0, y0, x1 - x0, y1 - y0, 30, fill=WHITE, stroke=INK, sw=SW, shadow=16)
            cv.c.save(); p_rrect(cv.c, x0, y0, x1 - x0, 250, 30); cv.c.clip()
            cv.rrect(x0, y0, x1 - x0, 250, 0, fill=rgb("eaf1e6"), stroke=None)
            for pts, wd in (([(x0, y0 + 180), (x1, y0 + 90)], 22), ([(x0 + 120, y0), (x0 + 210, y0 + 250)], 18), ([(x0 + 260, y0), (x1, y0 + 200)], 14)):
                cv.line(pts, WHITE, wd); cv.line(pts, rgb("d8dde6"), 2)
            cv.c.restore()
            cv.rrect(x0, y0, x1 - x0, y1 - y0, 30, stroke=INK, sw=SW)
            pd = ease((t - tg) / 0.5); pyy = lerp(y0 + 40, y0 + 130, pd)
            cv.shape(lambda c: (c.save(), c.translate(715, y0 + 168), c.scale(1, 0.3), p_circle(c, 0, 0, 22 * pd), c.restore()), fill=(0, 0, 0, 0.2), stroke=None)
            cv.shape(lambda c: (c.save(), c.translate(715, pyy), c.scale(1, -1), p_drop(c, 0, 0, 30), c.restore()), fill=RED, stroke=INK, sw=SW2)
            cv.circle(715, pyy, 11, fill=WHITE, stroke=None)
            cv.text(715, y0 + 300, "Google Cégprofil", 36, INK, "x")
            cv.rrect(x0 + 40, y0 + 336, x1 - x0 - 80, 14, 7, fill=rgb("dde3ee"), stroke=None)
    if t > th - 0.1:
        with cv.pop(715, 1000, t, th - 0.1, 0.45, 2.4):
            cv.circle(715, 1000, 110, fill=("lin", 0, 890, 0, 1110, [(0, rgb("27a35c")), (1, OK)]), stroke=WHITE, sw=8, shadow=16)
            cv.circle(715, 1000, 92, stroke=(255, 255, 255, 0.6), sw=3)
            cv.text(715, 990, "1 hét", 52, WHITE, "x"); cv.text(715, 1046, "alatt", 30, WHITE, "s")


SHARED = {"tw": tw}
SHARED_POPS = {"tw": []}
SHARED_SFX = {"tw": [("ding", "1", 0.15, 0.12)]}

VIDEOS = {
    "K": dict(topic="Kerti csap fagyban", trade="vízszerelő", biz="Tóth Vízszerelés", keys=["k1", "k2", "k3", "k4", "k5", "k6"],
              beats=dict(k1=k1, k2=k2, k3=k3, k4=k4, k5=k5, k6=k6),
              pops=dict(k1=[("EL VOLT ZÁRVA?", "pedig")], k2=[("NEM ELÉG", "elég"), ("SZÉTFESZÍTI", "szétfeszíti")],
                        k3=[("ELZÁRJA", "elzárja"), ("KINYITJA", "kinyitja"), ("LEENGEDI", "leengedi")],
                        k4=[("TELJESEN ZÁR?", "teljesen"), ("ELFOLYIK", "elfolyik")],
                        k5=[("HŐSZIGETELI", "hőszigeteli")], k6=[("A FELHASZNÁLÓ FIZETI", "felhasználó")]),
              sfx=dict(k1=[("crunch", "Szétfagyott", 0.2, 0.15)], k2=[("crunch", "szétfeszíti", 0.35, 0.18)],
                       k3=[("click", "elzárja", 0.1, 0.3), ("click", "kinyitja", 0.1, 0.3)], k4=[], k5=[], k6=[("tap", "felhasználó", 0.0, 0.2)])),
}

from scenes_r import R_VIDEO  # noqa: E402
VIDEOS["R"] = R_VIDEO
from scenes_b import B_VIDEO  # noqa: E402
VIDEOS["B"] = B_VIDEO
from scenes_c import C_VIDEO  # noqa: E402
VIDEOS["C"] = C_VIDEO
from scenes_j import J_VIDEO  # noqa: E402
VIDEOS["J"] = J_VIDEO
from scenes_p import P_VIDEO  # noqa: E402
VIDEOS["P"] = P_VIDEO
from scenes_g import G_VIDEO  # noqa: E402
VIDEOS["G"] = G_VIDEO
from scenes_f import F_VIDEO  # noqa: E402
VIDEOS["F"] = F_VIDEO
from scenes_e import E_VIDEO  # noqa: E402
VIDEOS["E"] = E_VIDEO
from scenes_h import H_VIDEO  # noqa: E402
VIDEOS["H"] = H_VIDEO
from scenes_t import T_VIDEO  # noqa: E402
VIDEOS["T"] = T_VIDEO
from scenes_v import V_VIDEO  # noqa: E402
VIDEOS["V"] = V_VIDEO
from scenes_a import A_VIDEO  # noqa: E402
VIDEOS["A"] = A_VIDEO
from scenes_q import Q_VIDEO  # noqa: E402
VIDEOS["Q"] = Q_VIDEO
from scenes_s import S_VIDEO  # noqa: E402
VIDEOS["S"] = S_VIDEO
from scenes_u import U_VIDEO  # noqa: E402
VIDEOS["U"] = U_VIDEO
from scenes_l import L_VIDEO  # noqa: E402
VIDEOS["L"] = L_VIDEO
from scenes_d import D_VIDEO  # noqa: E402
VIDEOS["D"] = D_VIDEO
from scenes_u2 import U2_VIDEO  # noqa: E402
VIDEOS["U2"] = U2_VIDEO
from scenes_l2 import L2_VIDEO  # noqa: E402
VIDEOS["L2"] = L2_VIDEO
from scenes_d2 import D2_VIDEO  # noqa: E402
VIDEOS["D2"] = D2_VIDEO
from scenes_vy import VY_VIDEO  # noqa: E402
VIDEOS["VY"] = VY_VIDEO
from scenes_er import ER_VIDEO  # noqa: E402
VIDEOS["ER"] = ER_VIDEO
from scenes_vy2 import VZ_VIDEO  # noqa: E402
VIDEOS["VZ"] = VZ_VIDEO
from scenes_dm import DM_VIDEO  # noqa: E402
VIDEOS["DM"] = DM_VIDEO
from scenes_dm6 import DM6_VIDEO  # noqa: E402
VIDEOS["DM6"] = DM6_VIDEO
from scenes_dm7 import DM7_VIDEO  # noqa: E402
VIDEOS["DM7"] = DM7_VIDEO
from scenes_ew import EW_VIDEO  # noqa: E402
VIDEOS["EW"] = EW_VIDEO
