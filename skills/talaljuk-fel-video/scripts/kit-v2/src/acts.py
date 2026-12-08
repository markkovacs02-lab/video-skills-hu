"""kit-v2 acting helpers (camera, posture, gestures, walk, talk), lifted from 2feet ep01.py / ep01_shots.py (v5) so episode
scripts don't need to copy them. All functions take the rig explicitly; rigs face -Y in rest.

Posture rule (2feet v5): standing characters = stand() + upright() by default; hips-hinge lean() instead of a curved back;
arms_crossed() / hands_in_pockets() / hands_on_hips() for idle 'confident' holds; weight_shift() keeps the feet planted.
Walks: walk_mx(rig, "walk_standard", ...) = Mixamo retarget with leg IK + posture guard (assets/mixamo/*.fbx).
"""
import os, math, random
import bpy
from mathutils import Vector, Matrix, Quaternion
import pose as P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MIXAMO = os.path.join(ROOT, "assets", "mixamo")
FPS = 24
scene = bpy.context.scene

SPINE = ["spine05", "spine04", "spine03", "spine02", "spine01"]
NECK = ["neck01", "neck02", "neck03"]
LEGB = [f"{b}.{s}" for s in "LR" for b in ("upperleg01", "upperleg02", "lowerleg01", "lowerleg02", "foot")]
ARMB = lambda s: list(P.ARM[s]) + [f"finger{k}-{j}.{s}" for k in range(1, 6) for j in (1, 2, 3)]


# ---------------------------------------------------------------- camera
class Cam:
    def __init__(self, name="cam", lens=30):
        cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01
        self.o = bpy.data.objects.new(name, cd); scene.collection.objects.link(self.o)
        self.t = bpy.data.objects.new(name + "_tgt", None); scene.collection.objects.link(self.t)
        c = self.o.constraints.new("TRACK_TO"); c.target = self.t
        c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
        scene.camera = self.o

    def clear(self):
        for o in (self.o, self.t):
            o.animation_data_clear()
        self.o.data.dof.use_dof = False

    def set(self, loc, tgt, lens=30, dof=None):
        self.keys([(1, loc, tgt)], lens, dof)

    def move(self, f0, loc0, tgt0, f1, loc1, tgt1, lens=30, dof=None):
        self.keys([(f0, loc0, tgt0), (f1, loc1, tgt1)], lens, dof)

    def keys(self, keys, lens=30, dof=None):
        self.o.data.lens = lens
        for f, l, t in keys:
            self.o.location = l; self.o.keyframe_insert("location", frame=f)
            self.t.location = t; self.t.keyframe_insert("location", frame=f)
        self.o.data.dof.use_dof = dof is not None
        if dof:
            self.o.data.dof.focus_object = self.t
            self.o.data.dof.aperture_fstop = dof


# ---------------------------------------------------------------- rig basics
def show(rig, on):
    for o in rig.children_recursive:
        if o.name.endswith("_off"):
            continue
        o.hide_render = not on
        o.hide_viewport = not on


def reset_rig(rig, loc=(0, 0, 0), rotz=0.0):
    rig.animation_data_clear()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.matrix_basis = Matrix()
    rig.location = loc
    rig.rotation_euler = (0, 0, rotz)
    if rig.name in P.CAL:     # natural default hands: any pose that never sets the fingers keeps them relaxed (TG 8825)
        for s in "LR":
            P.relaxed(rig, s)
    P.upd()


def face_z(d):
    """rotz so the rig (rest facing -Y) faces world direction d (xy)."""
    return math.atan2(d[0], -d[1])


def fwd(rig):
    return (rig.matrix_world.to_3x3() @ Vector((0, -1, 0))).normalized()


def right(rig):
    return (rig.matrix_world.to_3x3() @ Vector((-1, 0, 0))).normalized()


def eye_pos(rig):
    P.upd()
    return (P.head_w(rig, "eye.L") + P.head_w(rig, "eye.R")) / 2


def head_c(rig):
    P.upd()
    return (P.head_w(rig, "head") + P.tail_w(rig, "head")) / 2


def stand_at(rig, loc, face_to=None, rotz=None, upright_=None):
    """Place a standing character (v5 default: upright, chest open, chin level) facing the xy point face_to."""
    loc = Vector(loc)
    if rotz is None:
        rotz = face_z(Vector(face_to[:2]) - loc.xy) if face_to is not None else 0.0
    reset_rig(rig, (loc.x, loc.y, 0.0), rotz)
    P.stand(rig)
    if upright_ is None:
        upright_ = os.environ.get("KIT_UPRIGHT", "0") == "1"   # Gazda 17:44: natural rest spine, no chest-out
    if upright_:
        upright(rig)
    P.upd()
    look(rig, eye_pos(rig) + fwd(rig) * 3.0)          # level gaze by default (rest head pitches up after upright())


_V5 = os.environ.get("KIT_CHEST", "neutral") == "v5"


def upright(rig, back=None, chest=None):
    """Upright, natural stance. kit default (Gazda 17:44): straight vertical spine, NO chest-out lean (v5 had back 0.035 +
    chest 0.05 on the upper thoracic = barrel chest). KIT_CHEST=v5 restores the old look."""
    back = (0.035 if _V5 else 0.0) if back is None else back
    chest = (0.05 if _V5 else 0.0) if chest is None else chest
    Rz = rig.matrix_world.to_3x3()
    for b in SPINE:
        P.aim(rig, b, Rz @ Vector((0, back + (chest if b in ("spine02", "spine01") else 0.0), 1)))
    for b in NECK:
        P.aim(rig, b, Rz @ Vector((0, 0.02, 1)))


def lean(rig, amt):
    """Hip hinge with a straight back (no hunch)."""
    Rz = rig.matrix_world.to_3x3()
    d = Rz @ Vector((0, -amt, 1))
    for b in SPINE + NECK[:1]:
        P.aim(rig, b, d)
    for b in NECK[1:]:
        P.aim(rig, b, Rz @ Vector((0, -amt * 0.6, 1)))


def look(rig, target):
    P.look_at(rig, Vector(target))


def clear_keys(rig, bones, after=0):
    ad = rig.animation_data
    if not ad or not ad.action:
        return
    for fc in list(ad.action.fcurves):
        for b in bones:
            if fc.data_path == f'pose.bones["{b}"].rotation_quaternion':
                for k in reversed([k for k in fc.keyframe_points if k.co.x > after]):
                    fc.keyframe_points.remove(k)


# ---------------------------------------------------------------- talking
def jaw(rig, deg):
    pb = rig.pose.bones["jaw"]; pb.rotation_mode = "QUATERNION"
    pb.rotation_quaternion = Quaternion((1, 0, 0), math.radians(deg))


def talk(rig, f0, f1, amp=9.0, seed=0):
    rnd = random.Random(seed); f = f0
    while f < f1:
        jaw(rig, 0.5); rig.pose.bones["jaw"].keyframe_insert("rotation_quaternion", frame=f)
        jaw(rig, amp * rnd.uniform(0.55, 1.0)); rig.pose.bones["jaw"].keyframe_insert("rotation_quaternion", frame=f + 2)
        f += rnd.choice((4, 5, 6))
    jaw(rig, 0.0); rig.pose.bones["jaw"].keyframe_insert("rotation_quaternion", frame=min(f, f1 + 2))


# ---------------------------------------------------------------- holds / gestures (v5)
def hands_in_pockets(r):
    f = fwd(r); rt = right(r); up = Vector((0, 0, 1))
    P.upd()
    for s_, sx in (("R", 1), ("L", -1)):
        hip = P.head_w(r, "upperleg01." + s_)
        side = rt * sx
        pocket = hip + side * 0.125 + f * 0.045 - up * 0.04
        y = (-up * 0.85 - f * 0.20 - side * 0.30).normalized()
        P.reach(r, s_, P.wrist_for_palm(r, s_, pocket, y), side * 1.0 - f * 0.35 + Vector((0, 0, -0.15)), fingers=y, palm=-side * 0.6 - f * 0.4)
        for k in (2, 3, 4, 5):
            P.curl(r, s_, k, 25, 30, 15)
        P.aim(r, f"finger1-1.{s_}", f * 0.8 - up * 0.3)
        P.aim(r, f"finger1-2.{s_}", f * 0.9 - up * 0.3)
        P.aim(r, f"finger1-3.{s_}", f * 0.9 - up * 0.4)


def hands_on_hips(r):
    f = fwd(r); rt = right(r)
    for s, sx in (("R", 1), ("L", -1)):
        hip = P.head_w(r, "upperleg01." + s) + rt * sx * 0.07 + Vector((0, 0, 0.13))
        y = (Vector((0, 0, -1)) * 0.7 + f * 0.5 - rt * sx * 0.3).normalized()
        P.reach(r, s, P.wrist_for_palm(r, s, hip, y), rt * sx + Vector((0, 0, -0.2)) - f * 0.4, fingers=y, palm=-rt * sx)
        for k, a1, a2, a3 in ((2, 28, 36, 20), (3, 30, 38, 22), (4, 32, 40, 22), (5, 34, 42, 24)):   # TA review 11-29
            P.curl(r, s, k, a1, a2, a3)
        P.thumb_on(r, s, 2, 2)


AX = dict(r_z=-0.25, r_f=0.29, r_x=0.03, l_z=-0.32, l_f=0.25, l_x=0.0, pr_s=0.7, p_u=1.0, p_f=1.0, prot=12.0)   # 2feet 7a
AX_LOW = dict(AX, r_z=-0.31, l_z=-0.36, r_f=0.27, l_f=0.23, pr_s=0.45, p_u=1.2, p_f=0.6, prot=10.0)   # kit default: mid-chest, elbows in (out/arms m1)


def arms_crossed(r, ax=None):
    """Arms folded (right forearm on top). Default AX_LOW = forearms at mid-chest, elbows close to the body (coordinator
    2026-11-11: AX looked like a hug from a low camera); pass ax=AX for the exact 2feet 7a values."""
    AX = ax or AX_LOW
    f = fwd(r); rt = right(r); up = Vector((0, 0, 1))
    P.upd()
    for s_, sx in (("R", 1), ("L", -1)):
        Mw = P.bone_w(r, "clavicle." + s_); h = Mw.translation.copy()
        ax = (rt * sx).cross(f).normalized()
        Rm = Matrix.Translation(h) @ Matrix.Rotation(math.radians(AX["prot"]), 4, ax) @ Matrix.Translation(-h)
        P.set_bone_w(r, "clavicle." + s_, Rm @ Mw)
    mid = (P.head_w(r, "upperarm01.R") + P.head_w(r, "upperarm01.L")) / 2
    wR = mid - rt * AX["r_x"] + f * AX["r_f"] + up * AX["r_z"]
    yR = (-rt * 0.90 - f * 0.30 + up * 0.10).normalized()
    P.reach(r, "R", wR, rt * AX["pr_s"] - up * AX["p_u"] + f * AX["p_f"], fingers=yR, palm=-f * 0.7 - up * 0.3)
    for k, a in ((2, 48), (3, 50), (4, 52), (5, 54)):
        P.curl(r, "R", k, a, a * 1.1, a * 0.65)
    P.thumb_on(r, "R", 2, 2)   # TG 8822: a small thumb curl() left the MPFB rest thumb splayed out
    wL = mid + rt * AX["l_x"] + f * AX["l_f"] + up * AX["l_z"]
    yL = (rt * 0.90 - f * 0.20 + up * 0.25).normalized()
    P.reach(r, "L", wL, -rt * AX["pr_s"] - up * AX["p_u"] + f * AX["p_f"], fingers=yL, palm=-f * 0.6 + up * 0.4)
    for k, a in ((2, 50), (3, 55), (4, 58), (5, 60)):
        P.curl(r, "L", k, a, a * 1.1, a * 0.65)
    P.thumb_on(r, "L", 2, 2)


def point(r, s, target, lift=0.0):
    sh = P.head_w(r, "upperarm01." + s)
    d = ((Vector(target) - sh).normalized() + Vector((0, 0, lift))).normalized()
    c = P.CAL[r.name]
    L = (c["l1" + s] + c["l2" + s]) * 0.93
    side = right(r) * (1 if s == "R" else -1)
    P.reach(r, s, sh + d * L, side * 0.5 + Vector((0, 0, -1)), fingers=d, palm=Vector((0, 0, -1)) - side * 0.3)
    for k in (3, 4, 5):
        P.curl(r, s, k, 80, 95, 60)
    P.curl(r, s, 2, 0, 0, 0)
    P.thumb_on(r, s, 3, 2, along=0.5, side=0.10, pad=0.0)     # thumb resting on the curled middle finger


def present(r, s="R", height=-0.05, out=0.45, fwd_amt=0.30):
    """Open-palm 'ta-da' presenting gesture to the side (host introducing the invention)."""
    f = fwd(r); rt = right(r) * (1 if s == "R" else -1); up = Vector((0, 0, 1))
    P.upd()
    sh = P.head_w(r, "upperarm01." + s)
    wr = sh + rt * out + f * fwd_amt + up * height
    y = (rt * 0.8 + f * 0.4 + up * 0.15).normalized()
    P.reach(r, s, wr, -up + rt * 0.3 - f * 0.2, fingers=y, palm=(up * 0.8 + f * 0.3).normalized())
    for k, a in ((2, 10), (3, 12), (4, 14), (5, 16)):
        P.curl(r, s, k, a, a * 1.1, a * 0.8, spread=P.SPREAD.get(k, 0))
    P.thumb_tuck(r, s, ((0.55, 0.35, 0.25), (0.85, 0.15, 0.20), (0.85, 0.05, 0.25)))   # open palm, thumb close


def thumbs_up(r, s="R"):
    f = fwd(r); rt = right(r) * (1 if s == "R" else -1); up = Vector((0, 0, 1))
    P.upd()
    sh = P.head_w(r, "upperarm01." + s)
    wr = sh + f * 0.30 + rt * 0.10 - up * 0.22
    y = (f * 0.6 - rt * 0.75 + up * 0.1).normalized()
    P.reach(r, s, wr, -up + rt * 0.5, fingers=y, palm=-rt * 0.3 - up * 0.2 + (-f) * 0.1)
    P.fist(r, s, a=(80, 90, 60), thumb=(0, 0, 0))
    for j in (1, 2, 3):
        P.aim(r, f"finger1-{j}.{s}", up)


def plant_legs(r, ank, fdir):
    f = fwd(r)
    for s_ in "LR":
        a, a2, b, b2 = (f"upperleg01.{s_}", f"upperleg02.{s_}", f"lowerleg01.{s_}", f"lowerleg02.{s_}")
        P.upd()
        S0 = P.head_w(r, a)
        L1 = (P.head_w(r, b) - S0).length; L2 = (P.head_w(r, "foot." + s_) - P.head_w(r, b)).length
        T = ank[s_]; dv = T - S0; dist = min(dv.length, (L1 + L2) * 0.9995); u = dv.normalized()
        aa = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist); h = math.sqrt(max(L1 * L1 - aa * aa, 0.0))
        pole = (f - f.dot(u) * u).normalized()
        K = S0 + u * aa + pole * h; W_ = S0 + u * dist
        for bn in (a, a2):
            P.aim(r, bn, K - S0)
        for bn in (b, b2):
            P.aim(r, bn, W_ - K)
        P.aim(r, "foot." + s_, fdir[s_])


def weight_shift(r, f0, f1, amp=0.016, period=2.6):
    rt = right(r)
    P.upd()
    ank = {s_: P.head_w(r, "foot." + s_) for s_ in "LR"}
    fdir = {s_: (P.tail_w(r, "foot." + s_) - P.head_w(r, "foot." + s_)) for s_ in "LR"}
    base = r.location.copy()
    for fr in range(f0, f1 + 1, 4):
        scene.frame_set(fr)
        sw = math.sin(2 * math.pi * ((fr - f0) / 24.0) / period)
        r.location = base + rt * (amp * sw) + Vector((0, 0, -0.004 * abs(sw)))
        r.keyframe_insert("location", frame=fr)
        P.upd()
        plant_legs(r, ank, fdir)
        P.key_bones(r, LEGB, fr)
    r.location = base


def hold(r, f0, f1, seed=0.0, shift=True):
    """Key the current static pose at f0 and add breathing/head sway + planted weight shift up to f1."""
    P.key_all(r, f0)
    P.idle(r, f0, f1, breath=0.6, sway=0.5, seed=seed)
    if shift:
        weight_shift(r, f0, f1)


# ---------------------------------------------------------------- Mixamo
FINGERS_MX = tuple(f"{S}Hand{fn}{j}" for S in ("Left", "Right") for fn in ("Thumb", "Index", "Middle", "Ring", "Pinky")
                   for j in (1, 2, 3))
FINGER_BONES = [f"finger{k}-{j}.{s}" for s in "LR" for k in range(1, 6) for j in (1, 2, 3)]


def _mx_hands(rig, f0):
    """Mixamo X Bot fingers are straight and flat ('paddle' hands, TA review 11-29): key relaxed hands instead."""
    for s in "LR":
        P.relaxed(rig, s)
    P.key_bones(rig, FINGER_BONES, f0)


def walk_mx(rig, start_xy, goal_xy, f0, n, clip="walk_standard", speed=0.9, loop=True):
    """Mixamo walk (leg IK, posture guard, root motion) from start towards goal for n frames starting at f0."""
    import retarget
    d = (Vector(goal_xy) - Vector(start_xy)).normalized()
    out = retarget.apply_mixamo(rig, os.path.join(MIXAMO, clip + ".fbx"), f0, Vector(start_xy), d, speed=speed, loop=loop,
                                out_len=n, leg_ik=clip.startswith("walk"), spine_damp=0.12, skip=FINGERS_MX)
    _mx_hands(rig, f0)
    return out


def clip_mx(rig, clip, at_xy, facing, f0, n, src_range=None, mx_fingers=False, **kw):
    """Any other Mixamo clip (standing_arguing, reacting_surprised, happy_idle...) in place. mx_fingers=False (default since
    11-29): the clip's straight finger tracks are skipped and relaxed hands are keyed instead."""
    import retarget
    if not mx_fingers:
        kw["skip"] = tuple(kw.get("skip", ())) + FINGERS_MX
    out = retarget.apply_mixamo(rig, os.path.join(MIXAMO, clip + ".fbx"), f0, Vector(at_xy), Vector(facing),
                                src_range=src_range, out_len=n, **kw)
    if not mx_fingers:
        _mx_hands(rig, f0)
    return out


def hand_on_thigh(rig, s, at=0.62, lift=None, inward=0.02):
    """Seated: palm resting on top of the thigh. arms_down() on a seated rig dropped the hand INTO the thigh/seat
    (fists and claws in the cushion, TA review 11-29)."""
    P.upd()
    if lift is None:
        lift = 0.10 if rig.get("kit_gender", 1.0) < 0.5 else 0.085   # female thighs: 0.085 sank the fingers in (ep15 5a)
    rt = right(rig) * (1 if s == "R" else -1)
    hip, knee = P.head_w(rig, "upperleg01." + s), P.head_w(rig, "lowerleg01." + s)
    ax = (knee - hip).normalized()
    pt = hip.lerp(knee, at) + Vector((0, 0, lift)) - rt * inward
    y = (ax * 0.80 + Vector((0, 0, -0.45)) - rt * 0.20).normalized()
    P.reach(rig, s, P.wrist_for_palm(rig, s, pt, y), rt * 0.9 + Vector((0, 0, -0.5)) - fwd(rig) * 0.3,
            fingers=y, palm=Vector((0, 0, -1)))
    P.relaxed(rig, s)


def hands_on_thighs(rig, lift=None):
    for s in "LR":
        hand_on_thigh(rig, s, **({} if lift is None else {"lift": lift}))


def hand_on(rig, s, pt, fingers, pole):
    """Flat hand resting on a surface point (palm down)."""
    y = Vector(fingers).normalized()
    P.reach(rig, s, P.wrist_for_palm(rig, s, Vector(pt), y), pole, fingers=y, palm=Vector((0, 0, -1)))
    P.relaxed(rig, s)


def seated_hand_on_table(rig, s, table_z, depth=0.38, spread=0.20):
    """Seated character: one hand flat on the table in front (avoids the T-pose arm left by pose.sit)."""
    f = fwd(rig); r = right(rig); sx = 1 if s == "R" else -1
    pt = rig.location + f * depth + r * spread * sx
    hand_on(rig, s, Vector((pt.x, pt.y, table_z + 0.02)), f * 0.9 - r * 0.25 * sx, r * sx * 0.8 + Vector((0, 0, -1)) - f * 0.3)


def arms_down(rig, sides="LR"):
    """Relaxed hanging arms (pose.stand arm part) for the given sides, e.g. after pose.sit."""
    Rz = rig.matrix_world.to_3x3()
    for s in sides:
        sx = 1 if s == "L" else -1
        for b in ("upperarm01", "upperarm02"):
            P.aim(rig, f"{b}.{s}", Rz @ Vector((0.14 * sx, 0.0, -1)))
        for b in ("lowerarm01", "lowerarm02"):
            P.aim(rig, f"{b}.{s}", Rz @ Vector((0.06 * sx, -0.5, -1)))
        P.relaxed(rig, s)
