"""SajatBrand tip3d: retaining wall (támfal) in SECTION, low-poly Blender/Eevee, every state a function of the global time t
(seconds on the final reel timeline, tmp/timing.json from Whisper word times).
blender -b --factory-startup -P src/scene3d.py -- --stills 1.0,5.2 --res 50 --tag A      -> qa/still_A_<t>.png + qa/anch_A.json
blender -b --factory-startup -P src/scene3d.py -- --range 0 1370 [--world W] [--prefix x]  -> frames/<prefix>_<n>.png + tmp/anch/<prefix>_<n>.json
World: section plane y=0 (faces the camera at -y), x to the right, z up. High garden on the left, low lawn on the right.
"""
import bpy, math, json, os, sys, re
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return ARGV[ARGV.index(k) + 1] if k in ARGV else d
TM = json.load(open(f"{HERE}/tmp/timing.json")); FPS = 30
BK = {b["key"]: b for b in TM["beats"]}
def nz(s): return re.sub(r"[^\w%/]", "", s.lower())
def W(k, sub, n=0, end=False):
    hits = [w for w in BK[k]["words"] if nz(sub) in nz(w["w"])]
    return hits[n]["e" if end else "s"]
def BT(k): return BK[k]["t0"]
T4 = BT("w4"); TEND3D = BT("tw") + TM["trans"] + 0.1

def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))
def ease(x): x = clamp(x); return x * x * (3 - 2 * x)
def eo(x): x = clamp(x); return 1 - (1 - x) ** 3
def back(x, k=1.7): x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2
def lerp(a, b, f): return a + (b - a) * f
def rp(t, t0, d): return clamp((t - t0) / d)
def hsh(*a):
    h = math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return h - math.floor(h)

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
def coll(n):
    c = bpy.data.collections.new(n); S.collection.children.link(c); return c
CC, CW, CR = coll("COMMON"), coll("WRONG"), coll("RIGHT")
CRH = coll("RIGHT_HOLED"); CRI = coll("RIGHT_INTACT")

# ------------------------------------------------------------------ global shader values
G = bpy.data.node_groups.new("G", "ShaderNodeTree")
_go = G.nodes.new("NodeGroupOutput")
for k in ("snow", "gW", "gR", "flow", "ice", "wet"):
    G.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = G.nodes.new("ShaderNodeValue"); v.name = k; v.outputs[0].default_value = 0.0
    G.links.new(v.outputs[0], _go.inputs[k])
def gset(k, v): G.nodes[k].outputs[0].default_value = float(v)


def _mix(N, L, a, b, fac, blend="MIX"):
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = blend
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: L.new(fac, m.inputs[0])
    for s, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, tuple): s.default_value = v
        else: L.new(v, s)
    return m.outputs[2]


M = {}
def mat(name, col, rough=0.9, kind=None, sc=10.0, var=0.12, alpha=None, emit=0.0, snow=True, grow=None, grow_from=None):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    bs = N["Principled BSDF"]; bs.inputs["Roughness"].default_value = rough
    try: bs.inputs["Specular IOR Level"].default_value = 0.2
    except KeyError: pass
    tc = N.new("ShaderNodeTexCoord"); gn = N.new("ShaderNodeGroup"); gn.node_tree = G
    cur = (*col, 1.0)
    if kind in ("gravel", "crushed"):
        vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = sc; L.new(tc.outputs["Object"], vo.inputs["Vector"])
        bw = N.new("ShaderNodeRGBToBW"); L.new(vo.outputs["Color"], bw.inputs[0])
        mv = N.new("ShaderNodeMapRange"); mv.inputs["To Min"].default_value = 1 - var; mv.inputs["To Max"].default_value = 1 + var
        L.new(bw.outputs[0], mv.inputs["Value"]); cur = _mix(N, L, cur, mv.outputs["Result"], 1.0, "MULTIPLY")
        ve = N.new("ShaderNodeTexVoronoi"); ve.feature = "DISTANCE_TO_EDGE"; ve.inputs["Scale"].default_value = sc
        L.new(tc.outputs["Object"], ve.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.0; mr.inputs["From Max"].default_value = 0.09 if kind == "gravel" else 0.05
        mr.inputs["To Min"].default_value = 0.30; mr.inputs["To Max"].default_value = 1.0
        L.new(ve.outputs["Distance"], mr.inputs["Value"])
        cur = _mix(N, L, cur, mr.outputs["Result"], 1.0, "MULTIPLY")
    elif kind in ("noise", "clods"):
        no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = sc; no.inputs["Detail"].default_value = 1.0
        L.new(tc.outputs["Object"], no.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.35; mr.inputs["From Max"].default_value = 0.65
        mr.inputs["To Min"].default_value = 1 - var; mr.inputs["To Max"].default_value = 1 + var
        L.new(no.outputs["Fac"], mr.inputs["Value"])
        cur = _mix(N, L, cur, mr.outputs["Result"], 1.0, "MULTIPLY")
    elif kind == "bands":                 # corrugated drain pipe: dark rings along the pipe (object Y)
        wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = sc; wv.bands_direction = "Y"
        L.new(tc.outputs["Object"], wv.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 1 - var; mr.inputs["To Max"].default_value = 1.0
        L.new(wv.outputs["Fac"], mr.inputs["Value"]); cur = _mix(N, L, cur, mr.outputs["Result"], 1.0, "MULTIPLY")
    elif kind == "flow":                  # moving streaks along +x (water in the pipe), driven by G.flow
        mp = N.new("ShaderNodeMapping"); L.new(tc.outputs["Object"], mp.inputs["Vector"])
        sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
        cx = N.new("ShaderNodeCombineXYZ"); L.new(gn.outputs["flow"], cx.inputs["X"])
        L.new(tc.outputs["Object"], sub.inputs[0]); L.new(cx.outputs[0], sub.inputs[1])
        wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = sc; wv.bands_direction = "X"
        L.new(sub.outputs[0], wv.inputs["Vector"])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.6; mr.inputs["From Max"].default_value = 0.9
        L.new(wv.outputs["Fac"], mr.inputs["Value"])
        cur = _mix(N, L, cur, (0.85, 0.95, 1.0, 1.0), mr.outputs["Result"])
    if grow:                              # soil -> grass fade (G.gW / G.gR)
        cur = _mix(N, L, (*grow_from, 1.0), cur, gn.outputs[grow])
    if kind == "icefx":                   # water -> ice (G.ice)
        cur = _mix(N, L, cur, (0.50, 0.78, 1.0, 1.0), gn.outputs["ice"])
    if snow:
        ge = N.new("ShaderNodeNewGeometry"); sp = N.new("ShaderNodeSeparateXYZ"); L.new(ge.outputs["Normal"], sp.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 0.55; mr.inputs["From Max"].default_value = 0.85
        L.new(sp.outputs["Z"], mr.inputs["Value"])
        mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; L.new(mr.outputs["Result"], mu.inputs[0]); L.new(gn.outputs["snow"], mu.inputs[1])
        cur = _mix(N, L, cur, (0.93, 0.96, 1.0, 1.0), mu.outputs[0])
    if isinstance(cur, tuple): bs.inputs["Base Color"].default_value = cur
    else: L.new(cur, bs.inputs["Base Color"])
    if emit:
        if isinstance(cur, tuple): bs.inputs["Emission Color"].default_value = cur
        else: L.new(cur, bs.inputs["Emission Color"])
        bs.inputs["Emission Strength"].default_value = emit
    if alpha is not None:
        bs.inputs["Alpha"].default_value = alpha
        try: m.surface_render_method = "BLENDED"
        except AttributeError: m.blend_method = "BLEND"
    M[name] = m; return m


def c(h): h = h.lstrip("#"); return tuple((int(h[i:i + 2], 16) / 255) ** 2.2 for i in (0, 2, 4))
mat("grass", c("6fae4a"), kind="noise", sc=3.0, var=0.10)
mat("grassW", c("6fae4a"), kind="noise", sc=3.0, var=0.10, grow="gW", grow_from=c("7a5636"))
mat("grassR", c("6fae4a"), kind="noise", sc=3.0, var=0.10, grow="gR", grow_from=c("5a3d28"))
mat("topsoil", c("553826"), kind="noise", sc=6, var=0.10)
mat("clay", c("a8703f"), kind="noise", sc=4, var=0.08)
mat("clayTop", c("98653a"), kind="noise", sc=4, var=0.08)
mat("dark", c("6e4f3c"), kind="noise", sc=3, var=0.08)
mat("stone", c("9a9892"), rough=0.8)
mat("fillW", c("8c6340"), kind="clods", sc=9, var=0.18)
mat("liftA", c("a87a4a"), kind="noise", sc=7, var=0.07)
mat("liftB", c("7a5232"), kind="noise", sc=7, var=0.07)
mat("bed", c("6f7074"), kind="crushed", sc=30, var=0.22)
mat("gravel", c("cfc7b2"), kind="gravel", sc=15, var=0.16)
mat("geo", c("f4f1e6"), rough=0.95)
for i, h in enumerate(("b9b8b2", "b2b1ab", "bfbdb6")): mat(f"conc{i}", c(h), rough=0.85, kind="noise", sc=14, var=0.04)
mat("cap", c("8f8f92"), rough=0.8)
mat("drain", c("f2c12e"), rough=0.55, kind="bands", sc=60, var=0.25, snow=False)
mat("kg", c("c8622e"), rough=0.5, snow=False)
mat("pipein", c("3a2a20"), rough=0.9, snow=False)
mat("shaft", c("a3a3a0"), rough=0.85, kind="noise", sc=10, var=0.05)
mat("lid", c("55585e"), rough=0.6)
mat("pit", c("5e4130"), kind="noise", sc=6, var=0.1, snow=False)
mat("water", c("2f7de8"), rough=0.3, alpha=0.36, emit=0.1, snow=False, kind="icefx")
mat("wline", c("5aa8ff"), rough=0.2, emit=0.6, snow=False)
mat("arrowB", c("2b6fe0"), rough=0.4, emit=0.4, snow=False)
mat("plumb", c("ffffff"), rough=0.5, emit=0.7, snow=False)
mat("liftline", c("3b2616"), rough=1.0, snow=False)
mat("waterR", c("2f7de8"), rough=0.15, emit=0.35, snow=False)
mat("flowm", c("2f7de8"), rough=0.2, emit=0.35, snow=False, kind="flow", sc=14)
mat("drop", c("3b8cf0"), rough=0.1, emit=0.6, snow=False)
mat("icecr", c("ffffff"), rough=0.2, emit=0.8, snow=False)
mat("arrow", c("e53b2c"), rough=0.5, emit=0.35, snow=False)
mat("crack", c("2a1a12"), rough=1.0, snow=False)
mat("rain", c("cfe2ff"), rough=0.2, emit=0.8, alpha=0.65, snow=False)
mat("snowf", c("ffffff"), rough=0.5, emit=0.6, snow=False)
mat("yellow", c("f4b223"), rough=0.5)
mat("blk", c("2b2b2e"), rough=0.7, snow=False)
mat("glass", c("2c3e50"), rough=0.2, snow=False)
mat("red", c("d0392b"), rough=0.55)
mat("metal", c("6b6f76"), rough=0.4, snow=False)
mat("wallw", c("f1ebe0"), rough=0.9)
mat("roof", c("b4533a"), rough=0.8)
mat("wood", c("9a6b42"), rough=0.85)
mat("leaf", c("4f8f3c"), rough=0.9, kind="noise", sc=2, var=0.1)
mat("leaf2", c("3f7a34"), rough=0.9, kind="noise", sc=2, var=0.1)
mat("trunk", c("6b4a30"), rough=0.9)
mat("dust", c("d9cbb3"), rough=1.0, alpha=0.55, snow=False)
mat("soilclod", c("8c6340"), rough=1.0, snow=False)
mat("hill", c("78b55a"), rough=1.0, snow=True)


# ------------------------------------------------------------------ mesh helpers
def solid_data(xs, ys, top, bot, holes=(), ends=True):
    """closed-ish solid between bot(x,y) and top(x,y) over the xs*ys grid; front face (ys[0], the section) may carry
    holes = [(xa, xb, zlo(x), zhi(x))]: the band zlo..zhi is left open (a pipe / shaft sits there)."""
    V, F = [], []
    def v(p): V.append(p); return len(V) - 1
    nx, ny = len(xs), len(ys)
    TT = [[0] * nx for _ in ys]; BB = [[0] * nx for _ in ys]; zt = [[0] * nx for _ in ys]; zb = [[0] * nx for _ in ys]
    for j, y in enumerate(ys):
        for i, x in enumerate(xs):
            b = bot(x, y); t = max(top(x, y), b); zb[j][i], zt[j][i] = b, t
            TT[j][i] = v((x, y, t)); BB[j][i] = v((x, y, b))
    th = lambda j, i: zt[j][i] - zb[j][i] > 1e-5
    for j in range(ny - 1):
        for i in range(nx - 1):
            if not (th(j, i) or th(j, i + 1) or th(j + 1, i) or th(j + 1, i + 1)): continue
            F.append((TT[j][i], TT[j][i + 1], TT[j + 1][i + 1], TT[j + 1][i]))
            F.append((BB[j][i], BB[j + 1][i], BB[j + 1][i + 1], BB[j][i + 1]))
    y0 = ys[0]
    for i in range(nx - 1):
        if not (th(0, i) or th(0, i + 1)): continue
        xa, xb = xs[i], xs[i + 1]; xm = (xa + xb) / 2
        hb = next((h for h in holes if h[0] - 1e-6 <= xm <= h[1] + 1e-6), None)
        if hb is None:
            F.append((BB[0][i], BB[0][i + 1], TT[0][i + 1], TT[0][i])); continue
        la, lb, ha, hb_ = hb[2](xa), hb[2](xb), hb[3](xa), hb[3](xb)
        ta, tb = min(zt[0][i], la), min(zt[0][i + 1], lb)
        if ta > zb[0][i] + 1e-5 or tb > zb[0][i + 1] + 1e-5:
            F.append((BB[0][i], BB[0][i + 1], v((xb, y0, max(tb, zb[0][i + 1]))), v((xa, y0, max(ta, zb[0][i])))))
        ba, bb = max(zb[0][i], ha), max(zb[0][i + 1], hb_)
        if zt[0][i] > ba + 1e-5 or zt[0][i + 1] > bb + 1e-5:
            F.append((v((xa, y0, min(ba, zt[0][i]))), v((xb, y0, min(bb, zt[0][i + 1]))), TT[0][i + 1], TT[0][i]))
    j = ny - 1
    for i in range(nx - 1):
        if th(j, i) or th(j, i + 1): F.append((BB[j][i + 1], BB[j][i], TT[j][i], TT[j][i + 1]))
    if ends:
        for j in range(ny - 1):
            if th(j, 0) or th(j + 1, 0): F.append((BB[j + 1][0], BB[j][0], TT[j][0], TT[j + 1][0]))
            k = nx - 1
            if th(j, k) or th(j + 1, k): F.append((BB[j][k], BB[j + 1][k], TT[j + 1][k], TT[j][k]))
    return V, F


def setmi(me):
    if len(me.materials) < 2: return
    me.polygons.foreach_set("material_index", [0 if p.normal.z > 0.5 else 1 for p in me.polygons])


def mkobj(name, data, mats, cl, loc=(0, 0, 0)):
    V, F = data
    me = bpy.data.meshes.new(name); me.from_pydata(V, [], F); me.update()
    for m in mats: me.materials.append(m)
    setmi(me)
    ob = bpy.data.objects.new(name, me); ob.location = loc; cl.objects.link(ob); return ob


def remesh(ob, data):
    me = ob.data; mats = list(me.materials); me.clear_geometry(); V, F = data; me.from_pydata(V, [], F); me.update()
    if len(me.materials) == 0:
        for m in mats: me.materials.append(m)
    setmi(me)


def box_data(x0, x1, y0, y1, z0, z1, holes=()):
    xs = sorted(set([x0, x1] + [h[k] for h in holes for k in (0, 1) if x0 < h[k] < x1]))
    return solid_data(xs, [y0, y1], lambda x, y: z1, lambda x, y: z0, holes)


def box(name, x0, x1, y0, y1, z0, z1, mats, cl, holes=()):
    return mkobj(name, box_data(x0, x1, y0, y1, z0, z1, holes), mats if isinstance(mats, list) else [mats], cl)


def tube_data(path, ro, ri, n=12, caps=True):
    """thick-walled tube along a polyline (parallel-transport frames), closed manifold (annulus end caps)."""
    P = [Vector(p) for p in path]; T = []
    for i in range(len(P)):
        a, b = P[max(0, i - 1)], P[min(len(P) - 1, i + 1)]; T.append((b - a).normalized())
    up = Vector((0, 0, 1)) if abs(T[0].z) < 0.9 else Vector((1, 0, 0))
    Nn = (up - up.dot(T[0]) * T[0]).normalized(); fr = []
    for i in range(len(P)):
        Nn = (Nn - Nn.dot(T[i]) * T[i]).normalized(); fr.append((Nn.copy(), T[i].cross(Nn)))
    V, F = [], []
    for i, p in enumerate(P):
        Nv, Bv = fr[i]
        for r in (ro, ri):
            for k in range(n):
                a = 2 * math.pi * k / n; V.append(tuple(p + r * (math.cos(a) * Nv + math.sin(a) * Bv)))
    o = lambda i, k: i * 2 * n + k % n
    ii = lambda i, k: i * 2 * n + n + k % n
    for i in range(len(P) - 1):
        for k in range(n):
            F.append((o(i, k), o(i, k + 1), o(i + 1, k + 1), o(i + 1, k)))
            F.append((ii(i, k), ii(i + 1, k), ii(i + 1, k + 1), ii(i, k + 1)))
    if caps:
        e = len(P) - 1
        for k in range(n):
            F.append((o(0, k), ii(0, k), ii(0, k + 1), o(0, k + 1)))
            F.append((o(e, k), o(e, k + 1), ii(e, k + 1), ii(e, k)))
    return V, F


def cyl_data(c0, c1, r, n=14):
    """closed cylinder between centres c0, c1 (any direction)."""
    a, b = Vector(c0), Vector(c1); t = (b - a).normalized()
    up = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0)); nn = (up - up.dot(t) * t).normalized(); bb = t.cross(nn)
    V = [tuple(p + r * (math.cos(2 * math.pi * k / n) * nn + math.sin(2 * math.pi * k / n) * bb)) for p in (a, b) for k in range(n)]
    F = [(k, (k + 1) % n, n + (k + 1) % n, n + k) for k in range(n)]
    F.append(tuple(reversed(range(n)))); F.append(tuple(range(n, 2 * n)))
    return V, F


CUTTER = None
def section_cut(ob):
    """boolean away everything at y < 0 (the section plane) and bake the result."""
    global CUTTER
    if CUTTER is None:
        CUTTER = mkobj("cutter", box_data(-20, 20, -20, 0.0, -20, 20), [M["stone"]], CC); CUTTER.hide_render = True
    md = ob.modifiers.new("cut", "BOOLEAN"); md.operation = "DIFFERENCE"; md.object = CUTTER; md.solver = "EXACT"
    dg = bpy.context.evaluated_depsgraph_get(); ev = ob.evaluated_get(dg)
    me = bpy.data.meshes.new_from_object(ev); ob.modifiers.remove(md); old = ob.data; ob.data = me
    bpy.data.meshes.remove(old)
    return ob


def ico(name, r, m, cl, sub=1, sc=(1, 1, 1)):
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); bm.to_mesh(me); bm.free()
    me.materials.append(m); ob = bpy.data.objects.new(name, me); ob.scale = sc; cl.objects.link(ob); return ob


def poly2d(name, pts, y, m, cl, thick=0.0):
    """flat polygon in the x-z plane at depth y, facing the camera (-y). pts as (x, z), counter-clockwise seen from -y."""
    V = [(x, y, z) for x, z in pts]; F = [tuple(range(len(pts)))]
    return mkobj(name, (V, F), [m], cl)


# ------------------------------------------------------------------ terrain
WL = 5.5                         # wall / pit length along y (an embankment closes it beyond)
def jit(x, y): return 0.03 * (hsh(round(x, 3), round(y, 3)) - 0.5) if not (-1.25 < x < 0.45 and y < WL + 0.3) else 0.0
def NAT(x, y):
    """natural ground: high garden 1.4 left, lawn 0 right; beyond the wall end an embankment slope."""
    u = clamp((y - WL) / 1.2) if y > WL + 1e-6 else -1
    if u < 0:
        return (1.4 if x < -0.4501 else 0.0) + jit(x, y)
    xa, xb = lerp(-0.45, -0.95, u), lerp(-0.4499, 1.3, u)
    if x <= xa: z = 1.4
    elif x >= xb: z = 0.0
    else: z = lerp(1.4, 0.0, (x - xa) / (xb - xa))
    return z + jit(x, y)
def DK(x): return -1.75 + 0.12 * math.sin(1.3 * x + 0.5) + 0.05 * math.sin(3.7 * x)
def HW(x, y):
    if y > WL: return NAT(x, y)
    if x < -1.6: return NAT(x, y)
    if x < -0.5: return lerp(1.4, 0.0, (x + 1.6) / 1.1)
    return 0.0 + (jit(x, y) if x > 0.45 else 0.0)
def slopeR(x): return lerp(1.4, -0.30, (x + 2.0) / 0.9)
def HR(x, y):
    if y > WL: return NAT(x, y)
    if x <= -2.0: return NAT(x, y)
    if x <= -1.1: return slopeR(x)
    if x <= 0.30: return -1.0
    return NAT(x, y)

XS = sorted(set([round(-7 + 0.5 * i, 4) for i in range(5)] + [round(-5 + 0.1 * i, 4) for i in range(101)] + [round(5.5 + 0.5 * i, 4) for i in range(4)]
               + [-1.6, -1.1, -1.0999, -0.95, -0.85, -0.75, -0.58, -0.5, -0.4501, -0.45, -0.4499, 0.0, 0.30, 0.3001, 1.3, 2.0, 4.8]))
YS = [0.0, 0.5, 1.0, 1.5, 2.0, 2.5, 3.0, 3.5, 4.0, 4.5, 5.0, WL, WL + 0.0001, 6.0, 6.7, 7.5, 9.0, 11.0, 13.0, 16.0, 22.0]

def earth(name, H, cl, holes=()):
    ts = lambda x, y: min(NAT(x, y), H(x, y)); bs = lambda x, y: min(NAT(x, y) - (0.25 if x < 0.3 else 0.11), H(x, y))
    cb = lambda x, y: min(DK(x), H(x, y))
    mkobj(name + "_top", solid_data(XS, YS, ts, bs, holes), [M["grass"], M["topsoil"]], cl)
    mkobj(name + "_clay", solid_data(XS, YS, bs, cb, holes), [M["clayTop"], M["clay"]], cl)
    mkobj(name + "_dark", solid_data(XS, YS, cb, lambda x, y: -9.0, holes), [M["dark"], M["dark"]], cl)

earth("eW", HW, CW)
# pipe geometry (right world)
RO, RI, RB = 0.055, 0.047, 0.12          # pipe outer / inner radius, elbow bend radius
ZC0 = -0.20; PX = -0.70; YEND = 4.62; SL = 0.095 / (YEND - RB)
def zc(y): return ZC0 + SL * max(0.0, y - RB)
XL0 = PX + RB                             # lateral start (elbow end)
def zl(x): return ZC0 - 0.025 * max(0.0, x - XL0)
XSPOUT = 4.6                               # outlet pipe runs on, under the lawn, off the right edge of every shot
RL = RO + 0.012
hole_lat = (0.30, XSPOUT + 0.2, lambda x: zl(x) - RL, lambda x: zl(x) + RL)
earth("eR", HR, CRI)
earth("eRh", HR, CRH, holes=[hole_lat])

STONES = [(-3.3, -0.9, 0.13), (-2.6, -2.2, 0.10), (-1.7, -1.55, 0.09), (0.55, -1.75, 0.11), (2.1, -0.75, 0.12), (-0.4, -2.7, 0.14),
          (1.6, -2.4, 0.10), (-3.9, 0.35, 0.12), (-2.9, 0.9, 0.08), (2.7, -1.6, 0.09), (-4.2, -1.9, 0.12), (3.4, -0.4, 0.1)]
for i, (x, z, r) in enumerate(STONES):
    s = ico(f"stone{i}", r, M["stone"], CC, 1, (1.35, 0.55, 0.85)); s.location = (x, 0.01, z); s.rotation_euler = (0.3 * i, 0.0, 0.7 * i)

# ------------------------------------------------------------------ background garden (common)
def house(x0, y0, w, d, h):
    box("houseW", x0, x0 + w, y0, y0 + d, 1.4, 1.4 + h, [M["wallw"]], CC)
    rh = 1.3; V = [(x0 - 0.2, y0 - 0.2, 1.4 + h), (x0 + w + 0.2, y0 - 0.2, 1.4 + h), (x0 + w / 2, y0 - 0.2, 1.4 + h + rh),
                   (x0 - 0.2, y0 + d + 0.2, 1.4 + h), (x0 + w + 0.2, y0 + d + 0.2, 1.4 + h), (x0 + w / 2, y0 + d + 0.2, 1.4 + h + rh)]
    F = [(0, 1, 2), (3, 5, 4), (0, 3, 4, 1), (1, 4, 5, 2), (0, 2, 5, 3)]
    mkobj("roof", (V, F), [M["roof"]], CC)
    for k in range(3):
        xx = x0 + 0.6 + k * (w - 1.2) / 2
        box(f"win{k}", xx - 0.35, xx + 0.35, y0 - 0.02, y0, 2.4, 3.2, [M["glass"]], CC)
    box("door", x0 + w - 1.2, x0 + w - 0.5, y0 - 0.02, y0, 1.4, 3.0, [M["wood"]], CC)
house(-6.4, 9.0, 4.6, 3.5, 2.6)

def tree(name, x, y, z, s=1.0, m="leaf"):
    t = mkobj(name + "t", cyl_data((x, y, z), (x, y, z + 1.1 * s), 0.09 * s, 7), [M["trunk"]], CC)
    for k, (dx, dz, r) in enumerate(((0, 1.5, 0.75), (0.35, 1.15, 0.5), (-0.35, 1.2, 0.5))):
        o = ico(f"{name}c{k}", r * s, M[m], CC, 1); o.location = (x + dx * s, y, z + dz * s)
tree("tA", -1.6, 7.6, 1.4, 1.2); tree("tB", 2.3, 7.0, 0.0, 1.35, "leaf2"); tree("tC", -7.0, 6.5, 1.4, 1.0, "leaf2"); tree("tD", 4.0, 12.0, 0.0, 1.5)
for k, (x, y, z, r) in enumerate(((-3.2, 5.6, 1.4, 0.35), (1.7, 4.6, 0.0, 0.3), (2.8, 3.4, 0.0, 0.25), (-4.5, 7.8, 1.4, 0.4))):
    o = ico(f"bush{k}", r, M["leaf2"], CC, 1, (1.3, 1.0, 0.8)); o.location = (x, y, z + r * 0.5)
for k in range(13):                       # garden fence along the back of the high garden
    x = -7.0 + k * 0.55
    box(f"fp{k}", x - 0.04, x + 0.04, 13.0, 13.08, 1.4, 2.3, [M["wood"]], CC)
box("fr1", -7.0, -0.4, 12.98, 13.0, 1.95, 2.05, [M["wood"]], CC); box("fr2", -7.0, -0.4, 12.98, 13.0, 1.6, 1.7, [M["wood"]], CC)
for k in range(9):                        # low hedge at the back of the lawn
    o = ico(f"hedge{k}", 0.55, M["leaf"], CC, 1, (1.3, 0.8, 0.9)); o.location = (0.6 + k * 0.85, 14.5, 0.35)
far = mkobj("far", solid_data([-60, 60], [22.0, 90.0], lambda x, y: 0.6 + 0.0 * x, lambda x, y: -5), [M["hill"], M["hill"]], CC)

# ------------------------------------------------------------------ blocks
BH, BD, BLEN = 0.25, 0.45, 0.8
def blocks(prefix, z0, nc, cl, parent=None, hole=False):
    out = []
    for cidx in range(nc):
        off = 0.0 if cidx % 2 == 0 else BLEN / 2; y = 0.0; k = 0
        edges = [0.0] + [e for e in [off + BLEN * i for i in range(1, 12)] if 0 < e < WL] + [WL]
        if off > 0: edges = sorted(set([0.0, off] + [off + BLEN * i for i in range(1, 12) if off + BLEN * i < WL] + [WL]))
        for a, b in zip(edges, edges[1:]):
            zb = z0 + cidx * BH
            holes = []
            if hole and cidx == 0 and a == 0.0:
                holes = [(-0.45, 0.0, lambda x: zl(max(x, XL0)) - RO * 0.98, lambda x: zl(max(x, XL0)) + RO * 0.98)]
            ob = box(f"{prefix}{cidx}_{k}", -BD + 0.004, -0.004, a + 0.004 if a > 0 else 0.0, b - 0.004, zb + 0.003, zb + BH - 0.003,
                     [M[f"conc{int(hsh(cidx, k, 3.3) * 3)}"]], cl, holes)
            if not holes:
                bv = ob.modifiers.new("bv", "BEVEL"); bv.width = 0.012; bv.segments = 1; bv.limit_method = "ANGLE"
            if parent: ob.parent = parent
            out.append(dict(ob=ob, c=cidx, y=a, k=k)); k += 1
    return out

def caps(prefix, z, cl, parent=None):
    out = []
    for k in range(int(WL / BLEN) + 1):
        a, b = k * BLEN, min(WL, (k + 1) * BLEN)
        if b - a < 0.05: continue
        ob = box(f"{prefix}{k}", -BD - 0.03, 0.03, a + (0.004 if a > 0 else 0), b - 0.004, z, z + 0.08, [M["cap"]], cl)
        if parent: ob.parent = parent
        out.append(dict(ob=ob, y=a))
    return out

PIV = bpy.data.objects.new("pivW", None); CW.objects.link(PIV)
WBL = blocks("wb", 0.0, 6, CW, PIV)
WCAP = caps("wcap", 1.5, CW, PIV)
RBL = blocks("rb", -0.30, 7, CR, None, hole=True)
RCAP = caps("rcap", 1.45, CR)

# ------------------------------------------------------------------ wrong world: backfill, water, ice, arrows, cracks, fence
TILTMAX = math.radians(9.0)
XSB = [-1.6 + i * 1.15 / 12 for i in range(13)]; YSB = [0.0, 0.7, 1.4, 2.1, 2.8, 3.5, 4.2, 4.9, WL]
def bfW_data(f, s):
    bot = lambda x, y: HW(x, y) if x > -1.6 + 1e-6 else 1.4
    V, F = solid_data(XSB, YSB, lambda x, y: lerp(bot(x, y), 1.4 + 0.6 * jit(x + 3, y), f), bot)
    a = TILTMAX * s; V2 = []
    for (x, y, z) in V:
        w = clamp((x + 1.6) / 1.15) ** 1.3
        V2.append((x + w * z * math.tan(a), y, z - 0.14 * s * w * clamp(z / 1.4)))
    return V2, F
BFW = mkobj("bfW", bfW_data(0.0, 0.0), [M["grassW"], M["fillW"]], CW)
CACHE = {}
WATW = mkobj("watW", ([(0, -0.004, 0), (0.1, -0.004, 0), (0.1, -0.004, 0.1)], [(0, 1, 2)]), [M["water"]], CW)
DROPW = [ico(f"dw{k}", 0.028, M["drop"], CW, 1, (0.8, 0.5, 1.3)) for k in range(14)]
ICEC = []
for k in range(12):
    r = 0.05 + 0.025 * hsh(k, 1.7); pts = []
    for j in range(12):
        a = math.pi * 2 * j / 12; rr = r if j % 2 == 0 else r * 0.35; pts.append((rr * math.cos(a), rr * math.sin(a)))
    ICEC.append(poly2d(f"ice{k}", pts, -0.009, M["icecr"], CW))
ARB = [poly2d(f"arb{k}", [(-0.15, -0.03), (0.04, -0.03), (0.04, -0.075), (0.15, 0.0), (0.04, 0.075), (0.04, 0.03), (-0.15, 0.03)], -0.012, M["arrowB"], CW) for k in range(3)]
WLINE = mkobj("wline", ([(0, -0.006, 0), (0.1, -0.006, 0), (0.1, -0.006, 0.01), (0, -0.006, 0.01)], [(0, 1, 2, 3)]), [M["wline"]], CW)
PLUMB = []
for k in range(9):
    PLUMB.append(mkobj(f"plumb{k}", box_data(-0.008, 0.008, -0.03, -0.014, k * 0.2, k * 0.2 + 0.11), [M["plumb"]], CW))
ARW = [poly2d(f"arw{k}", [(-0.2, -0.045), (0.06, -0.045), (0.06, -0.10), (0.2, 0.0), (0.06, 0.10), (0.06, 0.045), (-0.2, 0.045)], -0.012, M["arrow"], CW) for k in range(3)]
CRK = []
def crack_data(x0, w, seed):
    pts = [(0.06 * (hsh(seed, i) - 0.5), i * 0.35) for i in range(int(WL / 0.35) + 1)]
    V = []; F = []
    for i, (x, y) in enumerate(pts):
        V += [(x - w / 2, y, 0.0), (x + w / 2, y, 0.0)]
        if i: F.append((2 * i - 2, 2 * i - 1, 2 * i + 1, 2 * i))
    return V, F
for k, x0 in enumerate((-1.62, -1.25)):
    o = mkobj(f"crk{k}", crack_data(x0, 0.05, k), [M["crack"]], CW); o.location = (x0, 0, 1.4 + 0.012); o["x0"] = x0; CRK.append(o)
CRKF = poly2d("crkF", [(-1.62, 1.4), (-1.58, 1.4), (-1.08, 0.7), (-1.13, 0.7)], -0.006, M["crack"], CW)
def fence(prefix, x, y0, y1, z, cl):
    obs = []
    n = int((y1 - y0) / 0.5) + 1
    for k in range(n):
        y = y0 + k * 0.5; obs.append(box(f"{prefix}p{k}", x - 0.035, x + 0.035, y - 0.035, y + 0.035, 0.0, 0.8, [M["wood"]], cl))
    obs.append(box(f"{prefix}r1", x - 0.02, x + 0.02, y0, y0 + (n - 1) * 0.5, 0.55, 0.62, [M["wood"]], cl))
    obs.append(box(f"{prefix}r2", x - 0.02, x + 0.02, y0, y0 + (n - 1) * 0.5, 0.25, 0.32, [M["wood"]], cl))
    e = bpy.data.objects.new(prefix, None); cl.objects.link(e); e.location = (x, 0, z)
    for o in obs:
        o.parent = e; o.location = (-x, 0, 0)
    return e
FENW = fence("fenW", -1.15, 1.2, 4.2, 1.4, CW)
FENR = fence("fenR", -1.15, 1.2, 4.2, 1.4, CR)

# ------------------------------------------------------------------ right world
PLUG = mkobj("plug", box_data(-1.1, 0.30, 0.0, WL, -1.0, 0.0), [M["clayTop"], M["clay"]], CR)
BED = mkobj("bed", box_data(-1.1, 0.30, 0.0, WL, -1.0, -0.999), [M["bed"]], CR)
def wedge_data():
    ys = [0.0, RB, YEND, YEND + 0.06]
    return solid_data([-0.80, -0.60], ys, lambda x, y: zc(min(y, YEND)) - RO + 0.005, lambda x, y: -0.30)
WEDGE = mkobj("wedge", wedge_data(), [M["gravel"]], CR)
GTB = box("gtB", -0.86, -0.45, 0.0, WL, -0.302, -0.288, [M["geo"]], CR)
GTK = box("gtK", -0.872, -0.858, 0.0, WL, -0.30, 0.05, [M["geo"]], CR)
GTF = box("gtF", -0.007, 0.007, 0.0, WL, 0.0, 0.40, [M["geo"]], CR); GTF.location = (-0.865, 0, 0.05)
pk_hole = (-0.75, -0.45, lambda x: zl(max(x, XL0)) - RO * 0.98, lambda x: zl(max(x, XL0)) + RO * 0.98)
PKG = mkobj("pkg", box_data(-0.858, -0.45, 0.0, WL, -0.288, -0.287, [pk_hole]), [M["gravel"]], CR)
COL = mkobj("col", box_data(-0.858, -0.45, 0.0, WL, 0.05, 0.051), [M["gravel"]], CR)
GTC = mkobj("gtC", box_data(-0.872, -0.858, 0.0, WL, 0.05, 0.051), [M["geo"]], CR)
gw_hole = (-0.47, -0.44, lambda x: ZC0 - RO, lambda x: ZC0 + RO)
GTW = mkobj("gtW", box_data(-0.459, -0.448, 0.0, WL, -0.29, -0.289, [gw_hole]), [M["geo"]], CR)
GTT = box("gtT", -0.872, -0.45, 0.0, WL, 1.15, 1.165, [M["geo"]], CR)
LIFTZ = [(-0.30, 0.10), (0.10, 0.50), (0.50, 0.90), (0.90, 1.15)]
XSL = sorted(set([-2.0 + i * 0.05 for i in range(24)] + [-1.1, -0.872]))
XSL = [x for x in XSL if x <= -0.872 + 1e-9]
def lift_data(i, f):
    z0, z1 = LIFTZ[i]
    bot = lambda x, y: max(z0, slopeR(x) if x > -2.0 else 1.4)
    return solid_data(XSL, [0.0, WL], lambda x, y: lerp(bot(x, y), z1, f), bot)
LIFTS = [mkobj(f"lift{i}", lift_data(i, 0.0), [M["liftA" if i % 2 == 0 else "liftB"]], CR) for i in range(4)]
XST = sorted(set([-2.0 + i * 0.1 for i in range(16)] + [-0.872, -0.45]))
XST = [x for x in XST if x <= -0.45 + 1e-9]
def tsR_data(f):
    bot = lambda x, y: max(1.15, slopeR(x) if x > -2.0 else 1.4)
    return solid_data(XST, [0.0, 1.0, 2.0, 3.0, 4.0, WL], lambda x, y: lerp(bot(x, y), 1.4 + 0.6 * jit(x + 3, y), f), bot)
TSR = mkobj("tsR", tsR_data(0.0), [M["grassR"], M["topsoil"]], CR)
ff_hole = (0.0, 0.30, lambda x: zl(x) - RO * 0.98, lambda x: zl(x) + RO * 0.98)
FFILL = mkobj("ffill", box_data(0.0, 0.30, 0.0, WL, -0.30, -0.299, [ff_hole]), [M["grassR"], M["clay"]], CR)

# pipes
drain_path = [(PX, y, zc(y)) for y in [RB + i * (YEND - RB) / 12 for i in range(13)]]
DRAIN = mkobj("drain", tube_data(drain_path, RO, RI, 12), [M["drain"]], CR)
DCAP = mkobj("dcap", cyl_data((PX, YEND - 0.01, zc(YEND)), (PX, YEND + 0.04, zc(YEND)), RO + 0.008, 12), [M["drain"]], CR)
kg_path = [(PX + RB + RB * math.cos(a), RB + RB * math.sin(a), ZC0) for a in [math.pi + i * (math.pi / 2) / 6 for i in range(7)]]
kg_path = [(PX, RB + 0.03, ZC0)] + kg_path + [(x, 0.0, zl(x)) for x in [XL0 + 0.05 + i * (XSPOUT - XL0 - 0.05) / 10 for i in range(11)]]
NEL = 8
KG = section_cut(mkobj("kg", tube_data(kg_path[:NEL] + [(XL0 + 0.01, 0.0, ZC0)], RO, RI, 16), [M["kg"]], CR))
_O = Vector((XL0, 0.0, ZC0))
KGL = section_cut(mkobj("kgl", tube_data([tuple(Vector(p) - _O) for p in [(XL0 - 0.004, 0.0, ZC0)] + kg_path[NEL:]], RO, RI, 16), [M["kg"]], CR, loc=tuple(_O)))
DRAIN_E = bpy.data.objects.new("drainE", None); CR.objects.link(DRAIN_E)
for o in (DRAIN, DCAP, KG, KGL): o.parent = DRAIN_E
# lateral reveal: a mask box that hides the not-yet-laid part of the outlet pipe (moves right as the pipe is laid)
def halftube_data(x0, x1, r, n=10, m=8):
    V = []; F = []
    for i in range(m + 1):
        x = x0 + (x1 - x0) * i / m
        for k in range(n + 1):
            a = math.pi * k / n; V.append((x, r * math.sin(a), zl(x) + r * math.cos(a)))
    for i in range(m):
        for k in range(n):
            a0 = i * (n + 1) + k; F.append((a0, a0 + 1, a0 + n + 2, a0 + n + 1))
    return V, F
mkobj("latL", halftube_data(0.30, XSPOUT + 0.2, RL, 10, 30), [M["pit"]], CRH)
KGMASK = None
# water (right world, final beat)
def ribbon_data(pts, w, z_off=0.0):
    V = []; F = []
    for i, p in enumerate(pts):
        a, b = Vector(pts[max(0, i - 1)]), Vector(pts[min(len(pts) - 1, i + 1)]); t = (b - a).normalized(); s = t.cross(Vector((0, 0, 1))).normalized()
        P = Vector(p) + Vector((0, 0, z_off))
        V += [tuple(P - s * w / 2), tuple(P + s * w / 2)]
        if i: F.append((2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1))
    return V, F
wpath = [(PX, 1.0, zc(1.0))] + kg_path[1:]
def flowstrip_data(x0, x1, m=24):
    V = []; F = []
    for i in range(m + 1):
        x = x0 + (x1 - x0) * i / m; V += [(x, 0.004, zl(x) - RI + 0.004), (x, 0.004, zl(x) - 0.2 * RI)]
        if i: F.append((2 * i - 2, 2 * i, 2 * i + 1, 2 * i - 1))
    return V, F
FLOW = mkobj("flow", flowstrip_data(XL0 - 0.02, XSPOUT), [M["flowm"]], CR)
SEEP = [ico(f"sp{k}", 0.026, M["drop"], CR, 1, (0.8, 0.5, 1.3)) for k in range(18)]
FDOT = [ico(f"fd{k}", 0.016, M["icecr"], CR, 1) for k in range(12)]

# ------------------------------------------------------------------ machines
def part(name, x0, x1, y0, y1, z0, z1, m, par):
    o = box(name, x0, x1, y0, y1, z0, z1, [M[m]], CR); o.parent = par; return o
def pivot(name, loc, par):
    e = bpy.data.objects.new(name, None); CR.objects.link(e); e.parent = par; e.location = loc; return e
EXC = bpy.data.objects.new("exc", None); CR.objects.link(EXC); EXC.location = (1.45, 3.6, 0.0)
for s in (-1, 1):
    part(f"trk{s}", -0.75, 0.75, s * 0.45 - 0.16, s * 0.45 + 0.16, 0.0, 0.32, "blk", EXC)
EXU = pivot("excU", (0, 0, 0.32), EXC)                            # upper structure, swings about z
part("body", -0.45, 0.65, -0.42, 0.42, 0.0, 0.45, "yellow", EXU)
part("cab", -0.35, 0.15, -0.40, 0.08, 0.45, 1.05, "yellow", EXU)
part("cabw", -0.36, 0.14, -0.41, 0.07, 0.62, 0.98, "glass", EXU)
part("cw", 0.45, 0.70, -0.40, 0.40, 0.05, 0.50, "blk", EXU)
BOOM = pivot("boom", (-0.35, 0.22, 0.40), EXU)
part("boomP", -1.45, 0.0, -0.07, 0.07, -0.08, 0.08, "yellow", BOOM)
ARM = pivot("arm", (-1.45, 0, 0), BOOM)
part("armP", -1.05, 0.0, -0.06, 0.06, -0.06, 0.06, "yellow", ARM)
BUCK = pivot("buck", (-1.05, 0, 0), ARM)
part("bk1", -0.30, 0.0, -0.17, 0.17, -0.05, 0.05, "blk", BUCK); part("bk2", -0.32, -0.26, -0.17, 0.17, -0.05, 0.25, "blk", BUCK)
LOAD = ico("load", 0.13, M["soilclod"], CR, 1, (1.2, 1.4, 0.8)); LOAD.parent = BUCK; LOAD.location = (-0.17, 0, 0.12)
DUMP = ico("dumpile", 0.5, M["soilclod"], CR, 1, (1.2, 1.0, 0.5)); DUMP.location = (1.6, 5.6, 0.0)

CMP = bpy.data.objects.new("cmp", None); CR.objects.link(CMP)
part("cplate", -0.18, 0.18, -0.25, 0.25, 0.0, 0.05, "metal", CMP)
part("cbody", -0.13, 0.13, -0.16, 0.14, 0.05, 0.27, "red", CMP)
part("ctop", -0.10, 0.10, -0.12, 0.10, 0.27, 0.33, "blk", CMP)
for s in (-1, 1):
    h = mkobj(f"ch{s}", cyl_data((s * 0.08, 0.10, 0.20), (s * 0.10, 0.62, 0.78), 0.015, 6), [M["blk"]], CR); h.parent = CMP
h = mkobj("chg", cyl_data((-0.12, 0.62, 0.78), (0.12, 0.62, 0.78), 0.02, 6), [M["blk"]], CR); h.parent = CMP
DUST = [ico(f"dust{k}", 0.05, M["dust"], CR, 1) for k in range(6)]

# pour particles (stones / clods falling into place)
POURS = []
def pour(name, n, m, t0, dur, x0, x1, ztop_fn, r=0.04, cl=CR, ylo=0.15, yhi=1.3):
    for k in range(n):
        o = ico(f"{name}{k}", r * (0.75 + 0.5 * hsh(k, 2.2, len(name))), M[m], cl, 1, (1.2, 1.0, 0.8))
        o.rotation_euler = (hsh(k, 1) * 3, hsh(k, 2) * 3, hsh(k, 3) * 3)
        POURS.append(dict(ob=o, ts=t0 + dur * k / n, x=lerp(x0, x1, hsh(k, 4.4, len(name))), y=lerp(ylo, yhi, hsh(k, 5.5, len(name))), zf=ztop_fn))

# ------------------------------------------------------------------ precipitation
NR, NS = 260, 160
def streaks(n, seed, sz):
    V = []; F = []
    for k in range(n):
        b = len(V)
        for dx, dz in ((-sz[0], 0), (sz[0], 0), (sz[0], sz[1]), (-sz[0], sz[1])): V.append((dx, 0, dz))
        F.append((b, b + 1, b + 2, b + 3))
    return V, F
RAIN = mkobj("rain", streaks(NR, 1, (0.006, 0.16)), [M["rain"]], CC)
SNOW = mkobj("snow", streaks(NS, 2, (0.018, 0.036)), [M["snowf"]], CC)
def precip(ob, n, t, amt, speed, seed, sway, sz):
    V = []
    for k in range(n):
        x = lerp(-3.4, 2.6, hsh(k, seed)); y = lerp(0.15, 6.0, hsh(k, seed + 1)); h = 4.6
        z = 4.2 - ((t * speed + hsh(k, seed + 2) * h) % h) - 0.6
        x += sway * math.sin(t * 1.7 + k)
        vis = hsh(k, seed + 3) < amt
        s = (1.0 if vis else 0.0)
        for dx, dz in ((-sz[0], 0), (sz[0], 0), (sz[0], sz[1]), (-sz[0], sz[1])):
            V.append((x + dx * s + 0.03 * dz * s, y, z + dz * s))
    ob.data.vertices.foreach_set("co", [c for v in V for c in v]); ob.data.update()

# ------------------------------------------------------------------ world / light / camera / render
wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True
WN, WLK = wd.node_tree.nodes, wd.node_tree.links
bgn = WN["Background"]; tcw = WN.new("ShaderNodeTexCoord"); spw = WN.new("ShaderNodeSeparateXYZ"); WLK.new(tcw.outputs["Generated"], spw.inputs[0])
mrw = WN.new("ShaderNodeMapRange"); mrw.inputs["From Min"].default_value = -0.05; mrw.inputs["From Max"].default_value = 0.45; WLK.new(spw.outputs["Z"], mrw.inputs["Value"])
skyA = WN.new("ShaderNodeRGB"); skyB = WN.new("ShaderNodeRGB"); skyA.name = "skyA"; skyB.name = "skyB"
mxw = WN.new("ShaderNodeMix"); mxw.data_type = "RGBA"; WLK.new(mrw.outputs["Result"], mxw.inputs[0]); WLK.new(skyA.outputs[0], mxw.inputs[6]); WLK.new(skyB.outputs[0], mxw.inputs[7])
WLK.new(mxw.outputs[2], bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = 1.0
SKY = dict(day=(c("e9f2fb"), c("8fc0ef")), winter=(c("dfe5ec"), c("9fb0c4")), rain=(c("c9d3de"), c("8796a8")))
def sky(mode_mix):
    A = [0, 0, 0]; B = [0, 0, 0]
    for k, w_ in mode_mix.items():
        for i in range(3): A[i] += SKY[k][0][i] * w_; B[i] += SKY[k][1][i] * w_
    skyA.outputs[0].default_value = (*A, 1); skyB.outputs[0].default_value = (*B, 1)

sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 3.6; sun.angle = math.radians(6); sun.color = (1.0, 0.96, 0.9)
SUN = bpy.data.objects.new("sun", sun); CC.objects.link(SUN)
SUN.rotation_euler = Vector((0.42, 0.72, -0.58)).to_track_quat("-Z", "Y").to_euler()

cam = bpy.data.cameras.new("cam"); cam.sensor_fit = "HORIZONTAL"; cam.sensor_width = 36; cam.clip_start = 0.05; cam.clip_end = 200
CAM = bpy.data.objects.new("cam", cam); CC.objects.link(CAM); S.camera = CAM

S.render.engine = "BLENDER_EEVEE_NEXT"
S.eevee.taa_render_samples = int(arg("--samples", 16))
S.eevee.use_shadows = True
try: S.eevee.use_raytracing = False
except AttributeError: pass
S.render.resolution_x, S.render.resolution_y = 1080, 1920
S.render.resolution_percentage = int(arg("--res", 100))
S.view_settings.view_transform = arg("--view", "AgX")
try: S.view_settings.look = arg("--look", "AgX - Medium High Contrast")
except TypeError: pass
S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGB"
S.render.film_transparent = False
S.render.filter_size = 1.2

# camera path: (t, position, target, lens); Catmull-Rom through the keys + a slow drift so the frame never freezes
def ok(t, tgt, d, yaw, pitch, lens):
    y, p = math.radians(yaw), math.radians(pitch)
    T = Vector(tgt); return (t, tuple(T + d * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))), tgt, lens)
CAMW = [ok(-0.5, (-0.50, 0, 0.30), 3.75, 4, 13, 50), ok(0.0, (-0.50, 0, 0.30), 3.7, 4, 13, 50),
        ok(W("w1", "kész"), (-0.52, 0, 0.28), 3.5, 7, 14, 50), ok(BT("w2"), (-0.52, 0, 0.28), 3.45, 4, 14, 50),
        ok(W("w2", "csúszik"), (-0.55, 0, 0.28), 3.4, 4, 15, 50), ok(BT("w3") + 1.2, (-0.58, 0, 0.24), 3.35, 4, 13, 50),
        ok(W("w3", "előrenyomja"), (-0.60, 0, 0.22), 3.25, 4, 12, 50), ok(T4 + 0.5, (-0.60, 0, 0.22), 3.2, 4, 12, 50)]
CAMR = [ok(T4 - 0.5, (0.2, 0, -0.35), 5.7, 2, 16, 50), ok(T4, (0.2, 0, -0.35), 5.6, 2, 16, 50),
        ok(BT("w5"), (0.0, 0, -0.40), 5.0, 2, 16, 50), ok(W("w5", "1 m"), (-0.35, 0, -0.45), 4.3, 1, 15, 50),
        ok(W("w5", "tömörített"), (-0.45, 0, -0.45), 4.1, 0, 15, 50), ok(BT("w6"), (-0.45, 0, -0.50), 4.0, 2, 16, 50),
        ok(W("w6", "dréncsövet"), (-0.40, 0, -0.50), 4.2, 10, 20, 50), ok(W("w6", "2%"), (-0.30, 0, -0.50), 4.3, 18, 24, 50),
        ok(BT("w7") + 0.3, (-0.45, 0, -0.40), 3.4, 10, 16, 50), ok(W("w7", "geotext"), (-0.55, 0, -0.35), 2.7, 5, 12, 50),
        ok(BT("w8") + 0.2, (-0.55, 0, -0.15), 3.9, 3, 13, 50), ok(W("w8", "tömöríti"), (-0.55, 0, -0.10), 4.2, 2, 13, 50),
        ok(W("w9", "elfolyik"), (-0.10, 0, -0.30), 3.9, 4, 13, 50), ok(W("w9", "áll"), (-0.50, 0, -0.10), 4.3, 1, 13, 50),
        ok(TEND3D + 1.0, (-0.50, 0, -0.10), 4.4, 0, 13, 50)]


def cr(keys, t):
    ts = [k[0] for k in keys]
    i = max(0, min(len(keys) - 2, max(j for j in range(len(ts)) if ts[j] <= t) if t >= ts[0] else 0))
    u = clamp((t - ts[i]) / max(1e-6, ts[i + 1] - ts[i]))
    def P(j, c): return Vector(keys[max(0, min(len(keys) - 1, j))][c]) if c < 3 else keys[max(0, min(len(keys) - 1, j))][c]
    out = []
    for c in (1, 2, 3):
        p0, p1, p2, p3 = P(i - 1, c), P(i, c), P(i + 1, c), P(i + 2, c)
        u2, u3 = u * u, u * u * u
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u2 + (-p0 + 3 * p1 - 3 * p2 + p3) * u3))
    return out


def set_cam(t, world):
    pos, tgt, lens = cr(CAMW if world == "W" else CAMR, t)
    pos = pos + Vector((0.06 * math.sin(t * 2 * math.pi / 7.3), 0.05 * math.sin(t * 2 * math.pi / 6.1 + 2.0), 0.05 * math.sin(t * 2 * math.pi / 5.3 + 1.0)))
    CAM.location = pos; CAM.rotation_euler = (tgt - pos).to_track_quat("-Z", "Y").to_euler(); cam.lens = lens


# ------------------------------------------------------------------ state(t)
def drop_z(t, ts, h=0.7, d=0.28):
    """block / item falling into place: hidden before ts, falls h in d seconds with a tiny settle."""
    if t < ts: return None
    p = clamp((t - ts) / d)
    z = h * (1 - p * p)
    if p >= 1: z = -0.012 * math.sin(clamp((t - ts - d) / 0.14) * math.pi)
    return z


def show(ob, v): ob.hide_render = not v
def show_tree(ob, v):
    for o in [ob] + list(ob.children_recursive): o.hide_render = not v


def place_blocks(bl, t, tstart, dt_course, dy=0.03, h=0.7, course_times=None):
    for b in bl:
        ts = (course_times[b["c"]] if course_times else tstart + b["c"] * dt_course) + dy * b["k"]
        z = drop_z(t, ts, h)
        show(b["ob"], z is not None)
        if z is not None: b["ob"].location = (0, 0, z)


def state(t, world):
    set_cam(t, world)
    for cl, v in ((CW, world == "W"), (CR, world == "R")):
        cl.hide_render = not v
    gset("snow", 0); gset("ice", 0); gset("flow", t * 0.35); sky(dict(day=1.0)); sun.energy = 3.6
    rain_amt = 0.0; snow_amt = 0.0
    anch = {}
    if world == "W":
        CRH.hide_render = True; CRI.hide_render = True
        # beat 1: stack blocks, dump soil, grass
        tb = 0.12
        place_blocks(WBL, t, tb, 0.30, 0.025)
        for cp in WCAP:
            z = drop_z(t, tb + 6 * 0.30 + 0.05 + 0.02 * cp["y"]); show(cp["ob"], z is not None)
            if z is not None: cp["ob"].location = (0, 0, 1.5 * 0 + z)
        tf = W("w1", "visszatöltöd") - 0.25
        f = ease(rp(t, tf, 1.5)); gset("gW", ease(rp(t, W("w1", "kész") - 0.3, 0.6)))
        # beat 2: winters, tilt, cracks, slide
        t2 = BT("w2")
        wint = 0.0
        for k, (a, b) in enumerate(((t2 + 0.15, t2 + 1.05), (t2 + 1.35, t2 + 2.25), (t2 + 2.55, t2 + 3.5))):
            wint = max(wint, clamp(min((t - a) / 0.25, (b - t) / 0.25)))
        tilt1 = 6.0 * ease(rp(t, W("w2", "fal") - 0.1, 1.6))
        tilt2 = 3.0 * ease(rp(t, W("w3", "előrenyomja") - 0.15, 0.9))
        tilt = math.radians(tilt1 + tilt2)
        PIV.rotation_euler = (0, tilt, 0)
        s = tilt / TILTMAX
        key = (round(f, 4), round(s, 4))
        if CACHE.get("bfw") != key: remesh(BFW, bfW_data(max(f, 0.0005), s)); CACHE["bfw"] = key
        show(BFW, f > 0.001)
        if f > 0: anch["fill"] = (-1.0, -0.01, 1.0)
        ca = ease(rp(t, W("w2", "előredől") - 0.1, 0.8))
        for k_, o in enumerate(CRK):
            show(o, ca > 0.01); o.scale = (max(0.01, ca * (1.0 + 0.6 * ease(rp(t, W("w2", "csúszik"), 1.0)))), 1, 1)
            o.location = (o["x0"] + (0.04 * s if k_ == 1 else 0.0), 0, 1.4 + 0.012 - (0.05 * s if k_ == 1 else 0))
        show(CRKF, ca > 0.01); CRKF.scale = (1, 1, 1)
        FENW.location = (-1.15 + 1.4 * math.tan(TILTMAX * s) * 0.33, 0, 1.4 - 0.05 * s)
        FENW.rotation_euler = (0, TILTMAX * s * 0.9, 0)
        show_tree(FENW, f > 0.95)
        # beat 3: rain -> water table; frost -> ice + arrows
        t3 = BT("w3")
        rain3 = clamp(min((t - t3 + 0.1) / 0.4, (W("w3", "télen") + 0.2 - t) / 0.4))
        snow3 = clamp(min((t - W("w3", "télen") + 0.15) / 0.4, (BT("w4") + 0.3 - t) / 0.4))
        lvl = 0.95 * ease(rp(t, W("w3", "mögött") - 0.3, 1.5))
        frz = ease(rp(t, W("w3", "megfagy") - 0.1, 0.6)); gset("ice", frz)
        if lvl > 0.01:
            a = tilt; xs_ = lambda z: lerp(-0.5, -1.6, z / 1.4) + 0.01; xw = lambda z: -0.45 * math.cos(a) + z * math.sin(a) - 0.01
            pts = [(xs_(0.02), 0.02), (xw(0.02), 0.02), (xw(lvl), lvl), (xs_(lvl), lvl)]
            remesh(WATW, ([(x, -0.004, z) for x, z in pts], [(0, 1, 2, 3)])); show(WATW, True)
            remesh(WLINE, ([(xs_(lvl) + 0.01, -0.006, lvl - 0.012), (xw(lvl), -0.006, lvl - 0.012), (xw(lvl), -0.006, lvl + 0.012), (xs_(lvl) + 0.01, -0.006, lvl + 0.012)], [(0, 1, 2, 3)])); show(WLINE, frz < 0.5)
        else: show(WATW, False); show(WLINE, False)
        pl = clamp(tilt / math.radians(1.0)); 
        for k, o in enumerate(PLUMB): show(o, pl > 0.5 and t < T4)
        tb_ = W("w3", "víz") - 0.15; tr_ = W("w3", "előrenyomja") - 0.35
        for k, o in enumerate(ARB):
            p = back(rp(t, tb_ + 0.08 * k, 0.3)); on = p > 0.01 and t < tr_ + 0.1; show(o, on)
            z = 0.15 + 0.22 * k; pul = 0.05 * math.sin(max(0, t - tb_) * 8 + k)
            o.location = (-0.78 + z * math.sin(tilt) + pul, 0, z); o.scale = (p, 1, p)
        if t > tb_: anch["water"] = (-0.85 + 0.37 * math.sin(tilt), -0.01, 0.37)
        for k, o in enumerate(DROPW):
            ph = (t * 0.9 + hsh(k, 7)) % 1.0; on = rain3 > 0.2 and t < W("w3", "megfagy")
            show(o, on)
            if on:
                zt = 1.35; z = lerp(zt, max(lvl, 0.05), ph); x = lerp(-1.45, -0.6, hsh(k, 8)) ; x = max(x, lerp(-0.5, -1.6, z / 1.4) + 0.05)
                o.location = (x + z * math.sin(tilt), -0.012, z)
        for k, o in enumerate(ICEC):
            p = back(rp(t, W("w3", "megfagy") - 0.15 + 0.05 * k, 0.35)); show(o, p > 0.01 and lvl > 0.1)
            z = 0.1 + (lvl - 0.2) * hsh(k, 11); x = lerp(lerp(-0.5, -1.6, z / 1.4) + 0.12, -0.55 + z * math.sin(tilt), hsh(k, 12))
            o.location = (x, 0, z); o.scale = (p, 1, p); o.rotation_euler = (0, t * 0.6 + k, 0)
        if frz > 0.5: anch["ice"] = (-0.95 + 0.75 * math.sin(tilt), -0.01, 0.75)
        ta = W("w3", "előrenyomja") - 0.35
        for k, o in enumerate(ARW):
            p = back(rp(t, ta + 0.1 * k, 0.3)); show(o, p > 0.01)
            z = 0.22 + 0.27 * k; pul = 0.06 * math.sin(max(0, t - ta) * 9 + k)
            o.location = (-0.62 + z * math.sin(tilt) + pul, 0, z); o.scale = (p, 1, p)
        if t > ta: anch["arrows"] = (-0.75, -0.01, 0.5)
        wsnow = max(wint, snow3)
        gset("snow", 0.85 * wsnow); sky(dict(day=1 - max(wint, snow3, rain3), winter=max(wint, snow3), rain=rain3 * (1 - snow3)))
        sun.energy = 3.6 - 1.6 * max(wint, rain3, snow3)
        rain_amt = rain3; snow_amt = max(wint, snow3)
        anch["wall_top"] = (-0.2 + 1.5 * math.sin(tilt), -0.01, 1.58)
    else:
        CRH.hide_render = t < W("w6", "fektet") - 0.45; CRI.hide_render = not CRH.hide_render
        # beat 4-5: excavator digs the trench
        c1, c2 = T4 + 0.25, T4 + 0.25 + 1.75
        dig = 0.0
        tc_ = [c1, c2, c2 + 1.75]
        ph_t = (t - c1) / 1.75
        n = int(math.floor(ph_t)) if ph_t >= 0 else -1
        u = ph_t - n if n >= 0 else 0.0
        dig = clamp(0.5 * clamp(n, 0, 2) + (0.5 * ease((u - 0.2) / 0.3) if 0 <= n < 2 else 0))
        ztop = -1.0 * dig
        dig_done = c1 + 2 * 1.75
        show(PLUG, ztop > -0.995)
        if ztop > -0.995: remesh(PLUG, box_data(-1.1, 0.30, 0.0, WL, -1.0, ztop))
        # excavator arm: target path per cycle (relative to the boom pivot, in the machine's x-z plane, machine faces -x)
        lv = rp(t, dig_done + 0.15, 1.3)
        EXC.location = (1.45 + 0.3 * ease(lv), 3.6 + 5.5 * ease(lv), 0.0); show_exc = t < dig_done + 1.6
        show_tree(EXC, show_exc)
        swing = 0.0; loaded = False
        if 0 <= n < 2:
            # key poses: (u, bucket target x, z, bucket angle, swing)
            ztr = -1.0 * dig + 0.05
            keys = [(0.0, -1.25, 0.2, 0.3, 0.0), (0.22, -1.65, ztr - 0.05, -0.2, 0.0), (0.45, -1.25, ztr + 0.05, 1.3, 0.0),
                    (0.62, -1.1, 1.0, 1.6, 0.0), (0.80, -0.9, 1.1, 1.5, 1.2), (0.9, -0.9, 1.1, -0.4, 1.2), (1.0, -1.25, 0.2, 0.3, 0.0)]
            for a_, b_ in zip(keys, keys[1:]):
                if a_[0] <= u <= b_[0]:
                    v_ = ease((u - a_[0]) / (b_[0] - a_[0])); tx, tz, ba, sw = [lerp(a_[i], b_[i], v_) for i in (1, 2, 3, 4)]
                    loaded = 0.42 <= u < 0.86; break
            swing = sw
        else:
            tx, tz, ba = -1.2, 0.45, 0.9
        EXU.rotation_euler = (0, 0, -swing)
        # 2-link IK in the boom plane: pivot at boom origin (world z 0.72 + pivot), local -x forward
        bx, bz = tx - (-0.35), tz - (0.32 + 0.40)
        L1, L2 = 1.45, 1.05; dd = min(L1 + L2 - 0.01, max(0.3, math.hypot(bx, bz)))
        ang = math.atan2(bz, -bx); cosb = clamp((L1 * L1 + dd * dd - L2 * L2) / (2 * L1 * dd), -1, 1)
        a1 = ang + math.acos(cosb)
        cose = clamp((L1 * L1 + L2 * L2 - dd * dd) / (2 * L1 * L2), -1, 1); a2 = math.pi - math.acos(cose)
        BOOM.rotation_euler = (0, a1, 0); ARM.rotation_euler = (0, -a2, 0); BUCK.rotation_euler = (0, -(ba) + (a2 - a1) * 0.0, 0)
        show(LOAD, loaded and show_exc)
        show(DUMP, t > c1 + 0.8)
        DUMP.scale = (1.2 * clamp(0.4 + 0.3 * n, 0.4, 1.0), 1.0, 0.5 * clamp(0.4 + 0.3 * n, 0.4, 1.0))
        if t > W("w5", "1 m") - 0.6: anch["d1_top"] = (0.42, -0.01, 0.0); anch["d1_bot"] = (0.42, -0.01, -1.0)
        # bed: crushed stone in, then the plate compactor
        tbd = W("w5", "teszi") - 0.1
        bf = ease(rp(t, tbd, 1.0)); cmpt = W("w5", "tömörített") - 0.25
        comp = ease(rp(t, cmpt + 0.4, 2.2))
        btop = -1.0 + 0.73 * bf - 0.03 * comp
        show(BED, bf > 0.001)
        if bf > 0.001: remesh(BED, box_data(-1.1, 0.30, 0.0, WL, -1.0, btop))
        # compactor schedule: (t0, t1, x0, x1, z, y)
        cs = [(cmpt, W("w6", "legalsó") - 0.4, -0.85, 0.05, -0.30)]
        LIFT_DT_ = LIFT_DT
        L_t = []
        for i in range(4):
            lt0 = LIFT_T[i]; L_t.append(lt0)
            z1 = LIFTZ[i][1]; xl = slopeR_inv(z1) + 0.2
            cs.append((lt0 + 0.42, lt0 + 0.42 + LIFT_DT - 0.5, xl, -1.06, z1))
        cmp_on = False
        for (a_, b_, x0, x1, z) in cs:
            if a_ <= t <= b_:
                p = (t - a_) / (b_ - a_); sweep = 0.5 - 0.5 * math.cos(p * math.pi * (3 if b_ - a_ > 1.2 else 1))
                pop = min(1.0, (t - a_) / 0.15, (b_ - t) / 0.15)
                CMP.location = (lerp(x0, x1, sweep), 0.42, z + 0.004 * math.sin(t * 2 * math.pi * 23)); CMP.scale = (pop, pop, pop)
                cmp_on = True
                for k, o in enumerate(DUST):
                    ph = (t * 2.2 + k / 6) % 1.0; show(o, True)
                    o.location = (CMP.location.x + (0.2 if k % 2 else -0.2), 0.3 + 0.1 * k / 6, z + 0.03 + 0.18 * ph); o.scale = (0.4 + 1.2 * ph, 0.4 + 1.2 * ph, 0.4 + 1.2 * ph)
                break
        show_tree(CMP, cmp_on)
        if not cmp_on:
            for o in DUST: show(o, False)
        # beat 6: base course, geotextile, bedding, pipe, shaft, outlet
        t6 = W("w6", "legalsó") - 0.15
        ctimes = [t6, LIFT_T[0] - 0.6, LIFT_T[0] - 0.3, LIFT_T[1] - 0.4, LIFT_T[2] - 0.4, LIFT_T[3] - 0.4, LIFT_T[3] + 0.1]
        place_blocks(RBL, t, 0, 0, 0.035, 0.6, ctimes)
        tcap = LIFT_T[3] + 0.8
        for cp in RCAP:
            z = drop_z(t, tcap + 0.03 * cp["y"]); show(cp["ob"], z is not None)
            if z is not None: cp["ob"].location = (0, 0, z)
        tg = W("w6", "magasságában") + 0.1
        gu = ease(rp(t, tg, 0.45)); show(GTB, gu > 0.01); show(GTK, gu > 0.01); show(GTF, gu > 0.01)
        GTB.scale = (1, 1, 1); GTK.scale = (1, 1, max(0.01, gu)); GTF.scale = (1, 1, max(0.01, gu))
        fold = ease(rp(t, W("w7", "geotext") + 0.05, 0.8)); GTF.rotation_euler = (0, lerp(-0.62, math.pi / 2, fold), 0)
        tw_ = W("w6", "dréncsövet") - 0.35
        wz = drop_z(t, tw_, 0.4, 0.22); show(WEDGE, wz is not None)
        if wz is not None: WEDGE.location = (0, 0, wz)
        pz = drop_z(t, W("w6", "dréncsövet") - 0.05, 0.6, 0.3); show(DRAIN, pz is not None); show(DCAP, pz is not None)
        if pz is not None: DRAIN_E.location = (0, 0, pz)
        tl = W("w6", "fektet") + 0.05; lp = ease(rp(t, tl, 0.6))
        show(KG, pz is not None); show(KGL, lp > 0.01); KGL.scale = (max(0.01, lp), 1, 1)
        anch["pipe_hi"] = (PX, 4.3, zc(4.3) + RO + 0.01); anch["pipe_lo"] = (PX, 0.9, zc(0.9) + RO + 0.01)
        anch["pipe_mid"] = (PX, 2.6, zc(2.6) + RO + 0.01)
        # beat 7: drain gravel around the pipe, wrapped
        t7 = W("w7", "köré") - 0.1
        pf = ease(rp(t, t7, 1.0)); show(PKG, pf > 0.001)
        if pf > 0.001: remesh(PKG, box_data(-0.858, -0.459, 0.0, WL, -0.288, lerp(-0.287, 0.05, pf), [pk_hole]))
        gwt = lerp(-0.287, 0.05, pf) if pf > 0.001 else -0.289
        ptop = lerp(-0.287, 0.05, pf); anch["pkg"] = (-0.80, -0.01, clamp(ptop - 0.03, -0.25, -0.04))
        # beat 8: lifts + gravel column + topsoil + front fill
        cf = 0.0; ctop = 0.05
        for i in range(4):
            lf = ease(rp(t, LIFT_T[i], 0.4))
            k_ = round(lf, 3)
            if CACHE.get(f"l{i}") != k_: remesh(LIFTS[i], lift_data(i, max(lf, 0.0005))); CACHE[f"l{i}"] = k_
            show(LIFTS[i], lf > 0.001); show(LLINE[i], lf > 0.97 and i < 3)
            if lf > 0: ctop = lerp(LIFTZ[i][0], LIFTZ[i][1], lf) if LIFTZ[i][0] >= 0.05 else max(ctop, lerp(0.05, LIFTZ[i][1], lf))
        ctop = max(0.05, min(1.15, ctop))
        show(COL, ctop > 0.052); show(GTC, ctop > 0.052)
        if ctop > 0.052: remesh(COL, box_data(-0.858, -0.459, 0.0, WL, 0.062, ctop)); remesh(GTC, box_data(-0.872, -0.858, 0.0, WL, 0.05, ctop)); gwt = ctop
        show(GTW, pf > 0.02)
        if pf > 0.02 and CACHE.get("gtw") != round(gwt, 3): remesh(GTW, box_data(-0.459, -0.448, 0.0, WL, -0.29, gwt, [gw_hole])); CACHE["gtw"] = round(gwt, 3)
        tt_ = LIFT_T[3] + LIFT_DT + 0.05
        show(GTT, t > tt_)
        tsf = ease(rp(t, tt_ + 0.15, 0.4)); show(TSR, tsf > 0.001)
        if tsf > 0.001 and CACHE.get("tsr") != round(tsf, 3): remesh(TSR, tsR_data(max(tsf, 0.0005))); CACHE["tsr"] = round(tsf, 3)
        gset("gR", ease(rp(t, tt_ + 0.6, 0.5)))
        ffp = ease(rp(t, LIFT_T[0] - 0.3, 0.4)); show(FFILL, ffp > 0.001)
        if ffp > 0.001: remesh(FFILL, box_data(0.0, 0.30, 0.0, WL, -0.30, lerp(-0.299, 0.0, ffp), [ff_hole]))
        fz = drop_z(t, tt_ + 0.7, 0.8, 0.3); show_tree(FENR, fz is not None)
        if fz is not None: FENR.location = (-1.15, 0, 1.4 + fz)
        anch["l40_bot"] = (-1.22, -0.01, LIFTZ[1][0]); anch["l40_top"] = (-1.22, -0.01, LIFTZ[1][1])
        # beat 9: rain, snow, seepage, pipe flow, outlet
        t9 = BT("w9")
        r9 = clamp(min((t - t9 - 0.05) / 0.4, (W("w9", "fagy") + 0.2 - t) / 0.4))
        s9 = clamp(min((t - W("w9", "fagy") + 0.35) / 0.4, (W("w9", "áll") + 0.1 - t) / 0.5))
        wflow = ease(rp(t, W("w9", "eső") + 0.4, 0.8))
        outf = ease(rp(t, W("w9", "elfolyik") - 0.55, 0.4))
        show(FLOW, wflow > 0.01)
        for k, o in enumerate(SEEP):
            on = wflow > 0.01; show(o, on)
            if on:
                ph = (t * 0.55 + hsh(k, 21)) % 1.0
                if k < 12:
                    o.location = (lerp(-0.82, -0.49, hsh(k, 22)), -0.012, lerp(1.12, -0.05, ph))
                else:
                    o.location = (lerp(lerp(-1.75, -1.3, hsh(k, 23)), -0.88, ph), -0.012, lerp(1.30, 0.75, ph))
                o.scale = (0.8 * wflow, 0.5, 1.3 * wflow)
        for k, o in enumerate(FDOT):
            ph = (t * 0.32 + k / 12) % 1.0; show(o, wflow > 0.3); x = lerp(XL0, 2.6, ph)
            o.location = (x, -0.006, zl(x) - RI * 0.6)
        rain_amt = r9; snow_amt = s9
        gset("snow", 0.85 * s9); sky(dict(day=1 - max(r9, s9), winter=s9, rain=r9 * (1 - s9))); sun.energy = 3.6 - 1.5 * max(r9, s9)
        if outf > 0.1: anch["outlet"] = (0.6, -0.01, zl(0.6))
        anch["wall_top"] = (-0.2, -0.01, 1.53)
        if show_exc: anch["exc_r"] = (EXC.location.x + 0.8, EXC.location.y - 0.5, 0.4); anch["exc_rt"] = (EXC.location.x + 0.75, EXC.location.y - 0.4, 1.4)
    precip(RAIN, NR, t, rain_amt, 7.5, 31, 0.0, (0.006, 0.16)); show(RAIN, rain_amt > 0.01)
    precip(SNOW, NS, t, snow_amt, 0.9, 41, 0.12, (0.018, 0.036)); show(SNOW, snow_amt > 0.01)
    for p_ in POURS:
        o = p_["ob"]; d = t - p_["ts"]; on = (p_["w"] == world) and 0 <= d < 0.55
        show(o, on)
        if on:
            zf = p_["zf"](t); z = zf + 1.2 * (1 - clamp(d / 0.38) ** 2); o.location = (p_["x"], p_["y"], z)
    return anch


def slopeR_inv(z): return lerp(-2.0, -1.1, (1.4 - z) / 1.7)


# lift timing (beat 8): 4 lifts between "mögé" and "tömöríti"
LIFT_DT = 0.9
LIFT_T = [W("w8", "fal") - 0.05, W("w8", "40 cm") - 0.35, W("w8", "rétegekben") + 0.05, W("w8", "mindegyiket") - 0.25]
LLINE = []
for i, (z0, z1) in enumerate(LIFTZ):
    xa = slopeR_inv(z1) + 0.01
    LLINE.append(mkobj(f"lline{i}", ([(xa, -0.005, z1 - 0.011), (-0.874, -0.005, z1 - 0.011), (-0.874, -0.005, z1 + 0.003), (xa, -0.005, z1 + 0.003)], [(0, 1, 2, 3)]), [M["liftline"]], CR))


# pours: (name, n, mat, t0, dur, x0, x1, ztop_fn, world)
def _pour(name, n, m, t0, dur, x0, x1, zf, w, r=0.04, ylo=0.15, yhi=1.3):
    k0 = len(POURS); pour(name, n, m, t0, dur, x0, x1, zf, r, CW if w == "W" else CR, ylo, yhi)
    for p_ in POURS[k0:]: p_["w"] = w
_pour("clW", 22, "soilclod", W("w1", "visszatöltöd") - 0.3, 1.3, -1.45, -0.55, lambda t: 1.1, "W", 0.07)
_pour("bedS", 26, "bed", W("w5", "teszi") - 0.15, 1.0, -1.0, 0.2, lambda t: -0.45, "R", 0.035)
_pour("pkS", 22, "gravel", W("w7", "köré") - 0.15, 1.0, -0.82, -0.5, lambda t: -0.15, "R", 0.035, 0.12, 0.9)
for i in range(4):
    _pour(f"lfS{i}", 10, "soilclod", LIFT_T[i] - 0.05, 0.35, slopeR_inv(LIFTZ[i][1]) + 0.05, -0.9, (lambda z: (lambda t: z))(LIFTZ[i][1] - 0.1), "R", 0.05)
    _pour(f"cgS{i}", 6, "gravel", LIFT_T[i] - 0.05, 0.3, -0.82, -0.5, (lambda z: (lambda t: z))(LIFTZ[i][1] - 0.1), "R", 0.035)


def events():
    tb = 0.12; t6 = W("w6", "legalsó") - 0.15
    ctimes = [t6, LIFT_T[0] - 0.6, LIFT_T[0] - 0.3, LIFT_T[1] - 0.4, LIFT_T[2] - 0.4, LIFT_T[3] - 0.4, LIFT_T[3] + 0.1]
    cmpt = W("w5", "tömörített") - 0.25
    comp = [(cmpt, W("w6", "legalsó") - 0.4)] + [(LIFT_T[i] + 0.42, LIFT_T[i] + 0.42 + LIFT_DT - 0.5) for i in range(4)]
    dig_done = T4 + 0.25 + 2 * 1.75
    t3, t9 = BT("w3"), BT("w9")
    return dict(thud=[tb + c * 0.30 + 0.28 for c in range(6)] + [tb + 6 * 0.30 + 0.05 + 0.28] + [x + 0.28 for x in ctimes] + [LIFT_T[3] + 0.8 + 0.28],
                pipe=[W("w6", "dréncsövet") - 0.05 + 0.3, W("w6", "fektet") - 0.45 + 0.35],
                excavator=[T4, dig_done + 1.6], compactor=comp,
                rain=[(t3 - 0.1, W("w3", "télen") + 0.2), (t9 + 0.05, W("w9", "fagy") + 0.2)],
                pour=[(p_["ts"] + 0.38) for p_ in POURS],
                water=[W("w9", "elfolyik") - 0.55, TEND3D], crack=[W("w2", "előredől") - 0.1, W("w3", "előrenyomja") - 0.15],
                fabric=[W("w7", "geotext") + 0.05])


def anchors_px(anch):
    out = {}
    for k, p in anch.items():
        co = world_to_camera_view(S, CAM, Vector(p)); out[k] = [round(co.x * 1080, 1), round((1 - co.y) * 1920, 1), round(co.z, 3)]
    return out


def render_at(t, world, path):
    a = state(t, world)
    bpy.context.view_layer.update()
    S.render.filepath = path
    bpy.ops.render.render(write_still=True)
    return anchors_px(a)


if __name__ == "__main__":
    os.makedirs(f"{HERE}/qa", exist_ok=True); os.makedirs(f"{HERE}/frames", exist_ok=True); os.makedirs(f"{HERE}/tmp/anch", exist_ok=True)
    json.dump(events(), open(f"{HERE}/tmp/events.json", "w"), indent=1)
    if "--stills" in ARGV:
        tag = arg("--tag", "A"); res = {}
        for ts in arg("--stills").split(","):
            t = float(ts); wv = arg("--world") or ("W" if t < T4 else "R")
            res[ts] = render_at(t, wv, f"{HERE}/qa/still_{tag}_{t:06.2f}.png"); print("STILL", ts, flush=True)
        json.dump(res, open(f"{HERE}/qa/anch_{tag}.json", "w"), indent=1)
    elif "--probe" in ARGV:
        out = {}
        for fr in range(0, int(TEND3D * FPS), int(arg("--probe"))):
            t = fr / FPS; wv = "W" if t < T4 else "R"; a = state(t, wv); bpy.context.view_layer.update(); out[fr] = anchors_px(a)
        json.dump(out, open(f"{HERE}/tmp/probe.json", "w"))
    elif "--range" in ARGV:
        i = ARGV.index("--range"); f0, f1 = int(ARGV[i + 1]), int(ARGV[i + 2]); pre = arg("--prefix", "f")
        for fr in range(f0, f1):
            out = f"{HERE}/frames/{pre}_{fr:05d}.png"
            if os.path.exists(out) and os.path.exists(f"{HERE}/tmp/anch/{pre}_{fr:05d}.json"): continue
            t = fr / FPS; wv = arg("--world") or ("W" if t < T4 else "R")
            an = render_at(t, wv, out)
            json.dump(dict(t=t, world=wv, a=an), open(f"{HERE}/tmp/anch/{pre}_{fr:05d}.json", "w"))
            print("FRAME", fr, flush=True)
    print("DONE", flush=True)
