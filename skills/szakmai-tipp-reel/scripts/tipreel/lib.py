"""Flat 2D vector toolkit (pycairo) for the SajatBrand tip reels. Frame coords 1080x1920; diagrams live in the white panel."""
import math, os, random
H0 = os.path.dirname(os.path.abspath(__file__))
os.environ["FONTCONFIG_FILE"] = f"{H0}/fonts.conf"
import cairo
import numpy as np
from PIL import Image, ImageFilter

W, H = 1080, 1920
PX0, PY0, PX1, PY1, PR = 60, 300, 940, 1200, 44          # white diagram panel (right edge < 0.88 W)
CXP = 500


def rgb(h): h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


BLUE, SOFT, INK, MUT = rgb("2346a8"), rgb("e9eefb"), rgb("111418"), rgb("4a5361")
OK, WARN, RED = rgb("1f8a4c"), rgb("b26a00"), rgb("c0392b")
WHITE = (255, 255, 255)
WATER, WATER2 = rgb("4f86e8"), rgb("2f63c9")
ICE, ICE2 = rgb("d8ecff"), rgb("8fc3f7")
METAL, METAL2 = rgb("d3dae4"), rgb("8f9bab")
SOIL, SOIL2 = rgb("efe5d4"), rgb("dccbb0")
CONC, CONC2 = rgb("d9dce1"), rgb("b9bec7")
WARM, WARM2 = rgb("f6b25a"), rgb("e0782f")
SW = 5          # standard outline
SW2 = 3         # detail outline


def clamp(x): return min(1.0, max(0.0, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, k=1.8): x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2
def ap(t, t0, d=0.35): return eo((t - t0) / d)
def lerp(a, b, f): return a + (b - a) * f
def mix(c1, c2, f): return tuple(lerp(a, b, clamp(f)) for a, b in zip(c1, c2))


# ---------------------------------------------------------------- path helpers (take a cairo context)
def p_rrect(c, x, y, w, h, r):
    r = min(r, w / 2, h / 2); c.new_sub_path()
    c.arc(x + w - r, y + r, r, -math.pi / 2, 0); c.arc(x + w - r, y + h - r, r, 0, math.pi / 2)
    c.arc(x + r, y + h - r, r, math.pi / 2, math.pi); c.arc(x + r, y + r, r, math.pi, 1.5 * math.pi); c.close_path()


def p_circle(c, x, y, r): c.new_sub_path(); c.arc(x, y, r, 0, 2 * math.pi); c.close_path()


def p_poly(c, pts, closed=True):
    c.move_to(*pts[0])
    for p in pts[1:]: c.line_to(*p)
    if closed: c.close_path()


def p_drop(c, x, y, r):
    """teardrop, tip up, centre of the round part at (x, y)."""
    c.move_to(x, y - r * 2.1); c.curve_to(x + r * 0.35, y - r * 1.3, x + r, y - r * 0.6, x + r, y)
    c.arc(x, y, r, 0, math.pi); c.curve_to(x - r, y - r * 0.6, x - r * 0.35, y - r * 1.3, x, y - r * 2.1); c.close_path()


def plen(pts): return sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))


def ppart(pts, f0, f1):
    """sub-polyline between length fractions f0..f1."""
    L = plen(pts); a, b = L * clamp(f0), L * clamp(f1); out = []; acc = 0
    for p, q in zip(pts, pts[1:]):
        s = math.dist(p, q)
        if s == 0: continue
        lo, hi = max(a, acc), min(b, acc + s)
        if lo <= hi:
            u, v = (lo - acc) / s, (hi - acc) / s
            P = (lerp(p[0], q[0], u), lerp(p[1], q[1], u)); Q = (lerp(p[0], q[0], v), lerp(p[1], q[1], v))
            if not out or math.dist(out[-1], P) > 0.01: out.append(P)
            out.append(Q)
        acc += s
    return out


def ppoint(pts, f):
    q = ppart(pts, 0, f); return q[-1] if q else pts[0]


# ---------------------------------------------------------------- canvas
class Canvas:
    """main ARGB surface + quarter-res shadow surface (blurred later); both share transforms."""

    def __init__(self, clip=True):
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H); self.c = cairo.Context(self.s)
        self.ss = cairo.ImageSurface(cairo.FORMAT_ARGB32, W // 4, H // 4); self.sc = cairo.Context(self.ss); self.sc.scale(0.25, 0.25)
        self.al = [1.0]
        self.boxes = []        # label chip boxes drawn this frame (device coords) and leader segments, for the QA overlap check
        self.leaders = []
        for c in (self.c, self.sc):
            c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
            if clip: p_rrect(c, PX0, PY0, PX1 - PX0, PY1 - PY0, PR); c.clip()

    # transforms / alpha group
    class _T:
        def __init__(s, cv, x, y, sc, rot, a, ox, oy): s.cv, s.args = cv, (x, y, sc, rot, a, ox, oy)

        def __enter__(s):
            x, y, sc, rot, a, ox, oy = s.args; cv = s.cv
            for c in (cv.c, cv.sc):
                c.save(); c.translate(ox + x, oy + y); c.rotate(rot); c.scale(sc, sc); c.translate(-ox, -oy)
            if a < 0.999: cv.c.push_group()
            cv.al.append(cv.al[-1] * a); return cv

        def __exit__(s, *e):
            cv = s.cv; a = s.args[4]; cv.al.pop()
            if a < 0.999: cv.c.pop_group_to_source(); cv.c.paint_with_alpha(max(0.0, a))
            cv.c.restore(); cv.sc.restore()

    def tr(self, x=0, y=0, s=1.0, rot=0.0, a=1.0, ox=0, oy=0): return Canvas._T(self, x, y, s, rot, a, ox, oy)

    def pop(self, x, y, t, t0, d=0.4, k=1.8):
        """pop-in about (x, y) starting at t0."""
        u = (t - t0) / d; return self.tr(s=max(0.001, back(u, k)) if u < 1 else 1.0, a=clamp(u * 2.5), ox=x, oy=y)

    def src(self, f):
        c = self.c
        if f is None: return
        if isinstance(f, tuple) and len(f) in (3, 4) and not isinstance(f[0], str):
            c.set_source_rgba(f[0] / 255, f[1] / 255, f[2] / 255, f[3] if len(f) == 4 else 1.0)
        else:   # ("v"|"h"|"lin", ...stops) gradient
            kind = f[0]
            if kind == "lin": g = cairo.LinearGradient(*f[1:5]); stops = f[5]
            elif kind == "rad": g = cairo.RadialGradient(*f[1:7]); stops = f[7]
            for o, col in stops:
                g.add_color_stop_rgba(o, col[0] / 255, col[1] / 255, col[2] / 255, col[3] if len(col) == 4 else 1.0)
            c.set_source(g)

    def shadow(self, pathfn, dy=14, a=0.16):
        c = self.sc; c.save(); c.translate(0, dy); pathfn(c); c.set_source_rgba(0.05, 0.08, 0.2, a * self.al[-1]); c.fill(); c.restore()

    def shape(self, pathfn, fill=None, stroke=INK, sw=SW, shadow=0, dash=None):
        if shadow: self.shadow(pathfn, dy=shadow)
        c = self.c; pathfn(c)
        if fill is not None:
            self.src(fill)
            if stroke is not None: c.fill_preserve()
            else: c.fill()
        if stroke is not None:
            self.src(stroke); c.set_line_width(sw)
            if dash: c.set_dash(dash)
            c.stroke(); c.set_dash([])
        elif fill is None: c.new_path()

    def rrect(self, x, y, w, h, r, fill=None, stroke=INK, sw=SW, shadow=0):
        self.shape(lambda c: p_rrect(c, x, y, w, h, r), fill, stroke, sw, shadow)

    def circle(self, x, y, r, fill=None, stroke=INK, sw=SW, shadow=0):
        self.shape(lambda c: p_circle(c, x, y, r), fill, stroke, sw, shadow)

    def poly(self, pts, fill=None, stroke=INK, sw=SW, shadow=0, closed=True):
        self.shape(lambda c: p_poly(c, pts, closed), fill, stroke, sw, shadow)

    def line(self, pts, col=INK, sw=SW, dash=None, cap=cairo.LINE_CAP_ROUND):
        if len(pts) < 2: return
        c = self.c; p_poly(c, pts, False); self.src(col); c.set_line_width(sw); c.set_line_cap(cap)
        if dash: c.set_dash(dash)
        c.stroke(); c.set_dash([]); c.set_line_cap(cairo.LINE_CAP_ROUND)

    def arrow(self, x0, y0, x1, y1, col=INK, sw=SW, head=18):
        self.line([(x0, y0), (x1, y1)], col, sw)
        ang = math.atan2(y1 - y0, x1 - x0); a1, a2 = ang + 2.6, ang - 2.6
        self.poly([(x1 + math.cos(ang) * 4, y1 + math.sin(ang) * 4), (x1 + head * math.cos(a1), y1 + head * math.sin(a1)),
                   (x1 + head * math.cos(a2), y1 + head * math.sin(a2))], fill=col, stroke=col, sw=2)

    # text (Poppins via local fontconfig)
    FACES = {"b": ("Poppins", cairo.FONT_WEIGHT_BOLD), "x": ("Poppins ExtraBold", cairo.FONT_WEIGHT_NORMAL), "s": ("Poppins SemiBold", cairo.FONT_WEIGHT_NORMAL)}

    def font(self, size, wt="b"):
        fam, w = Canvas.FACES[wt]; self.c.select_font_face(fam, cairo.FONT_SLANT_NORMAL, w); self.c.set_font_size(size)

    def tw(self, s, size, wt="b"): self.font(size, wt); return self.c.text_extents(s).x_advance

    def text(self, x, y, s, size, col=INK, wt="b", anchor="c", stroke=None):
        """y = optical centre of the line."""
        self.font(size, wt); e = self.c.text_extents(s)
        tx = x - e.x_advance / 2 if anchor == "c" else (x if anchor == "l" else x - e.x_advance)
        c = self.c; c.move_to(tx, y + size * 0.36)
        if stroke:
            c.text_path(s); self.src(stroke[0]); c.set_line_width(stroke[1]); c.stroke_preserve(); self.src(col); c.fill()
        else:
            self.src(col); c.show_text(s)

    def chip(self, x, y, s, size=34, fg=INK, bg=WHITE, border=INK, anchor="c", wt="b", pad=24, sw=SW2, shadow=8, icon=None):
        """rounded label; returns its box."""
        w = self.tw(s, size, wt) + 2 * pad + (size * 1.05 if icon else 0); h = size * 1.75
        x0 = x - w / 2 if anchor == "c" else (x if anchor == "l" else x - w)
        self.rrect(x0, y - h / 2, w, h, h / 2, fill=bg, stroke=border, sw=sw, shadow=shadow)
        tx = x0 + pad
        if icon:
            icon(self, tx + size * 0.42, y, size * 0.42); tx += size * 1.05
        self.text(tx, y, s, size, fg, wt, "l")
        if self.al[-1] > 0.5:
            dx0, dy0 = self.c.user_to_device(x0, y - h / 2); dx1, dy1 = self.c.user_to_device(x0 + w, y + h / 2)
            self.boxes.append((min(dx0, dx1), min(dy0, dy1), max(dx0, dx1), max(dy0, dy1), s))
        return (x0, y - h / 2, x0 + w, y + h / 2)

    def callout(self, x, y, s, ax, ay, f=1.0, size=32, fg=INK, bg=WHITE, border=INK, anchor="c", dot=OK, fade=1.0):
        """label chip at (x, y) with a leader line to the anchor (ax, ay); f = 0..1 reveal, fade = whole-label alpha (for exits)."""
        if f <= 0 or fade <= 0: return
        if fade < 1:
            with self.tr(a=fade): self.callout(x, y, s, ax, ay, f, size, fg, bg, border, anchor, dot)
            return
        w = self.tw(s, size) + 48; h = size * 1.75
        cx = x if anchor == "c" else (x + w / 2 if anchor == "l" else x - w / 2)
        ex = min(max(ax, cx - w / 2 + 20), cx + w / 2 - 20) if abs(ay - y) > h / 2 else (cx - w / 2 if ax < cx else cx + w / 2)
        ey = (y + h / 2 if ay > y else y - h / 2) if abs(ay - y) > h / 2 else y
        lf = clamp(f * 1.6)
        q = ppart([(ex, ey), (ax, ay)], 0, lf)
        if lf >= 1 and self.al[-1] * clamp((f - 0.15) * 2.5) > 0.5:
            self.leaders.append((self.c.user_to_device(ex, ey), self.c.user_to_device(ax, ay), s))
        self.line(q, border, SW2 + 1)
        if lf >= 1: self.circle(ax, ay, 8, fill=dot or border, stroke=WHITE, sw=3)
        with self.tr(a=clamp((f - 0.15) * 2.5)):
            self.chip(x, y, s, size, fg, bg, border, anchor)

    # ------------------------------------------------ icons
    def check(self, x, y, r, col=OK):
        self.circle(x, y, r, fill=col, stroke=WHITE, sw=max(3, r * 0.12), shadow=6)
        self.line([(x - r * 0.45, y + r * 0.02), (x - r * 0.12, y + r * 0.35), (x + r * 0.48, y - r * 0.35)], WHITE, r * 0.2)

    def cross(self, x, y, r, col=RED):
        self.circle(x, y, r, fill=col, stroke=WHITE, sw=max(3, r * 0.12), shadow=6)
        k = r * 0.38
        self.line([(x - k, y - k), (x + k, y + k)], WHITE, r * 0.2); self.line([(x - k, y + k), (x + k, y - k)], WHITE, r * 0.2)

    def warn(self, x, y, r, col=WARN):
        pts = [(x, y - r), (x + r * 1.05, y + r * 0.75), (x - r * 1.05, y + r * 0.75)]
        self.poly(pts, fill=col, stroke=WHITE, sw=max(3, r * 0.1), shadow=6)
        self.line([(x, y - r * 0.4), (x, y + r * 0.15)], WHITE, r * 0.18); self.circle(x, y + r * 0.45, r * 0.1, fill=WHITE, stroke=None)

    def snowflake(self, x, y, r, col=ICE2, sw=SW2, rot=0.0):
        for k in range(3):
            a = rot + k * math.pi / 3; dx, dy = math.cos(a) * r, math.sin(a) * r
            self.line([(x - dx, y - dy), (x + dx, y + dy)], col, sw)
            for sgn in (1, -1):
                bx, by = x + sgn * dx * 0.6, y + sgn * dy * 0.6
                for b in (0.7, -0.7):
                    aa = a + (0 if sgn > 0 else math.pi) + b
                    self.line([(bx, by), (bx + math.cos(aa) * r * 0.32, by + math.sin(aa) * r * 0.32)], col, sw)

    def crystal(self, x, y, r, rot=0.0, a=1.0):
        """ice crystal: hexagon with spokes."""
        pts = [(x + r * math.cos(rot + k * math.pi / 3), y + r * math.sin(rot + k * math.pi / 3)) for k in range(6)]
        self.poly(pts, fill=(255, 255, 255, 0.55 * a), stroke=ICE2 + (a,), sw=SW2)
        for k in range(3):
            self.line([pts[k], pts[k + 3]], ICE2 + (a * 0.9,), 2)

    def drop(self, x, y, r, col=WATER, stroke=WATER2):
        self.shape(lambda c: p_drop(c, x, y, r), fill=("lin", x - r, y - r * 2, x + r, y + r, [(0, mix(col, WHITE, 0.35)), (1, col)]), stroke=stroke, sw=2.5)

    def coin(self, x, y, r, txt="Ft"):
        self.circle(x, y, r, fill=("lin", x, y - r, x, y + r, [(0, rgb("f7c65a")), (1, rgb("d99a1e"))]), stroke=WARN, sw=SW2, shadow=6)
        self.circle(x, y, r * 0.78, stroke=(178, 106, 0, 0.55), sw=2)
        self.text(x, y, txt, r * 0.75, WARN, "x")

    def thermo(self, x, y, h, level, col=ICE2, mark=None):
        """vertical thermometer, bulb at bottom (x, y+h/2); level 0..1."""
        r = 26; top = y - h / 2; bot = y + h / 2 - r
        self.rrect(x - 15, top, 30, h - r, 15, fill=WHITE, stroke=INK, sw=SW2, shadow=8)
        self.circle(x, bot + 4, r, fill=col, stroke=INK, sw=SW2)
        lv = bot - (bot - top - 16) * clamp(level)
        self.rrect(x - 7, lv, 14, bot - lv + 4, 7, fill=col, stroke=None)
        for k in range(5):
            yy = top + 22 + k * (h - r - 44) / 4; self.line([(x + 15, yy), (x + 27, yy)], MUT, 2)
        if mark is not None:
            self.line([(x - 30, mark), (x + 30, mark)], MUT, 2, dash=[6, 6])

    def magnifier(self, x, y, r, a=1.0):
        with self.tr(a=a):
            self.circle(x, y, r, fill=(255, 255, 255, 0.25), stroke=INK, sw=8, shadow=10)
            ang = math.pi / 4
            self.line([(x + r * math.cos(ang) * 1.05, y + r * math.sin(ang) * 1.05), (x + r * 1.65 * math.cos(ang), y + r * 1.65 * math.sin(ang))], INK, 22)
            self.c.arc(x, y, r * 0.75, math.pi * 1.1, math.pi * 1.45); self.src((255, 255, 255, 0.9)); self.c.set_line_width(6); self.c.stroke()

    def puff(self, x, y, s, a=1.0):
        with self.tr(a=a):
            for dx, dy, r in ((0, 0, 1), (-0.8, 0.25, 0.7), (0.8, 0.3, 0.75), (0.3, -0.55, 0.65), (-0.45, -0.5, 0.55)):
                self.circle(x + dx * s, y + dy * s, r * s, fill=(255, 255, 255, 0.95), stroke=METAL2, sw=SW2)

    def crack(self, pts, f, col=RED, sw=6):
        q = ppart(pts, 0, f)
        if len(q) > 1:
            self.line(q, WHITE, sw + 6); self.line(q, col, sw)

    def hatch(self, x, y, w, h, gap=22, col=(0, 0, 0, 0.08), sw=2):
        c = self.c; c.save(); c.rectangle(x, y, w, h); c.clip()
        for k in range(int(-h / gap) - 1, int(w / gap) + 2):
            x0 = x + k * gap; self.line([(x0, y + h), (x0 + h, y)], col, sw, cap=cairo.LINE_CAP_BUTT)
        c.restore()

    def to_pil(self, blur=7):
        im = Image.frombuffer("RGBa", (W, H), bytes(self.s.get_data()), "raw", "BGRa", 0, 1).convert("RGBA")
        a = np.frombuffer(bytes(self.ss.get_data()), np.uint8).reshape(H // 4, W // 4, 4)[:, :, 3]
        sh = Image.fromarray(a.copy(), "L").filter(ImageFilter.GaussianBlur(blur)).resize((W, H), Image.BILINEAR)
        lay = Image.new("RGBA", (W, H), (12, 20, 50, 0)); lay.putalpha(sh); lay.alpha_composite(im); return lay


def snowfall(cv, t, n=14, x0=PX0 + 30, x1=PX1 - 30, y0=PY0 + 90, y1=780, seed=3, r=12, a=0.9):
    rnd = random.Random(seed)
    for i in range(n):
        x = rnd.uniform(x0, x1); sp = rnd.uniform(40, 80); ph = rnd.uniform(0, 1); rr = r * rnd.uniform(0.6, 1.1)
        y = y0 + ((ph * (y1 - y0) + sp * t) % (y1 - y0))
        xx = x + 14 * math.sin(t * 1.3 + i)
        fade = clamp((y - y0) / 40) * clamp((y1 - y) / 40)
        cv.snowflake(xx, y, rr, ICE2 + (a * fade,), 2.5, rot=t * 0.6 + i)
