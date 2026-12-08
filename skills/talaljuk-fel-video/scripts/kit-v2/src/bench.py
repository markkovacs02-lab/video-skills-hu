"""Timing benchmark: full kit scene build + host Mixamo walk on the street (E63 in frame) + interior 2-shot, 1080x1920 Eevee.
bash run.sh src/bench.py --samples 16 -> prints BUILD / FRAME timings (frames to out/bench/)"""
import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
t0 = time.time()
import base
import bpy
from mathutils import Vector
import cast, pose as P, acts as A, sets_v2 as SV
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HOST = cast.host(); OWNER = cast.person("owner_f_salon")
for r in (HOST, OWNER): P.calibrate(r)
SV.materials(); SV.world(); SV.shop(0.0, "salon", sign="KATI SZALON"); ST = SV.street(80.0, sign="KATI SZALON")
CAM = A.Cam(); base.render_settings()
print(f"BUILD {time.time() - t0:.1f}s")
sc = bpy.context.scene
cx = ST["car_x"]
A.show(OWNER, False)
A.reset_rig(HOST, (0, 0, 0)); t1 = time.time()
A.walk_mx(HOST, (cx + 6.0, -2.4), (cx + 2.5, -2.9), 1, 24)
print(f"RETARGET {time.time() - t1:.1f}s")
CAM.set((cx + 4.3, -8.8, 1.1), (cx + 4.3, -2.7, 1.0), lens=24)
sc.frame_start, sc.frame_end = 1, 24
sc.render.filepath = os.path.join(ROOT, "out", "bench", "walk_")
t2 = time.time(); bpy.ops.render.render(animation=True) if not base.arg("--quick") else [base.still(os.path.join(ROOT, "out", "bench", f"walk_q{f:04d}.png"), f) for f in (1, 12, 24)]
print(f"FRAME street+host+E63 {(time.time() - t2) / 24:.2f}s/f")
CAM.clear(); A.show(OWNER, True)
A.stand_at(OWNER, (-0.8, 2.85), face_to=(0.5, 2.0)); A.stand_at(HOST, (0.55, 2.95), face_to=(-0.6, 1.6))
A.hold(OWNER, 1, 24, shift=False); A.hold(HOST, 1, 24, seed=1.0, shift=False)
CAM.move(1, (-0.05, 0.3, 1.42), (-0.12, 2.9, 1.08), 24, (-0.05, 0.5, 1.42), (-0.12, 2.9, 1.08), lens=24)
sc.render.filepath = os.path.join(ROOT, "out", "bench", "int_")
t3 = time.time(); bpy.ops.render.render(animation=True)
print(f"FRAME interior 2-shot {(time.time() - t3) / 24:.2f}s/f")
print(f"TOTAL {time.time() - t0:.1f}s")
