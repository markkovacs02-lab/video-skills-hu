"""ep05 cast: Találjuk fel az AI-recepcióst! YOU = mechanic (owner), HAVER = ep01 green-jacket friend, CUSTOMER (teal tee).

ep04 cast doc (kept): Találjuk fel a webshopot!

OWNER (YOU)  = Kati, young woman, apricot-yellow blouse + jeans, ponytail (apron dropped: flat panel stuck out on the female rig)
OCSI (HAVER) = her younger brother (the saboteur), green tee + jeans, short hair, ~18-20
POSTMAN      = middle-aged man, dark-blue work overall + leather shoulder bag (peaked_cap() looked like a helmet: not used)
COURIER      = man, red tee + jeans

ep03 doc kept below for the shared helpers.
ep03 cast (all MakeHuman CC0 via MPFB). Built on the ep01/ep02 helpers.

BAKER = the ep01 striped-shirt guy (same face/hair) + white bib apron (male_worksuit01 retextured, its T-shirt removed) + white cap
HAVER = ep01 green-jacket friend (unchanged)
UNDERTAKER = older man, black suit (male_elegantsuit01 retextured), grey hair
CLIENT/CLIENT2/CLIENT3 = passers-by / customers

KOZM = beautician (female, mint tunic + white trousers: retextured female_casualsuit01)
FRIEND = her friend (female, denim jacket + dark jeans: retextured male_casualsuit05)
CLIENT = female client (striped blouse + knee skirt), CLIENT2 = male client.

Original ep01 doc: Build the two recurring MPFB (MakeHuman CC0) characters for the series.

YOU   = hairdresser, striped shirt + jeans (male_casualsuit03)
HAVER = the friend, green jacket (male_casualsuit05)
Fixes vs blender-proba: real iris texture on the eyes (were red), matte clothes,
optional 'toilet' variant for YOU: jeans cut to shorts + white socks (non-explicit).
"""
import os
import bpy
import bmesh
import addon_utils

addon_utils.enable("bl_ext.user_default.mpfb", default_set=True)
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402

SKIN_TYPE = os.environ.get("SKIN_TYPE", "GAMEENGINE")
MH = os.path.expanduser("~/projects/talaljuk-fel/blender-proba/assets/mh_data")


def base_info(name, race, skin, hair, clothes, eyebrow="eyebrow001",
              age=0.5, muscle=0.55, weight=0.5, height=0.5, gender=1.0):
    info = HumanService._create_default_human_info_dict()
    info["name"] = name
    ph = info["phenotype"]
    ph["gender"], ph["age"], ph["muscle"], ph["weight"], ph["height"] = gender, age, muscle, weight, height
    ph["race"] = race
    info["rig"] = "default"
    info["eyes"] = "high-poly.mhclo"
    info["eyebrows"] = eyebrow + ".mhclo"
    info["eyelashes"] = "eyelashes01.mhclo"
    info["teeth"] = "teeth_base.mhclo"
    info["tongue"] = "tongue01.mhclo"
    info["hair"] = hair + ".mhclo"
    info["clothes"] = [c + ".mhclo" for c in clothes]
    info["skin_mhmat"] = skin + ".mhmat"
    info["skin_material_type"] = SKIN_TYPE
    info["eyes_material_type"] = "MAKESKIN"
    info["clothes_material_type"] = "MAKESKIN"
    info["eyes_material_settings"] = {}
    return info


def build(info):
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    basemesh = HumanService.deserialize_from_dict(info, settings)
    rig = basemesh.parent if basemesh.parent and basemesh.parent.type == "ARMATURE" else None
    if rig is None:
        for o in bpy.data.objects:
            if o.type == "ARMATURE" and basemesh in o.children:
                rig = o
    return basemesh, rig


def fix_eyes(rig, iris="brown"):
    """Replace the MakeSkin eye material (rendered red) with a simple textured iris."""
    for o in rig.children:
        if o.name.endswith("high-poly"):
            m = bpy.data.materials.new(o.name + "_eyefix")
            m.use_nodes = True
            N, L = m.node_tree.nodes, m.node_tree.links
            b = N["Principled BSDF"]
            tex = N.new("ShaderNodeTexImage")
            ip = iris if iris.endswith(".png") else os.path.join(MH, "eyes", "materials", f"{iris}_eye.png")
            tex.image = bpy.data.images.load(ip, check_existing=True)
            L.new(tex.outputs["Color"], b.inputs["Base Color"])
            L.new(tex.outputs["Alpha"], b.inputs["Alpha"])   # cornea shell samples a transparent (black RGB) texel -> was a black eye
            m.surface_render_method = "DITHERED"
            b.inputs["Roughness"].default_value = 0.25
            b.inputs["Specular IOR Level"].default_value = 0.4
            o.data.materials.clear()
            o.data.materials.append(m)


def tame(rig):
    """MakeHuman materials are glossy under soft light; make them matte like the reference."""
    seen = set()

    def walk(nt):
        for n in nt.nodes:
            if n.type == "BSDF_PRINCIPLED":
                if "Specular IOR Level" in n.inputs and not n.inputs["Specular IOR Level"].is_linked:
                    n.inputs["Specular IOR Level"].default_value = min(n.inputs["Specular IOR Level"].default_value, 0.25)
                if not n.inputs["Roughness"].is_linked:
                    n.inputs["Roughness"].default_value = max(n.inputs["Roughness"].default_value, 0.6)
                for k in ("Coat Weight", "Sheen Weight"):
                    if k in n.inputs and not n.inputs[k].is_linked:
                        n.inputs[k].default_value = 0.0
            if n.type == "GROUP" and n.node_tree and n.node_tree.name not in seen:
                seen.add(n.node_tree.name)
                walk(n.node_tree)

    for o in rig.children:
        for sl in o.material_slots:
            if sl.material and sl.material.use_nodes and not sl.material.name.endswith("_eyefix"):
                walk(sl.material.node_tree)


def bone_z(rig, name, tail=False):
    pb = rig.pose.bones[name]
    return (rig.matrix_world @ (pb.tail if tail else pb.head)).z


def toilet_variant(rig, suit="male_casualsuit03"):
    """Jeans -> shorts (cut mid-thigh), bare shins, white socks. Must run in rest pose."""
    bpy.context.view_layer.update()
    hip = bone_z(rig, "upperleg01.L")
    knee = bone_z(rig, "lowerleg01.L")
    ankle = bone_z(rig, "foot.L")
    zcut = knee + 0.55 * (hip - knee)
    body = cloth = None
    for o in rig.children:
        if o.name.endswith(".body"):
            body = o
        if o.name.endswith(suit):
            cloth = o
    # 1) cut the trousers
    mw = cloth.matrix_world
    bm = bmesh.new()
    bm.from_mesh(cloth.data)
    kill = [v for v in bm.verts if (mw @ v.co).z < zcut]
    bmesh.ops.delete(bm, geom=kill, context="VERTS")
    bm.to_mesh(cloth.data)
    bm.free()
    # 2) un-hide the legs on the body (MPFB masks body under clothes)
    vg = body.vertex_groups.get("Delete." + suit)
    bw = body.matrix_world
    if vg:
        ids = [v.index for v in body.data.vertices if (bw @ v.co).z < zcut + 0.01]
        vg.remove(ids)
    # 3) white socks: body faces between ankle and mid-shin get a sock material
    sock = bpy.data.materials.new("white_sock")
    sock.use_nodes = True
    sb = sock.node_tree.nodes["Principled BSDF"]
    sb.inputs["Base Color"].default_value = (0.86, 0.86, 0.85, 1)
    sb.inputs["Roughness"].default_value = 0.9
    body.data.materials.append(sock)
    si = len(body.data.materials) - 1
    top = ankle + 0.42 * (knee - ankle)
    for p in body.data.polygons:
        zs = [(bw @ body.data.vertices[i].co).z for i in p.vertices]
        if max(zs) < top and min(zs) > ankle - 0.12:
            p.material_index = si
    return zcut


TEX2 = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "tex2")


def retexture(rig, suit, png):
    """Swap the diffuse image of one clothing item (all image nodes whose file ends with _diffuse.png)."""
    im = bpy.data.images.load(os.path.abspath(os.path.join(TEX2, png)), check_existing=True)
    seen = set()

    def walk(nt):
        for n in nt.nodes:
            if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                n.image = im
            if n.type == "GROUP" and n.node_tree and n.node_tree.name not in seen:
                seen.add(n.node_tree.name)
                walk(n.node_tree)
    for o in rig.children:
        if o.name.endswith(suit):
            for sl in o.material_slots:
                if sl.material and sl.material.use_nodes:
                    walk(sl.material.node_tree)


def barefoot(rig, shoes):
    """Hide the shoes and un-mask the feet on the body (for lying on the treatment bed)."""
    body = None
    for o in rig.children:
        if o.name.endswith(".body"):
            body = o
        if o.name.endswith(shoes):
            o.hide_render = True
            o.hide_viewport = True
            o.name = o.name + "_off"
    vg = body.vertex_groups.get("Delete." + shoes)
    if vg:
        vg.remove([v.index for v in body.data.vertices])




def drop_faces_by_texture(rig, suit, png, pred):
    """Delete faces of one clothing item whose UV centre samples a texel satisfying pred(r,g,b) (in rest pose)."""
    import numpy as np
    im = bpy.data.images.load(png, check_existing=True)
    W, H = im.size
    px_ = np.empty(W * H * 4, dtype=np.float32); im.pixels.foreach_get(px_)
    a = px_.reshape(H, W, 4)[::-1, :, :3]  # row 0 = top
    for o in rig.children:
        if not o.name.endswith(suit):
            continue
        me = o.data
        uv = me.uv_layers.active.data
        bm = bmesh.new(); bm.from_mesh(me)
        bm.faces.ensure_lookup_table()
        ul = bm.loops.layers.uv.active
        kill = []
        for f in bm.faces:
            u = sum(l[ul].uv.x for l in f.loops) / len(f.loops)
            v = sum(l[ul].uv.y for l in f.loops) / len(f.loops)
            px = a[min(H - 1, max(0, int((1 - v) * H))), min(W - 1, max(0, int(u * W)))]
            if pred(*px):
                kill.append(f)
        bmesh.ops.delete(bm, geom=kill, context="FACES")
        bm.to_mesh(me); bm.free()
        return len(kill)


def baker_cap(rig, hair="short02"):
    """White baker's cap (short pleated toque) parented to the head bone. Needs rest pose."""
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    hb = rig.pose.bones["head"]
    # top of the skull: highest vertex of the hair/body near the head
    top = None
    for o in rig.children:
        if o.type == "MESH" and (o.name.endswith(hair) or o.name.endswith(".body")):
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                if top is None or p.z > top.z:
                    top = p
    # trim the hair that would poke through the cap
    for o in rig.children:
        if o.type == "MESH" and o.name.endswith(hair):
            bm = bmesh.new(); bm.from_mesh(o.data)
            mw_ = o.matrix_world
            kill = [f for f in bm.faces if (mw_ @ f.calc_center_median()).z > top.z - 0.10]
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            bm.to_mesh(o.data); bm.free()
    m = bpy.data.materials.get("baker_cap") or bpy.data.materials.new("baker_cap")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.92, 0.92, 0.90, 1); b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.15
    hc = (mw @ hb.head + mw @ hb.tail) / 2
    from mathutils import Vector
    c = Vector((hc.x, hc.y + 0.012, top.z - 0.035))
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=0.103, depth=0.10, location=(c.x, c.y, c.z - 0.025))
    cap = bpy.context.active_object; cap.name = rig.name + "_cap"
    cap.scale = (1.0, 1.15, 1.0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    # flare the top ring + pleats
    import math
    for v in cap.data.vertices:
        if v.co.z > 0:
            ang = math.atan2(v.co.y, v.co.x)
            k = 1.12 + 0.025 * math.cos(ang * 12)
            v.co.x *= k; v.co.y *= k
    cap.data.materials.append(m)
    bev = cap.modifiers.new("bev", "BEVEL"); bev.width = 0.012; bev.segments = 3
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_torus_add(major_radius=0.105, minor_radius=0.008, location=(c.x, c.y, c.z - 0.075))
    band = bpy.context.active_object; band.name = rig.name + "_capband"; band.scale = (1.0, 1.15, 1.0)
    band.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    for o in (cap, band):
        Mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "head"
        bpy.context.view_layer.update()
        o.matrix_world = Mw
    return cap


def _panel(name, rig, bone, cx, top_z, bot_z, w_top, w_bot, front_y, curve=0.30, nx=10, nz=6):
    """front_y: float or callable(z) -> y of the panel centre line at height z."""
    verts, faces = [], []
    for j in range(nz + 1):
        z = top_z + (bot_z - top_z) * j / nz
        w = w_top + (w_bot - w_top) * j / nz
        fy = front_y(z) if callable(front_y) else front_y
        for i in range(nx + 1):
            u = (i / nx - 0.5)
            verts.append((cx + u * w, fy + (u * u) * curve * w, z))
    for j in range(nz):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces)
    ob = bpy.data.objects.new(name, me)
    for c in rig.children[0].users_collection:
        c.objects.link(ob)
    ob.modifiers.new("solid", "SOLIDIFY").thickness = 0.005
    bpy.context.view_layer.update()
    Mw = ob.matrix_world.copy()
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = Mw
    return ob


def apron(rig, suit="male_casualsuit03"):
    """Baker's bib apron (cream white): flat chest bib on spine03, skirt + waist band on spine05, neck strap.
    Flat panels (no cloth sim), placed in rest pose just in front of the clothing surface."""
    bpy.context.view_layer.update()
    cloth = [o for o in rig.children if o.name.endswith(suit)][0]
    knee = bone_z(rig, "lowerleg01.L"); hip = bone_z(rig, "upperleg01.L")
    neck = bone_z(rig, "neck01")
    cx = (rig.matrix_world @ rig.pose.bones["spine01"].head).x
    pts = [cloth.matrix_world @ v.co for v in cloth.data.vertices]

    def front(z, half=0.06):
        ys = [p.y for p in pts if abs(p.z - z) < 0.025 and abs(p.x - cx) < half]
        return min(ys) if ys else None

    def front_s(z, half, off):
        vals = [front(z + dz, half) for dz in (-0.04, 0.0, 0.04)]
        vals = [v for v in vals if v is not None]
        return min(vals) - off
    m = bpy.data.materials.new("apron_cream")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.83, 0.76, 1); b.inputs["Roughness"].default_value = 0.92
    b.inputs["Specular IOR Level"].default_value = 0.12
    waist = hip + 0.10
    bib_top = neck - 0.17
    bib = _panel(rig.name + "_bib", rig, "spine03", cx, bib_top, waist + 0.02, 0.24, 0.30,
                 lambda z: front_s(z, 0.11, 0.012), curve=0.40)
    skz = [front(z, 0.2) for z in [hip - 0.25 + 0.03 * k for k in range(13)]]
    sky = min(v for v in skz if v is not None) - 0.004
    top_y = front_s(waist + 0.02, 0.11, 0.010)
    skirt_y = lambda z: top_y + (sky - top_y) * min(1.0, (waist + 0.02 - z) / 0.18)
    sk = _panel(rig.name + "_skirt", rig, "spine05", cx, waist + 0.02, knee + 0.10 * (hip - knee), 0.40, 0.44,
                skirt_y, curve=0.32)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, top_y - 0.008, waist + 0.02))
    band = bpy.context.active_object; band.name = rig.name + "_apronband"
    band.scale = (0.40, 0.012, 0.03)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    Mw = band.matrix_world.copy()
    band.parent = rig; band.parent_type = "BONE"; band.parent_bone = "spine05"
    bpy.context.view_layer.update(); band.matrix_world = Mw
    for o in (bib, sk, band):
        o.data.materials.append(m)
    return bib



def _mat(name, col, rough=0.8):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*col, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.15
    return m


def _to_bone(rig, objs, bone):
    for o in objs:
        Mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = bone
        bpy.context.view_layer.update()
        o.matrix_world = Mw


def peaked_cap(rig, hair, col, visor_col=None):
    """Postman / courier cap: low crown + flat visor towards the face (-Y in rest pose), parented to the head bone."""
    import math
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    hb = rig.pose.bones["head"]
    top = None
    for o in rig.children:
        if o.type == "MESH" and (o.name.endswith(hair) or o.name.endswith(".body")):
            for v in o.data.vertices:
                p = o.matrix_world @ v.co
                if top is None or p.z > top.z:
                    top = p
    for o in rig.children:
        if o.type == "MESH" and o.name.endswith(hair):
            bm = bmesh.new(); bm.from_mesh(o.data)
            kill = [f for f in bm.faces if (o.matrix_world @ f.calc_center_median()).z > top.z - 0.045]
            bmesh.ops.delete(bm, geom=kill, context="FACES")
            bm.to_mesh(o.data); bm.free()
    m = _mat(rig.name + "_capmat", col)
    hc = (mw @ hb.head + mw @ hb.tail) / 2
    c = Vector((hc.x, hc.y + 0.008, top.z - 0.088))
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.112, location=c, segments=32, ring_count=16)
    crown = bpy.context.active_object; crown.name = rig.name + "_cap"
    crown.scale = (1.0, 1.10, 0.86)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(crown.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.z < -0.022], context="VERTS")
    bm.to_mesh(crown.data); bm.free()
    crown.modifiers.new("solid", "SOLIDIFY").thickness = 0.006
    crown.data.materials.append(m)
    bpy.ops.object.shade_smooth()
    bpy.ops.mesh.primitive_cylinder_add(vertices=40, radius=0.085, depth=0.006, location=(c.x, c.y - 0.118, c.z - 0.018))
    vis = bpy.context.active_object; vis.name = rig.name + "_capvisor"
    vis.scale = (1.0, 0.55, 1.0); vis.rotation_euler = (math.radians(-8), 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bm = bmesh.new(); bm.from_mesh(vis.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if v.co.y > 0.012], context="VERTS")
    bm.to_mesh(vis.data); bm.free()
    vis.modifiers.new("solid", "SOLIDIFY").thickness = 0.006
    vis.data.materials.append(_mat(rig.name + "_visormat", visor_col or col))
    _to_bone(rig, [crown, vis], "head")
    return crown


def shoulder_bag(rig, col=(0.16, 0.09, 0.05)):
    """Postman's leather bag on the left hip + a strap across the chest (rest pose)."""
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    hipL = mw @ rig.pose.bones["upperleg01.L"].head
    m = _mat("bag_leather", col, 0.6)
    c = Vector((hipL.x + 0.125, hipL.y + 0.02, hipL.z + 0.02))
    bpy.ops.mesh.primitive_cube_add(size=1, location=c)
    bag = bpy.context.active_object; bag.name = rig.name + "_bag"
    bag.scale = (0.07, 0.28, 0.22)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    bag.modifiers.new("bev", "BEVEL").width = 0.012
    bag.data.materials.append(m)
    _to_bone(rig, [bag], "spine05")
    return bag


# ================================================================ 2feet ep01 cast (Christmas dinner)
def boxers(rig, suit="male_casualsuit06", frac=0.62):
    """Jeans -> boxer shorts: cut the trouser mesh at frac of the thigh (from the knee up), un-mask the bare legs. Rest pose."""
    bpy.context.view_layer.update()
    hip = bone_z(rig, "upperleg01.L"); knee = bone_z(rig, "lowerleg01.L")
    zcut = knee + frac * (hip - knee)
    body = cloth = None
    for o in rig.children:
        if o.name.endswith(".body"):
            body = o
        if o.name.endswith(suit):
            cloth = o
    mw = cloth.matrix_world
    bm = bmesh.new(); bm.from_mesh(cloth.data)
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if (mw @ v.co).z < zcut], context="VERTS")
    bm.to_mesh(cloth.data); bm.free()
    vg = body.vertex_groups.get("Delete." + suit)
    bw = body.matrix_world
    if vg:
        vg.remove([v.index for v in body.data.vertices if (bw @ v.co).z < zcut + 0.01])
    return zcut


def slippers(rig, col=(0.30, 0.17, 0.08), scale=1.0):
    """Dad's oversized fluffy brown slippers, parented to the foot bones (shoes must be removed first). Rest pose."""
    import math
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    m = bpy.data.materials.get("slipper_fur") or bpy.data.materials.new("slipper_fur")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.95
    b.inputs["Specular IOR Level"].default_value = 0.05
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 180.0; nz.inputs["Detail"].default_value = 6.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (col[0] * 0.55, col[1] * 0.55, col[2] * 0.55, 1)
    ramp.color_ramp.elements[1].color = (col[0] * 1.35, col[1] * 1.35, col[2] * 1.35, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.8
    L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    sole = _mat("slipper_sole", (0.10, 0.07, 0.05), 0.7)
    tex = bpy.data.textures.get("slipper_fluff") or bpy.data.textures.new("slipper_fluff", "CLOUDS")
    tex.noise_scale = 0.008
    out = []
    for s in "LR":
        ank = mw @ rig.pose.bones["foot." + s].head
        toe = mw @ rig.pose.bones["foot." + s].tail
        d = Vector((toe.x - ank.x, toe.y - ank.y, 0)).normalized()
        L_ = 0.37 * scale; W_ = 0.16 * scale; H_ = 0.14 * scale
        c = Vector((ank.x, ank.y, 0)) + d * (0.10 * scale)
        ang = math.atan2(d.x, -d.y)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1, location=(c.x, c.y, 0.025), segments=32, ring_count=16)
        o = bpy.context.active_object; o.name = rig.name + "_slipper" + s
        o.scale = (W_ / 2, L_ / 2, H_)
        o.rotation_euler = (0, 0, ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        bm = bmesh.new(); bm.from_mesh(o.data)
        for v in bm.verts:
            if v.co.z < 0:
                v.co.z *= 0.12
        bm.to_mesh(o.data); bm.free()
        o.data.materials.append(m)
        sub = o.modifiers.new("sub", "SUBSURF"); sub.levels = 2; sub.render_levels = 2
        dp = o.modifiers.new("fluff", "DISPLACE"); dp.texture = tex; dp.strength = 0.026; dp.mid_level = 0.5
        bpy.ops.object.shade_smooth()
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=1, depth=0.022, location=(c.x, c.y, 0.011))
        so = bpy.context.active_object; so.name = rig.name + "_sole" + s
        so.scale = (W_ / 2 * 1.02, L_ / 2 * 1.02, 1); so.rotation_euler = (0, 0, ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        so.data.materials.append(sole)
        # fluffy cuff around the ankle opening so it reads as a slipper
        bpy.ops.mesh.primitive_torus_add(major_radius=0.062 * scale, minor_radius=0.026 * scale,
                                         location=(ank.x + d.x * 0.02, ank.y + d.y * 0.02, H_ * 0.62))
        cf = bpy.context.active_object; cf.name = rig.name + "_cuff" + s
        cf.scale = (1.0, 1.25, 0.8); cf.rotation_euler = (0, 0, ang)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        cf.data.materials.append(m)
        dc = cf.modifiers.new("fluff", "DISPLACE"); dc.texture = tex; dc.strength = 0.02
        bpy.ops.object.shade_smooth()
        _to_bone(rig, [o, so, cf], "foot." + s)
        out += [o, so, cf]
    return out


def _f(name, skin, hair, clothes, **kw):
    kw.setdefault("gender", 0.0)
    return build(base_info(name, {"caucasian": 1.0, "african": 0.0, "asian": 0.0}, skin, hair, clothes, **kw))


def aunt1():
    """AUNT 1 (proud): red top, brown bob, ~50."""
    b, r = _f("aunt1", "middleage_caucasian_female", os.environ.get("A1_HAIR", "braid01"), ["female_casualsuit01", "shoes05"], age=0.68, weight=0.62, muscle=0.45, height=0.45)
    retexture(r, "female_casualsuit01", "aunt1_diffuse.png"); fix_eyes(r, "brown"); tame(r)
    return b, r


def aunt2():
    """AUNT 2 (the Rózsadomb flat): bottle-green top, ponytail, ~50."""
    b, r = _f("aunt2", "middleage_caucasian_female", "ponytail01", ["female_casualsuit02", "shoes06"], age=0.66, weight=0.45, muscle=0.45, height=0.55)
    retexture(r, "female_casualsuit02", "aunt2_diffuse.png"); fix_eyes(r, "blue"); tame(r)
    return b, r


def gran():
    """GRANDMA: plum blouse, grey bob, ~78."""
    b, r = _f("gran", "old_caucasian_female", os.environ.get("GRAN_HAIR", "short03"), ["female_elegantsuit01", "shoes04"], age=0.92, weight=0.62, muscle=0.35, height=0.35)
    retexture(r, "female_elegantsuit01", "gran_diffuse.png"); retexture(r, os.environ.get("GRAN_HAIR", "short03"), "gran_hair_diffuse.png")
    fix_eyes(r, "blue"); tame(r)
    return b, r


def mum():
    """MUM: mustard top, long brown hair, ~50."""
    b, r = _f("mum", "middleage_caucasian_female", "long01", ["male_casualsuit04", "shoes05"], age=0.66, weight=0.5, muscle=0.45, height=0.5)
    retexture(r, "male_casualsuit04", "mum_diffuse.png"); fix_eyes(r, "brownlight"); tame(r)
    return b, r


def son():
    """SON (early 20s, messy hair): white 2feet tee, tartan boxers, dad's oversized fluffy slippers."""
    b, r = _f("son", "young_caucasian_male", os.environ.get("SON_HAIR", "short02"), ["male_casualsuit06", "shoes01"],
              age=0.45, weight=0.45, muscle=0.5, height=0.55, gender=1.0)
    retexture(r, "male_casualsuit06", "son_tee_diffuse.png")
    boxers(r)
    barefoot(r, "shoes01")
    slippers(r)
    fix_eyes(r, "brown"); tame(r)
    return b, r


def dad():
    """DAD (background): brown tee + jeans, ~55."""
    b, r = _f("dad", "middleage_caucasian_male", "short04", ["male_casualsuit02", "shoes03"], age=0.72, weight=0.66, muscle=0.5, height=0.55, gender=1.0)
    retexture(r, "male_casualsuit02", "dad_diffuse.png"); fix_eyes(r, "brown"); tame(r)
    return b, r


def sunglasses(rig):
    """Black wayfarer-ish sunglasses parented to the head bone (rest pose, face towards -Y)."""
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    eL = mw @ rig.pose.bones["eye.L"].head; eR = mw @ rig.pose.bones["eye.R"].head
    c = (eL + eR) / 2
    m = _mat("shades_lens", (0.004, 0.004, 0.005), 0.12); m.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = 0.35
    fr = _mat("shades_frame", (0.01, 0.01, 0.01), 0.35)
    objs = []
    for e in (eL, eR):
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=0.025, depth=0.004, location=(e.x, c.y - 0.030, c.z - 0.003), rotation=(1.5708, 0, 0.3927))
        o = bpy.context.active_object; o.scale = (1.30, 0.80, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        o.data.materials.append(m); o.name = rig.name + "_lens"; objs.append(o)
        bpy.ops.mesh.primitive_torus_add(major_number=8, major_radius=0.026, minor_radius=0.0035, location=(e.x, c.y - 0.031, c.z - 0.003), rotation=(1.5708, 0, 0.3927))
        t = bpy.context.active_object; t.scale = (1.30, 0.80, 1.0)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
        t.data.materials.append(fr); t.name = rig.name + "_rim"; objs.append(t)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(c.x, c.y - 0.033, c.z + 0.006))
    b_ = bpy.context.active_object; b_.scale = (abs(eL.x - eR.x) - 0.06, 0.006, 0.006)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); b_.data.materials.append(fr); objs.append(b_)
    for e, sx in ((eL, 1), (eR, -1)):
        bpy.ops.mesh.primitive_cube_add(size=1, location=(e.x + sx * 0.040, c.y + 0.02, c.z))
        a = bpy.context.active_object; a.scale = (0.005, 0.11, 0.008)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); a.data.materials.append(fr); objs.append(a)
    _to_bone(rig, objs, "head")
    return objs


def chrome_print(rig, suit, mask_png):
    """Print areas (mask) get a metallic, low-roughness look so the chrome print reads as chrome."""
    im = bpy.data.images.load(os.path.abspath(os.path.join(TEX2, mask_png)), check_existing=True)
    im.colorspace_settings.name = "Non-Color"
    done = set()

    def walk(nt):
        for n in list(nt.nodes):
            if n.type == "BSDF_PRINCIPLED" and nt.name not in done:
                done.add(nt.name)
                N, L = nt.nodes, nt.links
                t = N.new("ShaderNodeTexImage"); t.image = im
                uvsrc = None
                for x in N:
                    if x.type == "TEX_IMAGE" and x.inputs["Vector"].is_linked:
                        uvsrc = x.inputs["Vector"].links[0].from_socket
                        break
                if uvsrc is not None:
                    L.new(uvsrc, t.inputs["Vector"])
                mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = 0.85
                L.new(t.outputs["Color"], mt.inputs[0]); L.new(mt.outputs[0], n.inputs["Metallic"])
                rg = N.new("ShaderNodeMapRange")
                rg.inputs["To Min"].default_value = 0.85; rg.inputs["To Max"].default_value = 0.22
                L.new(t.outputs["Color"], rg.inputs["Value"]); L.new(rg.outputs["Result"], n.inputs["Roughness"])
                if "Specular IOR Level" in n.inputs:
                    for lk in list(n.inputs["Specular IOR Level"].links):
                        L.remove(lk)
                    sp = N.new("ShaderNodeMapRange")
                    sp.inputs["To Min"].default_value = 0.15; sp.inputs["To Max"].default_value = 0.8
                    L.new(t.outputs["Color"], sp.inputs["Value"]); L.new(sp.outputs["Result"], n.inputs["Specular IOR Level"])
            if n.type == "GROUP" and n.node_tree:
                walk(n.node_tree)
    for o in rig.children:
        if o.name.endswith(suit):
            for sl in o.material_slots:
                if sl.material and sl.material.use_nodes:
                    walk(sl.material.node_tree)
    return len(done)


def son2_old():
    """SON (success version): white 2feet tee + jeans + sneakers + sunglasses."""
    b, r = _f("son2", "young_caucasian_male", os.environ.get("SON_HAIR", "short02"), ["male_casualsuit06", "shoes01"],
              age=0.45, weight=0.45, muscle=0.5, height=0.55, gender=1.0)
    retexture(r, "male_casualsuit06", "son_tee_jeans_diffuse.png")
    sunglasses(r)
    fix_eyes(r, "brown"); tame(r)
    print("CHROME", chrome_print(r, "male_casualsuit06", "son_tee_printmask.png"))
    return b, r


# ================================================================ Gazda likeness (son): beard shell, skin-fade, gold chain
def _body(rig):
    return [o for o in rig.children if o.name.endswith(".body")][0]


def _eval_body_mesh(rig):
    """Body mesh with the phenotype shape keys applied (rest pose), vertex groups kept, masks/armature not applied."""
    body = _body(rig)
    saved = [(m_, m_.show_viewport) for m_ in body.modifiers if m_.type == "ARMATURE"]
    for m_, _ in saved:
        m_.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m_, v in saved:
        m_.show_viewport = v
    bpy.context.view_layer.update()
    return body, me


def _shell_from_body(rig, name, keep, mat, push=0.003, alpha=None):
    """Copy of the (shape-key evaluated) body mesh, only faces whose rest-pose world verts satisfy keep(p), pushed out
    along the normals; armature modifier added so it deforms with the jaw/head like the skin."""
    body, me = _eval_body_mesh(rig)
    ob = bpy.data.objects.new(name, me)
    for c in body.users_collection:
        c.objects.link(ob)
    ob.parent = body.parent; ob.matrix_world = body.matrix_world.copy()
    for m_ in body.modifiers:
        if m_.type == "ARMATURE":
            a = ob.modifiers.new("arm", "ARMATURE"); a.object = m_.object; a.use_vertex_groups = True
    mw = ob.matrix_world
    print("SHELL", name, "verts", len(me.vertices))
    bm = bmesh.new(); bm.from_mesh(me)
    if alpha is not None:
        al = {v.index: alpha(mw @ v.co) for v in bm.verts}
        kill = [f for f in bm.faces if max(al[v.index] for v in f.verts) <= 0.0]
        lay = bm.verts.layers.float.new("balpha")
        for v in bm.verts:
            v[lay] = al[v.index]
        zs = [(mw @ v.co).z for v in bm.verts if al[v.index] > 0.5]
        print("SHELLZ", name, round(min(zs), 3) if zs else None, round(max(zs), 3) if zs else None)
    else:
        kill = [f for f in bm.faces if not all(keep(mw @ v.co) for v in f.verts)]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    for v in bm.verts:
        v.co += v.normal * push
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def _hair_mat(name, col, alpha_fn=None, rough=0.85):
    """Short-hair/stubble material: dark noise-broken colour; alpha_fn(nodes, links, bsdf) may wire an alpha gradient."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 900.0; nz.inputs["Detail"].default_value = 4.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (col[0] * 0.5, col[1] * 0.5, col[2] * 0.5, 1)
    ramp.color_ramp.elements[1].color = (col[0] * 1.6, col[1] * 1.6, col[2] * 1.6, 1)
    L.new(nz.outputs["Fac"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bump = N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.6
    L.new(nz.outputs["Fac"], bump.inputs["Height"]); L.new(bump.outputs["Normal"], b.inputs["Normal"])
    if alpha_fn:
        alpha_fn(N, L, b)
        m.surface_render_method = "DITHERED"
    return m


def _attr_alpha(gain=1.0):
    def fn(N, L, b):
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "balpha"
        mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = gain; mt.use_clamp = True
        L.new(at.outputs["Fac"], mt.inputs[0]); L.new(mt.outputs[0], b.inputs["Alpha"])
    return fn


def _ss(a, b, x):
    """smoothstep from a to b (a<b: 0->1)."""
    if a == b:
        return 1.0 if x >= b else 0.0
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def host_face(rig, hair="short02"):
    """Beard (full, trimmed, defined cheek line + moustache), skin fade on the sides, hair kept only on top. Rest pose."""
    from mathutils import Vector
    import math
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    eL = mw @ rig.pose.bones["eye.L"].head; eR = mw @ rig.pose.bones["eye.R"].head
    ec = (eL + eR) / 2
    hb = rig.pose.bones["head"]
    hc = (mw @ hb.head + mw @ hb.tail) / 2
    body, me_ = _eval_body_mesh(rig)
    bw = body.matrix_world
    pts = [bw @ v.co for v in me_.vertices]
    bpy.data.meshes.remove(me_)
    # face landmarks: nose tip = most -Y vertex on the centre line just below the eyes; lips = most -Y further down
    nose = min([p for p in pts if abs(p.x - ec.x) < 0.012 and ec.z - 0.065 < p.z < ec.z - 0.015], key=lambda p: p.y)
    lips = min([p for p in pts if abs(p.x - ec.x) < 0.012 and ec.z - 0.115 < p.z < nose.z - 0.025], key=lambda p: p.y)
    mouth_z = lips.z - 0.006
    top = max(p.z for p in pts)
    print("FACE", "eye", round(ec.z, 3), "nose", round(nose.z, 3), "mouth", round(mouth_z, 3), "top", round(top, 3))
    nose_bot = nose.z - 0.012

    def beard(p):
        """0..1 coverage: soft cheek line, sideburns into the fade, moustache, clear lips, trimmed neckline."""
        x = abs(p.x - ec.x)
        dy = p.y - ec.y
        # cheek line rises from the moustache corner (x 0.026, nose bottom) to the sideburn (x 0.066, just under eye level)
        t = _ss(0.018, 0.070, x) ** 0.8
        zl = (nose_bot + 0.002) + t * ((ec.z - 0.020) - (nose_bot + 0.002))
        if dy > 0.050:
            zl = ec.z + 0.03
        a = 1.0 - _ss(zl - 0.010, zl + 0.004, p.z)
        if dy > 0.040:                                            # sideburn: short, fades up into the skin fade
            a *= 1.0 - 0.75 * _ss(ec.z - 0.045, ec.z + 0.0, p.z)
        a *= 1.0 - _ss(0.080, 0.095, dy)                          # stops at the ears
        # lips: clear band around the mouth line (upper lip shows a thin moustache edge above it)
        lip = (1.0 - _ss(0.020, 0.030, x)) * (1.0 - _ss(0.007, 0.013, abs(p.z - (mouth_z - 0.002))))
        lip *= 1.0 - _ss(0.004, 0.012, dy - (lips.y - ec.y))
        a *= 1.0 - lip
        # neckline: full under the jaw, fades out on the throat
        a *= _ss(mouth_z - 0.088, mouth_z - 0.074, p.z)
        a *= 1.0 - _ss(0.020, 0.036, dy) * (1.0 - _ss(mouth_z - 0.072, mouth_z - 0.058, p.z))
        return a

    bm_ = _hair_mat("host_beard", (0.022, 0.016, 0.013), alpha_fn=_attr_alpha(1.6))
    _shell_from_body(rig, rig.name + "_beard", None, bm_, push=0.0040, alpha=beard)

    # skin fade: stubble shell on the scalp sides/back, darker towards the top
    def scalp(p):
        x = abs(p.x - ec.x)
        dy = p.y - ec.y
        a = _ss(ec.z - 0.040, top - 0.055, p.z) ** 0.6 * 0.95      # fade: bare low, dark high
        a *= _ss(0.000, 0.030, dy) if p.z < top - 0.035 else 1.0   # no forehead / temples in front of the hairline
        a *= max(_ss(0.055, 0.070, x), _ss(0.020, 0.040, dy))        # front: only beyond the temple corners
        if p.z < ec.z + 0.03:                                         # around the ear: only behind the ear front
            a *= _ss(0.040, 0.060, dy)
        if p.z < ec.z - 0.06:
            a = 0.0
        return a

    fm = _hair_mat("host_fade", (0.05, 0.04, 0.035), alpha_fn=_attr_alpha(1.0))
    fade = _shell_from_body(rig, rig.name + "_fade", None, fm, push=0.0020, alpha=scalp)
    # hair: keep the textured top; the side/back hair sinks into the scalp below the fade top (smooth fade line, no cut edge)
    for o in rig.children:
        if o.type == "MESH" and o.name.endswith(hair):
            ow = o.matrix_world; inv = ow.inverted()
            for v in o.data.vertices:
                p = ow @ v.co
                side = max(_ss(0.045, 0.065, abs(p.x - ec.x)), _ss(0.085, 0.110, p.y - ec.y))
                w = side * (1.0 - _ss(top - 0.085, top - 0.040, p.z))
                if w > 0:
                    d = (Vector((hc.x, hc.y + 0.02, p.z - 0.02)) - p)
                    v.co = inv @ (p + d.normalized() * 0.022 * w)
    return fade


def gold_chain(rig):
    """Thin gold chain around the neck base, dipping in front (visible above the tee collar)."""
    import math
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    n1 = mw @ rig.pose.bones["neck01"].head
    body, me_ = _eval_body_mesh(rig); bw = body.matrix_world
    ring = [bw @ v.co for v in me_.vertices if abs((bw @ v.co).z - (n1.z - 0.01)) < 0.012 and (bw @ v.co - n1).length < 0.12]
    rx = (max(p.x for p in ring) - min(p.x for p in ring)) / 2 + 0.0015
    ry = (max(p.y for p in ring) - min(p.y for p in ring)) / 2 + 0.0015
    cy = (max(p.y for p in ring) + min(p.y for p in ring)) / 2
    bpy.data.meshes.remove(me_)
    cu = bpy.data.curves.new(rig.name + "_chain", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.0009; cu.bevel_resolution = 2
    sp = cu.splines.new("POLY")
    n = 64
    sp.points.add(n)
    for k in range(n + 1):
        a = 2 * math.pi * k / n
        x = n1.x + rx * 1.05 * math.sin(a)
        y = cy - ry * 1.05 * math.cos(a)
        front = max(0.0, math.cos(a))           # 1 at the front (-Y)
        z = n1.z - 0.020 - 0.036 * front ** 2
        y -= 0.010 * front
        sp.points[k].co = (x, y, z, 1)
    ob = bpy.data.objects.new(rig.name + "_chain", cu)
    for c in body.users_collection:
        c.objects.link(ob)
    gm = _mat("gold_chain", (0.95, 0.70, 0.30), 0.25)
    gm.node_tree.nodes["Principled BSDF"].inputs["Metallic"].default_value = 1.0
    cu.materials.append(gm)
    _to_bone(rig, [ob], "spine01")
    return ob


def collar_glasses(rig, glasses):
    """Make a second, folded pair hanging from the tee neckline (used when the face pair is hidden)."""
    return None


HOST_TARGETS = [  # MPFB face modifiers for Gazda's likeness (long oval-rectangular face, strong jaw/chin, long straight
    # prominent nose with a slight hump, low heavy brows / deep-set eyes, lean cheeks, medium-full lips)
    ("head-oval", 0.33), ("head-rectangular", 0.21), ("head-scale-horiz-decr", 0.12), ("head-scale-vert-incr", 0.10),
    ("chin-prominent-incr", 0.45), ("chin-height-incr", 0.35), ("chin-bones-incr", 0.55), ("chin-width-decr", 0.10),
    ("l-cheek-volume-decr", 0.55), ("r-cheek-volume-decr", 0.55), ("l-cheek-bones-incr", 0.30), ("r-cheek-bones-incr", 0.30),
    ("nose-scale-vert-incr", 0.55), ("nose-hump-incr", 0.55), ("nose-scale-depth-incr", 0.45), ("nose-width1-decr", 0.35),
    ("nose-point-width-decr", 0.30), ("nose-nostrils-width-decr", 0.20), ("nose-trans-down", 0.15),
    ("eyebrows-trans-down", 0.65), ("eyebrows-trans-forward", 0.60), ("forehead-trans-forward", 0.20), ("forehead-scale-vert-decr", 0.55),
    ("l-eye-push1-in", 0.35), ("r-eye-push1-in", 0.35), ("l-eye-height2-decr", 0.25), ("r-eye-height2-decr", 0.25),
    ("mouth-lowerlip-volume-incr", 0.30), ("mouth-upperlip-volume-incr", 0.25), ("neck-scale-horiz-decr", 0.15),
]


NEUTRAL_CHEST = os.environ.get("KIT_CHEST", "neutral") != "v5"   # kit-v2 (Gazda 2026-11-11 17:44: no pushed-out chest)
SON_BODY_TARGETS = [  # v5 body proportions: arms ~12% shorter (upper + forearm), broader shoulders (kit: no pectoral boost)
    ("measure-upperarm-length-decr", 0.72), ("measure-lowerarm-length-decr", 0.72),
    ("measure-shoulder-dist-incr", 0.60)] + ([] if NEUTRAL_CHEST else [("torso-muscle-pectoral-incr", 0.20)])


def rebase_rest(rig, rots):
    """Make a posed state the new REST pose while keeping skinning: rots = [(bone, world_axis, degrees)] applied
    parent-first about each bone head; every skinned child mesh gets the armature deformation baked into its vertices
    (target shape keys are baked into the basis first), then the armature's rest is set to the pose."""
    from mathutils import Matrix, Vector
    import math
    mw = rig.matrix_world; mwi = mw.inverted()
    for pb in rig.pose.bones:
        pb.rotation_mode = "QUATERNION"; pb.matrix_basis = Matrix()
    bpy.context.view_layer.update()
    for bn, ax, deg in rots:
        pb = rig.pose.bones[bn]
        Mw = mw @ pb.matrix
        h = Mw.translation.copy()
        R = Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg), 4, Vector(ax).normalized()) @ Matrix.Translation(-h)
        pb.matrix = mwi @ (R @ Mw)
        bpy.context.view_layer.update()
    meshes = [o for o in bpy.data.objects if o.type == "MESH" and any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
    baked = {}
    for o in meshes:
        if o.data.shape_keys:
            kb = o.shape_key_add(name="__mix", from_mix=True)
            co = [d.co.copy() for d in kb.data]
            o.shape_key_clear()
            for v, c in zip(o.data.vertices, co):
                v.co = c
        state = [(m, m.show_viewport) for m in o.modifiers]
        for m, _ in state:
            m.show_viewport = m.type == "ARMATURE" and m.object == rig
        dg = bpy.context.evaluated_depsgraph_get(); dg.update()
        oe = o.evaluated_get(dg); me = oe.to_mesh()
        baked[o.name] = [v.co.copy() for v in me.vertices]
        oe.to_mesh_clear()
        for m, sv in state:
            m.show_viewport = sv
    # armature: rest := pose (edit bones from the posed armature-space matrices, rotation only so lengths are kept)
    pm = {pb.name: pb.matrix.copy() for pb in rig.pose.bones}
    prev = bpy.context.view_layer.objects.active
    bpy.context.view_layer.objects.active = rig
    hv = rig.hide_viewport; rig.hide_viewport = False
    bpy.ops.object.mode_set(mode="EDIT")
    for eb in rig.data.edit_bones:
        L = eb.length
        eb.matrix = pm[eb.name]
        eb.length = L
    bpy.ops.object.mode_set(mode="OBJECT")
    rig.hide_viewport = hv
    bpy.context.view_layer.objects.active = prev
    for pb in rig.pose.bones:
        pb.matrix_basis = Matrix()
    for o in meshes:
        co = baked[o.name]
        if len(co) == len(o.data.vertices):
            for v, c in zip(o.data.vertices, co):
                v.co = c
        o.data.update()
    bpy.context.view_layer.update()


def son_posture_rest(rig, lift=float(os.environ.get("SON_CLAV_LIFT", 6.0)), retract=None, chest=None):
    chest = (0.0 if NEUTRAL_CHEST else 5.0) if chest is None else chest
    retract = (2.0 if NEUTRAL_CHEST else 6.0) if retract is None else retract   # less shoulder pull-back = no chest-out
    """v5: squarer, higher shoulders and an open chest baked into the son's REST pose (mesh + tee + rig), so every shot
    inherits it: clavicles raised `lift` deg and drawn back `retract` deg; upper thoracic (spine01/spine02) tilted back."""
    X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
    rots = [("spine02", (-1, 0, 0), chest * 0.4), ("spine01", (-1, 0, 0), chest * 0.6),   # rig faces -Y: tail -> +Y = back
            ("neck01", (1, 0, 0), chest)]   # neck/head keep the v4 orientation: hosthead's beard/hair rules are in world axes
                                            # relative to the eyes, a tilted rest head slid the beard down the face
    for s, sx in (("L", 1), ("R", -1)):
        rots.append((f"clavicle.{s}", (0, -sx, 0), lift))           # side x up
        rots.append((f"clavicle.{s}", (0, 0, sx), retract))         # side x back
    rebase_rest(rig, rots)
    rig["keep_clavicle"] = 1          # retarget: clavicles stay at this rest (Mixamo shoulders would slope them again)


def host_son():
    """SON = Gazda: mid-20s, slim-athletic, short dark hair with a skin fade, full trimmed dark beard with a clean cheek line,
    thick straight brows, hazel-green eyes, light olive skin, thin gold chain; black 3b2 chrome tee, darker jeans,
    white sneakers, slim black wayfarers. Beard/hair = texture-masked shells (src/hosthead.py)."""
    import hosthead
    hair = "short02"
    info = base_info("son2", {"caucasian": 0.88, "african": 0.0, "asian": 0.12}, os.environ.get("SON_SKIN", "young_caucasian_male2"), hair,
                     ["male_casualsuit06", "shoes05"], eyebrow=os.environ.get("SON_BROW", "eyebrow009"),
                     age=0.50, weight=0.40, muscle=0.60, height=0.6, gender=1.0)
    v5 = os.environ.get("SON_PROPS", "1") != "0"                       # v5 proportions (Gazda 2026-11-11: hunched look)
    info["targets"] = [{"target": t, "value": v} for t, v in HOST_TARGETS + (SON_BODY_TARGETS if v5 else [])]
    b, r = build(info)
    if v5:
        son_posture_rest(r)
    retexture(r, "male_casualsuit06", "son_tee_jeans_diffuse.png")
    retexture(r, "body", "host_skin_diffuse.png")
    streetwear_fit(r)
    retexture(r, "shoes05", "shoes_dunk_diffuse.png")
    hosthead.build_host_head(r, hair_obj_suffix=hair)
    brows = os.environ.get("SON_BROW", "eyebrow009")
    im = bpy.data.images.load(os.path.abspath(os.path.join(TEX2, "host_brow.png")), check_existing=True)
    for o in r.children:
        if o.name.endswith(brows):
            for sl in o.material_slots:
                for n in sl.material.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image:
                        n.image = im
    # gold chain removed (Gazda, 2026-11-10)
    hosthead.wayfarers(r)
    fix_eyes(r, os.path.abspath(os.path.join(TEX2, "hazel_eye.png"))); tame(r)
    if not os.environ.get("MATTE_PRINT"):                                         # 4a6: chrome finish again
        print("CHROME", chrome_print(r, "male_casualsuit06", "son_tee_printmask.png"))   # matte white ink for 4a3 (no metallic)
    return b, r


son2 = host_son


def streetwear_fit(rig, suit="male_casualsuit06", shoes="shoes05"):
    """Oversized boxy tee (inflated, dropped shoulders, longer hem) + baggy wide-leg trousers stacking over the shoes +
    chunky sneakers. Rest pose; tee vs trousers decided by UV (tee = upper part of the texture)."""
    from mathutils import Vector
    bpy.context.view_layer.update()
    mw = rig.matrix_world
    hip = bone_z(rig, "upperleg01.L"); knee = bone_z(rig, "lowerleg01.L"); ankle = bone_z(rig, "foot.L")
    sh_z = (mw @ rig.pose.bones["upperarm01.L"].head).z
    cx = (mw @ rig.pose.bones["spine01"].head).x
    for o in rig.children:
        if o.name.endswith(suit):
            me = o.data
            uv = me.uv_layers.active.data
            vuv = {}
            for p in me.polygons:
                for li, vi in zip(p.loop_indices, p.vertices):
                    vuv[vi] = uv[li].uv[1]
            bm = bmesh.new(); bm.from_mesh(me); bm.verts.ensure_lookup_table(); bm.normal_update()
            ow = o.matrix_world; inv = ow.inverted()
            tee_bottom = min(((ow @ v.co).z for v in bm.verts if vuv.get(v.index, 0) > 0.57), default=hip)
            for v in bm.verts:
                p = ow @ v.co
                n = (ow.to_3x3() @ v.normal).normalized()
                if vuv.get(v.index, 0) > 0.57:          # tee
                    push = 0.016
                    if p.z > sh_z - 0.06 and abs(p.x - cx) > 0.16:   # sleeves / shoulder: dropped, roomier
                        push = 0.012 if rig.get("keep_clavicle") else 0.022   # v5: less puffy shoulder
                        p = p + Vector((0, 0, -(0.008 if rig.get("keep_clavicle") else 0.025) * min(1.0, (abs(p.x - cx) - 0.16) / 0.06)))
                    p = p + n * push                                # boxy, slightly cropped length (hem kept)
                else:                                    # trousers: wide leg, widening to the hem, stacked over the shoe
                    t = max(0.0, min(1.0, (hip - p.z) / max(0.01, hip - ankle)))
                    push = 0.010 + 0.030 * min(1.0, t * 1.7)        # wide straight leg (fleece sweatpants)
                    nn = Vector((n.x, n.y, 0)).normalized() if Vector((n.x, n.y, 0)).length > 0.2 else n
                    p = p + nn * push
                    if p.z < ankle + 0.10:                          # extend hem down over the shoe (stacking)
                        p = p + Vector((0, 0, -0.07 * (1.0 - (p.z - ankle) / 0.10 if p.z > ankle else 1.0)))
                        p.z = max(p.z, 0.045)
                v.co = inv @ p
            bm.to_mesh(me); bm.free()
        if o.name.endswith(shoes):                       # chunky sneakers: bulkier, wider sole
            ow = o.matrix_world; inv = ow.inverted()
            bm = bmesh.new(); bm.from_mesh(o.data); bm.normal_update()
            for v in bm.verts:
                p = ow @ v.co
                n = (ow.to_3x3() @ v.normal).normalized()
                k = 0.008 + (0.010 if p.z < 0.035 else 0.0)
                p = p + Vector((n.x, n.y, max(n.z, 0.0))) * k
                if p.z < 0.035:
                    p.z = p.z * 0.6 + 0.0
                v.co = inv @ p
            bm.to_mesh(o.data); bm.free()
