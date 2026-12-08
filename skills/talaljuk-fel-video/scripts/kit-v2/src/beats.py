"""kit-v2 reusable SajatBrand beats (same in every episode; tuned on ep06 stills):

    import beats
    beats.car_arrival(CAM, ST, n)            # white E63 pulls up to the kerb in front of the shop (sfx: car_arrive @ f1)
    beats.host_walk_in(CAM, ST, HOST, n)     # host walks from the car's nose to the shop door (sfx: car_door @ ~f1)
    beats.host_by_car(CAM, ST, HOST, n)      # closing beat: host by the E63, arms crossed (mid-chest), small nod
    beats.over_shoulder(CAM, rig, c, n)      # phone close-up over the left shoulder (phone in the right hand)

ST = sets_v2.street(...) result (car nose towards -X, door anchor ST['door'])."""
import bpy
from mathutils import Vector
import pose as P
import acts as A
import sets_v2 as SV

scene = bpy.context.scene


def car_parked(ST):
    car = ST["car"]; car.animation_data_clear()
    car.location = (ST["car_x"], -4.55, 0); car.rotation_euler = (0, 0, ST["car_front"] * 3.14159265 / 2)


def car_arrival(CAM, ST, n):
    car = ST["car"]; CX = ST["car_x"]
    car.rotation_euler = (0, 0, ST["car_front"] * 3.14159265 / 2)
    SV.car_arrive(car, 1, int(n * 0.72), CX - ST["car_front"] * 16.0, CX)
    CAM.move(1, (CX - 4.2, -2.3, 0.80), (CX + 3.5, -4.4, 0.85), n, (CX - 4.0, -2.3, 0.80), (CX + 0.3, -4.5, 0.85), lens=22)


def host_walk_in(CAM, ST, HOST, n):
    car_parked(ST); CX = ST["car_x"]; door = ST["door"]
    A.show(HOST, True)
    A.walk_mx(HOST, (CX - 2.9, -3.1), (door.x + 0.05, door.y - 0.1), 1, n, speed=1.0)
    CAM.move(1, (CX - 6.0, -6.0, 1.30), (CX - 2.6, -2.6, 1.15), n, (CX - 5.6, -5.4, 1.30), (CX - 1.0, -1.6, 1.15), lens=26)


def nod(r, frames, amt=0.12):
    hb = ["head", "neck02"]
    base_t = A.head_c(r) + A.fwd(r) * 2.0
    for f, dz in frames:
        scene.frame_set(f); P.look_at(r, base_t + Vector((0, 0, -amt * dz))); P.key_bones(r, hb, f)


def host_by_car(CAM, ST, HOST, n, nod_at=30):
    car_parked(ST); CX = ST["car_x"]
    A.show(HOST, True)
    A.stand_at(HOST, Vector((CX - 3.0, -2.95, 0)), face_to=(CX - 6.5, -6.0)); A.arms_crossed(HOST)
    A.hold(HOST, 1, n, seed=3.0); nod(HOST, [(nod_at, 0), (nod_at + 8, 1), (nod_at + 16, 0)], amt=0.10)
    CAM.move(1, (CX - 5.6, -5.5, 0.80), (CX - 2.0, -3.4, 1.20), n, (CX - 5.3, -5.2, 0.82), (CX - 2.1, -3.3, 1.22), lens=19)


SCREEN_EMIT = float(__import__("os").environ.get("KIT_SCREEN_EMIT", "1.0"))
INSERT_FSTOP = float(__import__("os").environ.get("KIT_INSERT_FSTOP", "16"))
INSERT_DIST = float(__import__("os").environ.get("KIT_INSERT_DIST", "0.235"))


def hide_holder(r):
    """Hide the holder's body/clothes for this cut, keep the attached phone (any object carrying 'screen_mat' and its
    children). The next cut's A.show(r, True) brings the body back."""
    keep = set()
    for o in r.children_recursive:
        if "screen_mat" in o.keys():
            keep.add(o.name); keep.update(ch.name for ch in o.children_recursive)
            # crisp white UI under AgX: emission 1.1 read as grey/flat (nexus 5240); bright is not keyed, so set it here
            bpy.data.materials[o["screen_mat"]].node_tree.nodes["bright"].outputs[0].default_value = SCREEN_EMIT
    for o in r.children_recursive:
        if o.name not in keep:
            o.hide_render = True; o.hide_viewport = True


def over_shoulder(CAM, r, c, n, lens=38, dof=5.0, hand=None):
    """Phone insert: camera between the eyes and the phone, looking at the screen (an over-the-shoulder camera kept
    hitting the head/ear at phone-in-front distance, ep06 st2).
    hand=False (default since 2026-11-29, Gazda TG 8816 "az ujja felfelé áll, legyen profibb"): clean hand-free phone
    mockup in front of the blurred set; the MPFB grip always left a thumb standing up over the screen.
    hand=True or KIT_PHONE_HAND=1 restores the old gripping-hand insert."""
    import os
    if hand is None:
        hand = os.environ.get("KIT_PHONE_HAND") == "1"
    e = A.eye_pos(r); c = Vector(c); d = (e - c).normalized()
    if hand:
        t = c + Vector((0, 0, 0.035))      # aim at the upper screen: the gripping hand drops out of the bottom of the frame
        CAM.move(1, t + d * 0.24, t, n, t + d * 0.21, t, lens=lens, dof=dof)
        return
    hide_holder(r)
    if os.environ.get("KIT_INSERT_AGX") != "1":   # AgX greys a white emissive UI; Standard maps emission 1.0 to the PNG as is
        scene.view_settings.view_transform = "Standard"; scene.view_settings.look = "None"
    t = c                                  # phone centred, fills the frame, slow push-in; screen sharp (f/16 at 0.2 m),
    D = INSERT_DIST                        # the set behind (1-3 m) stays soft
    CAM.move(1, t + d * D, t, n, t + d * (D - 0.025), t, lens=lens, dof=INSERT_FSTOP)
