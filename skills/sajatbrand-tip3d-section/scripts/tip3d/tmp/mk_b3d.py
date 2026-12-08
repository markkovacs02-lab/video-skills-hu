# builds src/b3d.py from the helper functions of src/scene3d.py (tamfal), unchanged, plus a reel-agnostic world/camera/run layer
import ast
src = open('src/scene3d.py').read(); tree = ast.parse(src)
want = ["clamp", "ease", "eo", "back", "lerp", "rp", "hsh", "coll", "gset", "_mix", "mat", "c", "solid_data", "setmi", "mkobj", "remesh",
        "box_data", "box", "tube_data", "cyl_data", "section_cut", "ico", "poly2d", "streaks", "ok", "cr", "drop_z", "show", "show_tree"]
seg = {n.name: ast.get_source_segment(src, n) for n in tree.body if isinstance(n, ast.FunctionDef) and n.name in want}
assert not [w for w in want if w not in seg], [w for w in want if w not in seg]
head = '''"""Shared Blender/Eevee helpers for the tip3d section reels (extracted from scene3d.py, the tamfal pilot, unchanged).
A reel script does: sys.path.insert(0, <src>); from b3d import *; load_timing(); builds its scene; defines state(t, world) -> anchors; run(...)."""
import bpy, math, json, os, sys, re
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
def arg(k, d=None): return ARGV[ARGV.index(k) + 1] if k in ARGV else d
FPS = 30
TM, BK = None, None
def nz(s): return re.sub(r"[^\\w%/]", "", s.lower())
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
'''
body = "\n\n".join(seg[k] for k in ["clamp", "ease", "eo", "back", "lerp", "rp", "hsh", "coll"])
body += '''

CC = coll("COMMON")
G = bpy.data.node_groups.new("G", "ShaderNodeTree")
_go = G.nodes.new("NodeGroupOutput")
for k in ("snow", "gW", "gR", "flow", "ice", "wet"):
    G.interface.new_socket(k, in_out="OUTPUT", socket_type="NodeSocketFloat")
    v = G.nodes.new("ShaderNodeValue"); v.name = k; v.outputs[0].default_value = 0.0
    G.links.new(v.outputs[0], _go.inputs[k])
M = {}
CACHE = {}

'''
body += "\n\n".join(seg[k] for k in ["gset", "_mix", "mat", "c", "solid_data", "setmi", "mkobj", "remesh", "box_data", "box", "tube_data", "cyl_data"])
body += "\n\nCUTTER = None\n" + seg["section_cut"].replace('[M["stone"]]', '[list(M.values())[0]]') + "\n\n" + seg["ico"] + "\n\n" + seg["poly2d"] + "\n\n" + seg["streaks"]
body += '''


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


'''
body += seg["ok"] + "\n\n\n" + seg["cr"] + '''


def set_cam_keys(keys, t, drift=(0.06, 0.05, 0.05)):
    pos, tgt, lens = cr(keys, t)
    pos = pos + Vector((drift[0] * math.sin(t * 2 * math.pi / 7.3), drift[1] * math.sin(t * 2 * math.pi / 6.1 + 2.0), drift[2] * math.sin(t * 2 * math.pi / 5.3 + 1.0)))
    CAM.location = pos; CAM.rotation_euler = (Vector(tgt) - pos).to_track_quat("-Z", "Y").to_euler(); cam.lens = lens


''' + seg["drop_z"] + "\n\n\n" + seg["show"] + "\n\n\n" + seg["show_tree"] + '''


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
'''
open('src/b3d.py', 'w').write(head + body); print("written", len((head + body).splitlines()), "lines")
