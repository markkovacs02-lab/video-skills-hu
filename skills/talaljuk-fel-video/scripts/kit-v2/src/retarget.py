"""Mixamo (X Bot, FBX, 24 fps, root motion) -> MPFB2/MakeHuman 'default' rig retarget, depsgraph-free.

apply_mixamo(rig, fbx, f_out0, start_xy, facing, src_range=None, speed=1.0, bones="all"|"upper"|"lower", keep_root_z=True)
  * evaluates the Mixamo action fcurves directly (manual FK on the Mixamo rest pose) -> world bone frames
  * places the motion in the scene: rotation about Z so the Mixamo character's rest facing == `facing` (xy vector),
    translation so the hips start over `start_xy`; translation scaled by our/Mixamo hip-height ratio
  * per mapped bone: our bone's Y axis := Mixamo bone's Y axis, our bone's rest-forward axis := Mixamo bone's rest-forward
    axis (absolute orientation, so A-pose vs T-pose rest does not matter); unmapped bones keep their rest offset
  * keys rotation_quaternion of the mapped bones + rig.location, one key per output frame
The rig object must have rotation 0 (world == armature space apart from translation).
"""
import math
import bpy
from mathutils import Vector, Matrix, Quaternion

MAP = {
    "Hips": ["root"],
    "Spine": ["spine05", "spine04"], "Spine1": ["spine03", "spine02"], "Spine2": ["spine01"],
    "Neck": ["neck01", "neck02", "neck03"], "Head": ["head"],
}
for S, s in (("Left", "L"), ("Right", "R")):
    MAP.update({
        f"{S}Shoulder": [f"clavicle.{s}"],
        f"{S}Arm": [f"upperarm01.{s}", f"upperarm02.{s}"], f"{S}ForeArm": [f"lowerarm01.{s}", f"lowerarm02.{s}"],
        f"{S}Hand": [f"wrist.{s}"],
        f"{S}UpLeg": [f"upperleg01.{s}", f"upperleg02.{s}"], f"{S}Leg": [f"lowerleg01.{s}", f"lowerleg02.{s}"],
        f"{S}Foot": [f"foot.{s}"],
    })
    for k, fn in ((1, "Thumb"), (2, "Index"), (3, "Middle"), (4, "Ring"), (5, "Pinky")):
        for j in (1, 2, 3):
            MAP[f"{S}Hand{fn}{j}"] = [f"finger{k}-{j}.{s}"]
UPPER = {k for k in MAP if not any(x in k for x in ("UpLeg", "Leg", "Foot", "Hips"))}

_CACHE = {}


def load_fbx(path):
    """Import once; returns (armature object, action, rest world matrices dict, parent dict). Armature is hidden."""
    if path in _CACHE:
        return _CACHE[path]
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=path, automatic_bone_orientation=False)
    new = [o for o in bpy.data.objects if o not in before]
    arm = [o for o in new if o.type == "ARMATURE"][0]
    for o in new:
        o.hide_render = True; o.hide_viewport = True
    act = arm.animation_data.action
    arm.animation_data.action = None          # never evaluated by the depsgraph
    W = arm.matrix_world.copy()
    rest = {b.name: W @ b.matrix_local for b in arm.data.bones}          # world rest (includes the 0.01 scale)
    restA = {b.name: b.matrix_local.copy() for b in arm.data.bones}      # armature-space rest
    par = {b.name: (b.parent.name if b.parent else None) for b in arm.data.bones}
    curves = {}
    for fc in act.fcurves:
        dp = fc.data_path
        if dp.startswith('pose.bones["'):
            bn = dp.split('"')[1]; prop = dp.split(".")[-1]
            curves.setdefault(bn, {}).setdefault(prop, {})[fc.array_index] = fc
    _CACHE[path] = (arm, act, rest, restA, par, curves, W)
    return _CACHE[path]


def mix_pose(data, f):
    """World matrices of all Mixamo bones at source frame f (manual FK)."""
    arm, act, rest, restA, par, curves, W = data
    out = {}
    order = list(restA.keys())
    for bn in order:                                        # bones are stored parent-first
        c = curves.get(bn, {})
        q = Quaternion([c["rotation_quaternion"][i].evaluate(f) if "rotation_quaternion" in c and i in c["rotation_quaternion"] else (1, 0, 0, 0)[i] for i in range(4)])
        l = Vector([c["location"][i].evaluate(f) if "location" in c and i in c["location"] else 0.0 for i in range(3)])
        basis = Matrix.Translation(l) @ q.normalized().to_matrix().to_4x4()
        p = par[bn]
        if p is None:
            out[bn] = restA[bn] @ basis
        else:
            out[bn] = out[p] @ (restA[p].inverted() @ restA[bn]) @ basis
    return {k: W @ v for k, v in out.items()}


def _unit3(M):
    m = M.to_3x3()
    return Matrix((m.col[0].normalized(), m.col[1].normalized(), m.col[2].normalized())).transposed()


def apply_mixamo(rig, fbx, f_out0, start_xy, facing, src_range=None, speed=1.0, bones="all", out_len=None, root_motion=True,
                 loop=False, upright_max=2.0, spine_damp=0.35, ground=True, knee_fix=(0.6, 0.25), head_free=True, leg_ik=False, bob=0.3, skip=(), keep_root=False, phase=0.0):
    data = load_fbx(fbx)
    arm, act, rest, restA, par, curves, W = data
    pre = "mixamorig:"
    fr0, fr1 = src_range or (int(act.frame_range[0]), int(act.frame_range[1]))
    # Mixamo rest facing (world): foot -> toe direction, horizontal
    ft = rest[pre + "LeftFoot"].translation; tt = rest[pre + "LeftToeBase"].translation
    F0m = Vector((tt.x - ft.x, tt.y - ft.y, 0)).normalized()
    d = Vector((facing[0], facing[1], 0)).normalized()
    ang = math.atan2(d.y, d.x) - math.atan2(F0m.y, F0m.x)
    Rp = Matrix.Rotation(ang, 3, "Z")
    # our rig: armature space -> world rotation RR (non-zero for seated relatives when keep_root=True)
    if not keep_root:
        rig.rotation_euler = (0, 0, 0)
    bpy.context.view_layer.update()
    RR = rig.matrix_world.to_3x3().normalized(); RRi = RR.inverted()
    if keep_root:
        skip = tuple(skip) + ("Hips",)
    if rig.get("keep_clavicle"):
        skip = tuple(skip) + ("LeftShoulder", "RightShoulder")   # v5 son: raised/retracted rest clavicles are kept
    if head_free:
        skip = tuple(skip) + ("Neck", "Head")       # head/neck stay upright (rest), aimed later with look_at
    ob = rig.data.bones
    restB = {b.name: b.matrix_local.copy() for b in ob}
    parB = {b.name: (b.parent.name if b.parent else None) for b in ob}
    F0b = Vector((0, -1, 0))
    # forward axes in bone-local space
    # reference axis per mapping: character-forward, or world-up when the bone itself points (mostly) forward (feet, toes)
    UP = Vector((0, 0, 1))
    refM, refB = {}, {}
    for k in MAP:
        if pre + k not in rest:
            continue
        ym = (_unit3(rest[pre + k]) @ Vector((0, 1, 0))).normalized()
        yb = [(restB[b].to_3x3() @ Vector((0, 1, 0))).normalized() for b in MAP[k] if b in restB]
        use_up = abs(ym.dot(F0m)) > 0.5 or any(abs(v.dot(F0b)) > 0.5 for v in yb)
        refM[k] = UP if use_up else F0m
        for b in MAP[k]:
            refB[b] = UP if use_up else F0b
    fwdM = {k: (_unit3(rest[pre + k]).inverted() @ refM[k]) for k in refM}
    fwdB = {b: (restB[b].to_3x3().inverted() @ refB[b]).normalized() for k in MAP for b in MAP[k] if b in restB and b in refB}
    # height ratio
    hipM = rest[pre + "Hips"].translation.z
    hipB = (rig.matrix_world @ restB["upperleg01.L"].translation).z
    ratio = hipB / hipM
    use = set(MAP) if bones == "all" else (UPPER if bones == "upper" else set(MAP) - UPPER)
    mapped = {b: k for k, bl in MAP.items() if k in use for b in bl if b in restB}
    order = [b.name for b in ob]                       # parent-first
    p0 = mix_pose(data, fr0)[pre + "Hips"].translation
    start = Vector((start_xy[0], start_xy[1], 0))
    n_out = out_len or int((fr1 - fr0) / speed) + 1
    cyc = fr1 - fr0
    if loop:
        Pa, Pb = mix_pose(data, fr0), mix_pose(data, fr1)
        cyc_off = Pb[pre + "Hips"].translation - Pa[pre + "Hips"].translation
        cyc_off.z = 0
    # rest-relative ('delta') mapping for the trunk + legs (same rest shape on both rigs), absolute mapping for arms/hands
    DELTA = {k for k in MAP if k in ("Hips", "Spine", "Spine1", "Spine2", "Neck", "Head")}     # trunk rest-relative; limbs absolute
    TRUNK = {"Spine", "Spine1", "Spine2", "Neck", "Head"}
    fb = RR @ F0b
    Rface = Matrix.Rotation(math.atan2(d.y, d.x) - math.atan2(fb.y, fb.x), 3, "Z")   # our rest facing -> facing
    up = Vector((0, 0, 1)); side = d.cross(up).normalized()
    ik_targets = []
    for i in range(n_out):
        t = fr0 + i * speed + phase
        k_cyc = 0
        if loop:
            k_cyc = int((t - fr0) // cyc); t = fr0 + (t - fr0) % cyc
        fs = min(fr1, t)
        P = mix_pose(data, fs)
        poseA = {}
        for b in order:
            pb = rig.pose.bones[b]
            p = parB[b]
            off = restB[b] if p is None else (restB[p].inverted() @ restB[b])
            base = off if p is None else poseA[p] @ off
            if b in mapped and mapped[b] not in skip:
                k = mapped[b]
                M = P[pre + k]
                if k in DELTA:
                    dlt = _unit3(M) @ _unit3(rest[pre + k]).inverted()          # Mixamo world rotation since its rest
                    if k in TRUNK and spine_damp < 1.0:
                        dlt = Quaternion().slerp(dlt.to_quaternion(), spine_damp).to_matrix()
                    R = (Rp @ dlt @ Rp.inverted()) @ Rface @ RR @ restB[b].to_3x3()
                    if k in TRUNK or k == "Hips":                              # posture guard: upright, level
                        yv = R @ Vector((0, 1, 0))
                        lim = math.radians(upright_max)
                        fwd_t = math.asin(max(-1, min(1, yv.dot(d))))
                        if fwd_t > lim:
                            R = Matrix.Rotation(-(fwd_t - lim), 3, side) @ R
                        elif fwd_t < -lim:                                           # no leaning back / chin-up either
                            R = Matrix.Rotation(-(fwd_t + lim), 3, side) @ R
                else:
                    y = (Rp @ _unit3(M) @ Vector((0, 1, 0))).normalized()
                    if k.endswith("Leg") and "Up" not in k and knee_fix:
                        S_ = k[:-3]
                        th = (P[pre + S_ + "Leg"].translation - P[pre + S_ + "UpLeg"].translation)
                        th = (Rp @ th).normalized()
                        other = "Right" if S_ == "Left" else "Left"
                        stance = P[pre + S_ + "Foot"].translation.z <= P[pre + other + "Foot"].translation.z + 0.01
                        amt = knee_fix[0] if stance else knee_fix[1]
                        y = y.lerp(th, amt).normalized()     # straighten the knee (clip is crouched)
                    fw = Rp @ _unit3(M) @ fwdM[k]
                    fw = (fw - fw.dot(y) * y).normalized()
                    lb = fwdB[b]; lb = (lb - lb.dot(Vector((0, 1, 0))) * Vector((0, 1, 0))).normalized()

                    def frame(a, c):
                        a = a.normalized(); c = (c - c.dot(a) * a).normalized()
                        return Matrix((a, c, a.cross(c))).transposed()
                    R = frame(y, fw) @ frame(Vector((0, 1, 0)), lb).transposed()
                    R = R @ restB[b].to_3x3().inverted() @ restB[b].to_3x3()
                    R = RR @ RRi @ R
                R = RRi @ R                                                # world -> armature space
                desired = Matrix.Translation(base.translation) @ R.to_4x4()
                basis = base.inverted() @ desired
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = basis.to_quaternion()
                pb.keyframe_insert("rotation_quaternion", frame=f_out0 + i)
                poseA[b] = base @ basis
            elif head_free and b in ("neck01", "neck02", "neck03", "head"):
                # upright neck + level head: bone Y = world up, bone forward = character facing
                def frame(a, c):
                    a = a.normalized(); c = (c - c.dot(a) * a).normalized()
                    return Matrix((a, c, a.cross(c))).transposed()
                lf = (restB[b].to_3x3().inverted() @ F0b); lf = (lf - lf.dot(Vector((0, 1, 0))) * Vector((0, 1, 0))).normalized()
                Rw = frame(Vector((0, 0, 1)) + d * 0.03, d) @ frame(Vector((0, 1, 0)), lf).transposed()
                desired = Matrix.Translation(base.translation) @ (RRi @ Rw).to_4x4()
                basis = base.inverted() @ desired
                pb.rotation_mode = "QUATERNION"; pb.rotation_quaternion = basis.to_quaternion()
                pb.keyframe_insert("rotation_quaternion", frame=f_out0 + i)
                poseA[b] = base @ basis
            else:
                poseA[b] = base @ pb.matrix_basis
        # root motion: our hip joint over the (rotated, scaled) Mixamo hips
        hm = P[pre + "Hips"].translation
        hmv = hm + (cyc_off * k_cyc if loop else Vector())
        dlt = Rp @ (hmv - p0) * ratio if root_motion else Vector((0, 0, (hm.z - p0.z) * ratio))
        target = start + Vector((dlt.x, dlt.y, 0)) + Vector((0, 0, hm.z * ratio))
        if ground and not keep_root:
            # foot contact: the lower ankle sits at its rest height (legs are absolute directions, so this keeps knees straight)
            ank = min((poseA["foot.L"].translation - poseA["upperleg01.L"].translation.lerp(poseA["upperleg01.R"].translation, 0.5)).z,
                      (poseA["foot.R"].translation - poseA["upperleg01.L"].translation.lerp(poseA["upperleg01.R"].translation, 0.5)).z)
            rest_ank = restB["foot.L"].translation.z
            target.z = rest_ank - ank
        if keep_root:
            continue
        if leg_ik:
            off3 = (cyc_off * k_cyc if loop else Vector())
            tg = {}
            for S_, s_ in (("Left", "L"), ("Right", "R")):
                am = P[pre + S_ + "Foot"].translation + off3
                w = start + Rp @ Vector((am.x - p0.x, am.y - p0.y, 0)) * ratio
                tg[s_] = Vector((w.x, w.y, am.z * ratio))
            ik_targets.append((f_out0 + i, tg, hm.z))
        ours = poseA["upperleg01.L"].translation.lerp(poseA["upperleg01.R"].translation, 0.5)
        rig.location = target - RR @ ours
        rig.keyframe_insert("location", frame=f_out0 + i)
    if leg_ik and ik_targets:
        _leg_ik_pass(rig, ik_targets, ratio, bob, d)
    return n_out


def _leg_ik_pass(rig, targets, ratio, bob, facing):
    """No-sink walk: pelvis held at standing height (+ a small scaled bob), legs solved with 2-bone IK onto the Mixamo
    ankle paths (ankles never below their rest height). Knees bend only as much as the foot path requires."""
    import pose as P
    sc = bpy.context.scene
    rb = rig.data.bones
    rest_ank = rb["foot.L"].head_local.z
    hip_rest = rb["upperleg01.L"].head_local.z
    hz = [t[2] for t in targets]; hmean = sum(hz) / len(hz)
    fw = Vector((facing[0], facing[1], 0)).normalized()
    LEG = {s: (f"upperleg01.{s}", f"upperleg02.{s}", f"lowerleg01.{s}", f"lowerleg02.{s}") for s in "LR"}
    for f, tg, hmz in targets:
        sc.frame_set(f)
        P.upd()
        hipc = (P.head_w(rig, "upperleg01.L") + P.head_w(rig, "upperleg01.R")) / 2
        want = hip_rest + bob * (hmz - hmean) * ratio
        rig.location.z += want - hipc.z
        rig.keyframe_insert("location", index=2, frame=f)
        P.upd()
        for s_ in "LR":
            a, a2, b, b2 = LEG[s_]
            S = P.head_w(rig, a)
            L1 = (P.head_w(rig, b) - S).length
            L2 = (P.head_w(rig, "foot." + s_) - P.head_w(rig, b)).length
            T = tg[s_].copy(); T.z = max(T.z, rest_ank)
            side_v = Vector((0, 0, 1)).cross(fw).normalized() * (1 if s_ == "L" else -1)   # +X for L when facing -Y
            lat = (T - hipc).dot(side_v)
            if lat < 0.095:                                  # keep the feet about hip-width apart
                T = T + side_v * (0.095 - lat)
            dvec = T - S; dist = min(dvec.length, (L1 + L2) * 0.9995)
            u = dvec.normalized()
            aa = (L1 * L1 - L2 * L2 + dist * dist) / (2 * dist)
            h = math.sqrt(max(L1 * L1 - aa * aa, 0.0))
            pole = fw - fw.dot(u) * u
            pole = pole.normalized() if pole.length > 1e-6 else fw
            K = S + u * aa + pole * h
            W = S + u * dist
            for bn in (a, a2):
                P.aim(rig, bn, K - S)
            for bn in (b, b2):
                P.aim(rig, bn, W - K)
            P.aim(rig, "foot." + s_, fw + Vector((0, 0, -0.35)))
            P.key_bones(rig, [a, a2, b, b2, "foot." + s_], f)
