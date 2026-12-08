"""kit-v2 scene base: argv parsing, clean scene, Eevee render settings (= 2feet ep01), shot runner.

Episode script skeleton (src/epNN.py in the episode folder, run via kit-v2/run.sh):

    import sys, os; sys.path.insert(0, os.path.expanduser("~/projects/talaljuk-fel/kit-v2/src")); sys.path.insert(0, os.path.dirname(__file__))
    import base                       # clears the scene FIRST (MPFB must load before sets)
    import cast, acts as A, sets_v2 as SV
    HOST = cast.host(); OWNER = cast.person("owner_f_salon")
    for r in (HOST, OWNER): import pose; pose.calibrate(r)
    SV.materials(); SV.world(); SHOP = SV.shop(0, "salon", sign="KATI SZALON"); ST = SV.street(80, sign="KATI SZALON")
    CAM = A.Cam()
    def cut_1a(n): ...
    SHOTS = {1: [("a", cut_1a, 60)], ...}
    base.run(SHOTS, ep_root=os.path.dirname(os.path.dirname(__file__)), rigs=[HOST, OWNER], cam=CAM)

Frames -> <ep>/frames/NN/<cut>_####.png ; stills -> <ep>/out/<sdir>/sNNx_FFF.png
"""
import sys, os, time, json
import bpy

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []


def arg(name, default=None):
    if name in argv:
        i = argv.index(name)
        return argv[i + 1] if i + 1 < len(argv) and not argv[i + 1].startswith("--") else True
    return default


scene = bpy.context.scene
scene.render.fps = 24
for o in list(bpy.data.objects):
    bpy.data.objects.remove(o)


def render_settings(res=None, samples=None):
    res = int(res or arg("--res", 1080))
    scene.render.resolution_x = res
    scene.render.resolution_y = int(res * 16 / 9)
    scene.render.resolution_percentage = 100
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.eevee.taa_render_samples = int(samples or arg("--samples", 16))
    scene.eevee.use_shadows = True
    scene.eevee.use_raytracing = arg("--rt", "1") == "1"
    scene.eevee.ray_tracing_options.resolution_scale = "2"
    scene.eevee.use_gtao = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = arg("--look", "AgX - Base Contrast")
    scene.view_settings.exposure = float(arg("--exposure", 0.0))
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"


def still(path, frame=1):
    scene.frame_set(frame)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def hand_stills(rigs, prefix, frame, size=420, dist=0.32):
    """--handcam: square close-ups of every visible hand (finger-pose QA, Gazda TG 8822 'one finger always sticks out').
    A temporary camera looks at each hand from the shot camera's side; the shot camera is restored afterwards."""
    import bpy as _b
    from mathutils import Vector as V
    scene.frame_set(frame)
    main = scene.camera
    cd = _b.data.cameras.new("handcam"); cd.lens = 50; cd.dof.use_dof = False; cd.clip_start = 0.01
    hc = _b.data.objects.new("handcam", cd); scene.collection.objects.link(hc)
    rx, ry, pct = scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage
    scene.render.resolution_x = scene.render.resolution_y = size; scene.render.resolution_percentage = 100
    scene.camera = hc
    try:
        for r in rigs:
            meshes = [o for o in r.children_recursive if o.type == "MESH"]
            body = max(meshes, key=lambda o: len(o.data.vertices)) if meshes else None
            if r.location.y < -50 or body is None or body.hide_render:   # hidden rig / hand-free phone insert
                continue
            for s in "LR":
                w = r.matrix_world @ r.pose.bones["wrist." + s].head
                m = r.matrix_world @ r.pose.bones["finger3-1." + s].tail
                c = (w + m) / 2
                d = (main.matrix_world.translation - c).normalized() if main else V((0, -1, 0))
                hc.location = c + d * dist
                hc.rotation_euler = (c - hc.location).to_track_quat("-Z", "Y").to_euler()
                still(f"{prefix}_{r.name}_{s}.png", frame)
    finally:
        scene.camera = main
        scene.render.resolution_x, scene.render.resolution_y, scene.render.resolution_percentage = rx, ry, pct
        _b.data.objects.remove(hc); _b.data.cameras.remove(cd)


def run(SHOTS, ep_root, rigs=(), cam=None, reset=None):
    """Render shot --shot N (all cuts or --cuts a,b). --still 1/30/60 renders stills only. reset() is called before each cut
    (hide all rigs, clear props); default hides every rig and clears the camera animation."""
    import acts as A
    render_settings()
    shot = int(arg("--shot", 1))
    fr_dir = os.path.join(ep_root, "frames", f"{shot:02d}")
    os.makedirs(fr_dir, exist_ok=True)
    only = arg("--cuts").split(",") if arg("--cuts") else None
    stills = arg("--still")
    meta = []; t0 = time.time()
    for key, fn, n in SHOTS[shot]:
        if only and key not in only:
            continue
        for r in rigs:
            A.reset_rig(r, (0, -60, 0)); A.show(r, False)
        if cam:
            cam.clear()
        # beats.over_shoulder switches phone inserts to Standard (exact UI colours): restore the film look per cut
        scene.view_settings.view_transform = "AgX"; scene.view_settings.look = arg("--look", "AgX - Base Contrast")
        if reset:
            reset()
        fn(n)
        scene.frame_start, scene.frame_end = 1, n
        if stills:
            for f in ([1, n // 2, n] if stills is True else [min(int(x), n) for x in stills.split("/")]):
                if arg("--handcam"):
                    hand_stills(rigs, os.path.join(ep_root, "out", arg("--sdir", "stills"), f"s{shot:02d}{key}_{f:03d}"), f)
                    continue
                still(os.path.join(ep_root, "out", arg("--sdir", "stills"), f"s{shot:02d}{key}_{f:03d}.png"), f)
        else:
            scene.render.filepath = os.path.join(fr_dir, f"{key}_")
            t = time.time()
            bpy.ops.render.render(animation=True)
            print(f"CUT {shot}{key} {n} frames {time.time() - t:.1f}s = {(time.time() - t) / n:.2f}s/f")
        meta.append({"cut": key, "frames": n})
    print(f"SHOT {shot} DONE {time.time() - t0:.1f}s", json.dumps(meta))
