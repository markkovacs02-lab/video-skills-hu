"""tip3d reel 2: 'Kocsibeálló térkőből' (szakmai-tipp-reel 8-point template), one continuously building 3D cross-section ACROSS a
driveway (x), cut at y=0 facing the camera, lawn on both sides, garage at the back, a car on the wheel tracks.
Layers bottom to top (right way): compacted subsoil, frost layer in 2 lifts of 20 cm, 10-20 cm load-bearing crushed stone with a
2-2.5 % cross slope, 3-6 cm bedding, pavers; kerbs on both sides and at the far end. No concrete anywhere.
blender -b --factory-startup -P src/scene_terko.py -- --stills 1,5 --res 50 --tag A | --probe 3 | --range 0 1420 [--world W --prefix x]
"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import b3d as B
from b3d import *
from mathutils import Vector
import bmesh

REEL = "terko"
load_timing(f"{HERE}/tmp/timing_terko.json")
T3 = BT("k3"); TEND3D = BT("tw") + B.TM["trans"] + 0.1

CW, CR = coll("WRONG"), coll("RIGHT")

# ------------------------------------------------------------------ materials
mat("grass", c("6fae4a"), kind="noise", sc=3.0, var=0.10)
mat("topsoil", c("553826"), kind="noise", sc=6, var=0.10)
mat("clay", c("a8703f"), kind="noise", sc=4, var=0.08)
mat("clayTop", c("98653a"), kind="noise", sc=4, var=0.08)
mat("dark", c("6e4f3c"), kind="noise", sc=3, var=0.08)
mat("stone", c("9a9892"), rough=0.8)
mat("subc", c("6a4a30"), rough=1.0, snow=False)
mat("frost", c("9b9284"), kind="crushed", sc=18, var=0.20)
mat("base", c("6f7074"), kind="crushed", sc=30, var=0.22)
mat("bed", c("c2bcae"), kind="crushed", sc=70, var=0.14)
for i, h in enumerate(("8b857e", "7b766f", "958f86")): mat(f"pav{i}", c(h), rough=0.85, kind="noise", sc=18, var=0.05)
mat("kerb", c("cfccc4"), rough=0.85, kind="noise", sc=14, var=0.04)
mat("rubber", c("1b1b1d"), rough=0.9, snow=False)
mat("carb", c("3f74b8"), rough=0.35)
mat("glass", c("2c3e50"), rough=0.15, snow=False)
mat("tyre", c("1e1e20"), rough=0.8, snow=False)
mat("rim", c("c3c7cc"), rough=0.3, snow=False)
mat("lamp", c("fff3c4"), rough=0.3, emit=0.8, snow=False)
mat("blk", c("2b2b2e"), rough=0.7, snow=False)
mat("yellow", c("f4b223"), rough=0.5)
mat("red", c("d0392b"), rough=0.55)
mat("metal", c("6b6f76"), rough=0.4, snow=False)
mat("wallw", c("f1ebe0"), rough=0.9)
mat("roof", c("b4533a"), rough=0.8)
mat("gdoor", c("3a3d42"), rough=0.9, snow=False)
mat("wood", c("9a6b42"), rough=0.85)
mat("leaf", c("4f8f3c"), rough=0.9, kind="noise", sc=2, var=0.1)
mat("leaf2", c("3f7a34"), rough=0.9, kind="noise", sc=2, var=0.1)
mat("trunk", c("6b4a30"), rough=0.9)
mat("hill", c("78b55a"), rough=1.0)
mat("arrow", c("e53b2c"), rough=0.5, emit=0.35, snow=False)
mat("rain", c("cfe2ff"), rough=0.2, emit=0.8, alpha=0.65, snow=False)
mat("snowf", c("ffffff"), rough=0.5, emit=0.6, snow=False)
mat("dust", c("d9cbb3"), rough=1.0, alpha=0.55, snow=False)
mat("soilclod", c("6b4a30"), rough=1.0, snow=False)
mat("sand", c("d8c49a"), rough=1.0, kind="noise", sc=40, var=0.08, snow=False)
mat("drop", c("3b8cf0"), rough=0.1, emit=0.6, snow=False)

# ------------------------------------------------------------------ geometry constants
XE, XK, YL = 1.3, 1.2, 6.9            # driveway half width (pit edge), kerb inner face, driveway length
SLP = 0.075                            # drawn cross fall: 3x the real 2.5 % so it reads on a phone (plate says 2-2,5 %)
def S(x): return SLP * x - 0.10                      # finished paver surface (right way); all layers run parallel to it
def ZBf(x): return S(x) - 0.27                       # base bottom = frost layer top (base 15 cm, bedding 4 cm, pavers 8 cm)
def LZ(i, x): return (S(x) - 0.67 + 0.2 * i, S(x) - 0.47 + 0.2 * i)     # frost layer lift i (2 lifts of 20 cm)
def NAT0(x): return SLP * max(-1.9, min(1.9, x)) - 0.105
def jit(x, y): return 0.03 * (hsh(round(x, 3), round(y, 3)) - 0.5) if not (abs(x) < 1.75 and y < YL + 0.4) else 0.0
def NAT(x, y): return NAT0(x) + jit(x, y)
def DK(x): return -1.75 + 0.12 * math.sin(1.3 * x + 0.5) + 0.05 * math.sin(3.7 * x)
def HW(x, y): return NAT0(x) - 0.25 if (abs(x) < XE - 1e-6 and y <= YL + 0.05) else NAT(x, y)
def HR(x, y): return S(x) - 0.67 if (abs(x) < XE - 1e-6 and y <= YL + 0.05) else NAT(x, y)
XS = sorted(set([round(-7 + 0.5 * i, 4) for i in range(5)] + [round(-5 + 0.1 * i, 4) for i in range(101)] + [round(5.5 + 0.5 * i, 4) for i in range(4)]
               + [-XE - 0.0001, -XE + 0.0001, XE - 0.0001, XE + 0.0001]))
YS = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, 5.5, 6.0, 6.5, YL + 0.05, YL + 0.0501, 7.5, 9.0, 11.0, 13.0, 16.0, 22.0]

def earth(name, H, cl):
    ts = lambda x, y: min(NAT(x, y), H(x, y)); bs = lambda x, y: min(NAT(x, y) - 0.25, H(x, y))
    cb = lambda x, y: min(DK(x), H(x, y))
    mkobj(name + "_top", solid_data(XS, YS, ts, bs), [M["grass"], M["topsoil"]], cl)
    mkobj(name + "_clay", solid_data(XS, YS, bs, cb), [M["clayTop"], M["clay"]], cl)
    mkobj(name + "_dark", solid_data(XS, YS, cb, lambda x, y: -9.0), [M["dark"], M["dark"]], cl)
earth("eW", HW, CW); earth("eR", HR, CR)
for i, (x, z, r) in enumerate([(-3.2, -0.9, 0.13), (-2.4, -1.4, 0.10), (2.2, -1.1, 0.11), (3.3, -0.5, 0.12), (-0.6, -2.3, 0.14), (0.9, -1.6, 0.10),
                               (-1.7, -2.5, 0.12), (2.8, -2.2, 0.09), (-4.0, -0.4, 0.12), (0.2, -1.2, 0.09)]):
    s_ = ico(f"stone{i}", r, M["stone"], CC, 1, (1.35, 0.55, 0.85)); s_.location = (x, 0.01, z); s_.rotation_euler = (0.3 * i, 0.0, 0.7 * i)

# ------------------------------------------------------------------ background: house with garage, trees, fence
box("houseW", -3.0, 3.2, 7.4, 11.0, -0.35, 2.9, [M["wallw"]], CC)
_rh = 1.4; _V = [(-3.2, 7.2, 2.9), (3.4, 7.2, 2.9), (0.1, 7.2, 2.9 + _rh), (-3.2, 11.2, 2.9), (3.4, 11.2, 2.9), (0.1, 11.2, 2.9 + _rh)]
mkobj("roof", (_V, [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]), [M["roof"]], CC)
box("gopen", -1.35, 1.35, 7.36, 7.42, -0.25, 2.2, [M["gdoor"]], CC)        # garage door
mkobj("gfloor", solid_data([-1.32, 0.0, 1.32], [6.7, 7.42], lambda x, y: S(x) + 0.003, lambda x, y: S(x) - 0.03), [M["kerb"]], CC)
for k, xx in enumerate((-2.4, 2.3)): box(f"win{k}", xx - 0.35, xx + 0.35, 7.38, 7.4, 1.0, 1.9, [M["glass"]], CC)
def tree(name, x, y, z, s=1.0, m="leaf"):
    mkobj(name + "t", cyl_data((x, y, z), (x, y, z + 1.1 * s), 0.09 * s, 7), [M["trunk"]], CC)
    for k, (dx, dz, r) in enumerate(((0, 1.5, 0.75), (0.35, 1.15, 0.5), (-0.35, 1.2, 0.5))):
        o = ico(f"{name}c{k}", r * s, M[m], CC, 1); o.location = (x + dx * s, y, z + dz * s)
tree("tA", -3.4, 5.0, NAT0(-3.4), 1.2); tree("tB", 3.6, 6.0, NAT0(3.6), 1.35, "leaf2"); tree("tC", -5.5, 9.0, NAT0(-5.5), 1.0, "leaf2"); tree("tD", 5.2, 11.0, NAT0(5.2), 1.4)
for k, (x, y, r) in enumerate(((-2.3, 3.4, 0.32), (2.4, 2.6, 0.3), (2.9, 4.6, 0.28), (-2.7, 6.2, 0.35), (-2.0, 1.8, 0.22))):
    o = ico(f"bush{k}", r, M["leaf2"], CC, 1, (1.3, 1.0, 0.8)); o.location = (x, y, NAT(x, y) + r * 0.5)
for k in range(10):
    x = -6.5 + k * 0.5; box(f"fp{k}", x - 0.04, x + 0.04, 6.6, 6.68, -0.2, 0.8, [M["wood"]], CC)
box("fr1", -6.5, -3.3, 6.58, 6.6, 0.45, 0.55, [M["wood"]], CC)
mkobj("far", solid_data([-60, 60], [22.0, 90.0], lambda x, y: 0.4, lambda x, y: -5), [M["hill"], M["hill"]], CC)

# ------------------------------------------------------------------ pavers / kerbs (linked duplicates of bevelled meshes)
PW, PL, PH = 0.2, 0.3, 0.08
def bev_box_mesh(name, sx, sy, sz, m, bev=0.008):
    me = bpy.data.meshes.new(name); bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts: v.co.x *= sx; v.co.y *= sy; v.co.z = v.co.z * sz - sz / 2      # origin at top centre
    bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bev, segments=1, affect="EDGES")
    bm.to_mesh(me); bm.free(); me.materials.append(m); return me
PMESH = [bev_box_mesh(f"pav{i}", PW - 0.006, PL - 0.006, PH, M[f"pav{i}"]) for i in range(3)]
NROW = 22                               # rows to y = 6.6; the end kerb sits at 6.6-6.7, the garage apron from 6.7
def paver_set(name, cxs, cl):
    out = []
    for i, cx in enumerate(cxs):
        for j in range(NROW):
            me = PMESH[int(hsh(i, j, len(name)) * 3)]
            o = bpy.data.objects.new(f"{name}_{i}_{j}", me); cl.objects.link(o)
            out.append(dict(ob=o, i=i, j=j, cx=cx, cy=PL * j + PL / 2))
    return out
PAVW = paver_set("pw", [-1.2 + 0.2 * i for i in range(13)], CW)       # wrong: flat, field to the pit edge, no kerb
PAV4 = paver_set("p4", [-1.2 + 0.2 * i for i in range(13)], CR)       # right base, still no kerb (hidden fault)
PAVF = paver_set("pf", [-1.1 + 0.2 * i for i in range(12)], CR)       # final, between the kerbs
KMESH = bev_box_mesh("kerbm", 0.098, 0.994, 0.32, M["kerb"], 0.01)
KERBS = []
for side in (-1, 1):
    for j in range(7):
        o = bpy.data.objects.new(f"kerb{side}_{j}", KMESH); CR.objects.link(o)
        KERBS.append(dict(ob=o, x=side * 1.25, y=0.5 + j * 1.0 if j < 6 else 6.35, sy=1.0 if j < 6 else 0.7, side=side, j=j))
KEND = mkobj("kerbEnd", solid_data([-1.2, 1.2], [6.603, 6.697], lambda x, y: S(x) + 0.004, lambda x, y: ZBf(x)), [M["kerb"]], CR)

# ------------------------------------------------------------------ wrong-world dynamic layers
def dip(x): return -0.05 * math.exp(-((abs(x) - 0.8) / 0.16) ** 2)
XD = sorted(set([-XE + 2 * XE * i / 52 for i in range(53)]))
TURF = []
for k in range(6):
    x0 = -XE + k * 2 * XE / 6; x1 = x0 + 2 * XE / 6
    TURF.append(mkobj(f"turf{k}", solid_data([x0, (x0 + x1) / 2, x1], [0.0, YL + 0.05], lambda x, y: NAT0(x) + 0.005, lambda x, y: NAT0(x) - 0.12), [M["grass"], M["topsoil"]], CW))
CAPW = mkobj("capW", solid_data(XD, [0.0, YL + 0.05], lambda x, y: NAT0(x) - 0.12, lambda x, y: NAT0(x) - 0.25), [M["topsoil"], M["topsoil"]], CW)
GRVW = mkobj("grvW", solid_data(XD, [0.0, YL], lambda x, y: NAT0(x) - 0.119, lambda x, y: NAT0(x) - 0.12), [M["bed"]], CW)
ARD = [poly2d(f"ard{k}", [(-0.045, 0.2), (0.045, 0.2), (0.045, 0.06), (0.10, 0.06), (0.0, -0.06), (-0.10, 0.06), (-0.045, 0.06)], -0.02, M["arrow"], CC) for k in range(2)]
ARO = [poly2d(f"aro{k}", [(-0.2, -0.045), (0.06, -0.045), (0.06, -0.10), (0.2, 0.0), (0.06, 0.10), (0.06, 0.045), (-0.2, 0.045)], -0.02, M["arrow"], CC) for k in range(2)]

# ------------------------------------------------------------------ right-world dynamic layers
_F = lambda x: S(x) - 0.67
SUBC = mkobj("subc", ([(-XE, -0.004, _F(-XE) - 0.04), (XE, -0.004, _F(XE) - 0.04), (XE, -0.004, _F(XE)), (-XE, -0.004, _F(-XE))], [(0, 1, 2, 3)]), [M["subc"]], CR)
XG0 = [-XE, 0.0, XE]
LIFTS = [mkobj(f"lift{i}", solid_data(XG0, [0.0, YL + 0.05], lambda x, y, i=i: LZ(i, x)[0] + 0.001, lambda x, y, i=i: LZ(i, x)[0]), [M["frost"]], CR) for i in range(2)]
BASE = mkobj("base", solid_data(XG0, [0.0, YL + 0.05], lambda x, y: ZBf(x) + 0.001, lambda x, y: ZBf(x)), [M["base"]], CR)
BED = mkobj("bed", solid_data(XG0, [0.0, YL + 0.05], lambda x, y: ZBf(x) + 0.001, lambda x, y: ZBf(x)), [M["bed"]], CR)
SCREED = mkobj("screed", solid_data([-1.18, 1.18], [-0.03, 0.03], lambda x, y: S(x) - 0.08 + 0.05, lambda x, y: S(x) - 0.08), [M["metal"]], CR)
XG = [-XE + 2 * XE * i / 26 for i in range(27)]
# joint sand (Leier: "A burkolat fugái zúzott homokkal vagy kőzúzalékkal kerülnek besöprésre"): a sand fill under the paver tops shows
# only in the joints; a loose sand layer on top is swept off by a broom
JOINT = mkobj("joint", solid_data([-XK, 0.0, XK], [0.0, 6.6], lambda x, y: S(x) - 0.079, lambda x, y: S(x) - 0.08), [M["sand"]], CR)
SANDL = mkobj("sandl", solid_data([-1.15, 1.15], [0.05, 6.5], lambda x, y: S(x) + 0.012, lambda x, y: S(x) + 0.001), [M["sand"]], CR)
BROOM = bpy.data.objects.new("broom", None); CR.objects.link(BROOM)
_bh = mkobj("broomH", cyl_data((0, 0, 0.03), (0.0, 0.55, 1.05), 0.014, 6), [M["wood"]], CR); _bh.parent = BROOM
_bb = box("broomB", -0.22, 0.22, -0.04, 0.04, 0.0, 0.05, [M["wood"]], CR); _bb.parent = BROOM
_bs = box("broomS", -0.21, 0.21, -0.035, 0.035, -0.012, 0.0, [M["blk"]], CR); _bs.parent = BROOM

# ------------------------------------------------------------------ car (rolls out of the garage)
CAR = bpy.data.objects.new("car", None); CC.objects.link(CAR)
def cpart(name, x0, x1, y0, y1, z0, z1, m):
    o = box(name, x0, x1, y0, y1, z0, z1, [M[m]], CC); o.parent = CAR; return o
cpart("cbody", -0.88, 0.88, 0.0, 4.3, 0.26, 0.78, "carb")
cpart("chood", -0.84, 0.84, 0.05, 1.3, 0.78, 0.84, "carb")
cpart("ccab", -0.76, 0.76, 1.3, 3.5, 0.78, 1.28, "glass")
cpart("croof", -0.72, 0.72, 1.45, 3.4, 1.28, 1.34, "carb")
cpart("cbump", -0.9, 0.9, -0.06, 0.06, 0.22, 0.42, "blk")
cpart("cgrill", -0.45, 0.45, -0.07, -0.03, 0.46, 0.62, "blk")
for s in (-1, 1): cpart(f"clamp{s}", s * 0.78 - 0.14, s * 0.78 + 0.14, -0.05, 0.0, 0.58, 0.68, "lamp")
WHEELS = []
for s in (-1, 1):
    for wy in (0.7, 3.55):
        e = bpy.data.objects.new(f"wh{s}{wy}", None); CC.objects.link(e); e.parent = CAR; e.location = (s * 0.8, wy, 0.31)
        t_ = mkobj(f"tyre{s}{wy}", cyl_data((-0.1, 0, 0), (0.1, 0, 0), 0.31, 14), [M["tyre"]], CC); t_.parent = e
        r_ = mkobj(f"rim{s}{wy}", cyl_data((s * 0.1, 0, 0), (s * 0.105, 0, 0), 0.19, 10), [M["rim"]], CC); r_.parent = e
        sp = mkobj(f"spk{s}{wy}", box_data(s * 0.103 - 0.004, s * 0.103 + 0.004, -0.03, 0.03, -0.17, 0.17), [M["blk"]], CC); sp.parent = e
        WHEELS.append(e)
CAR_FRONT = 1.15                        # parked: front bumper at y = 1.15, front axle at 1.85

# ------------------------------------------------------------------ plate compactor (+ rubber mat for pavers)
CMP = bpy.data.objects.new("cmp", None); CC.objects.link(CMP)
def part(name, x0, x1, y0, y1, z0, z1, m):
    o = box(name, x0, x1, y0, y1, z0, z1, [M[m]], CC); o.parent = CMP; return o
part("cplate", -0.18, 0.18, -0.25, 0.25, 0.0, 0.05, "metal")
part("cbody", -0.13, 0.13, -0.16, 0.14, 0.05, 0.27, "red")
part("ctop", -0.10, 0.10, -0.12, 0.10, 0.27, 0.33, "blk")
for s in (-1, 1):
    h = mkobj(f"ch{s}", cyl_data((s * 0.08, 0.10, 0.20), (s * 0.10, 0.62, 0.78), 0.015, 6), [M["blk"]], CC); h.parent = CMP
h = mkobj("chg", cyl_data((-0.12, 0.62, 0.78), (0.12, 0.62, 0.78), 0.02, 6), [M["blk"]], CC); h.parent = CMP
MAT = box("cmat", -0.21, 0.21, -0.28, 0.28, -0.018, 0.0, [M["rubber"]], CC); MAT.parent = CMP
DUST = [ico(f"dust{k}", 0.05, M["dust"], CC, 1) for k in range(6)]

# ------------------------------------------------------------------ pours, precipitation
POURS = []
def pour(name, n, m, t0, dur, x0, x1, zf, w, r=0.035, ylo=0.15, yhi=1.3):
    cl = CW if w == "W" else CR
    for k in range(n):
        o = ico(f"{name}{k}", r * (0.75 + 0.5 * hsh(k, 2.2, len(name))), M[m], cl, 1, (1.2, 1.0, 0.8))
        o.rotation_euler = (hsh(k, 1) * 3, hsh(k, 2) * 3, hsh(k, 3) * 3)
        POURS.append(dict(ob=o, ts=t0 + dur * k / n, x=lerp(x0, x1, hsh(k, 4.4, len(name))), y=lerp(ylo, yhi, hsh(k, 5.5, len(name))), zf=zf, w=w))
SLD = [ico(f"sld{k}", 0.022, M["drop"], CR, 1, (1.4, 0.8, 0.6)) for k in range(10)]
RAIN = mkobj("rain", streaks(260, 1, (0.006, 0.16)), [M["rain"]], CC)
SNOW = mkobj("snow", streaks(160, 2, (0.018, 0.036)), [M["snowf"]], CC)

setup_world_render(sun_dir=(0.38, 0.78, -0.55))

# ------------------------------------------------------------------ timeline (all from Whisper word times of the take)
T_TURF = W("k1", "gyepet") - 0.3
T_GRV = W("k1", "zúzalékot") - 0.2
T_PAVW = W("k1", "lerakod") - 0.1
T_CARW = W("k1", "és") - 0.3
T_MON = W("k2", "pár") - 0.1                           # months pass
T_RUT = W("k2", "besüllyed") - 0.1
T_EDGEW = W("k2", "szétcsúsznak") - 0.1
T_SUB = W("k3", "tömörített") - 0.05
T_L1 = W("k3", "fagyvédő") - 0.1; T_L2 = W("k3", "legfeljebb") - 0.1
T_BASE = W("k3", "rá") - 0.05
T_GRADE = W("k3", "2-2,5%") - 0.05
T_BED4 = W("k4", "lényeg") - 0.6
T_PAV4 = W("k4", "lényeg") - 0.15
T_CAR4 = W("k4", "kövek") - 0.6
T_EDGE4 = W("k4", "kimozdulnak") - 0.2
T_OUT4 = W("k4", "kimozdulnak") + 0.8
T_KERB = W("k5", "szegély") - 0.35
T_SCREED = BT("k6")
T_PAVF = W("k6", "zúzalékágyazatba") - 0.1
T_SWEEP = W("k6", "zúzalékágyazatba") - 0.1 + 1.0; D_SWEEP = 1.5
T_CMP6 = T_SWEEP + D_SWEEP; T_CMP6E = BT("k7") + 0.05
T_CAR7 = BT("k7") - 0.05
COMP = [(T_SUB, T_L1 - 0.05, "sub"), (T_L1 + 0.45, T_L2 - 0.05, "l1"), (T_L2 + 0.45, T_BASE - 0.05, "l2"), (T_BASE + 0.55, T_GRADE - 0.1, "base"), (T_CMP6, T_CMP6E, "pav")]

pour("grv", 26, "bed", T_GRV, 0.8, -1.2, 1.2, lambda t: -0.11, "W", 0.03)
pour("l1s", 26, "frost", T_L1, 0.45, -1.2, 1.2, lambda t: -0.62, "R", 0.045)
pour("l2s", 26, "frost", T_L2, 0.45, -1.2, 1.2, lambda t: -0.42, "R", 0.045)
pour("bs", 26, "base", T_BASE, 0.5, -1.2, 1.2, lambda t: -0.22, "R", 0.035)
pour("bds", 22, "bed", T_BED4, 0.45, -1.2, 1.2, lambda t: -0.11, "R", 0.025)

# camera: (t, target on the section plane, distance, yaw, pitch, lens)
CAMW = [ok(-0.5, (0.05, 0, 0.0), 5.1, 2, 15, 50), ok(0.0, (0.05, 0, 0.0), 5.0, 2, 15, 50),
        ok(W("k1", "lerakod"), (0.05, 0, -0.05), 4.8, 3, 13, 50), ok(W("k1", "kész a"), (0.05, 0, 0.0), 5.0, 2, 14, 50),
        ok(BT("k2"), (0.15, 0, -0.08), 5.9, 1, 12, 50), ok(W("k2", "besüllyed"), (0.15, 0, -0.12), 5.75, 0, 11, 50),
        ok(W("k2", "szélén"), (0.15, 0, -0.12), 5.65, 0, 11, 50), ok(T3 + 0.5, (0.15, 0, -0.12), 5.55, 0, 11, 50)]
CAMR = [ok(T3 - 0.5, (-0.45, 0, -0.3), 3.0, 3, 9, 50), ok(T3, (-0.45, 0, -0.3), 3.0, 3, 9, 50),
        ok(W("k3", "tömörített"), (-0.45, 0, -0.3), 2.95, 4, 8, 50), ok(W("k3", "fagyvédő"), (-0.5, 0, -0.32), 2.85, 4, 8, 50),
        ok(W("k3", "20 centinként"), (-0.5, 0, -0.32), 2.75, 5, 7, 50), ok(W("k3", "teherhordó"), (-0.45, 0, -0.25), 2.85, 4, 8, 50),
        ok(W("k3", "2-2,5%"), (0.15, 0, -0.18), 4.6, 0, 6, 50), ok(W("k3", "lejtéssel"), (0.15, 0, -0.18), 4.5, 1, 7, 50),
        ok(W("k4", "lényeg"), (0.15, 0, -0.08), 5.9, 1, 12, 50), ok(W("k4", "kimozdulnak"), (0.15, 0, -0.12), 5.7, 0, 11, 50),
        ok(BT("k5") + 0.5, (0.15, 0, -0.12), 5.6, 0, 11, 50)]
CAMR2 = [ok(BT("k5") - 0.5, (-0.45, 0, -0.25), 3.0, 4, 8, 50), ok(BT("k5"), (-0.45, 0, -0.25), 3.0, 4, 8, 50),
         ok(W("k5", "szegély"), (-0.45, 0, -0.25), 2.9, 4, 8, 50), ok(W("k6", "3-6"), (-0.5, 0, -0.25), 2.6, 4, 7, 50),
         ok(W("k6", "gumilappal"), (-0.4, 0, -0.2), 3.0, 5, 10, 50), ok(W("k7", "így"), (0.1, 0, -0.05), 5.0, 1, 12, 50),
         ok(W("k8", "kész"), (0.1, 0, -0.05), 5.2, 0, 11, 50), ok(TEND3D + 1.0, (0.1, 0, -0.05), 5.3, 0, 11, 50)]


def pav_place(P, t, t0, dur, slope, top_fn, extra=None, h=0.5):
    """drop a paver set in a wave (front rows and left columns first); extra(p, t) -> (dx, dz, rot) adds rut / drift moves."""
    ncol = max(p["i"] for p in P) + 1
    for p in P:
        ts = t0 + dur * (0.55 * p["i"] / max(1, ncol - 1) + 0.45 * p["j"] / (NROW - 1))
        z = drop_z(t, ts, h, 0.22); o = p["ob"]
        show(o, z is not None)
        if z is None: continue
        dx, dz, rot = extra(p, t) if extra else (0.0, 0.0, 0.0)
        o.location = (p["cx"] + dx, p["cy"], top_fn(p["cx"]) + z + dz)
        o.rotation_euler = (0, -math.atan(slope) + rot, 0)


def car_at(t, t_in, t_out=None, z0=0.0, roll=0.0, dz=0.0, dur=1.2):
    """car rolls out of the garage (y 8.4 -> parked front at y=CAR_FRONT) from t_in; reverses back at t_out."""
    if t < t_in or (t_out is not None and t > t_out + 1.0): show_tree(CAR, False); return None
    show_tree(CAR, True)
    u = ease((t - t_in) / dur)
    if t_out is not None and t > t_out: u = 1 - ease((t - t_out) / 0.9)
    y = lerp(8.4, CAR_FRONT, u)
    CAR.location = (0, y, z0 + dz); CAR.rotation_euler = (0, roll, 0)
    for e in WHEELS: e.rotation_euler = (-(y - CAR_FRONT) / 0.31, 0, 0)
    return y


def state(t, world):
    set_cam_keys(CAMW if world == "W" else (CAMR if t < BT("k5") else CAMR2), t)
    CW.hide_render = world != "W"; CR.hide_render = world != "R"
    gset("snow", 0); sky(dict(day=1.0)); B.sun.energy = 3.6
    rain_amt = snow_amt = 0.0; an = {}
    for o in SLD: show(o, False)
    for o in ARD + ARO: show(o, False)
    show_tree(CMP, False); show(MAT, False)
    for o in DUST: show(o, False)
    if world == "W":
        # 1: turf out, thin gravel on bare soil, pavers, car
        for k, o in enumerate(TURF):
            u = ease((t - T_TURF - 0.12 * k) / 0.45); show(o, u < 0.99)
            o.location = (0, 0, 0.7 * u); o.scale = (1, 1, max(0.01, 1 - u))
        gf = ease((t - T_GRV) / 0.9)
        r = ease((t - T_RUT) / max(1.2, T3 - T_RUT)); e = ease((t - T_EDGEW) / max(0.9, T3 - 0.05 - T_EDGEW))
        key = (round(gf, 3), round(r, 3))
        if CACHE.get("w") != key:
            remesh(CAPW, solid_data(XD, [0.0, YL + 0.05], lambda x, y: NAT0(x) - 0.12 + dip(x) * r, lambda x, y: NAT0(x) - 0.25))
            remesh(GRVW, solid_data(XD, [0.0, YL], lambda x, y: NAT0(x) - 0.12 + dip(x) * r + 0.04 * max(gf, 0.02), lambda x, y: NAT0(x) - 0.12 + dip(x) * r))
            CACHE["w"] = key
        show(GRVW, gf > 0.01)
        def ex(p, t):
            dx = dz = rot = 0.0
            dz += dip(p["cx"]) * r
            if p["i"] in (0, 12): s_ = -1 if p["i"] == 0 else 1; dx += s_ * 0.19 * e; dz -= 0.035 * e; rot += s_ * 0.33 * e
            if p["i"] in (1, 11): s_ = -1 if p["i"] == 1 else 1; dx += s_ * 0.08 * e; dz -= 0.01 * e; rot += s_ * 0.12 * e
            return dx, dz, rot
        pav_place(PAVW, t, T_PAVW, 0.9, SLP, NAT0, ex)
        car_at(t, T_CARW, None, NAT0(0), -math.atan(SLP), -0.05 * r, 1.9)
        # 2: months pass, rut, edges drift
        mon = max(clamp(min((t - T_MON) / 0.3, (T_MON + 0.6 - t) / 0.3)), clamp(min((t - T_MON - 0.8) / 0.3, (T_MON + 1.4 - t) / 0.3)))
        rain_amt = clamp(min((t - T_MON) / 0.3, (T_MON + 0.6 - t) / 0.3)); snow_amt = clamp(min((t - T_MON - 0.8) / 0.3, (T_MON + 1.4 - t) / 0.3))
        gset("snow", 0.8 * snow_amt); sky(dict(day=1 - mon, winter=snow_amt, rain=rain_amt * (1 - snow_amt))); B.sun.energy = 3.6 - 1.5 * mon
        for k, o in enumerate(ARD):
            p = back((t - T_RUT - 0.1) / 0.3); show(o, p > 0.01 and t < T3)
            o.location = ((-0.8, 0.8)[k], 0, NAT0((-0.8, 0.8)[k]) + 0.12 + 0.03 * math.sin(t * 6)); o.scale = (p, 1, p)
        for k, o in enumerate(ARO):
            p = back((t - T_EDGEW - 0.1) / 0.3); show(o, p > 0.01 and t < T3); s_ = (-1, 1)[k]
            o.location = (s_ * (1.28 + 0.03 * math.sin(t * 6)), 0, NAT0(s_ * 1.3) + 0.2); o.rotation_euler = (0, 0 if s_ > 0 else math.pi, 0); o.scale = (p, 1, p)
        if t > T_RUT: an["rutL"] = (-0.8, -0.01, NAT0(-0.8) - 0.06); an["rutR"] = (0.8, -0.01, NAT0(0.8) - 0.06)
        if t > T_EDGEW: an["edgeL"] = (-1.2 - 0.19 * e, -0.01, NAT0(-1.3) - 0.05); an["edgeR"] = (1.2 + 0.19 * e, -0.01, NAT0(1.3) - 0.05)
    else:
        # 3: compacted subsoil, frost layer in 2 lifts, base, cross slope
        show(SUBC, t > T_SUB + 0.6)
        for i, o in enumerate(LIFTS):
            f = ease((t - (T_L1, T_L2)[i]) / 0.45); show(o, f > 0.001)
            if f > 0.001 and CACHE.get(f"l{i}") != round(f, 3): remesh(o, solid_data(XG0, [0.0, YL + 0.05], lambda x, y, i=i: lerp(LZ(i, x)[0] + 0.001, LZ(i, x)[1], f), lambda x, y, i=i: LZ(i, x)[0])); CACHE[f"l{i}"] = round(f, 3)
        bf = ease((t - T_BASE) / 0.5); gr = 1.0; kerbs_in = t >= T_KERB
        xl = XK if kerbs_in else XE
        bkey = (round(bf, 3), round(gr, 3), kerbs_in)
        if bf > 0.001 and CACHE.get("b") != bkey:
            xs = [x for x in XG if abs(x) <= xl + 1e-9] if kerbs_in else XG
            if kerbs_in: xs = sorted(set([-XK, XK] + [x for x in XG if abs(x) < XK]))
            remesh(BASE, solid_data(xs, [0.0, YL + 0.05], lambda x, y: lerp(ZBf(x) + 0.001, S(x) - 0.12, bf), lambda x, y: ZBf(x))); CACHE["b"] = bkey
        show(BASE, bf > 0.001)
        sd_on = T_GRADE + 0.9 < t < BT("k4") + 0.35
        for k, o in enumerate(SLD):
            show(o, sd_on)
            if sd_on:
                ph = ((t - T_GRADE - 0.9) * 0.55 + k / 10) % 1.0; x = lerp(1.15, -1.25, ph)
                o.location = (x, 0.12 + 0.09 * (k % 5), S(x) - 0.12 + 0.016)
        # 4: bedding + pavers without kerb, car, edges pushed out
        bd = ease((t - T_BED4) / 0.45)
        dkey = (round(bd, 3), kerbs_in)
        if bd > 0.001 and CACHE.get("d") != dkey:
            xs = sorted(set([-XK, XK] + [x for x in XG if abs(x) < XK])) if kerbs_in else XG
            remesh(BED, solid_data(xs, [0.0, 6.6 if kerbs_in else 6.7], lambda x, y: S(x) - 0.12 + 0.04 * bd, lambda x, y: S(x) - 0.12)); CACHE["d"] = dkey
        show(BED, bd > 0.001)
        e4 = ease((t - T_EDGE4) / max(0.6, BT("k5") - 0.05 - T_EDGE4))
        lift = 1.0 if t >= BT("k5") else 0.0          # hard cut on "Ezért": the failed paving is gone
        def ex4(p, t):
            dx = dz = rot = 0.0
            if p["i"] in (0, 12): s_ = -1 if p["i"] == 0 else 1; dx += s_ * 0.19 * e4; dz -= 0.035 * e4; rot += s_ * 0.33 * e4
            if p["i"] in (1, 11): s_ = -1 if p["i"] == 1 else 1; dx += s_ * 0.08 * e4; dz -= 0.01 * e4; rot += s_ * 0.12 * e4
            return dx, dz, rot
        if lift < 0.5: pav_place(PAV4, t, T_PAV4, 0.8, SLP, S, ex4)
        else:
            for p in PAV4: show(p["ob"], False)
        # 5: kerbs all round
        for k_ in KERBS:
            z = drop_z(t, T_KERB + 0.3 * k_["j"] + (0.6 if k_["side"] > 0 else 0.0), 0.6, 0.25); o = k_["ob"]; show(o, z is not None)
            if z is not None:
                top = S(k_["side"] * XK) + 0.004
                o.location = (k_["x"], k_["y"], top + z); o.scale = (1, k_["sy"], (top - ZBf(k_["side"] * XK)) / 0.32)
        zk = drop_z(t, T_KERB + 2.6, 0.6, 0.25); show(KEND, zk is not None)
        if zk is not None: KEND.location = (0, 0, zk)
        # 6: bedding screeded, pavers laid, plate compactor with rubber mat
        sp = (t - T_SCREED) / 1.8; show(SCREED, 0 <= sp <= 1)
        if 0 <= sp <= 1: SCREED.location = (0, 0.2 + (YL - 0.6) * ease(sp), S(0) - 0.08)
        pav_place(PAVF, t, T_PAVF, 1.1, SLP, S)
        # joint sand swept in with a broom, right after the pavers are laid
        sw = (t - T_SWEEP) / D_SWEEP; bx = 1.1 - 2.2 * ease(sw) + 0.12 * math.sin((t - T_SWEEP) * 9)
        show(SANDL, 0.0 <= sw < 1.0); show_tree(BROOM, 0.0 <= sw <= 1.0)
        if 0.0 <= sw < 1.0:
            sl = max(-1.149, min(1.149, bx))
            if CACHE.get("sand") != round(sl, 3): remesh(SANDL, solid_data([-1.15, sl], [0.05, 6.5], lambda x, y: S(x) + 0.012, lambda x, y: S(x) + 0.001)); CACHE["sand"] = round(sl, 3)
            BROOM.location = (bx + 0.22, 0.55 + 0.25 * math.sin((t - T_SWEEP) * 4.0), S(bx + 0.22) + 0.013); BROOM.rotation_euler = (0, -math.atan(SLP), 0)
        jf = ease((t - T_SWEEP) / D_SWEEP); show(JOINT, jf > 0.01)
        if jf > 0.01 and CACHE.get("joint") != round(jf, 3): remesh(JOINT, solid_data([-XK, 0.0, XK], [0.0, 6.6], lambda x, y: S(x) - 0.08 + 0.07 * jf, lambda x, y: S(x) - 0.08)); CACHE["joint"] = round(jf, 3)
        an["fuga"] = (-0.6, -0.012, S(-0.6) - 0.03)
        car_y = None
        if T_CAR4 - 0.1 < t < BT("k5"): car_y = car_at(t, T_CAR4, None, S(0) + 0.0, -math.atan(SLP))
        elif t >= T_CAR7: car_y = car_at(t, T_CAR7, None, S(0) + 0.0, -math.atan(SLP), 0.0, 1.8)
        else: show_tree(CAR, False)
        for k, o in enumerate(ARO):
            p = back((t - T_EDGE4 - 0.1) / 0.3); show(o, p > 0.01 and t < BT("k5")); s_ = (-1, 1)[k]
            o.location = (s_ * (1.28 + 0.03 * math.sin(t * 6)), 0, S(s_ * 1.3) + 0.2); o.rotation_euler = (0, 0 if s_ > 0 else math.pi, 0); o.scale = (p, 1, p)
        # compactor passes
        for (a_, b_, nm) in COMP:
            if a_ <= t <= b_:
                p = (t - a_) / (b_ - a_); sw = 0.5 - 0.5 * math.cos(p * math.pi * 3); pop = min(1.0, (t - a_) / 0.15, (b_ - t) / 0.15)
                x = lerp(-1.02, -0.05, sw)
                ztop = {"sub": S(x) - 0.67, "l1": S(x) - 0.47, "l2": S(x) - 0.27, "base": S(x) - 0.12, "pav": S(x)}[nm]
                show_tree(CMP, True); show(MAT, nm == "pav")
                CMP.location = (x, 0.45, ztop + (0.018 if nm == "pav" else 0.0) + 0.004 * math.sin(t * 2 * math.pi * 23)); CMP.scale = (pop, pop, pop)
                CMP.rotation_euler = (0, -math.atan(SLP), 0)
                for k, o in enumerate(DUST):
                    ph = (t * 2.2 + k / 6) % 1.0; show(o, nm != "pav")
                    o.location = (x + (0.2 if k % 2 else -0.2), 0.3 + 0.1 * k / 6, ztop + 0.03 + 0.18 * ph); o.scale = (0.4 + 1.2 * ph,) * 3
                if nm == "pav": an["mat"] = (x - 0.15, -0.01, S(x) + 0.01)
                break
        if t > T_CAR7:
            r7 = clamp(min((t - T_CAR7 - 1.0) / 0.4, (T_CAR7 + 2.8 - t) / 0.4)); s7 = clamp(min((t - T_CAR7 - 2.4) / 0.5, (TEND3D + 1 - t) / 0.5))
            rain_amt, snow_amt = r7, s7
            gset("snow", 0.35 * s7); sky(dict(day=1 - max(r7, s7), winter=s7, rain=r7 * (1 - s7))); B.sun.energy = 3.6 - 1.2 * max(r7, s7)
        # anchors for the plates / brackets / rings
        an["frost"] = (-0.35, -0.01, LZ(0, -0.35)[0] + 0.1); an["l2_bot"] = (-0.95, -0.01, LZ(1, -0.95)[0]); an["l2_top"] = (-0.95, -0.01, LZ(1, -0.95)[1])
        btop = lambda x: lerp(ZBf(x), S(x) - 0.12, bf)
        an["b_bot"] = (-0.55, -0.01, ZBf(-0.55)); an["b_top"] = (-0.55, -0.01, btop(-0.55)); an["base"] = (0.25, -0.01, (ZBf(0.25) + btop(0.25)) / 2)
        an["lvl_l"] = (-1.25, -0.01, btop(1.25)); an["lvl_r"] = (1.25, -0.01, btop(1.25))
        an["sl_l"] = (-1.15, -0.01, btop(-1.15)); an["sl_r"] = (1.15, -0.01, btop(1.15))
        an["edgeL"] = (-1.2 - 0.19 * e4, -0.01, S(-1.3) - 0.04); an["edgeR"] = (1.2 + 0.19 * e4, -0.01, S(1.3) - 0.04)
        an["kerbL"] = (-1.25, -0.01, S(-1.2) - 0.05); an["bedc"] = (-0.62, -0.01, S(-0.62) - 0.10)
    precip(RAIN, 260, t, rain_amt, 7.5, 31, 0.0, (0.006, 0.16), xr=(-2.6, 2.6), yr=(0.3, 7.0)); show(RAIN, rain_amt > 0.01)
    precip(SNOW, 160, t, snow_amt, 0.9, 41, 0.12, (0.018, 0.036), xr=(-2.6, 2.6), yr=(0.3, 7.0)); show(SNOW, snow_amt > 0.01)
    for p_ in POURS:
        o = p_["ob"]; d = t - p_["ts"]; on = (p_["w"] == world) and 0 <= d < 0.55
        show(o, on)
        if on: o.location = (p_["x"], p_["y"], p_["zf"](t) + 1.2 * (1 - clamp(d / 0.38) ** 2))
    an["right_edge"] = (1.32, -0.01, S(1.3))
    return an


def events():
    thud = [T_PAVW + 0.3, T_PAVW + 0.7, T_PAV4 + 0.3, T_PAV4 + 0.6] + [T_KERB + 0.25 + 0.3 * j for j in range(7)] + [T_KERB + 0.85 + 0.3 * j for j in range(7)] + [T_KERB + 2.85, T_PAVF + 0.3, T_PAVF + 0.6, T_PAVF + 0.9]
    return dict(thud=thud, compactor=[(a, b) for a, b, _ in COMP], car=[(T_CARW, T_CARW + 2.0), (T_CAR4, T_CAR4 + 1.3), (T_CAR7, T_CAR7 + 1.9)],
                rain=[(T_MON, T_MON + 0.65), (T_CAR7 + 1.0, T_CAR7 + 2.8)], pour=[p_["ts"] + 0.38 for p_ in POURS], crack=[T_RUT, T_EDGEW, T_EDGE4], scrape=[(T_SCREED, T_SCREED + 1.8), (T_SWEEP, T_SWEEP + D_SWEEP)],
                turf=[T_TURF + 0.12 * k for k in range(6)])


run(state, T3, TEND3D, REEL, events)
