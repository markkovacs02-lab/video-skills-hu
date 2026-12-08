"""kit-v2 proof stills: (A) street + white E63 + host upright, (B) salon interior with host + owner.
bash run.sh src/test_kit.py --res 540 --samples 16 [--only A|B] [--dbg]   -> out/test/A.png, B.png (+ posture lines)"""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base
from base import arg
import bpy
from mathutils import Vector
import cast, pose as P
import acts as A
import sets_v2 as SV

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
OUT = os.path.join(ROOT, "out", arg("--sdir", "test"))
only = arg("--only")

HOST = cast.host()
OWNER = cast.person(arg("--owner", "owner_f_salon"))
for r in (HOST, OWNER):
    P.calibrate(r)
    P.stand(r); cast.posture_report(r)
SV.materials(); SV.world()
SH = SV.shop(0.0, "salon", sign="KATI SZALON")
ST = SV.street(80.0, sign="KATI SZALON", car_front=1)
CAM = A.Cam()
base.render_settings()
scene = bpy.context.scene

if only in (None, "A"):
    A.show(OWNER, False); A.reset_rig(OWNER, (0, -60, 0))
    cx = ST["car_x"]                                   # car front = +X, nose at about cx + 2.5
    hp = Vector((cx + 2.95, -3.05, 0))                 # on the pavement just past the nose
    cam = Vector((cx + 5.3, -6.1, 0.80))
    A.stand_at(HOST, hp, face_to=(cam.x, cam.y))
    A.arms_crossed(HOST)
    A.look(HOST, Vector((cam.x, cam.y, 1.6)))
    CAM.set(cam, (cx + 1.85, -3.45, 1.22), lens=19)
    base.still(os.path.join(OUT, "A.png"))
    if arg("--faces"):
        CAM.set(A.eye_pos(HOST) + (Vector((cam.x, cam.y, 1.6)) - A.eye_pos(HOST)).normalized() * 0.9, A.eye_pos(HOST) - Vector((0, 0, 0.05)), lens=50)
        base.still(os.path.join(OUT, "A_face.png"))

if only in (None, "B"):
    A.show(OWNER, True)
    op, hp = Vector((-0.80, 2.85, 0)), Vector((0.55, 2.95, 0))
    cam = Vector((-0.05, 0.30, 1.42))
    A.stand_at(OWNER, op, face_to=(hp.x - 0.3, hp.y - 0.9))
    A.hands_on_hips(OWNER)
    A.look(OWNER, A.head_c(HOST) if False else Vector((hp.x, hp.y, 1.70)))
    A.stand_at(HOST, hp, face_to=(op.x + 0.2, op.y - 1.3))
    A.present(HOST, "R", height=-0.36, out=0.30, fwd_amt=0.34)
    A.look(HOST, Vector((op.x, op.y, 1.50)))
    CAM.set(cam, (-0.12, 2.9, 1.08), lens=24)
    base.still(os.path.join(OUT, "B.png"))
    if arg("--faces"):
        for nm, r, other in (("B_face_owner", OWNER, HOST), ("B_face_host", HOST, OWNER)):
            e = A.eye_pos(r); d = (Vector((cam.x, cam.y, e.z)) - e).normalized()
            CAM.set(e + d * 0.8, e - Vector((0, 0, 0.04)), lens=50)
            base.still(os.path.join(OUT, nm + ".png"))
print("TEST_DONE")
