"""kit-v2 props: phone (two keyable screens), picture card with a reveal-overlay, plates/cups/cookies, and hand attachment.

    ph = props.phone("ph", "/abs/a.png", "/abs/b.png")      # root empty; local x = right, y = up, z = screen normal
    props.hold_phone(rig, "R", ph, centre, screen_normal, up, pole)  # grip (2feet ep03 helper), phone parented to the wrist
    props.screen_switch(ph, frame)                          # A -> B at frame
    card = props.card("sign", png, w, h, overlay=png2)      # standing picture; props.reveal(card, f0, f1) wipes overlay in
"""
import math
import bpy
from mathutils import Vector, Matrix
import pose as P
from setkit import mat_basic, mat_image, mat_screen, box, cyl, plane

scene = bpy.context.scene
_M = {}


def _m(key, *a, **k):
    if key not in _M:
        _M[key] = mat_basic("p_" + key, *a, **k)
    return _M[key]


def empty(name, loc=(0, 0, 0)):
    o = bpy.data.objects.new(name, None); o.location = loc; scene.collection.objects.link(o); return o


def parent_keep(child, parent):
    bpy.context.view_layer.update()
    Mw = child.matrix_world.copy(); child.parent = parent; child.matrix_world = Mw


def phone(name, screen_a, screen_b=None, emit=1.1):
    """Upright phone object at the origin: local +Y up, local +Z = screen normal (as place_obj expects)."""
    root = empty(name)
    b = box(name + "_body", (0, 0, -0.0045), (0.074, 0.156, 0.009), _m("phone", (0.03, 0.03, 0.035), 0.3, 0.5), bevel=0.004)
    mat = mat_screen(name + "_screen", screen_a, screen_b, emit=emit)
    s = plane(name + "_scr", (0, 0, 0.0002), 0.068, 0.148, mat, rot=(0, 0, 0))
    for o in (b, s):
        parent_keep(o, root)
    root["screen_mat"] = mat.name
    return root


def screen_mat(ph):
    return bpy.data.materials[ph["screen_mat"]]


def screen_switch(ph, f):
    sw = screen_mat(ph).node_tree.nodes["switch"].outputs[0]
    sw.default_value = 0.0; sw.keyframe_insert("default_value", frame=f - 1)
    sw.default_value = 1.0; sw.keyframe_insert("default_value", frame=f)


def screen_set(ph, a, b=None):
    N = screen_mat(ph).node_tree.nodes
    N["imgA"].image = bpy.data.images.load(a, check_existing=True)
    N["imgB"].image = bpy.data.images.load(b or a, check_existing=True)
    N["switch"].outputs[0].default_value = 0.0


def place_obj(c, s, u):
    s, u = Vector(s).normalized(), Vector(u)
    u = (u - u.dot(s) * s).normalized()
    x = u.cross(s)
    Mx = Matrix((x, u, s)).transposed().to_4x4(); Mx.translation = Vector(c)
    return Mx


def attach(obj, rig, bone, Mworld):
    # ROOT CAUSE of the 'invisible phone in the 2nd cut' bug: base.run hides every rig child between cuts
    # (acts.show(rig, False) also hides an attached phone) and detach() kept hide_render=True -> unhide on attach.
    for o in [obj] + list(obj.children_recursive):
        o.hide_render = False; o.hide_viewport = False
    obj.parent = rig; obj.parent_type = "BONE"; obj.parent_bone = bone
    P.upd(); obj.matrix_world = Mworld; P.upd()


def detach(obj):
    obj.parent = None; obj.matrix_world = Matrix(); obj.animation_data_clear()


PHONE_LIFT = 0.016


PHONE_THUMB = ((0.55, 0.30, 0.25), (0.75, -0.15, 0.30), (0.55, -0.45, 0.40))   # shorter tip (TA review)
# at the ear the hand axes tilt ~30 deg up (u = up - 0.6 f): a thumb along the fingers still stood up beside the head
# (02 pizza, Gazda TG 8822). Lay it flat on the phone back along the fingers (n>0.3 pushed it through to the cheek).
EAR_THUMB = ((0.80, 0.10, 0.12), (0.95, -0.05, 0.12), (0.90, -0.15, 0.20))


def hold_phone(rig, s, ph, c, scr_n, up, pole, curl=(70, 75, 45), thumb=None):
    sn = Vector(scr_n).normalized()
    u = Vector(up); u = (u - u.dot(sn) * sn).normalized()
    y = sn.cross(u) if s == "R" else u.cross(sn)
    mcp = Vector(c) + y * 0.056 - sn * 0.026 - u * 0.045
    wrist = P.wrist_for_palm(rig, s, mcp, y)
    P.reach(rig, s, wrist, pole, fingers=y, palm=sn)
    for k in (2, 3, 4, 5):
        P.curl(rig, s, k, curl[0] + (k - 2) * 4, curl[1], curl[2])
    # thumb up along the near side edge, BEHIND the screen plane (ep06: tip folded across the screen as a skin polygon)
    # thumb along the near edge, behind the screen plane. (A deeper tuck -0.9 sn turned the female hand into a fist
    # over the screen, ep07 chest-fix render 21:4x; this version is the one used in ep06/ep08 v2/ep09.)
    # 2026-11-29 (Gazda TG 8822 "egy ujj kinyúlik"): the old up-and-back aim (u*0.5 - sn*0.7) left a hitch-hiker thumb
    # sticking out of the grip (straight up beside the head at the ear). Now the thumb lies across the phone back next
    # to the index finger. Hand axes here: fingers = y, thumb side = u, palm = sn.
    if thumb == "ear":     # TA review 11-29: thumb pad on the index base, on the phone back, inside the hand outline
        P.thumb_on(rig, s, 2, 1, along=0.70, side=0.12, pad=0.02)
    else:
        P.thumb_tuck(rig, s, thumb or PHONE_THUMB)
    tgt = _fresh(ph)
    P.upd()
    miss = P.head_w(rig, "wrist." + s) - wrist          # IK can fall short (short female arms): follow the REAL hand,
    c = Vector(c) + miss                                # otherwise the hand ends up in front of the screen (ep07 Kati)
    attach(tgt, rig, "wrist." + s, place_obj(c + sn * PHONE_LIFT, sn, u))   # lifted off the palm: no skin through the screen
    return c


def _fresh(ph):
    """Re-attaching the same phone object in a later cut of the same Blender run left it invisible (ep08 1b, ep10 1b/4b):
    from the 2nd use on, attach a fresh copy (same screen material) and delete the previous copies."""
    if not ph.get("used"):
        ph["used"] = 1
        return ph
    for nm in list(ph.get("copies", [])):
        o = bpy.data.objects.get(nm)
        if o:
            for c in list(o.children):
                bpy.data.objects.remove(c)
            bpy.data.objects.remove(o)
    ph.location = (0, 0, -50)
    new = ph.copy(); new.animation_data_clear(); new.parent = None
    for col in ph.users_collection:
        col.objects.link(new)
    for c in ph.children:
        c2 = c.copy(); c2.parent = new
        for col in c.users_collection:
            col.objects.link(c2)
    ph["copies"] = [new.name]
    new["copies"] = []; new["used"] = 1
    return new


PHONE_CURL = (45, 50, 30)   # lighter grip: with (70,75,45) the fingers wrapped over the screen front (ep07 Kati, 21:5x)


def phone_in_front(rig, ph, s="R", dist=0.30, drop=0.36, look=True, curl=None):
    """Character looks down at a phone held in front of the chest (screen towards the eyes)."""
    import acts as A
    f = A.fwd(rig); r = A.right(rig); e = A.eye_pos(rig)
    c = e + f * dist + Vector((0, 0, -drop)) + r * (0.02 if s == "R" else -0.02)
    sn = (e - c).normalized()
    c = hold_phone(rig, s, ph, c, sn, Vector((0, 0, 1)) + f * 0.3, pole=r * (0.8 if s == "R" else -0.8) + Vector((0, 0, -1)),
                   curl=curl or PHONE_CURL)
    if look:
        P.look_at(rig, c)
    return c, sn


def card(name, png, w, h, overlay=None, loc=(0, 0, 0), rotz=0.0, tilt=0.0, stand=True, emit=0.0):
    """Picture card (sign/poster). stand=True adds an A-frame back so it stands on a counter; bottom edge at loc."""
    root = empty(name, loc)
    mat = mat_image(name + "_mat", png, overlay=overlay, emit=emit, rough=0.7, axis="x")
    p = plane(name + "_pic", (loc[0], loc[1] - 0.004, loc[2] + h / 2), w, h, mat)
    b = box(name + "_board", (loc[0], loc[1], loc[2] + h / 2), (w + 0.02, 0.006, h + 0.02), _m("board", (0.45, 0.30, 0.18), 0.6))
    objs = [p, b]
    if stand:
        objs.append(box(name + "_leg", (loc[0], loc[1] + 0.06, loc[2] + h * 0.45), (w * 0.8, 0.006, h * 0.9), _m("board", (0.45, 0.30, 0.18), 0.6), rot=(math.radians(-20), 0, 0)))
    for o in objs:
        parent_keep(o, root)
    root.rotation_euler = (math.radians(-tilt), 0, rotz)
    root["mat"] = mat.name
    return root


def reveal(card_root, f0, f1):
    rv = bpy.data.materials[card_root["mat"]].node_tree.nodes["reveal"].outputs[0]
    rv.default_value = 0.0; rv.keyframe_insert("default_value", frame=f0)
    rv.default_value = 1.05; rv.keyframe_insert("default_value", frame=f1)


def plate(name, loc, r=0.11, cookie=False):
    root = empty(name, loc)
    objs = [cyl(name + "_p", (loc[0], loc[1], loc[2] + 0.006), r, 0.012, _m("plate", (0.92, 0.92, 0.90), 0.3))]
    if cookie:
        objs.append(cyl(name + "_c", (loc[0], loc[1], loc[2] + 0.022), r * 0.45, 0.02, _m("cookie", (0.62, 0.40, 0.18), 0.8)))
    for o in objs:
        parent_keep(o, root)
    return root


def cup(name, loc):
    root = empty(name, loc)
    objs = [cyl(name + "_s", (loc[0], loc[1], loc[2] + 0.004), 0.065, 0.008, _m("plate", (0.92, 0.92, 0.90), 0.3)),
            cyl(name + "_c", (loc[0], loc[1], loc[2] + 0.045), 0.042, 0.075, _m("cupw", (0.95, 0.95, 0.93), 0.3)),
            cyl(name + "_k", (loc[0], loc[1], loc[2] + 0.079), 0.037, 0.004, _m("coffee", (0.20, 0.11, 0.05), 0.2))]
    for o in objs:
        parent_keep(o, root)
    return root


def show_from(obj, f, on=True):
    """Keyed visibility switch at frame f (obj + children)."""
    for o in [obj] + list(obj.children_recursive):
        o.hide_render = on; o.keyframe_insert("hide_render", frame=f - 1)
        o.hide_render = not on; o.keyframe_insert("hide_render", frame=f)


def phone_at_ear(rig, ph, s="R"):
    """Phone held to the ear (2feet/ep01 helper)."""
    import acts as A
    hc = A.head_c(rig); r = A.right(rig) * (1 if s == "R" else -1); f = A.fwd(rig)
    ear = hc + r * 0.085 - f * 0.005 - Vector((0, 0, 0.02))
    cpos = ear + r * 0.015 + f * 0.045 - Vector((0, 0, 0.035))
    hold_phone(rig, s, ph, cpos, -r, Vector((0, 0, 1)) - f * 0.6, pole=r * 0.3 + Vector((0, 0, -1)), curl=(45, 60, 40),
               thumb="ear")


def hold_flat(rig, s, obj, f_off=0.42, side=0.10, dz=-0.32):
    """Hold a small flat object (note, card) out in front, palm up, object lying on the fingers."""
    import acts as A
    f = A.fwd(rig); r = A.right(rig) * (1 if s == "R" else -1)
    sh = P.head_w(rig, "upperarm01." + s)
    w = sh + f * f_off + r * side + Vector((0, 0, dz))
    P.reach(rig, s, w, r * 0.6 + Vector((0, 0, -1)), fingers=f, palm=Vector((0, 0, 1)))
    for k, a in ((2, 3), (3, 3), (4, 4), (5, 5)):              # flat fingers: curled ones poked up through the note (RC 11-29)
        P.curl(rig, s, k, a, a, a, spread=6)
    P.thumb_on(rig, s, 2, 1, along=0.6, side=0.18, pad=0.05)   # palm up: the default thumb stood straight up (ep07 3a)
    P.upd()
    hz = max(obj.dimensions.z, 0.004) / 2 if obj.type == "MESH" else 0.004
    c = P.head_w(rig, "wrist." + s) + f * 0.09 + Vector((0, 0, 0.028 + hz))   # resting ON the palm (a tall parcel sank onto the hand)
    M = place_obj(c, Vector((0, 0, 1)), f); attach(obj, rig, "wrist." + s, M)
