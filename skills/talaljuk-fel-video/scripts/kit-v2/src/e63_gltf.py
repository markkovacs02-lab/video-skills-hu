"""Mercedes-AMG E 63 S (W213) from Sketchfab (CC-BY-4.0, "Mercedes-AMG E 63 S (W213)" by Mona x Supercars,
https://sketchfab.com/3d-models/mercedes-amg-e-63-s-w213-f61d8efb0b9b4c499fc66fcf35a4d09c; assets/e63_sketchfab/license.txt).

load_e63(name, loc=(0,0), rotz=0, paint="white", front="-Y") -> root empty at ground centre, real size (length 4.99 m),
front of the car towards local -Y (same convention as the rest of the project). Body paint repainted white metallic.
"""
import os
import math
import bpy
from mathutils import Vector, Matrix

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
GLTF = os.path.join(ROOT, "assets", "e63_sketchfab", "scene.gltf")
PAINT_MATS = os.environ.get("E63_PAINT_MATS", "New_Material")  # kit: New_Material = body paint (33k tris).split(",")     # body-paint material names in the glTF
FRONT_SIGN = float(os.environ.get("E63_FRONT", "-1"))   # the glTF faces +Y; flip so the front is -Y                   # flip if the car faces the wrong way
LENGTH = 4.99


def white_paint():
    m = bpy.data.materials.get("e63_white_paint")
    if m:
        return m
    m = bpy.data.materials.new("e63_white_paint"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.82, 0.83, 0.85, 1)
    b.inputs["Metallic"].default_value = 0.35; b.inputs["Roughness"].default_value = 0.16
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.03
    return m


def load_e63(name="e63", loc=(0, 0), rotz=0.0, repaint=False, headlights=True, glass=True):   # original graphite paint kept (Gazda OK)
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=GLTF)
    new = [o for o in bpy.data.objects if o not in before]
    bpy.context.view_layer.update()
    meshes = [o for o in new if o.type == "MESH"]
    # world bbox of the meshes
    pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    size = mx - mn
    # long horizontal axis and the vertical axis
    axes = sorted(range(3), key=lambda i: -size[i])
    long_ax = axes[0]
    up_ax = 2 if long_ax != 2 else axes[1]
    sc = LENGTH / size[long_ax]
    ctr = (mn + mx) / 2
    root = bpy.data.objects.new(name, None); bpy.context.scene.collection.objects.link(root)
    pivot = bpy.data.objects.new(name + "_pivot", None); bpy.context.scene.collection.objects.link(pivot)
    tops = [o for o in new if o.parent is None]
    for o in tops:
        Mw = o.matrix_world.copy(); o.parent = pivot; o.matrix_world = Mw
    # pivot: centre the model, scale, rotate the long axis onto Y, put the wheels on the ground
    R = Matrix.Identity(3)
    if long_ax == 0:
        R = Matrix.Rotation(math.pi / 2, 3, "Z")
    if up_ax != 2:
        R = Matrix.Rotation(-math.pi / 2, 3, "X") @ R if up_ax == 1 else R
    Mp = Matrix.Translation(Vector((0, 0, 0))) @ (R.to_4x4() * 1.0)
    Mp = Mp @ Matrix.Diagonal((sc, sc, sc, 1)) @ Matrix.Translation(-ctr)
    if FRONT_SIGN < 0:
        Mp = Matrix.Rotation(math.pi, 4, "Z") @ Mp
    pivot.matrix_world = Mp
    bpy.context.view_layer.update()
    zmin = min((o.matrix_world @ Vector(c)).z for o in meshes for c in o.bound_box)
    pivot.matrix_world = Matrix.Translation((0, 0, -zmin)) @ pivot.matrix_world
    pivot.parent = root
    root.location = (loc[0], loc[1], 0); root.rotation_euler = (0, 0, rotz)
    if repaint:
        wp = white_paint()
        for o in meshes:
            for sl in o.material_slots:
                if sl.material and sl.material.name.split(".")[0] in PAINT_MATS:
                    sl.material = wp
    mats_all = {sl.material for o in meshes for sl in o.material_slots if sl.material}
    if headlights:
        # light units glow: their own base-colour texture drives the emission (white DRL/headlights, red tails)
        for m in mats_all:
            if m.name.lower().startswith("mesheslights") and m.use_nodes:
                N, L = m.node_tree.nodes, m.node_tree.links
                b = N.get("Principled BSDF")
                if not b:
                    continue
                if b.inputs["Base Color"].is_linked:
                    L.new(b.inputs["Base Color"].links[0].from_socket, b.inputs["Emission Color"])
                else:
                    b.inputs["Emission Color"].default_value = b.inputs["Base Color"].default_value
                b.inputs["Emission Strength"].default_value = float(os.environ.get("E63_LIGHT", 12.0))
    if glass:
        # proper windscreen/side glass: dark tint, sharp reflections, partly see-through (works in Eevee + Cycles)
        for m in mats_all:
            if m.name.split(".")[0] in ("Glass", "glass_18") and m.use_nodes:
                N, L = m.node_tree.nodes, m.node_tree.links
                b = N.get("Principled BSDF")
                for sock in ("Base Color", "Alpha"):
                    for lk in list(b.inputs[sock].links):
                        L.remove(lk)
                b.inputs["Base Color"].default_value = (0.020, 0.026, 0.032, 1)
                b.inputs["Roughness"].default_value = 0.02; b.inputs["Metallic"].default_value = 0.0
                b.inputs["Specular IOR Level"].default_value = 1.0; b.inputs["IOR"].default_value = 1.52
                b.inputs["Alpha"].default_value = float(os.environ.get("E63_GLASS_ALPHA", 0.72))
                m.surface_render_method = "BLENDED"
    for o in meshes:
        o.hide_render = False
    root["meshes"] = [o.name for o in meshes][:400]
    print("E63 loaded", len(meshes), "meshes, scale", round(sc, 4), "long axis", long_ax, "up", up_ax)
    return root
