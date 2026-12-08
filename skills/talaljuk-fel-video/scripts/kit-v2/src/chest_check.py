"""Side + front views of the host and the presets used in ep06-ep10 (one variant per run: KIT_CHEST=v5 or neutral).
bash run.sh src/chest_check.py -- <tag>  -> out/chest/<tag>_<who>_<view>.png"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import base, bpy
from mathutils import Vector
import cast, pose as P, acts as A, sets_v2 as SV
tag = base.argv[0] if base.argv else "x"
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
who = [("host", None), ("owner_m_shirt", "owner_m_shirt"), ("owner_f_salon", "owner_f_salon"), ("owner_f_shop", "owner_f_shop"),
       ("owner_m_mech", "owner_m_mech"), ("friend", "friend"), ("cust_f1", "cust_f1"), ("cust_f2", "cust_f2")]
SV.materials(); SV.world()
for loc, rot, e in (((1.5, -2.5, 2.8), (0.8, 0, 0.5), 500), ((-1.5, 2.5, 2.8), (-0.8, 0, 0.5), 300), ((3, 0, 1.5), (0, 1.4, 0), 200)):
    SV.area("a", loc, (3, 3), e, rot=rot)
C = A.Cam(); base.render_settings(400, 12)
rigs = []
for i, (nm, spec) in enumerate(who):
    r = cast.host() if spec is None else cast.person(spec, name=nm + "_" + tag)
    P.calibrate(r); rigs.append((nm, r))
for nm, r in rigs:
    for _, o in rigs:
        A.show(o, o is r); A.reset_rig(o, (0, 0, 0) if o is r else (0, -60, 0))
    A.stand_at(r, Vector((0, 0, 0)), rotz=0.0)
    for view, cl in (("side", (2.6, 0.0, 1.25)), ("front", (0.0, -2.6, 1.25))):
        C.set(cl, (0, 0, 1.15), lens=45); base.still(os.path.join(ROOT, "out", "chest", f"{tag}_{nm}_{view}.png"))
print("CHEST_DONE")
