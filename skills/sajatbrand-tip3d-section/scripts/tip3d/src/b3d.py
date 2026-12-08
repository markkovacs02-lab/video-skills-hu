"""Shared Blender/Eevee helpers for the tip3d section reels (extracted from scene3d.py, the tamfal pilot, unchanged).
A reel script does: sys.path.insert(0, <src>); from b3d import *; load_timing(); builds its scene; defines state(t, world) -> anchors; run(...)."""
import bpy, math, json, os, sys, re
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return ARGV[ARGV.index(k) + 1] if k in ARGV else d
FPS = 30
TM, BK = None, None
def nz(s): return re.sub(r"[^\w%/]", "", s.lower())
def load_timing(path):
    global TM, BK
    TM = json.load(open(path)); BK = {b["key"]: b for b in TM["beats"]}; return TM
def W(k, sub, n=0, end=False):
    hits = [w for w in BK[k]["words"] if nz(sub) in nz(w["w"])]
    if len(hits) <= n: raise KeyError(f"{k}: '{sub}' #{n} not in {[w['w'] for w in BK[k]['words']]}")
    return hits[n]["e" if end else "s"]
def BT(k): return BK[k]["t0"]

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
def clamp(x, a=0.0, b=1.0): return max(a, min(b, x))

def ease(x): x = clamp(x); return x * x * (3 - 2 * x)

def eo(x): x = clamp(x); return 1 - (1 - x) ** 3

def back(x, k=1.7): x = clamp(x) - 1; return 1 + (k + 1) * x ** 3 + k * x ** 2

def lerp(a, b, f): return a + (b - a) * f

def rp(t, t0, d): return clamp((t - t0) / d)

def hsh(*a):
    h = math.sin(sum(v * k for v, k in zip(a, (12.9898, 78.233, 37.719, 4.581)))) * 43758.5453
    return h - math.floor(h)

def coll(n):
    c = bpy.data.collections.new(n); S.collection.children.link(c); return c

CC = coll("COMMON")
G = bpy.data.node_groups.new("G", "ShaderNodeTree")
_go = G.nodes.new("NodeGroupOutput")
for k in ("snow", "gW", "gR", "flow", "ice", "wet"):
    G.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = G.nodes.new("ShaderNodeValue"); v.name = k; v.outputs[0].default_value = 0.0
    G.links.new(v.outputs[0], _go.inputs[k])
M = {}
CACHE = {}

def gset(k, v): G.nodes[k].outputs[0].default_value = float(v)

def _mix(N, L, a, b, fac, blend="MIX"):
    m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; m.blend_type = blend
    if isinstance(fac, (int, float)): m.inputs[0].default_value = fac
    else: L.new(fac, m.inputs[0])
    for s, v in ((m.inputs[6], a), (m.inputs[7], b)):
        if isinstance(v, tuple): s.default_value = v
        else: L.new(v, s)
    return m.outputs[2]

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
        CUTTER = mkobj("cutter", box_data(-20, 20, -20, 0.0, -20, 20), [list(M.values())[0]], CC); CUTTER.hide_render = True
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

def streaks(n, seed, sz):
    V = []; F = []
    for k in range(n):
        b = len(V)
        for dx, dz in ((-sz[0], 0), (sz[0], 0), (sz[0], sz[1]), (-sz[0], sz[1])): V.append((dx, 0, dz))
        F.append((b, b + 1, b + 2, b + 3))
    return V, F


def precip(ob, n, t, amt, speed, seed, sway, sz, xr=(-3.4, 2.6), yr=(0.15, 6.0), ztop=4.2, h=4.6):
    V = []
    for k in range(n):
        x = lerp(xr[0], xr[1], hsh(k, seed)); y = lerp(yr[0], yr[1], hsh(k, seed + 1))
        z = ztop - ((t * speed + hsh(k, seed + 2) * h) % h) - 0.6
        x += sway * math.sin(t * 1.7 + k)
        s = 1.0 if hsh(k, seed + 3) < amt else 0.0
        for dx, dz in ((-sz[0], 0), (sz[0], 0), (sz[0], sz[1]), (-sz[0], sz[1])):
            V.append((x + dx * s + 0.03 * dz * s, y, z + dz * s))
    ob.data.vertices.foreach_set("co", [c_ for v in V for c_ in v]); ob.data.update()


def setup_world_render(sun_dir=(0.42, 0.72, -0.58), sun_energy=3.6):
    global skyA, skyB, sun, SUN, cam, CAM, SKY
    wd = bpy.data.worlds.new("W"); S.world = wd; wd.use_nodes = True
    WN, WLK = wd.node_tree.nodes, wd.node_tree.links
    bgn = WN["Background"]; tcw = WN.new("ShaderNodeTexCoord"); spw = WN.new("ShaderNodeSeparateXYZ"); WLK.new(tcw.outputs["Generated"], spw.inputs[0])
    mrw = WN.new("ShaderNodeMapRange"); mrw.inputs["From Min"].default_value = -0.05; mrw.inputs["From Max"].default_value = 0.45; WLK.new(spw.outputs["Z"], mrw.inputs["Value"])
    skyA = WN.new("ShaderNodeRGB"); skyB = WN.new("ShaderNodeRGB")
    mxw = WN.new("ShaderNodeMix"); mxw.data_type = "RGBA"; WLK.new(mrw.outputs["Result"], mxw.inputs[0]); WLK.new(skyA.outputs[0], mxw.inputs[6]); WLK.new(skyB.outputs[0], mxw.inputs[7])
    WLK.new(mxw.outputs[2], bgn.inputs["Color"]); bgn.inputs["Strength"].default_value = 1.0
    SKY = dict(day=(c("e9f2fb"), c("8fc0ef")), winter=(c("dfe5ec"), c("9fb0c4")), rain=(c("c9d3de"), c("8796a8")))
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = sun_energy; sun.angle = math.radians(6); sun.color = (1.0, 0.96, 0.9)
    SUN = bpy.data.objects.new("sun", sun); CC.objects.link(SUN)
    SUN.rotation_euler = Vector(sun_dir).to_track_quat("-Z", "Y").to_euler()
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
    S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGB"; S.render.image_settings.compression = 30
    S.render.film_transparent = False; S.render.filter_size = 1.2


def sky(mode_mix):
    A = [0, 0, 0]; B = [0, 0, 0]
    for k, w_ in mode_mix.items():
        for i in range(3): A[i] += SKY[k][0][i] * w_; B[i] += SKY[k][1][i] * w_
    skyA.outputs[0].default_value = (*A, 1); skyB.outputs[0].default_value = (*B, 1)


def ok(t, tgt, d, yaw, pitch, lens):
    y, p = math.radians(yaw), math.radians(pitch)
    T = Vector(tgt); return (t, tuple(T + d * Vector((math.sin(y) * math.cos(p), -math.cos(y) * math.cos(p), math.sin(p)))), tgt, lens)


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


def set_cam_keys(keys, t, drift=(0.06, 0.05, 0.05)):
    pos, tgt, lens = cr(keys, t)
    pos = pos + Vector((drift[0] * math.sin(t * 2 * math.pi / 7.3), drift[1] * math.sin(t * 2 * math.pi / 6.1 + 2.0), drift[2] * math.sin(t * 2 * math.pi / 5.3 + 1.0)))
    CAM.location = pos; CAM.rotation_euler = (Vector(tgt) - pos).to_track_quat("-Z", "Y").to_euler(); cam.lens = lens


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


def anchors_px(anch):
    out = {}
    for k, p in anch.items():
        co = world_to_camera_view(S, CAM, Vector(p)); out[k] = [round(co.x * 1080, 1), round((1 - co.y) * 1920, 1), round(co.z, 3)]
    return out


def run(state, t_switch, t_end, reel, events=None):
    """--stills t1,t2 --res 50 --tag X | --probe N | --range a b [--world W --prefix x]. Frames + anchors in frames_<reel>/, tmp/anch_<reel>/."""
    fdir, adir = f"{HERE}/frames_{reel}", f"{HERE}/tmp/anch_{reel}"
    for d in (fdir, adir, f"{HERE}/qa"): os.makedirs(d, exist_ok=True)
    if events: json.dump(events(), open(f"{HERE}/tmp/events_{reel}.json", "w"), indent=1)
    def render_at(t, world, path):
        a = state(t, world); bpy.context.view_layer.update(); S.render.filepath = path; bpy.ops.render.render(write_still=True); return anchors_px(a)
    if "--stills" in ARGV:
        tag = arg("--tag", "A"); res = {}
        for ts in arg("--stills").split(","):
            t = float(ts); wv = arg("--world") or ("W" if t < t_switch else "R")
            res[ts] = render_at(t, wv, f"{HERE}/qa/{reel}_still_{tag}_{t:06.2f}.png"); print("STILL", ts, flush=True)
        json.dump(res, open(f"{HERE}/qa/{reel}_anch_{tag}.json", "w"), indent=1)
    elif "--probe" in ARGV:
        out = {}
        for fr in range(0, int(t_end * FPS), int(arg("--probe"))):
            t = fr / FPS; wv = "W" if t < t_switch else "R"; a = state(t, wv); bpy.context.view_layer.update(); out[fr] = anchors_px(a)
        json.dump(out, open(f"{HERE}/tmp/probe_{reel}.json", "w"))
    elif "--motion" in ARGV:
        # drawing-space motion with the CAMERA REMOVED: per frame, how much the scene itself changes (object transforms,
        # visibility, rebuilt meshes, precipitation). Output tmp/motion_<reel>.json: [t, metres moved, visibility flips, mesh edits, precip]
        def sig():
            d = {}
            for o in S.objects:
                if o.type not in ("MESH", "EMPTY") or o == CAM or o.hide_render or any(c_.hide_render for c_ in o.users_collection): continue
                mw = o.matrix_world; d[o.name] = (tuple(mw.translation), tuple(mw.to_euler()), tuple(mw.to_scale()), len(o.data.vertices) if o.type == "MESH" else 0)
            return d
        out = []; prev = None; prevc = None
        for fr in range(0, int(t_end * FPS)):
            t = fr / FPS; wv = "W" if t < t_switch else "R"; state(t, wv); bpy.context.view_layer.update(); cur = sig(); cc = dict(CACHE)
            if prev is not None:
                mv = sum((Vector(cur[k][0]) - Vector(prev[k][0])).length + 0.3 * sum(abs(a_ - b_) for a_, b_ in zip(cur[k][1], prev[k][1]))
                         + sum(abs(a_ - b_) for a_, b_ in zip(cur[k][2], prev[k][2])) for k in cur if k in prev)
                flips = len(set(cur) ^ set(prev)); edits = sum(1 for k in cc if cc.get(k) != prevc.get(k))
                pr = int(any(k in cur for k in ("rain", "snow")))
                out.append([round(t, 3), round(mv, 5), flips, edits, pr])
            prev, prevc = cur, cc
        json.dump(out, open(f"{HERE}/tmp/motion_{reel}.json", "w"))
    elif "--range" in ARGV:
        i = ARGV.index("--range"); f0, f1 = int(ARGV[i + 1]), int(ARGV[i + 2]); pre = arg("--prefix", "f")
        for fr in range(f0, f1):
            out = f"{fdir}/{pre}_{fr:05d}.png"
            if os.path.exists(out) and os.path.exists(f"{adir}/{pre}_{fr:05d}.json"): continue
            t = fr / FPS; wv = arg("--world") or ("W" if t < t_switch else "R")
            an = render_at(t, wv, out)
            json.dump(dict(t=t, world=wv, a=an), open(f"{adir}/{pre}_{fr:05d}.json", "w"))
            print("FRAME", fr, flush=True)
    print("DONE", flush=True)
