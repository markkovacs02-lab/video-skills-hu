"""Posing helpers for MPFB 'default' rigs: aim, frame-orient, 2-bone IK, finger curl, look-at, idle."""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion

ARM = {s: ("upperarm01." + s, "upperarm02." + s, "lowerarm01." + s, "lowerarm02." + s, "wrist." + s) for s in "LR"}
CAL = {}  # per rig name: calibration data


def upd():
    bpy.context.view_layer.update()


def head_w(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].head


def tail_w(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].tail


def bone_w(rig, name):
    return rig.matrix_world @ rig.pose.bones[name].matrix


def set_bone_w(rig, name, Mw):
    rig.pose.bones[name].matrix = rig.matrix_world.inverted() @ Mw
    upd()


def aim(rig, name, d):
    """Minimal rotation so the bone points along world direction d."""
    upd()
    Mw = bone_w(rig, name)
    cur = (Mw.to_3x3() @ Vector((0, 1, 0))).normalized()
    q = cur.rotation_difference(Vector(d).normalized())
    rot = q.to_matrix() @ Mw.to_3x3()
    set_bone_w(rig, name, Matrix.Translation(Mw.translation) @ rot.to_4x4())


def frame3(a, b):
    a = Vector(a).normalized()
    b = (Vector(b) - Vector(b).dot(a) * a).normalized()
    return Matrix((a, b, a.cross(b))).transposed()


def orient(rig, name, la, wa, lb, wb):
    """Rotate bone so bone-local vector la -> world wa and lb -> (approx) world wb."""
    upd()
    Mw = bone_w(rig, name)
    R = frame3(wa, wb) @ frame3(la, lb).transposed()
    # R maps bone-local to world directly
    set_bone_w(rig, name, Matrix.Translation(Mw.translation) @ R.to_4x4())


def calibrate(rig):
    """Measure bone-local hand / face axes in rest pose (rig unrotated, facing -Y)."""
    upd()
    c = {}
    for s in "LR":
        Mw = bone_w(rig, "wrist." + s).to_3x3()
        inv = Mw.inverted()
        fing = (head_w(rig, "finger3-1." + s) - head_w(rig, "wrist." + s)).normalized()
        thumbside = (head_w(rig, "finger2-1." + s) - head_w(rig, "finger5-1." + s)).normalized()
        c["fing" + s] = inv @ fing
        c["thumb" + s] = inv @ thumbside
        c["handlen" + s] = (head_w(rig, "finger3-1." + s) - head_w(rig, "wrist." + s)).length
        c["l1" + s] = (head_w(rig, "lowerarm01." + s) - head_w(rig, "upperarm01." + s)).length
        c["l2" + s] = (head_w(rig, "wrist." + s) - head_w(rig, "lowerarm01." + s)).length
    Mh = bone_w(rig, "head").to_3x3()
    c["face"] = Mh.inverted() @ Vector((0, -1, 0))
    c["up"] = Mh.inverted() @ Vector((0, 0, 1))
    # finger curl sign: positive local-X rotation should move tip towards palm
    for s in "LR":
        for k in range(1, 6):
            tip0 = tail_w(rig, f"finger{k}-3.{s}")
            n = palm_normal(rig, s, c)
            for j in (1, 2, 3):
                rig.pose.bones[f"finger{k}-{j}.{s}"].rotation_mode = "QUATERNION"
                rig.pose.bones[f"finger{k}-{j}.{s}"].rotation_quaternion = Quaternion((1, 0, 0), 0.4)
            upd()
            tip1 = tail_w(rig, f"finger{k}-3.{s}")
            c[f"sign{k}{s}"] = 1 if (tip1 - tip0).dot(n) > 0 else -1
            for j in (1, 2, 3):
                rig.pose.bones[f"finger{k}-{j}.{s}"].rotation_quaternion = Quaternion()
            upd()
    # finger spread sign (technical-artist review 11-29): +local-Z on the MCP moves the tip towards the middle finger?
    for s in "LR":
        mid = tail_w(rig, f"finger3-3.{s}")
        for k in (2, 4, 5):
            pb = rig.pose.bones[f"finger{k}-1.{s}"]; tip0 = tail_w(rig, f"finger{k}-3.{s}")
            pb.rotation_quaternion = Quaternion((0, 0, 1), 0.2); upd()
            c[f"zsign{k}{s}"] = 1 if (tail_w(rig, f"finger{k}-3.{s}") - mid).length < (tip0 - mid).length else -1
            pb.rotation_quaternion = Quaternion(); upd()
    CAL[rig.name] = c
    return c


def palm_normal(rig, s, c=None):
    c = c or CAL[rig.name]
    M = bone_w(rig, "wrist." + s).to_3x3()
    y = (M @ c["fing" + s]).normalized()
    t = (M @ c["thumb" + s]).normalized()
    return t.cross(y).normalized() if s == "R" else y.cross(t).normalized()


def hand_axes(fingers, palm, s):
    """Thumb-side direction for desired finger + palm directions."""
    y, n = Vector(fingers).normalized(), Vector(palm).normalized()
    return y.cross(n) if s == "R" else n.cross(y)


def orient_hand(rig, s, fingers, palm):
    c = CAL[rig.name]
    orient(rig, "wrist." + s, c["fing" + s], fingers, c["thumb" + s], hand_axes(fingers, palm, s))


def reach(rig, s, target, pole, fingers=None, palm=None):
    """Two-bone IK: put the wrist head at target, elbow bending toward pole (world dir)."""
    c = CAL[rig.name]
    upd()
    S = head_w(rig, "upperarm01." + s)
    T = Vector(target)
    L1, L2 = c["l1" + s], c["l2" + s]
    d = min((T - S).length, (L1 + L2) * 0.999)
    u = (T - S).normalized()
    a = (L1 * L1 - L2 * L2 + d * d) / (2 * d)
    h = math.sqrt(max(L1 * L1 - a * a, 0.0))
    p = Vector(pole) - Vector(pole).dot(u) * u
    p.normalize()
    E = S + u * a + p * h
    W = S + u * d
    ua, ub, la, lb, wr = ARM[s]
    aim(rig, ua, E - S)
    aim(rig, ub, E - S)
    aim(rig, la, W - E)
    aim(rig, lb, W - E)
    if fingers is not None:
        orient_hand(rig, s, fingers, palm)


def wrist_for_palm(rig, s, mcp_target, fingers):
    """Wrist position so that the knuckle line (finger bases) lands on mcp_target."""
    return Vector(mcp_target) - Vector(fingers).normalized() * CAL[rig.name]["handlen" + s]


def curl(rig, s, k, a1, a2=None, a3=None, spread=0.0):
    """Curl finger k (1=thumb..5=pinky): angles in degrees per joint. spread (deg) pulls index/ring/pinky towards the
    middle finger (the MPFB rest fan reads as a claw)."""
    c = CAL[rig.name]
    a2 = a1 if a2 is None else a2
    a3 = a2 * 0.7 if a3 is None else a3
    sg = c[f"sign{k}{s}"]
    for j, a in ((1, a1), (2, a2), (3, a3)):
        pb = rig.pose.bones[f"finger{k}-{j}.{s}"]
        pb.rotation_mode = "QUATERNION"
        q = Quaternion((1, 0, 0), sg * math.radians(a))
        if j == 1 and spread and k in (2, 4, 5) and f"zsign{k}{s}" in c:
            q = Quaternion((0, 0, 1), c[f"zsign{k}{s}"] * math.radians(spread)) @ q
        pb.rotation_quaternion = q
    upd()


def fist(rig, s, a=(70, 80, 50), thumb=(20, 20, 10)):
    for k in (2, 3, 4, 5):
        curl(rig, s, k, *a)
    curl(rig, s, 1, *thumb)


def hand_frame(rig, s):
    """World (fingers, thumb-side, palm-normal) axes of the current hand pose."""
    c = CAL[rig.name]; upd()
    M = bone_w(rig, "wrist." + s).to_3x3()
    return (M @ c["fing" + s]).normalized(), (M @ c["thumb" + s]).normalized(), palm_normal(rig, s, c)


THUMB_TUCK = ((0.50, 0.25, 0.45), (0.80, 0.0, 0.45), (0.70, -0.10, 0.65))   # (fingers, thumb-side, palm) per joint


def thumb_tuck(rig, s, w=None):
    """Thumb lying beside the index finger, slightly bent. The MPFB rest thumb splays ~45 deg away from the palm, and a
    small curl() keeps it there: in every shot one digit stuck out (Gazda TG 8822/8825 2026-11-29). Aim is set in world
    space but stored relative to the wrist, so a later reach()/orient_hand() carries it along."""
    y, t, n = hand_frame(rig, s)
    for j, (a, b, c_) in enumerate(w or THUMB_TUCK, 1):
        aim(rig, f"finger1-{j}.{s}", y * a + t * b + n * c_)
    if __import__("os").environ.get("KIT_DEBUG_THUMB"):
        upd()
        for j in (1, 2, 3):
            d = (tail_w(rig, f"finger1-{j}.{s}") - head_w(rig, f"finger1-{j}.{s}")).normalized()
            print(f"THUMB {rig.name}.{s} j{j} y={d.dot(y):+.2f} t={d.dot(t):+.2f} n={d.dot(n):+.2f} up={d.z:+.2f}")
        for k in (2, 3):
            d = (tail_w(rig, f"finger{k}-3.{s}") - head_w(rig, f"finger{k}-1.{s}")).normalized()
            print(f"FING{k} {rig.name}.{s} y={d.dot(y):+.2f} t={d.dot(t):+.2f} n={d.dot(n):+.2f} up={d.z:+.2f}")


def thumb_on(rig, s, k=2, j=2, along=0.5, side=0.11, pad=0.06, base=(0.62, 0.42, 0.28), bend=(-0.6, 0.4)):
    """Thumb tip resting on the radial side of finger k, joint j (side/pad in hand lengths). Contact-based (technical-
    artist review 11-29), so it follows the finger's curl: no hovering in front of the palm, no thumb standing up on a
    palm-up hand, no 'finger gun' in point()."""
    c = CAL[rig.name]; hl = c["handlen" + s]
    y, t, n = hand_frame(rig, s)
    aim(rig, f"finger1-1.{s}", y * base[0] + t * base[1] + n * base[2])
    upd()
    a, b = head_w(rig, f"finger{k}-{j}.{s}"), tail_w(rig, f"finger{k}-{j}.{s}")
    T = a.lerp(b, along) + t * (side * hl) + n * (pad * hl)
    S = head_w(rig, f"finger1-2.{s}")
    L1 = (tail_w(rig, f"finger1-2.{s}") - S).length
    L2 = (tail_w(rig, f"finger1-3.{s}") - head_w(rig, f"finger1-3.{s}")).length
    d = max(min((T - S).length, (L1 + L2) * 0.999), abs(L1 - L2) + 1e-4)
    u = (T - S).normalized()
    p = n * bend[0] + t * bend[1]; p = (p - p.dot(u) * u).normalized()
    aa = (L1 * L1 - L2 * L2 + d * d) / (2 * d); h = math.sqrt(max(L1 * L1 - aa * aa, 0.0))
    E = S + u * aa + p * h
    aim(rig, f"finger1-2.{s}", E - S)
    aim(rig, f"finger1-3.{s}", (S + u * d) - E)


RELAX = ((2, 22, 32, 14), (3, 26, 37, 16), (4, 30, 40, 18), (5, 34, 43, 20))   # k, MCP, PIP, DIP (TA review 11-29)
SPREAD = {2: 4, 4: 4, 5: 8}


def relaxed(rig, s):
    for k, a1, a2, a3 in RELAX:
        curl(rig, s, k, a1, a2, a3, spread=SPREAD.get(k, 0))
    thumb_on(rig, s, 2, 2, along=0.45)


def look_at(rig, target, neck_share=0.35):
    """Orient neck + head so the face points at target."""
    c = CAL[rig.name]
    upd()
    hp = (head_w(rig, "head") + tail_w(rig, "head")) / 2
    f = (Vector(target) - hp).normalized()
    up = Vector((0, 0, 1))
    orient(rig, "head", c["face"], f, c["up"], up)


def key_all(rig, f):
    for pb in rig.pose.bones:
        pb.keyframe_insert("rotation_quaternion", frame=f)
        pb.keyframe_insert("location", frame=f)


def key_bones(rig, names, f):
    for n in names:
        pb = rig.pose.bones[n]
        pb.keyframe_insert("rotation_quaternion", frame=f)
        pb.keyframe_insert("location", frame=f)


def idle(rig, f0, f1, breath=0.9, sway=1.6, seed=0.0, bones_extra=()):
    """Breathing (spine) + slow head sway, keyed on top of the current pose."""
    base = {n: rig.pose.bones[n].rotation_quaternion.copy() for n in ("spine03", "spine02", "neck02", "head")}
    for f in range(f0, f1 + 1, 6):
        t = (f - f0) / 24.0
        br = math.radians(breath) * math.sin(2 * math.pi * t / 3.6 + seed)
        hx = math.radians(sway) * math.sin(2 * math.pi * t / 5.3 + 1.3 + seed)
        hz = math.radians(sway) * math.sin(2 * math.pi * t / 7.1 + seed * 2)
        for n, q in (("spine03", Quaternion((1, 0, 0), br)), ("spine02", Quaternion((1, 0, 0), br * 0.6)),
                     ("neck02", Quaternion((0, 0, 1), hz * 0.4)),
                     ("head", Quaternion((1, 0, 0), hx * 0.6) @ Quaternion((0, 1, 0), hz))):
            pb = rig.pose.bones[n]
            pb.rotation_quaternion = base[n] @ q
            pb.keyframe_insert("rotation_quaternion", frame=f)
    for n, q in base.items():
        rig.pose.bones[n].rotation_quaternion = q
    upd()


def stand(rig):
    """Neutral standing pose: legs straight, arms down."""
    upd()
    Rz = rig.matrix_world.to_3x3()
    for s in "LR":
        sx = 1 if s == "L" else -1
        for b in ("upperleg01", "upperleg02"):
            aim(rig, f"{b}.{s}", Rz @ Vector((0.035 * sx, 0, -1)))
        for b in ("lowerleg01", "lowerleg02"):
            aim(rig, f"{b}.{s}", Rz @ Vector((0.02 * sx, 0.02, -1)))
        fem = rig.get("kit_gender", 1.0) < 0.5           # women: hands sank into the hip/thigh (ep07 Juli, TA review 11-29)
        for b in ("upperarm01", "upperarm02"):
            aim(rig, f"{b}.{s}", Rz @ Vector(((0.30 if fem else 0.14) * sx, 0.0, -1)))
        for b in ("lowerarm01", "lowerarm02"):
            aim(rig, f"{b}.{s}", Rz @ Vector(((0.22 if fem else 0.06) * sx, -0.12, -1)))
        aim(rig, f"wrist.{s}", Rz @ Vector((0.04 * sx, -0.10, -1)))
        relaxed(rig, s)


def sit(rig, lean=0.0):
    """Seated pose (thighs forward, shins down). rig local frame: faces -Y."""
    upd()
    Rz = rig.matrix_world.to_3x3()
    for s in "LR":
        sx = 1 if s == "L" else -1
        aim(rig, f"upperleg01.{s}", Rz @ Vector((0.10 * sx, -1, 0.06)))
        aim(rig, f"upperleg02.{s}", Rz @ Vector((0.10 * sx, -1, 0.06)))
        aim(rig, f"lowerleg01.{s}", Rz @ Vector((0.06 * sx, -0.22, -1)))
        aim(rig, f"lowerleg02.{s}", Rz @ Vector((0.06 * sx, -0.22, -1)))
    lb = lean  # >0 lean back, <0 hunch forward
    for b, d in (("spine05", (0, 0.02, 1)), ("spine04", (0, -0.12 + lb, 1)), ("spine03", (0, -0.2 + lb, 1)),
                 ("spine02", (0, -0.22 + lb, 1)), ("spine01", (0, -0.2 + lb, 1)),
                 ("neck01", (0, -0.30 + lb, 1)), ("neck02", (0, -0.35 + lb, 1)), ("neck03", (0, -0.4 + lb, 1)),
                 ("head", (0, -0.25 + lb, 1))):
        aim(rig, b, Rz @ Vector(d))


def seat_on(rig, z):
    """Translate rig so the hip joints sit at height z."""
    upd()
    hip = head_w(rig, "upperleg01.L")
    rig.location.z += z - hip.z
    upd()
