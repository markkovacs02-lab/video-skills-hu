"""Shared pieces for the 'szakmai-tipp-reel' template (one continuously building section): yellow label plates,
red fault rings, the KÉSZ badge, and a small helper to fade a state in and out on the global clock."""
import math
from lib import *

YEL = rgb("ffd600")


def plate(cv, x, y, text, ax, ay, a=1.0, anchor="c", size=30):
    """yellow label plate with a leader to the element that has just gone in."""
    if a <= 0: return
    cv.callout(x, y, text, ax, ay, 1.0, size=size, fg=INK, bg=YEL, border=INK, anchor=anchor, dot=INK, fade=min(1.0, a))   # label + leader together


def ring(cv, x, y, r, a=1.0, t=0.0):
    """red fault circle, gently pulsing."""
    if a <= 0: return
    rr = r * (1 + 0.06 * math.sin(t * 6))
    c = cv.c; c.new_sub_path(); c.arc(x, y, rr, 0, 2 * math.pi); cv.src(RED + (a,)); c.set_line_width(6); c.stroke()


def kesz(cv, x, y, a=1.0, t=0.0):
    """KÉSZ badge for the 'Kész a X.' line."""
    if a <= 0: return
    with cv.tr(a=a, s=0.6 + 0.4 * back(min(1.0, a)), ox=x, oy=y):
        cv.chip(x, y, "KÉSZ", 40, fg=WHITE, bg=OK, border=OK, anchor="r")
        cv.check(x - 200, y, 30)


def win(t, t0, t1, fin=0.4, fout=0.4):
    """0..1 envelope: fades in at t0, out at t1."""
    return ap(t, t0, fin) * (1 - ap(t, t1, fout))
