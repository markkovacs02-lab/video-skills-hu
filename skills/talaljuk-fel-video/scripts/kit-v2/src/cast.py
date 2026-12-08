"""kit-v2 character factory (MPFB2 / MakeHuman CC0), built on the 2feet v5 tech (copied humans.py + hosthead.py).

    import cast
    host = cast.host()                       # SajatBrand host = 2feet 'son2' (Gazda likeness: face, fade, hair+beard curves,
                                             # wayfarers, v5 upright body, arms -12%, black oversized tee + baggy pants)
    owner = cast.person("owner_m_mech")      # any preset from PRESETS, or cast.person(spec_dict)
    cast.posture_report(owner)               # numeric check: shoulder slope, fingertip vs hip/knee height, arm ratio

Every non-host character gets the v5 posture by default (Gazda 2026-11-11 'gornyedt, logo kar'):
  * MPFB arm targets -12% (upper + lower arm length 0.72), a bit wider shoulders
  * rest pose rebased: clavicles 6 deg up + 6 deg back, upper thoracic 5 deg back, neck counter-rotated (head unchanged)
  * rig['keep_clavicle'] = 1 so the Mixamo retarget keeps the level shoulders
Disable per character with spec {"v5": False}.

Shirt print of the host: assets/tex2/son_tee_jeans_diffuse.png + son_tee_printmask.png (2feet 4a8 chrome, front 2feet*,
back $tand on Business; Gazda 2026-11-11: keep). Swappable: env HOST_TEE=<png in assets/tex2> HOST_TEE_MASK=<mask png>.
"""
import os
import bpy
import humans
from humans import base_info, build, retexture, fix_eyes, tame, son_posture_rest

TEX2 = humans.TEX2

# skin / hair / wardrobe presets (suit + optional recoloured diffuse from earlier episodes, all in assets/tex2)
PRESETS = {
    # --- owners (the 'you' of the story)
    "owner_m_mech":   dict(name="owner", gender=1.0, race=(1.0, 0, 0), skin="middleage_caucasian_male", hair="short04",
                           clothes=["male_worksuit01", "shoes03"], tex={"male_worksuit01": "mech_diffuse.png"},
                           age=0.62, weight=0.58, muscle=0.55, height=0.55, iris="blue"),
    "owner_m_shirt":  dict(name="owner", gender=1.0, race=(0.9, 0, 0.1), skin="young_caucasian_male", hair="short03",
                           clothes=["male_casualsuit03", "shoes03"], tex={"male_casualsuit03": "baker_shirt_diffuse.png"},
                           age=0.52, weight=0.52, muscle=0.55, height=0.55, iris="brown"),
    "owner_f_salon":  dict(name="owner", gender=0.0, race=(0.95, 0, 0.05), skin="young_caucasian_female2", hair="ponytail01",
                           clothes=["female_casualsuit01", "shoes05"], tex={"female_casualsuit01": "kozm_tunic_diffuse.png"},
                           age=0.45, weight=0.5, muscle=0.5, height=0.5, iris="brown"),
    "owner_f_shop":   dict(name="owner", gender=0.0, race=(0.95, 0, 0.05), skin="young_caucasian_female2", hair="bob02",
                           clothes=["female_casualsuit01", "shoes05"], tex={"female_casualsuit01": "owner_top_diffuse.png"},
                           age=0.50, weight=0.5, muscle=0.5, height=0.5, iris="brownlight"),
    # --- recurring friend / saboteur
    "friend":         dict(name="friend", gender=1.0, race=(0.95, 0, 0.05), skin="young_caucasian_male2", hair="short02",
                           clothes=["male_casualsuit04", "shoes02"], tex={"male_casualsuit04": "ocsi_tee_diffuse.png"},
                           age=0.40, weight=0.45, muscle=0.45, height=0.55, iris="brown"),
    "friend_green":   dict(name="friend", gender=1.0, race=(0, 1.0, 0), skin="young_african_male", hair="afro01",
                           clothes=["male_casualsuit05", "shoes02"], tex={}, age=0.45, weight=0.45, muscle=0.5, height=0.6,
                           iris="brownlight"),
    # --- customers / passers-by
    "cust_f1":        dict(name="cust_f1", gender=0.0, race=(0.2, 0.8, 0), skin="young_african_female", hair="bob01",
                           clothes=["female_elegantsuit01", "shoes04"], tex={"female_elegantsuit01": "client_top_diffuse.png"},
                           age=0.45, weight=0.5, muscle=0.45, height=0.5, iris="brown"),
    "cust_f2":        dict(name="cust_f2", gender=0.0, race=(0.3, 0, 0.7), skin="young_asian_female", hair="long01",
                           clothes=["female_casualsuit02", "shoes06"], tex={"female_casualsuit02": "client3_top_diffuse.png"},
                           age=0.42, weight=0.45, muscle=0.45, height=0.5, iris="brown"),
    "cust_f_older":   dict(name="cust_f3", gender=0.0, race=(1.0, 0, 0), skin="middleage_caucasian_female", hair="braid01",
                           clothes=["female_casualsuit01", "shoes05"], tex={"female_casualsuit01": "aunt1_diffuse.png"},
                           age=0.68, weight=0.6, muscle=0.45, height=0.45, iris="blue"),
    "cust_m1":        dict(name="cust_m1", gender=1.0, race=(0.1, 0, 0.9), skin="young_asian_male", hair="short01",
                           clothes=["male_casualsuit06", "shoes01"], tex={"male_casualsuit06": "customer_tee_diffuse.png"},
                           age=0.45, weight=0.5, muscle=0.6, height=0.55, iris="brown"),
    "cust_m_older":   dict(name="cust_m2", gender=1.0, race=(1.0, 0, 0), skin="middleage_caucasian_male", hair="short04",
                           clothes=["male_casualsuit02", "shoes03"], tex={"male_casualsuit02": "dad_diffuse.png"},
                           age=0.72, weight=0.66, muscle=0.5, height=0.55, iris="brown"),
    "courier":        dict(name="courier", gender=1.0, race=(0.1, 0, 0.9), skin="young_asian_male", hair="short01",
                           clothes=["male_casualsuit06", "shoes01"], tex={"male_casualsuit06": "courier_tee_diffuse.png"},
                           age=0.45, weight=0.5, muscle=0.6, height=0.55, iris="brown"),
}

ARM_TARGETS = [("measure-upperarm-length-decr", 0.72), ("measure-lowerarm-length-decr", 0.72)]   # = 2feet v5 (-12%)


def person(spec, name=None, v5=None, **over):
    """Build a non-host character from a PRESETS key or a spec dict. Returns the rig (armature)."""
    sp = dict(PRESETS[spec]) if isinstance(spec, str) else dict(spec)
    sp.update(over)
    if name:
        sp["name"] = name
    v5 = sp.get("v5", True) if v5 is None else v5
    c, a, s = sp["race"]
    info = base_info(sp["name"], {"caucasian": c, "african": a, "asian": s}, sp["skin"], sp["hair"], sp["clothes"],
                     eyebrow=sp.get("brow", "eyebrow001"), age=sp["age"], muscle=sp["muscle"], weight=sp["weight"],
                     height=sp["height"], gender=sp["gender"])
    if v5:
        male = sp["gender"] > 0.5
        k = 1.0 if male else 0.5          # female MPFB arms are already shorter: -12% made them T-rex (tip 0.12); half -> ~host ratio
        info["targets"] = [{"target": t, "value": v * k} for t, v in ARM_TARGETS] + \
                          [{"target": "measure-shoulder-dist-incr", "value": 0.45 if male else 0.2}]
    _, r = build(info)
    if v5:
        son_posture_rest(r, lift=6.0, retract=None if humans.NEUTRAL_CHEST else 6.0, chest=None if humans.NEUTRAL_CHEST else 4.0)   # neutral chest (Gazda 17:44)
    for suit, png in sp.get("tex", {}).items():
        retexture(r, suit, png)
    fix_eyes(r, sp.get("iris", "brown"))
    tame(r)
    r["kit_role"] = sp["name"]
    r["kit_gender"] = float(sp["gender"])   # pose.stand / acts.hand_on_thigh: wider hips + thighs for women
    return r


def host():
    """SajatBrand host = 2feet host_son (v5), unchanged except the optional tee swap (HOST_TEE / HOST_TEE_MASK)."""
    tee = os.environ.get("HOST_TEE")
    _, r = humans.host_son()
    if tee:
        retexture(r, "male_casualsuit06", tee)
    if os.environ.get("HOST_TEE_MASK"):
        humans.chrome_print(r, "male_casualsuit06", os.environ["HOST_TEE_MASK"])
    r["kit_role"] = "host"
    return r


def posture_report(r):
    """Rest-standing proportions (call after pose.stand). Reference = the host (Gazda OK'd v5, 2026-11-11): fingertip 0.28 of
    the way from hip joint to knee, arm/torso 0.80, shoulders 8.8 cm below neck01. Without v5 MPFB males give 0.45 / 0.89 /
    10.6 cm (the 'long-arm, dropped shoulders' look). ok = 0.18-0.40, 0.73-0.86, <= 9 cm."""
    import math
    import pose as P
    P.upd()
    W = lambda b, t=False: P.tail_w(r, b) if t else P.head_w(r, b)
    shL, shR = W("upperarm01.L"), W("upperarm01.R")
    slope = math.degrees(math.atan2(abs((W("clavicle.L", True) - W("clavicle.L")).z), (W("clavicle.L", True) - W("clavicle.L")).length))
    tipL = W("finger3-3.L", True); hip = W("upperleg01.L"); knee = W("lowerleg01.L")
    arm = (W("lowerarm01.L") - shL).length + (W("wrist.L") - W("lowerarm01.L")).length
    torso = (W("neck01") - (hip + W("upperleg01.R")) / 2).length
    frac = (hip.z - tipL.z) / max(1e-6, hip.z - knee.z)
    rep = dict(role=r.get("kit_role", r.name), shoulder_drop_cm=round((W("neck01").z - (shL.z + shR.z) / 2) * 100, 1),
               clav_slope_deg=round(slope, 1), tip_below_hip_frac=round(frac, 2), arm_torso=round(arm / torso, 2),
               height_m=round(max(v.z for v in [W("head", True)]), 2))
    rep["ok"] = bool(0.18 <= frac <= 0.40 and 0.73 <= rep["arm_torso"] <= 0.86 and rep["shoulder_drop_cm"] <= 9.0)
    print("POSTURE", rep)
    return rep
