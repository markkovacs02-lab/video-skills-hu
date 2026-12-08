"""Shared props for the second batch of tip reels (flat 2D, no hands)."""
import math, random
from lib import *
from scenes_r import wall, flame, FLOOR


def person(cv, x, y, s=1.0, col=BLUE, walk=0.0):
    """flat pictogram person, feet at (x, y)."""
    sw = math.sin(walk * 6) * 0.35
    for k, a in ((-1, sw), (1, -sw)):
        cv.line([(x + k * 14 * s, y - 110 * s), (x + k * 14 * s + math.sin(a) * 60 * s, y)], col, 22 * s)
    cv.rrect(x - 40 * s, y - 230 * s, 80 * s, 130 * s, 36 * s, fill=col, stroke=None, shadow=10)
    for k, a in ((-1, -sw), (1, sw)):
        cv.line([(x + k * 40 * s, y - 210 * s), (x + k * 48 * s + math.sin(a) * 30 * s, y - 130 * s)], col, 18 * s)
    cv.circle(x, y - 270 * s, 34 * s, fill=col, stroke=None)


def phone(cv, x, y, s=1.0, waves=0.0, t=0.0):
    cv.rrect(x - 40 * s, y - 75 * s, 80 * s, 150 * s, 16 * s, fill=INK, stroke=INK, sw=SW2, shadow=8)
    cv.rrect(x - 32 * s, y - 62 * s, 64 * s, 118 * s, 10 * s, fill=("lin", 0, y - 60, 0, y + 60, [(0, SOFT), (1, rgb("d5def5"))]), stroke=None)
    if waves > 0:
        for k in range(3):
            u = (t * 1.2 + k / 3) % 1.0
            c = cv.c; c.new_sub_path(); c.arc(x + 40 * s, y - 70 * s, (30 + 50 * u) * s, -1.2, 0.2)
            cv.src(BLUE + (waves * (1 - u),)); c.set_line_width(5); c.stroke()


def light_switch(cv, x, y, s=1.0, on=0.0):
    cv.rrect(x - 50 * s, y - 70 * s, 100 * s, 140 * s, 14 * s, fill=WHITE, stroke=INK, sw=SW, shadow=8)
    cv.rrect(x - 26 * s, y - 44 * s, 52 * s, 88 * s, 8 * s, fill=rgb("eef1f6"), stroke=INK, sw=SW2)
    yy = y - 18 * s + 36 * s * on
    cv.rrect(x - 22 * s, yy - 20 * s, 44 * s, 40 * s, 6 * s, fill=METAL, stroke=INK, sw=2)


def matches(cv, x, y, s=1.0):
    cv.rrect(x - 60 * s, y - 30 * s, 120 * s, 60 * s, 8 * s, fill=rgb("e9c99a"), stroke=INK, sw=SW2, shadow=8)
    cv.rrect(x - 50 * s, y - 18 * s, 100 * s, 36 * s, 4 * s, fill=RED, stroke=None)
    for k in range(3):
        cv.line([(x - 30 * s + k * 26 * s, y - 30 * s), (x - 20 * s + k * 26 * s, y - 90 * s)], rgb("e6c08c"), 7 * s)
        cv.circle(x - 20 * s + k * 26 * s, y - 92 * s, 7 * s, fill=RED, stroke=INK, sw=2)


def spark(cv, x, y, r, t=0.0, a=1.0):
    with cv.tr(a=a):
        pts = []
        for k in range(16):
            ang = k * math.pi / 8 + t * 3; rr = r * (1.0 if k % 2 == 0 else 0.42) * (1 + 0.1 * math.sin(t * 20 + k))
            pts.append((x + rr * math.cos(ang), y + rr * math.sin(ang)))
        cv.poly(pts, fill=rgb("ffd84a"), stroke=WARN, sw=3)


def burst(cv, x, y, r, t=0.0, a=1.0):
    """stylised ignition burst (no gore): layered star in amber/orange/red."""
    with cv.tr(a=a):
        for rr, col in ((1.0, RED), (0.75, WARM2), (0.5, rgb("ffd84a"))):
            pts = [(x + r * rr * (1 if k % 2 == 0 else 0.6) * math.cos(k * math.pi / 9 + t), y + r * rr * (1 if k % 2 == 0 else 0.6) * math.sin(k * math.pi / 9 + t)) for k in range(18)]
            cv.poly(pts, fill=col, stroke=None)


def smell_lines(cv, t, x0, y0, x1, y1, a=1.0, col=(120, 140, 70), n=6):
    """gas smell: wavy rising lines (stylised odour, not smoke)."""
    for k in range(n):
        u = (t * 0.4 + k / n) % 1.0
        x = lerp(x0, x1, (k + 0.5) / n) + 30 * math.sin(t + k)
        y = lerp(y1, y0, u)
        pts = [(x + 12 * math.sin(j * 0.9 + t * 4 + k), y - j * 10) for j in range(8)]
        cv.line(pts, col + (a * 0.8 * clamp(u * 4) * clamp((1 - u) * 4),), 4)


def gas_valve(cv, x, y, closed, t=0.0, pipe_len=360, down_to=None):
    """yellow-handle gas ball valve on a horizontal pipe; closed: handle ACROSS the pipe (perpendicular).
    The pipe runs off the right edge; on the left it turns down into the floor (down_to) so it never ends in mid-air."""
    pts = [(PX1 + 20, y), (x - pipe_len / 2, y)] + ([(x - pipe_len / 2, down_to)] if down_to else [])
    cv.line(pts, INK, 34); cv.line(pts, METAL2, 24)
    cv.rrect(x - 46, y - 34, 92, 68, 14, fill=("lin", 0, y - 34, 0, y + 34, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW, shadow=8)
    ang = closed * math.pi / 2          # 0 = along the pipe (open), 90 deg = across (closed)
    with cv.tr(rot=-ang, ox=x, oy=y - 40):          # short, flat yellow lever
        cv.rrect(x - 6, y - 47, 84, 14, 6, fill=rgb("f2c400"), stroke=INK, sw=SW2, shadow=6)
    cv.circle(x, y - 40, 12, fill=METAL, stroke=INK, sw=2)
    if 0.02 < closed < 0.98:
        c = cv.c; c.new_sub_path(); c.arc_negative(x, y - 40, 150, -0.1, -1.3); cv.src(BLUE); c.set_line_width(6); c.stroke()


def calendar_chip(cv, x, y, txt, size=34):
    def ic(cv, cx, cy, r):
        cv.rrect(cx - r, cy - r * 0.8, 2 * r, 1.8 * r, 4, fill=WHITE, stroke=BLUE, sw=3)
        cv.rrect(cx - r, cy - r * 0.8, 2 * r, r * 0.5, 3, fill=BLUE, stroke=None)
    cv.chip(x, y, txt, size, icon=ic)


def magnify_check(cv, t, items, x0=575, y0=520, w=335):
    """checklist card: items = [(label, t_tick)]"""
    cv.rrect(x0, y0, w, 110 + 110 * len(items), 24, fill=WHITE, stroke=INK, sw=SW, shadow=14)
    cv.rrect(x0 + w / 2 - 40, y0 - 18, 80, 36, 10, fill=METAL2, stroke=INK, sw=SW2)
    for i, (lab, t0) in enumerate(items):
        yy = y0 + 100 + i * 110
        cv.rrect(x0 + 26, yy - 24, 48, 48, 10, fill=WHITE, stroke=INK, sw=SW2)
        cv.text(x0 + 88, yy, lab, 28, INK, "b", "l")
        if t > t0 + 0.2:
            with cv.pop(x0 + 50, yy, t, t0 + 0.2): cv.line([(x0 + 36, yy), (x0 + 48, yy + 14), (x0 + 68, yy - 16)], OK, 8)


def hob(cv, x, y, t, flames=0.0, w=360):
    cv.rrect(x - w / 2, y, w, 230, 16, fill=WHITE, stroke=INK, sw=SW, shadow=12)
    cv.rrect(x - w / 2, y, w, 30, 10, fill=rgb("2b313b"), stroke=None)
    for k in range(4): cv.circle(x - w / 2 + 50 + k * (w - 100) / 3, y + 190, 12, fill=WHITE, stroke=INK, sw=2)
    for k, bx in enumerate((x - w / 4, x + w / 4)):
        cv.rrect(bx - 60, y - 10, 120, 14, 6, fill=INK, stroke=None)
        if flames > 0:
            for j in range(5):
                fl = 1 + 0.25 * math.sin(t * 14 + j + k)
                fx = bx - 44 + j * 22
                cv.shape(lambda c, fx=fx, fl=fl: (c.move_to(fx - 8, y - 10), c.curve_to(fx - 8, y - 30 * fl * flames, fx, y - 40 * fl * flames, fx, y - 46 * fl * flames),
                                                   c.curve_to(fx, y - 40 * fl * flames, fx + 8, y - 30 * fl * flames, fx + 8, y - 10), c.close_path()),
                         fill=("lin", 0, y - 46, 0, y - 10, [(0, rgb("9ec3ff")), (1, rgb("2f63c9"))]), stroke=None)


def wall_boiler2(cv, x0, y0, w=230, h=360, t=0.0):
    cv.rrect(x0, y0, w, h, 28, fill=("lin", 0, y0, 0, y0 + h, [(0, WHITE), (1, rgb("eef1f6"))]), stroke=INK, sw=SW, shadow=14)
    cv.rrect(x0 + 26, y0 + 44, w - 52, 64, 12, fill=INK, stroke=None)
    flame(cv, x0 + 62, y0 + 76, 18)
    cv.rrect(x0 + w / 2 - 20, PY0 - 20, 40, y0 - PY0 + 24, 8, fill=("lin", x0, 0, x0 + w, 0, [(0, METAL), (1, METAL2)]), stroke=INK, sw=SW2)   # flue runs off the top (no open end in the room)
    for xx in (x0 + 50, x0 + 100, x0 + w - 100, x0 + w - 50):
        cv.rrect(xx - 8, y0 + h - 4, 16, FLOOR - y0 - h + 4, 6, fill=METAL2, stroke=INK, sw=2)


def window_open(cv, x0, y0, w, h, op=0.0):
    """tilt-in sash: the top comes into the room and leaves a visible opening along the top."""
    cv.rrect(x0 - 16, y0 - 16, w + 32, h + 32, 8, fill=WHITE, stroke=INK, sw=SW, shadow=8)
    gap = 0.22 * h * op
    if op > 0: cv.rrect(x0, y0, w, gap + 6, 0, fill=rgb("cfdff6"), stroke=INK, sw=2)
    cv.poly([(x0 - 12 * op, y0 + gap), (x0 + w + 12 * op, y0 + gap), (x0 + w, y0 + h), (x0, y0 + h)],
            fill=("lin", 0, y0, 0, y0 + h, [(0, rgb("cfe0f7")), (1, rgb("b9d1f0"))]), stroke=INK, sw=SW2)
    px, py = x0 + w - 18, y0 + gap + (h - gap) / 2 - 16          # handle: down = closed, up = tilt
    with cv.tr(rot=math.pi * op, ox=px, oy=py):
        cv.rrect(px - 7, py - 5, 14, 64, 6, fill=WHITE, stroke=INK, sw=2)
    cv.circle(px, py, 9, fill=WHITE, stroke=INK, sw=2)


def flow_arrows(cv, t, x0, y0, x1, y1, a=1.0, n=4, col=BLUE, spread=120, speed=0.8):
    ang = math.atan2(y1 - y0, x1 - x0); nx, ny = -math.sin(ang), math.cos(ang)
    for k in range(n):
        u = (t * speed + k / n) % 1.0; off = (k - (n - 1) / 2) * spread / max(1, n - 1)
        px, py = lerp(x0, x1, u) + nx * off, lerp(y0, y1, u) + ny * off
        L = 40
        cv.arrow(px, py, px + math.cos(ang) * L, py + math.sin(ang) * L, col + (a * clamp(u * 5) * clamp((1 - u) * 5),), 6, 16)


def hatched_gas(cv, t, cx, cy, s, a=1.0, label=None, seed=3):
    """invisible / toxic gas drawn as dashed hatched lobes (never as black smoke)."""
    from scenes_c import co_cloud
    co_cloud(cv, t, cx, cy, s, a=a, seed=seed)


def window_turn(cv, x0, y0, w, h, op=0.0, t=0.0):
    """casement fully opened (turn position): the sash swings into the room on the left hinge, the opening shows outside;
    the handle on the free edge is HORIZONTAL when turned (down = closed)."""
    cv.rrect(x0 - 16, y0 - 16, w + 32, h + 32, 8, fill=WHITE, stroke=INK, sw=SW, shadow=8)
    cv.rrect(x0, y0, w, h, 0, fill=("lin", 0, y0, 0, y0 + h, [(0, rgb("e3ecfa")), (1, rgb("cddcf3"))]), stroke=INK, sw=2)
    sw_ = w * (1 - 0.72 * op); dy = 26 * op          # foreshortened sash, its free edge comes towards the viewer
    sash = [(x0, y0), (x0 + sw_, y0 - dy), (x0 + sw_, y0 + h + dy), (x0, y0 + h)]
    cv.poly(sash, fill=("lin", 0, y0, 0, y0 + h, [(0, rgb("cfe0f7")), (1, rgb("b9d1f0"))]), stroke=INK, sw=SW2)
    px, py = x0 + sw_ - 16, y0 + h / 2 - 10
    with cv.tr(rot=math.pi / 2 * op, ox=px, oy=py):
        cv.rrect(px - 7, py - 5, 14, 60, 6, fill=WHITE, stroke=INK, sw=2)
    cv.circle(px, py, 9, fill=WHITE, stroke=INK, sw=2)
