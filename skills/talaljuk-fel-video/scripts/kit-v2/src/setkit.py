"""Sets for ep01: tiled bathroom (origin) and the hair salon + street (offset SX).

Look: flat, low-contrast, grey-blue game-engine light like @aistudiohu.
"""
import os, math
import bpy
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX = os.path.join(ROOT, "assets", "tex")
PH = os.path.join(ROOT, "assets", "polyhaven")
UI = os.path.join(ROOT, "assets", "ui")
scene = bpy.context.scene


# ---------------------------------------------------------------- materials
def mat_basic(name, color, rough=0.6, spec=0.3, emit=None, metal=0.0, alpha=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = spec
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    if alpha is not None:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    return m


def img(path):
    return bpy.data.images.load(path, check_existing=True)


def mat_tex(name, path, scale=1.0, rough=0.55, tint=None, coords="Object", rot=0.0):
    """Box-projected tiling texture (Poly Haven CC0)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.3
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = (scale, scale, scale)
    mp.inputs["Rotation"].default_value = (0, 0, rot)
    L.new(tc.outputs[coords], mp.inputs[0])
    t = N.new("ShaderNodeTexImage")
    t.image = img(path)
    t.projection = "BOX"
    t.projection_blend = 0.2
    L.new(mp.outputs[0], t.inputs["Vector"])
    out = t.outputs["Color"]
    if tint:
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
        mix.inputs["Factor"].default_value = 1.0
        mix.inputs["B"].default_value = (*tint, 1)
        L.new(out, mix.inputs["A"])
        out = mix.outputs["Result"]
    L.new(out, b.inputs["Base Color"])
    return m


def mat_wall(name, tile_top=1.5, paint=(0.66, 0.69, 0.74), stripe=(0.06, 0.20, 0.50), tiles=True, z0=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.45
    b.inputs["Specular IOR Level"].default_value = 0.3
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(geo.outputs["Position"], sep.inputs[0])
    t = N.new("ShaderNodeTexImage")
    t.image = img(os.path.join(TEX, "tile.png"))
    t.projection = "BOX"
    L.new(geo.outputs["Position"], t.inputs["Vector"])
    dim = N.new("ShaderNodeMix"); dim.data_type = "RGBA"; dim.blend_type = "MULTIPLY"
    dim.inputs["Factor"].default_value = 1.0
    dim.inputs["B"].default_value = (0.80, 0.82, 0.86, 1)  # tiles were blowing out: grey them down
    L.new(t.outputs["Color"], dim.inputs["A"])
    lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"; lt.inputs[1].default_value = z0 + tile_top
    L.new(sep.outputs[2], lt.inputs[0])
    lt2 = N.new("ShaderNodeMath"); lt2.operation = "LESS_THAN"; lt2.inputs[1].default_value = z0 + tile_top + 0.07
    L.new(sep.outputs[2], lt2.inputs[0])
    mix1 = N.new("ShaderNodeMix"); mix1.data_type = "RGBA"
    mix1.inputs["A"].default_value = (*paint, 1)
    mix1.inputs["B"].default_value = (*stripe, 1)
    L.new(lt2.outputs[0], mix1.inputs["Factor"])
    mix2 = N.new("ShaderNodeMix"); mix2.data_type = "RGBA"
    L.new(mix1.outputs["Result"], mix2.inputs["A"])
    if tiles:
        L.new(dim.outputs["Result"], mix2.inputs["B"])
    else:
        mix2.inputs["B"].default_value = (*paint, 1)
    L.new(lt.outputs[0], mix2.inputs["Factor"])
    L.new(mix2.outputs["Result"], b.inputs["Base Color"])
    return m


def mat_checker(name, c1, c2, cell=0.3):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.35
    b.inputs["Specular IOR Level"].default_value = 0.3
    geo = N.new("ShaderNodeNewGeometry")
    mp = N.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.0, 0.05)
    L.new(geo.outputs["Position"], mp.inputs[0])
    ch = N.new("ShaderNodeTexChecker")
    ch.inputs["Scale"].default_value = 1.0 / cell
    ch.inputs["Color1"].default_value = (*c1, 1)
    ch.inputs["Color2"].default_value = (*c2, 1)
    L.new(mp.outputs[0], ch.inputs["Vector"])
    L.new(ch.outputs["Color"], b.inputs["Base Color"])
    return m


def mat_image(name, path, emit=0.0, rough=0.6, overlay=None, axis="x"):
    """UV-mapped picture (print or screen). overlay: RGBA png revealed by a keyable 'reveal' value (0..1, left->right; axis="y": top->bottom)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.2
    uv = N.new("ShaderNodeTexCoord")
    t = N.new("ShaderNodeTexImage"); t.name = "imgA"
    t.image = img(path)
    t.extension = "CLIP"
    L.new(uv.outputs["UV"], t.inputs["Vector"])
    col = t.outputs["Color"]
    if overlay:
        o = N.new("ShaderNodeTexImage"); o.name = "overlay"
        o.image = img(overlay)
        L.new(uv.outputs["UV"], o.inputs["Vector"])
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(uv.outputs["UV"], sep.inputs[0])
        rv = N.new("ShaderNodeValue"); rv.name = "reveal"; rv.outputs[0].default_value = 0.0
        lt = N.new("ShaderNodeMath"); lt.operation = "LESS_THAN"
        if axis == "y":
            inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
            L.new(sep.outputs[1], inv.inputs[1]); L.new(inv.outputs[0], lt.inputs[0])
        else:
            L.new(sep.outputs[0], lt.inputs[0])
        L.new(rv.outputs[0], lt.inputs[1])
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"
        L.new(o.outputs["Alpha"], mul.inputs[0]); L.new(lt.outputs[0], mul.inputs[1])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        L.new(mul.outputs[0], mix.inputs["Factor"])
        L.new(col, mix.inputs["A"]); L.new(o.outputs["Color"], mix.inputs["B"])
        col = mix.outputs["Result"]
    L.new(col, b.inputs["Base Color"])
    if emit:
        L.new(col, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    return m


def mat_screen(name, path_a, path_b=None, emit=1.0):
    """Phone/laptop screen: two images, keyable 'switch' (0=A,1=B) and 'map' mapping node (scroll / zoom)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    for n in list(N):
        if n.type == "BSDF_PRINCIPLED":
            N.remove(n)
    out = N["Material Output"]
    uv = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.name = "map"
    L.new(uv.outputs["UV"], mp.inputs[0])
    a = N.new("ShaderNodeTexImage"); a.name = "imgA"; a.image = img(path_a); a.extension = "EXTEND"
    b = N.new("ShaderNodeTexImage"); b.name = "imgB"; b.image = img(path_b or path_a); b.extension = "EXTEND"
    L.new(mp.outputs[0], a.inputs["Vector"]); L.new(mp.outputs[0], b.inputs["Vector"])
    sw = N.new("ShaderNodeValue"); sw.name = "switch"; sw.outputs[0].default_value = 0.0
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
    L.new(sw.outputs[0], mix.inputs["Factor"])
    L.new(a.outputs["Color"], mix.inputs["A"]); L.new(b.outputs["Color"], mix.inputs["B"])
    br = N.new("ShaderNodeValue"); br.name = "bright"; br.outputs[0].default_value = emit
    em = N.new("ShaderNodeEmission")
    L.new(mix.outputs["Result"], em.inputs["Color"]); L.new(br.outputs[0], em.inputs["Strength"])
    L.new(em.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- geometry
def box(name, center, size, mat, bevel=0.0, rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 3
    return o


def cyl(name, center, r, h, mat, verts=40, rot=(0, 0, 0), scale=(1, 1, 1), bevel=0.0, smooth=True):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    if bevel:
        mod = o.modifiers.new("bevel", "BEVEL"); mod.width = bevel; mod.segments = 3
    if smooth:
        bpy.ops.object.shade_smooth()
    return o


def sphere(name, center, r, mat, scale=(1, 1, 1)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=center, segments=24, ring_count=12)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def plane(name, center, w, h, mat, rot=(math.pi / 2, 0, 0)):
    """Vertical picture plane facing -Y by default (UV 0..1 upright)."""
    bpy.ops.mesh.primitive_plane_add(size=1, location=center, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = (w, h, 1)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    return o


def area(name, loc, size, energy, color=(0.90, 0.94, 1.0), rot=(0, 0, 0)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size, ld.size_y = size
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); o.location = loc; o.rotation_euler = rot
    scene.collection.objects.link(o)
    return o


# ---------------------------------------------------------------- shared materials
M = {}


def materials():
    M["wall"] = mat_wall("wall_tiles")
    M["floor"] = mat_checker("floor_checker", (0.70, 0.72, 0.76), (0.42, 0.47, 0.57), cell=0.38)
    M["ceil"] = mat_basic("ceiling", (0.30, 0.30, 0.32), 0.9)
    M["trim"] = mat_basic("trim_bluegrey", (0.34, 0.43, 0.56), 0.5)
    M["ceramic"] = mat_basic("ceramic", (0.80, 0.81, 0.83), 0.2, 0.5)
    M["chrome"] = mat_basic("chrome", (0.75, 0.75, 0.78), 0.2, 0.5, metal=1.0)
    M["door"] = mat_tex("door_wood", os.path.join(PH, "fine_grained_wood.jpg"), scale=1.2, rough=0.5, tint=(0.95, 0.85, 0.75))
    M["counterwood"] = mat_tex("counter_wood", os.path.join(PH, "fine_grained_wood.jpg"), scale=1.0, rough=0.5, tint=(0.8, 0.7, 0.6))
    M["planks"] = mat_tex("corridor_planks", os.path.join(PH, "wood_floor_deck.jpg"), scale=0.45, rough=0.6)
    M["laminate"] = mat_tex("salon_floor", os.path.join(PH, "laminate_floor_02.jpg"), scale=0.35, rough=0.5, tint=(0.85, 0.82, 0.80))
    M["concrete"] = mat_tex("sidewalk", os.path.join(PH, "concrete_floor_02.jpg"), scale=0.35, rough=0.8, tint=(0.75, 0.77, 0.80))
    M["asphalt"] = mat_tex("asphalt", os.path.join(PH, "asphalt_02.jpg"), scale=0.18, rough=0.85, tint=(0.6, 0.62, 0.66))
    M["brick"] = mat_tex("brick", os.path.join(PH, "brick_wall_001.jpg"), scale=0.45, rough=0.8, tint=(0.85, 0.8, 0.8))
    M["plaster"] = mat_basic("plaster", (0.62, 0.66, 0.72), 0.8)
    M["plaster2"] = mat_basic("plaster_warm", (0.70, 0.62, 0.52), 0.8)
    M["plaster3"] = mat_basic("plaster_green", (0.55, 0.64, 0.58), 0.8)
    M["alu"] = mat_basic("alu_frame", (0.12, 0.13, 0.15), 0.4, metal=0.6)
    M["glass"] = mat_basic("glass", (0.70, 0.80, 0.88), 0.05, 0.6, alpha=0.12)
    M["darkglass"] = mat_basic("darkglass", (0.12, 0.15, 0.20), 0.1, 0.6)
    M["phone"] = mat_basic("phone_body", (0.03, 0.03, 0.035), 0.3, 0.5)
    M["black"] = mat_basic("black_leather", (0.05, 0.05, 0.06), 0.5)
    M["pot"] = mat_basic("pot", (0.55, 0.28, 0.17), 0.6)
    M["leaf"] = mat_basic("leaf", (0.12, 0.33, 0.13), 0.6)
    M["frame"] = mat_basic("window_frame", (0.80, 0.80, 0.80), 0.5)
    M["winglass"] = mat_basic("window_glass", (0.70, 0.80, 0.90), 0.1, emit=((0.75, 0.84, 0.95), 1.4))
    M["mirror"] = mat_basic("mirror", (0.62, 0.70, 0.80), 0.08, 0.8, metal=1.0)
    M["paper"] = mat_basic("paper", (0.88, 0.88, 0.88), 0.85)
    M["bin"] = mat_basic("bin_green", (0.16, 0.30, 0.22), 0.6)
    M["tape"] = mat_basic("tape", (0.85, 0.85, 0.80), 0.4, alpha=0.6)
    M["poster"] = mat_image("poster", os.path.join(UI, "poster.png"), overlay=os.path.join(UI, "poster_moustache.png"), rough=0.7)
    M["flyer"] = mat_image("flyer", os.path.join(UI, "flyer.png"), rough=0.7)
    M["flyer_w"] = mat_image("flyer_written", os.path.join(UI, "flyer.png"), overlay=os.path.join(UI, "flyer_scribble.png"), rough=0.7)
    M["sign"] = mat_image("sign", os.path.join(UI, "sign.png"), emit=0.3)
    M["laptop_screen"] = mat_screen("laptop_screen", os.path.join(UI, "desktop_site.png"), emit=1.0)
    M["phone_screen"] = mat_screen("phone_screen", os.path.join(UI, "call.png"), emit=1.2)
    M["lamp"] = mat_basic("lamp", (0.95, 0.95, 0.95), 0.5, emit=((1.0, 0.98, 0.95), 4.0))
    M["tumble"] = mat_basic("tumbleweed", (0.45, 0.33, 0.20), 0.9)
    M["bottle1"] = mat_basic("bottle1", (0.10, 0.35, 0.60), 0.3)
    M["bottle2"] = mat_basic("bottle2", (0.75, 0.30, 0.35), 0.3)
    M["bottle3"] = mat_basic("bottle3", (0.85, 0.80, 0.70), 0.3)
    M["marker"] = mat_basic("marker", (0.10, 0.25, 0.75), 0.4)
    return M


# ---------------------------------------------------------------- bathroom (origin)
RX0, RX1, RY0, RY1, RH = -1.1, 1.1, 0.0, 2.6, 2.6
WT = 0.12
DX, DW, DH = 0.35, 0.86, 2.05
TX, TY = -0.40, 2.22  # toilet


def bathroom():
    box("floor", (0, 1.3, -0.05), (2.2, 2.6, 0.1), M["floor"])
    box("ceiling", (0, 1.3, RH + 0.05), (2.2, 2.6, 0.1), M["ceil"])
    box("wall_back", (0, RY1 + WT / 2, RH / 2), (2.2 + 2 * WT, WT, RH), M["wall"])
    box("wall_left", (RX0 - WT / 2, 1.3, RH / 2), (WT, 2.6, RH), M["wall"])
    box("wall_right", (RX1 + WT / 2, 1.3, RH / 2), (WT, 2.6, RH), M["wall"])
    dl, dr = DX - DW / 2, DX + DW / 2
    box("wall_front_l", ((RX0 - WT + dl) / 2, -WT / 2, RH / 2), (dl - RX0 + WT, WT, RH), M["wall"])
    box("wall_front_r", ((dr + RX1 + WT) / 2, -WT / 2, RH / 2), (RX1 + WT - dr, WT, RH), M["wall"])
    box("wall_front_top", (DX, -WT / 2, (DH + RH) / 2), (DW, WT, RH - DH), M["wall"])
    TR = 0.05
    box("jamb_l", (dl - TR / 2 + 0.005, -WT / 2, DH / 2), (TR, WT + 0.03, DH), M["trim"])
    box("jamb_r", (dr + TR / 2 - 0.005, -WT / 2, DH / 2), (TR, WT + 0.03, DH), M["trim"])
    box("jamb_t", (DX, -WT / 2, DH + TR / 2 - 0.005), (DW + 2 * TR, WT + 0.03, TR), M["trim"])
    corr = mat_wall("corridor_wall", tile_top=-1, paint=(0.50, 0.58, 0.70), tiles=False)
    box("corr_floor", (DX, -1.6, -0.05), (3.0, 3.0, 0.1), M["planks"])
    box("corr_back", (DX, -3.1, 1.3), (3.0, 0.1, 2.6), corr)
    box("corr_l", (DX - 1.5, -1.6, 1.3), (0.1, 3.0, 2.6), corr)
    box("corr_r", (DX + 1.5, -1.6, 1.3), (0.1, 3.0, 2.6), corr)
    box("corr_ceil", (DX, -1.6, 2.65), (3.0, 3.0, 0.1), M["ceil"])
    # toilet
    cyl("toilet_pedestal", (TX, TY + 0.05, 0.19), 0.15, 0.38, M["ceramic"], scale=(1, 1.25, 1), bevel=0.02)
    cyl("toilet_bowl", (TX, TY - 0.02, 0.33), 0.20, 0.10, M["ceramic"], scale=(1, 1.3, 1), bevel=0.03)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.17, minor_radius=0.025, location=(TX, TY - 0.03, 0.405))
    seat = bpy.context.active_object; seat.name = "toilet_seat"; seat.scale = (1, 1.3, 0.6)
    seat.data.materials.append(M["ceramic"]); bpy.ops.object.shade_smooth()
    box("toilet_tank", (TX, RY1 - 0.10, 0.62), (0.44, 0.18, 0.40), M["ceramic"], bevel=0.025)
    box("toilet_tank_lid", (TX, RY1 - 0.10, 0.835), (0.47, 0.20, 0.03), M["ceramic"], bevel=0.01)
    cyl("flush_btn", (TX, RY1 - 0.10, 0.855), 0.025, 0.012, M["chrome"])
    box("toilet_lid", (TX, RY1 - 0.21, 0.66), (0.36, 0.025, 0.42), M["ceramic"], bevel=0.01)
    cyl("paper_roll", (RX0 + 0.08, 1.85, 0.72), 0.055, 0.10, M["paper"], rot=(0, math.pi / 2, 0))
    # sink + arched mirror
    SX_, SY_ = RX1 - 0.22, 1.75
    cyl("sink_pedestal", (SX_ + 0.05, SY_, 0.38), 0.07, 0.76, M["ceramic"], scale=(1, 1.2, 1))
    cyl("sink_basin", (SX_, SY_, 0.80), 0.22, 0.12, M["ceramic"], scale=(0.85, 1.15, 1), bevel=0.03)
    cyl("tap", (RX1 - 0.06, SY_, 0.92), 0.012, 0.12, M["chrome"])
    box("mirror_frame", (RX1 - 0.01, SY_, 1.42), (0.02, 0.48, 0.55), M["pot"])
    box("mirror", (RX1 - 0.022, SY_, 1.42), (0.01, 0.42, 0.49), M["mirror"])
    cyl("mirror_arch_f", (RX1 - 0.01, SY_, 1.695), 0.24, 0.02, M["pot"], rot=(0, math.pi / 2, 0))
    cyl("mirror_arch", (RX1 - 0.022, SY_, 1.695), 0.21, 0.01, M["mirror"], rot=(0, math.pi / 2, 0))
    # window + plant
    WX, WZ = 0.45, 1.80
    box("window_frame", (WX, RY1 - 0.01, WZ), (0.50, 0.04, 0.46), M["frame"])
    box("window_glass", (WX, RY1 - 0.032, WZ), (0.42, 0.01, 0.38), M["winglass"])
    box("window_bar", (WX, RY1 - 0.04, WZ), (0.02, 0.012, 0.38), M["frame"])
    box("window_sill", (WX, RY1 - 0.08, WZ - 0.245), (0.56, 0.16, 0.03), M["frame"])
    cyl("pot", (WX + 0.12, RY1 - 0.09, WZ - 0.17), 0.055, 0.12, M["pot"])
    for i, (dx, dy, dz, s) in enumerate([(0, 0, 0.09, 0.07), (0.04, -0.02, 0.14, 0.05), (-0.035, 0.01, 0.13, 0.055), (0.0, -0.03, 0.19, 0.045)]):
        sphere(f"leaf{i}", (WX + 0.12 + dx, RY1 - 0.09 + dy, WZ - 0.17 + dz), s, M["leaf"], scale=(1, 1, 1.3))
    # lights: soft, low contrast
    area("bath_light", (0, 1.3, RH - 0.02), (1.9, 2.3), 75)
    area("bath_fill", (0.0, 0.2, 1.6), (1.8, 1.2), 22, rot=(math.radians(-90), 0, 0))
    area("corr_light", (DX, -1.6, 2.58), (2.6, 2.6), 110)


# ---------------------------------------------------------------- salon + street (offset)
SX = 30.0  # salon origin x. Facade plane y=0 (street y<0, salon interior y>0)
FW = 0.2   # facade thickness
DOOR_X0, DOOR_X1, DOOR_H = 0.55, 1.55, 2.25


def salon_street():
    X = SX
    # --- facade (brick lower band, plaster)
    def fbox(n, x0, x1, z0, z1, mat):
        box(n, (X + (x0 + x1) / 2, FW / 2, (z0 + z1) / 2), (x1 - x0, FW, z1 - z0), mat)
    fbox("fac_left", -4.0, -3.0, 0, 3.8, M["plaster"])
    fbox("fac_sill", -3.0, 0.25, 0, 0.6, M["brick"])
    fbox("fac_mid", 0.25, DOOR_X0, 0, 3.8, M["plaster"])
    fbox("fac_right", DOOR_X1, 4.0, 0, 3.8, M["plaster"])
    fbox("fac_top", -3.0, DOOR_X1, 2.45, 3.8, M["plaster"])
    fbox("fac_door_top", DOOR_X0, DOOR_X1, DOOR_H, 2.45, M["plaster"])
    # shop window
    box("shopwin_glass", (X - 1.375, 0.1, 1.525), (3.25, 0.02, 1.85), M["glass"])
    for x in (-3.0, 0.25):
        box("shopwin_post", (X + x, 0.1, 1.525), (0.06, 0.08, 1.85), M["alu"])
    box("shopwin_rail_b", (X - 1.375, 0.1, 0.6), (3.3, 0.08, 0.06), M["alu"])
    box("shopwin_rail_t", (X - 1.375, 0.1, 2.45), (3.3, 0.08, 0.06), M["alu"])
    # sign
    plane("sign", (X - 1.0, -0.02, 2.95), 3.6, 0.65, M["sign"])
    # glass door (closed) with poster on the inside, facing out
    box("door_frame_l", (X + DOOR_X0 + 0.03, 0.1, DOOR_H / 2), (0.06, 0.1, DOOR_H), M["alu"])
    box("door_frame_r", (X + DOOR_X1 - 0.03, 0.1, DOOR_H / 2), (0.06, 0.1, DOOR_H), M["alu"])
    box("door_frame_t", (X + (DOOR_X0 + DOOR_X1) / 2, 0.1, DOOR_H - 0.04), (DOOR_X1 - DOOR_X0, 0.1, 0.08), M["alu"])
    box("door_frame_b", (X + (DOOR_X0 + DOOR_X1) / 2, 0.1, 0.06), (DOOR_X1 - DOOR_X0, 0.1, 0.12), M["alu"])
    box("door_glass", (X + (DOOR_X0 + DOOR_X1) / 2, 0.1, DOOR_H / 2), (DOOR_X1 - DOOR_X0 - 0.1, 0.015, DOOR_H - 0.15), M["glass"])
    box("door_handle", (X + DOOR_X1 - 0.12, 0.0, 1.05), (0.03, 0.04, 0.45), M["chrome"])
    pcx = X + (DOOR_X0 + DOOR_X1) / 2
    plane("poster", (pcx, 0.085, 1.42), 0.42, 0.594, M["poster"])
    for dx in (-0.17, 0.17):
        box("tape", (pcx + dx, 0.083, 1.42 + 0.29), (0.07, 0.002, 0.025), M["tape"])
    # sidewalk, curb, road, buildings across + neighbours
    box("sidewalk", (X, -1.75, -0.05), (30, 3.5, 0.1), M["concrete"])
    box("curb", (X, -3.55, -0.02), (30, 0.15, 0.16), M["concrete"])
    box("road", (X, -8.0, -0.12), (30, 9.0, 0.1), M["asphalt"])
    for i in range(-7, 8):
        box(f"lane{i}", (X + i * 2.0, -8.0, -0.065), (1.0, 0.12, 0.005), mat_basic(f"lane_{i}", (0.8, 0.8, 0.75), 0.7) if i == -7 else bpy.data.materials["lane_-7"])
    box("nb_left", (X - 8.0, 0.6, 2.5), (8.0, 1.2, 5.0), M["plaster2"])
    box("nb_right", (X + 8.0, 0.6, 2.5), (8.0, 1.2, 5.0), M["plaster3"])
    box("upper_floor", (X, 0.6, 5.0), (8.0, 1.2, 2.4), M["plaster"])
    for i in range(-5, 6):
        if i == 0:
            continue
        box(f"win_frame{i}", (X + i * 1.45, -0.01, 4.9), (0.9, 0.02, 1.2), M["frame"])
        box(f"win_up{i}", (X + i * 1.45, -0.03, 4.9), (0.8, 0.04, 1.1), M["darkglass"])
    for side, mat in ((-1, M["plaster2"]), (1, M["plaster3"])):
        for k in range(3):
            cx = X + side * (5.5 + k * 2.2)
            box(f"nbwin{side}{k}", (cx, -0.01, 1.6), (1.2, 0.04, 1.4), M["darkglass"])
            box(f"nbwin2{side}{k}", (cx, -0.01, 3.7), (1.2, 0.04, 1.2), M["darkglass"])
    box("across", (X, -13.5, 3.0), (30, 1.0, 6.0), M["plaster2"])
    for k in range(-6, 7):
        box(f"acwin{k}", (X + k * 2.2, -12.99, 1.8), (1.1, 0.04, 1.3), M["darkglass"])
        box(f"acwin2{k}", (X + k * 2.2, -12.99, 4.2), (1.1, 0.04, 1.3), M["darkglass"])
    # lamp post
    cyl("lamp_post", (X + 3.2, -3.2, 2.0), 0.05, 4.0, M["alu"])
    box("lamp_head", (X + 3.2, -2.9, 4.0), (0.25, 0.7, 0.1), M["alu"])
    # street bin with flyers (shot 4)
    cyl("bin", (X - 2.2, -0.75, 0.45), 0.26, 0.9, M["bin"], bevel=0.01)
    cyl("bin_rim", (X - 2.2, -0.75, 0.9), 0.28, 0.04, M["alu"])
    import random
    rnd = random.Random(4)
    for i in range(28):
        r = rnd.uniform(0, 0.24); a = rnd.uniform(0, 6.28)
        f = plane(f"binflyer{i}", (X - 2.2 + r * math.cos(a), -0.75 + r * math.sin(a), 0.92 + rnd.uniform(0, 0.16)),
                  0.148, 0.21, M["flyer"], rot=(rnd.uniform(-0.6, 0.6), rnd.uniform(-0.6, 0.6), rnd.uniform(0, 6.28)))
    for i in range(16):
        f = plane(f"groundflyer{i}", (X - 2.2 + rnd.uniform(-1.0, 1.2), -0.75 + rnd.uniform(-0.9, 0.5), 0.003 + i * 0.0004),
                  0.148, 0.21, M["flyer"], rot=(0, 0, rnd.uniform(0, 6.28)))
    # --- interior
    IY = 6.0
    box("in_floor", (X, IY / 2, -0.05), (8.0, IY, 0.1), M["laminate"])
    box("in_ceil", (X, IY / 2, 3.0), (8.0, IY, 0.1), M["ceil"])
    inwall = mat_wall("salon_wall", tile_top=1.1, paint=(0.66, 0.68, 0.72), stripe=(0.08, 0.22, 0.48))
    box("in_back", (X, IY + 0.05, 1.5), (8.0, 0.1, 3.0), inwall)
    box("in_left", (X - 4.0, IY / 2, 1.5), (0.1, IY, 3.0), inwall)
    box("in_right", (X + 4.0, IY / 2, 1.5), (0.1, IY, 3.0), inwall)
    for i, (lx, ly) in enumerate(((-2, 1.8), (1, 1.8), (-2, 4.2), (1, 4.2))):
        cyl(f"ceil_lamp{i}", (X + lx, ly, 2.94), 0.22, 0.04, M["lamp"])
    area("salon_light", (X - 0.5, 3.0, 2.9), (6.0, 4.5), 260)
    area("salon_fill", (X - 0.5, 0.6, 1.6), (6.0, 1.4), 40, rot=(math.radians(-90), 0, 0))
    # styling station on the back wall: mirror + shelf + chair
    for k, cx in enumerate((-2.2, 0.6)):
        box(f"st_mirror_frame{k}", (X + cx, IY - 0.03, 1.65), (1.0, 0.04, 1.25), M["black"])
        box(f"st_mirror{k}", (X + cx, IY - 0.06, 1.65), (0.9, 0.02, 1.15), M["mirror"])
        box(f"st_shelf{k}", (X + cx, IY - 0.20, 0.85), (1.1, 0.35, 0.05), M["counterwood"])
        box(f"st_cab{k}", (X + cx, IY - 0.20, 0.42), (1.1, 0.35, 0.82), M["counterwood"])
        for j, bm in enumerate((M["bottle1"], M["bottle2"], M["bottle3"], M["bottle1"])):
            cyl(f"bottle{k}{j}", (X + cx - 0.35 + j * 0.22, IY - 0.22, 0.97), 0.035, 0.18 + 0.03 * (j % 2), bm)
        chair(f"chair{k}", X + cx, IY - 1.25)
    # reception counter (left, near the window) with laptop and flyers
    CX, CY = X - 2.6, 2.3
    box("counter", (CX, CY, 0.52), (1.6, 0.6, 1.04), M["counterwood"], bevel=0.01)
    box("counter_top", (CX, CY - 0.02, 1.06), (1.7, 0.7, 0.04), M["black"], bevel=0.005)
    laptop("laptop", CX + 0.25, CY + 0.05, 1.08)
    for i in range(14):
        box(f"flyerstack{i}", (CX - 0.45, CY - 0.10, 1.081 + i * 0.0012), (0.148, 0.21, 0.0011), M["paper"],
            rot=(0, 0, 0.04 * ((i * 37) % 5 - 2)))
    plane("flyer_top", (CX - 0.45, CY - 0.10, 1.081 + 14 * 0.0012 + 0.0006), 0.148, 0.21, M["flyer"], rot=(0, 0, 0))
    # waiting bench + plant
    box("bench", (X + 3.2, 2.2, 0.45), (0.5, 1.6, 0.08), M["counterwood"])
    for dy in (-0.7, 0.7):
        box("bench_leg", (X + 3.2, 2.2 + dy, 0.21), (0.45, 0.06, 0.42), M["alu"])
    cyl("big_pot", (X + 3.4, 4.6, 0.25), 0.22, 0.5, M["pot"])
    for i in range(6):
        a = i * 1.05
        sphere(f"bigleaf{i}", (X + 3.4 + 0.18 * math.cos(a), 4.6 + 0.18 * math.sin(a), 0.75 + 0.12 * (i % 3)), 0.18, M["leaf"], scale=(1, 1, 1.6))
    # outside daylight
    sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 1.6; sun.color = (0.95, 0.96, 1.0); sun.angle = 0.3
    so = bpy.data.objects.new("sun", sun); so.rotation_euler = (math.radians(50), math.radians(-25), math.radians(20))
    scene.collection.objects.link(so)
    area("street_fill", (X, -5.0, 3.5), (12.0, 4.0), 900, rot=(math.radians(-60), 0, 0))


def chair(name, x, y):
    box(name + "_seat", (x, y, 0.55), (0.55, 0.5, 0.12), M["black"], bevel=0.04)
    box(name + "_back", (x, y + 0.27, 0.92), (0.52, 0.10, 0.62), M["black"], bevel=0.04)
    for dx in (-0.3, 0.3):
        box(name + "_arm", (x + dx, y, 0.72), (0.07, 0.45, 0.06), M["black"], bevel=0.02)
    cyl(name + "_pole", (x, y, 0.27), 0.05, 0.5, M["chrome"])
    cyl(name + "_base", (x, y, 0.02), 0.28, 0.04, M["chrome"])
    box(name + "_foot", (x, y - 0.4, 0.15), (0.4, 0.12, 0.03), M["chrome"])


def laptop(name, x, y, z):
    # base
    box(name + "_base", (x, y, z + 0.009), (0.34, 0.24, 0.018), M["alu"], bevel=0.003)
    kb = mat_basic(name + "_kb", (0.05, 0.05, 0.06), 0.6)
    box(name + "_kb", (x, y - 0.02, z + 0.0185), (0.30, 0.12, 0.001), kb)
    # lid hinged at the back edge, tilted back ~105 deg; screen faces -Y (towards the user standing at y-)
    bpy.ops.object.empty_add(location=(x, y + 0.12, z + 0.018))
    hinge = bpy.context.active_object; hinge.name = name + "_hinge"
    lid = box(name + "_lid", (x, y + 0.12 + 0.005, z + 0.018 + 0.11), (0.34, 0.01, 0.22), M["alu"], bevel=0.003)
    scr = plane(name + "_screen", (x, y + 0.12 - 0.0005, z + 0.018 + 0.112), 0.31, 0.195, M["laptop_screen"])
    for o in (lid, scr):
        o.parent = hinge
        o.matrix_parent_inverse = hinge.matrix_world.inverted()
    hinge.rotation_euler = (math.radians(-12), 0, 0)
    return hinge


def world():
    w = bpy.data.worlds.new("world"); scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (0.62, 0.70, 0.84, 1)
    bg.inputs[1].default_value = 0.85


def build_all():
    materials()
    world()
    bathroom()
    salon_street()
