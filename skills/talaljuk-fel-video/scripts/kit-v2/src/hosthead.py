"""Gazda likeness for the son (2feet ep01): clean texture-masked beard + skin-fade hair shells, slim wayfarer sunglasses.

The beard / hair are thin shells copied from the (shape-key evaluated) body mesh, pushed out along the normals, rigged with the
body's armature modifier (so they follow jaw + head). Their coverage is a per-pixel ALPHA TEXTURE baked here in the body's UV
space by rasterising the head triangles and evaluating the coverage function on the interpolated REST-POSE 3D position:
crisp, clean lines (cheek line, hairline, neckline), no mesh-resolution raggedness.
"""
import os
import bpy
import bmesh
import numpy as np
from mathutils import Vector

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
TEX2 = os.path.join(ROOT, "assets", "tex2")


def ss(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def lerp_clamp(x, x0, x1, y0, y1):
    t = np.clip((x - x0) / (x1 - x0), 0.0, 1.0)
    return y0 + (y1 - y0) * t


def body_of(rig):
    return [o for o in rig.children if o.name.endswith(".body")][0]


def eval_mesh(body):
    saved = [(m, m.show_viewport) for m in body.modifiers if m.type == "ARMATURE"]
    for m, _ in saved:
        m.show_viewport = False
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    for m, v in saved:
        m.show_viewport = v
    bpy.context.view_layer.update()
    return me


def bake(me, mw, fn, zmin, size, path):
    """Rasterise triangles (any vertex above zmin) in UV space; alpha = fn(world rest positions (N,3))."""
    me.calc_loop_triangles()
    uvl = me.uv_layers.active.data
    co = np.array([tuple(mw @ v.co) for v in me.vertices])
    img = np.zeros((size, size), np.float32)
    for t in me.loop_triangles:
        vs = t.vertices
        if max(co[i][2] for i in vs) < zmin:
            continue
        uv = np.array([tuple(uvl[l].uv) for l in t.loops]) * (size - 1)
        P3 = co[list(vs)]
        x0, y0 = np.floor(uv.min(0)).astype(int)
        x1, y1 = np.ceil(uv.max(0)).astype(int)
        x0, y0 = max(x0 - 1, 0), max(y0 - 1, 0)
        x1, y1 = min(x1 + 1, size - 1), min(y1 + 1, size - 1)
        xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
        px = np.stack([xs.ravel() + 0.5, ys.ravel() + 0.5], 1)
        a, b, c = uv
        v0, v1 = b - a, c - a
        den = v0[0] * v1[1] - v1[0] * v0[1]
        if abs(den) < 1e-9:
            continue
        d = px - a
        l1 = (d[:, 0] * v1[1] - v1[0] * d[:, 1]) / den
        l2 = (v0[0] * d[:, 1] - d[:, 0] * v0[1]) / den
        l0 = 1 - l1 - l2
        eps = 0.02
        inside = (l0 >= -eps) & (l1 >= -eps) & (l2 >= -eps)
        if not inside.any():
            continue
        W = np.stack([l0, l1, l2], 1)[inside]
        Pp = W @ P3
        al = fn(Pp)
        xi = (px[inside, 0] - 0.5).astype(int); yi = (px[inside, 1] - 0.5).astype(int)
        img[yi, xi] = np.maximum(img[yi, xi], al)
    # write (Blender image rows go bottom-up, same as UV v)
    im = bpy.data.images.new(os.path.basename(path), size, size, alpha=False, float_buffer=False)
    rgba = np.zeros((size, size, 4), np.float32)
    rgba[..., 0] = rgba[..., 1] = rgba[..., 2] = img; rgba[..., 3] = 1.0
    im.pixels.foreach_set(rgba.ravel())
    im.filepath_raw = path; im.file_format = "PNG"; im.save()
    im.colorspace_settings.name = "Non-Color"
    return im


def shell(rig, name, me_src, keep_face, push_fn, mat):
    body = body_of(rig)
    me = me_src.copy()
    ob = bpy.data.objects.new(name, me)
    for c in body.users_collection:
        c.objects.link(ob)
    ob.parent = body.parent
    ob.matrix_world = body.matrix_world.copy()
    for m in body.modifiers:
        if m.type == "ARMATURE":
            a = ob.modifiers.new("arm", "ARMATURE"); a.object = m.object; a.use_vertex_groups = True
    mw = ob.matrix_world
    bm = bmesh.new(); bm.from_mesh(me)
    kill = [f for f in bm.faces if not keep_face(mw @ f.calc_center_median())]
    bmesh.ops.delete(bm, geom=kill, context="FACES")
    bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context="VERTS")
    bm.normal_update()
    P = np.array([tuple(mw @ v.co) for v in bm.verts]) if bm.verts else np.zeros((0, 3))
    pu = push_fn(P) if len(P) else []
    for v, d in zip(bm.verts, pu):
        v.co += v.normal * float(d)
    bm.to_mesh(me); bm.free()
    me.materials.clear(); me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = True
    return ob


def hair_mat(name, col, mask_img, noise_scale=700.0, bump=0.5, gain=1.0, stubble=0.35, strands=None, mask_pow=1.0):
    """Very dark brown short hair: noisy colour, alpha = baked mask x (stubble noise near the edges)."""
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    b.inputs["Specular IOR Level"].default_value = 0.25
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = noise_scale; nz.inputs["Detail"].default_value = 6.0
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (col[0] * 0.45, col[1] * 0.45, col[2] * 0.45, 1)
    ramp.color_ramp.elements[1].color = (col[0] * 1.9, col[1] * 1.9, col[2] * 1.9, 1)
    fac = nz.outputs["Fac"]
    if strands:
        # hair-strand variation: distorted wave bands along the generated (rest) axis, mixed with the fine noise
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = strands[0]
        wv.inputs["Scale"].default_value = strands[1]; wv.inputs["Distortion"].default_value = 6.0
        wv.inputs["Detail"].default_value = 4.0; wv.inputs["Detail Scale"].default_value = 2.0
        mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.inputs["Factor"].default_value = 0.55
        L.new(nz.outputs["Fac"], mx.inputs["A"]); L.new(wv.outputs["Fac"], mx.inputs["B"])
        fac = mx.outputs["Result"]
    L.new(fac, ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump
    L.new(fac, bp.inputs["Height"]); L.new(bp.outputs["Normal"], b.inputs["Normal"])
    uv = N.new("ShaderNodeUVMap")
    t = N.new("ShaderNodeTexImage"); t.image = mask_img; t.interpolation = "Linear"
    L.new(uv.outputs["UV"], t.inputs["Vector"])
    msk = t.outputs["Color"]
    if mask_pow != 1.0:
        pw = N.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = mask_pow
        L.new(t.outputs["Color"], pw.inputs[0]); msk = pw.outputs[0]
    # stubble: alpha = clamp(mask*gain - stubble*(1-mask)*noise2)
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = noise_scale * 1.7; nz2.inputs["Detail"].default_value = 2.0
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(msk, inv.inputs[1])
    m1 = N.new("ShaderNodeMath"); m1.operation = "MULTIPLY"; L.new(inv.outputs[0], m1.inputs[0]); L.new(nz2.outputs["Fac"], m1.inputs[1])
    m2 = N.new("ShaderNodeMath"); m2.operation = "MULTIPLY"; m2.inputs[1].default_value = stubble; L.new(m1.outputs[0], m2.inputs[0])
    g = N.new("ShaderNodeMath"); g.operation = "MULTIPLY"; g.inputs[1].default_value = gain; L.new(msk, g.inputs[0])
    sub = N.new("ShaderNodeMath"); sub.operation = "SUBTRACT"; sub.use_clamp = True
    L.new(g.outputs[0], sub.inputs[0]); L.new(m2.outputs[0], sub.inputs[1])
    L.new(sub.outputs[0], b.inputs["Alpha"])
    m.surface_render_method = "DITHERED"
    return m


def landmarks(rig, co):
    mw = rig.matrix_world
    eL = mw @ rig.pose.bones["eye.L"].head; eR = mw @ rig.pose.bones["eye.R"].head
    ec = np.array(tuple((eL + eR) / 2))
    rel = co - ec
    cl = np.abs(rel[:, 0]) < 0.012
    nb = rel[cl & (rel[:, 2] > -0.065) & (rel[:, 2] < -0.015)]
    nose = nb[np.argmin(nb[:, 1])]
    lb = rel[cl & (rel[:, 2] > -0.115) & (rel[:, 2] < nose[2] - 0.025)]
    lips = lb[np.argmin(lb[:, 1])]
    top = rel[:, 2].max()
    return ec, nose, lips, top


def tint_lips(body, mask_img, col=(0.50, 0.24, 0.22), amt=0.55):
    """Insert a lip-colour mix (masked by the baked lip ellipse) in front of the skin Base Color."""
    for sl in body.material_slots:
        m = sl.material
        if not (m and m.use_nodes):
            continue
        trees = [m.node_tree] + [n.node_tree for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]
        for nt in trees:
            for n in nt.nodes:
                if n.type == "BSDF_PRINCIPLED" and n.inputs["Base Color"].is_linked:
                    lk = n.inputs["Base Color"].links[0]
                    src = lk.from_socket
                    N, L = nt.nodes, nt.links
                    uv = N.new("ShaderNodeUVMap")
                    t = N.new("ShaderNodeTexImage"); t.image = mask_img
                    L.new(uv.outputs["UV"], t.inputs["Vector"])
                    mt = N.new("ShaderNodeMath"); mt.operation = "MULTIPLY"; mt.inputs[1].default_value = amt
                    L.new(t.outputs["Color"], mt.inputs[0])
                    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
                    mx.inputs["B"].default_value = (*[c * 1.9 for c in col], 1)
                    L.new(mt.outputs[0], mx.inputs["Factor"]); L.new(src, mx.inputs["A"])
                    L.remove(lk); L.new(mx.outputs["Result"], n.inputs["Base Color"])
                    print("LIPS tinted in", m.name)
                    return


def upper_lip_top(me, mw, ec, nb, lips):
    """Highest centre-line point (between nose bottom and the lip protrusion + 1 cm) whose skin texel is lip-red."""
    try:
        im = None
        for m in me.materials:
            if m and m.use_nodes:
                for n in m.node_tree.nodes:
                    if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                        im = n.image
                for g in [n for n in m.node_tree.nodes if n.type == "GROUP" and n.node_tree]:
                    for n in g.node_tree.nodes:
                        if n.type == "TEX_IMAGE" and n.image and "diffuse" in n.image.name.lower():
                            im = n.image
        W_, H_ = im.size
        px = np.empty(W_ * H_ * 4, np.float32); im.pixels.foreach_get(px); px = px.reshape(H_, W_, 4)
        uvl = me.uv_layers.active.data
        rows = []
        for poly in me.polygons:
            for li, vi in zip(poly.loop_indices, poly.vertices):
                p = np.array(tuple(mw @ me.vertices[vi].co)) - ec
                if abs(p[0]) < 0.004 and lips[2] - 0.004 < p[2] < nb:
                    u, v = uvl[li].uv
                    c = px[min(H_ - 1, int(v * H_)), min(W_ - 1, int(u * W_))]
                    rows.append((p[2], c[0] - 0.5 * (c[1] + c[2])))
        rows.sort()
        r = np.array([x[1] for x in rows]); z = np.array([x[0] for x in rows])
        thr = (r.max() + np.median(r[z > lips[2] + 0.010]) if (z > lips[2] + 0.010).any() else r.max() * 0.6) / 2
        red = z[r > thr]
        top = red.max() if len(red) else lips[2] + 0.005
        print("LIPPROFILE", [(round(a, 4), round(b, 3)) for a, b in rows[::max(1, len(rows) // 12)]], "thr", round(float(thr), 3))
        return float(min(max(top, lips[2] + 0.002), lips[2] + 0.010))
    except Exception as ex:
        print("LIPTOP fallback", ex)
        return float(lips[2] + 0.005)


def build_host_head(rig, hair_obj_suffix=None, size=2048):
    bpy.context.view_layer.update()
    body = body_of(rig)
    me = eval_mesh(body)
    mw = body.matrix_world
    co = np.array([tuple(mw @ v.co) for v in me.vertices])
    ec, nose, lips, top = landmarks(rig, co)
    nb = nose[2] - 0.009          # nose bottom (moustache top), relative to eye centre
    mz = lips[2] - 0.004          # mouth line
    print("HOSTHEAD nose", round(nose[2], 3), "lips", round(lips[2], 3), "top", round(top, 3))
    # actual upper-lip top (vermilion border): sample the skin texture redness along the face centre line (after shape keys)
    ulip = upper_lip_top(me, mw, ec, nb, lips)
    mb = ulip + 0.0035                     # moustache lower edge: ~3.5 mm skin strip above the upper lip
    print("HOSTHEAD upper-lip top", round(ulip, 4), "moustache bottom", round(mb, 4), "nose bottom", round(nb, 4))

    def rel(P):
        R = P - ec
        return np.abs(R[:, 0]), R[:, 1] - 0.0, R[:, 2]

    def beard_fn(P, lipscale=1.0):
        X, Y, Z = rel(P)
        # cheek line: moustache top under the nose -> drops to the mouth corner -> straight diagonal up to the sideburn
        mtop = min(nb - 0.0015, mb + 0.0075)                                # narrow moustache band (~7 mm) under the nose
        zl = np.where(X < 0.021, mtop,
             np.where(X < 0.030, lerp_clamp(X, 0.021, 0.030, mtop, mb + 0.004),
                      lerp_clamp(X, 0.030, 0.069, mb + 0.004, -0.0465)))   # start ~1.25 cm lower at the ear end (Gazda)
        # sideburn: starts BELOW the ear's mid level as short stubble and fades in (denser towards the jaw)
        zsb = np.full_like(Z, -0.0485)                                   # sideburn start ~1.25 cm lower (Gazda)
        wsb = ss(0.040, 0.056, Y)
        zl = zl + (np.maximum(zl, zsb) - zl) * wsb
        soft = np.where(X < 0.026, 0.0015, 0.0120)                       # crisp moustache top, ~1.2 cm soft cheek-line fade
        soft = soft + (0.038 - soft) * ss(0.030, 0.052, Y)                # ~3.5-4 cm barber fade on the sideburn / cheek back
        a = 1.0 - ss(zl - soft, zl + np.where(X < 0.026, 0.0012, 0.0030), Z)   # fade centred on the (unchanged) cheek line
        # (no extra power: the smoothstep above is the continuous 0 -> full gradient; length + density follow it)
        # moustache entirely on the skin: lower edge mb (3.5 mm above the measured upper-lip top)
        inner_m = 1.0 - ss(0.024, 0.033, X)
        a *= 1.0 - inner_m * (1.0 - ss(mb - 0.0004, mb + 0.0012, Z)) * ss(mz - 0.002, mz + 0.002, Z)
        inner = 1.0 - ss(0.022, 0.030, X)
        keep = np.clip(ss(mz + 0.0065, mz + 0.0085, Z) + (1.0 - ss(mz - 0.0100, mz - 0.0085, Z)), 0, 1)
        # (rectangular gap rule removed: the expanded lip ellipse below gives a rounded skin gap)
        a *= 1.0 - ss(0.058, 0.068, Y)                                    # stop IN FRONT of the ear (Gazda: no beard on the ears)
        # lips: elliptical mouth opening (upper lip shorter: the moustache hangs over its edge), soft 1.5 mm edge
        zc = mz
        hu, hl, wl = 0.0050, 0.0080, 0.0245
        hz_ = np.where(Z > zc, hu, hl)
        e = (X / wl) ** 2 + ((Z - zc) / hz_) ** 2
        e = e * lipscale
        lip = 1.0 - ss(0.85, 1.15, e)
        lip *= 1.0 - ss(lips[1] + 0.010, lips[1] + 0.017, Y)
        a *= 1.0 - lip
        # clean neckline under the chin, rising back towards the ear lobe
        zn = lerp_clamp(Y, 0.0, 0.075, mz - 0.068, mz + 0.010)
        a *= ss(zn - 0.0015, zn + 0.0045, Z)
        # (sideburn density handled by the long fade above)
        a *= 0.80 + 0.20 * (1.0 - ss(0.025, 0.055, X))                   # tight on the cheeks, fuller at the chin
        return np.clip(a, 0, 1)

    def hair_fn(P):
        X, Y, Z = rel(P)
        topr = top
        hz = 0.044 + 0.011 * ss(0.020, 0.056, X)                         # front hairline, slight temple corners
        front = ss(hz - 0.004, hz + 0.006, Z)
        lower = lerp_clamp(Y, 0.075, 0.125, 0.004, -0.070)   # bald at/below the ear top + nape, raised mid fade              # fade bottom: ear level at the sides, nape at the back
        side = ss(lower, topr - 0.062, Z) ** 1.3
        side *= 1.0 - ss(0.079, 0.086, X) * (1.0 - ss(0.005, 0.020, Z))   # keep the protruding ears clean
        wf = 1.0 - ss(0.028, 0.050, Y)                                   # weight of the front rule
        ws = np.maximum(ss(0.052, 0.066, X), ss(0.030, 0.055, Y))       # side/back rule only off the forehead
        a = np.maximum(front * wf, 0.75 * side * ws * (1.0 - wf * (1.0 - ss(0.050, 0.066, X))))
        a = np.where(Z > topr - 0.040, np.maximum(a, front), a)
        return np.clip(a, 0, 1)

    def lip_fn(P):
        X, Y, Z = rel(P)
        hz_ = np.where(Z > mz, 0.0050, 0.0080)
        e = (X / 0.0245) ** 2 + ((Z - mz) / hz_) ** 2
        return (1.0 - ss(0.75, 1.10, e)) * (1.0 - ss(lips[1] + 0.010, lips[1] + 0.017, Y))
    limg = bake(me, mw, lip_fn, ec[2] - 0.12, size, os.path.join(TEX2, "host_lip_mask.png"))
    tint_lips(body, limg)
    bimg = bake(me, mw, lambda P: beard_fn(P, lipscale=0.55), ec[2] - 0.16, size, os.path.join(TEX2, "host_beard_mask.png"))
    himg = bake(me, mw, hair_fn, ec[2] - 0.14, size, os.path.join(TEX2, "host_hair_mask.png"))
    bmat = hair_mat("host_beard", (0.020, 0.015, 0.012), bimg, noise_scale=1100.0, bump=0.9, gain=1.05, stubble=0.75, strands=("Z", 220.0), mask_pow=1.5)   # base darkens gradually like the hair skin fade
    hmat = hair_mat("host_hair", (0.012, 0.011, 0.010), himg, noise_scale=420.0, bump=0.35, gain=1.15, stubble=0.40, strands=("Y", 90.0))

    def beard_keep(c):
        r = np.array(tuple(c)) - ec
        return (mz - 0.105) < r[2] < 0.012 and r[1] < 0.095 and abs(r[0]) < 0.095

    def hair_keep(c):
        r = np.array(tuple(c)) - ec
        return r[2] > -0.11 and not (r[1] < -0.004 and r[2] < 0.030 and abs(r[0]) < 0.058) and abs(r[0]) < 0.11

    shell(rig, rig.name + "_beard", me, beard_keep, lambda P: 0.0012 + 0.0012 * (1.0 - ss(0.025, 0.055, np.abs(P[:, 0] - ec[0]))), bmat)

    def hair_push(P):
        X, Y, Z = rel(P)
        topr = top
        top_ = ss(topr - 0.048, topr - 0.004, Z) * (1.0 - ss(0.058, 0.078, X))
        quiff = ss(topr - 0.040, topr - 0.012, Z) * (1.0 - ss(-0.01, 0.05, Y)) * (1.0 - ss(0.03, 0.06, X))
        return np.full(len(P), 0.0014)                                  # flat base (round skull); volume = strands
    shell(rig, rig.name + "_hairshell", me, hair_keep, hair_push, hmat)
    bpy.data.meshes.remove(me)
    def front_only(P):
        X, Y, Z = rel(P)
        hz = 0.044 + 0.011 * ss(0.020, 0.056, X)
        return ss(hz + 0.002, hz + 0.010, Z)
    build_strands(rig, ec, top, mz, beard_fn, front_only)
    if hair_obj_suffix:
        for o in rig.children:
            if o.name.endswith(hair_obj_suffix):
                o.hide_render = True; o.hide_viewport = True; o.name = o.name + "_off"
    return ec


def _bar(name, p0, p1, w, h, mat, rig):
    """Thin box from p0 to p1 (width w across, height h), returned unparented."""
    import math
    d = p1 - p0
    L = d.length
    bpy.ops.mesh.primitive_cube_add(size=1, location=(p0 + p1) / 2)
    o = bpy.context.active_object; o.name = name
    o.scale = (w, L, h)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 1, 0)).rotation_difference(d.normalized())
    o.data.materials.append(mat)
    return o


def wayfarers(rig):
    """Slim black wayfarer-style sunglasses fitted to the ACTUAL head mesh (after the face modifiers): bridge on the nose
    bridge, lenses ~1 cm in front of the eyelids, top bar just under the brows, arms along the temples to the ears."""
    import math
    bpy.context.view_layer.update()
    eyes = [o for o in rig.children if o.name.endswith("high-poly")][0]
    dg = bpy.context.evaluated_depsgraph_get()
    em = eyes.evaluated_get(dg).to_mesh(); ew = eyes.matrix_world
    pts = [ew @ v.co for v in em.vertices]
    eyes.evaluated_get(dg).to_mesh_clear()
    cx0 = sum(p.x for p in pts) / len(pts)
    L_ = [p for p in pts if p.x > cx0]; R_ = [p for p in pts if p.x <= cx0]
    eL = sum(L_, Vector()) / len(L_); eR = sum(R_, Vector()) / len(R_)
    c = (eL + eR) / 2
    half = abs(eL.x - eR.x) / 2
    body = body_of(rig)
    me = eval_mesh(body); bw = body.matrix_world
    B = [bw @ v.co for v in me.vertices]
    bpy.data.meshes.remove(me)
    near = lambda f: [p for p in B if f(p)]
    lid_y = min(p.y for p in near(lambda p: abs(abs(p.x - c.x) - half) < 0.008 and abs(p.z - c.z) < 0.007))
    bridge = min(near(lambda p: abs(p.x - c.x) < 0.005 and abs(p.z - (c.z + 0.002)) < 0.006), key=lambda p: p.y)
    brow_z = c.z + 0.016
    # temple / ear: outermost head points at eye height (excluding the ear lobe region), ear top front
    temple = max(near(lambda p: abs(p.z - (c.z + 0.004)) < 0.006 and p.y < c.y + 0.03 and p.y > c.y - 0.01), key=lambda p: abs(p.x - c.x))
    ear = near(lambda p: abs(p.x - c.x) > half + 0.045 and c.z - 0.03 < p.z < c.z + 0.02 and p.y > c.y + 0.03)
    ear_y = min(p.y for p in ear) + 0.012 if ear else c.y + 0.08
    ear_x = (max(abs(p.x - c.x) for p in ear) if ear else half + 0.06) - 0.004
    yL = min(lid_y - 0.008, bridge.y - 0.003)
    print("WAYFARER lid", round(lid_y, 3), "bridge", round(bridge.y, 3), "temple x", round(abs(temple.x - c.x), 3), "ear y", round(ear_y, 3))
    # Gazda's reference: RIMLESS rectangular lenses (~5.5 x 3 cm, slightly rounded corners, blue-grey -> black gradient),
    # thin gold bridge + small gold hinges at the outer edges, thin gold temples with clear tips. No frame, no logos.
    lens = bpy.data.materials.new("rl_lens"); lens.use_nodes = True
    N, Lk = lens.node_tree.nodes, lens.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.22; b.inputs["Specular IOR Level"].default_value = 0.18
    tc = N.new("ShaderNodeTexCoord"); sep = N.new("ShaderNodeSeparateXYZ")
    Lk.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0.030, 0.040, 0.055, 1)      # bottom: dark blue-grey
    ramp.color_ramp.elements[1].color = (0.006, 0.007, 0.009, 1)      # top: near black
    Lk.new(sep.outputs[2], ramp.inputs["Fac"]); Lk.new(ramp.outputs["Color"], b.inputs["Base Color"])
    gold = bpy.data.materials.new("rl_gold"); gold.use_nodes = True
    g = gold.node_tree.nodes["Principled BSDF"]
    g.inputs["Base Color"].default_value = (0.52, 0.30, 0.025, 1); g.inputs["Metallic"].default_value = 1.0; g.inputs["Roughness"].default_value = 0.30  # #C9A23A
    clear = bpy.data.materials.new("rl_tip"); clear.use_nodes = True
    ct = clear.node_tree.nodes["Principled BSDF"]
    ct.inputs["Base Color"].default_value = (0.85, 0.85, 0.85, 1); ct.inputs["Roughness"].default_value = 0.1
    ct.inputs["Alpha"].default_value = 0.35; clear.surface_render_method = "BLENDED"
    objs = []
    tx = abs(temple.x - c.x)
    gap = 0.009                                    # half bridge gap
    lw = min(0.055, tx - gap - 0.002)              # total width = face width at the temples
    lh = 0.030
    wrap = 0.0                                     # flat: both lenses in one vertical plane (Gazda)
    for e, sx in ((eL, 1), (eR, -1)):
        cx = c.x + sx * (gap + lw / 2)
        bpy.ops.mesh.primitive_cube_add(size=1, location=(cx, yL + 0.003, c.z - 0.004))
        o = bpy.context.active_object; o.name = rig.name + "_wf_lens"
        o.scale = (lw, 0.0022, lh)
        bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
        o.rotation_euler = (0, 0, -sx * wrap)
        bv = o.modifiers.new("bev", "BEVEL"); bv.width = 0.0055; bv.segments = 5; bv.limit_method = "NONE"
        o.data.materials.append(lens)
        objs.append(o)
        # temple arm: one thin straight gold line from the lens' outer top corner back to the ear (no hinge blocks, no tips)
        outer = Vector((c.x + sx * (gap + lw - 0.001), yL + 0.003, c.z - 0.004 + lh / 2 - 0.004))
        earp = Vector((c.x + sx * min(ear_x, tx + 0.006), ear_y + 0.010, c.z + 0.003))
        objs.append(_bar(rig.name + "_wf_arm", outer, earp, 0.0013, 0.0016, gold, rig))
    # straight gold bridge bar joining the lenses' inner edges at mid-height, ~2x thicker (Gazda, v5)
    ztop = c.z - 0.004                              # vertical middle of the lenses (Gazda)
    br = _bar(rig.name + "_wf_bridge", Vector((c.x - gap - 0.003, yL + 0.001, ztop)), Vector((c.x + gap + 0.003, yL + 0.001, ztop)),
              0.0026, 0.0032, gold, rig)
    objs.append(br)
    for o in objs:
        bpy.context.view_layer.update()
        Mw = o.matrix_world.copy()
        o.parent = rig; o.parent_type = "BONE"; o.parent_bone = "head"
        bpy.context.view_layer.update()
        o.matrix_world = Mw
    return objs


# ================================================================ strand hair (hair curves) for the top + beard
def _tri_samples(me, mw, zmin, n_target, accept, seed):
    """Area-weighted random points on triangles above zmin; accept(P) -> probability. Returns roots, normals."""
    rng = np.random.default_rng(seed)
    me.calc_loop_triangles()
    me.calc_normals_split() if hasattr(me, "calc_normals_split") else None
    co = np.array([tuple(mw @ v.co) for v in me.vertices])
    nm3 = mw.to_3x3()
    vn = np.array([tuple((nm3 @ v.normal).normalized()) for v in me.vertices])
    tris = np.array([tuple(t.vertices) for t in me.loop_triangles])
    keep = co[tris][:, :, 2].max(1) > zmin
    tris = tris[keep]
    A = co[tris[:, 0]]; Bv = co[tris[:, 1]]; C = co[tris[:, 2]]
    area = 0.5 * np.linalg.norm(np.cross(Bv - A, C - A), axis=1)
    p = area / area.sum()
    k = rng.choice(len(tris), size=n_target, p=p)
    r1 = np.sqrt(rng.random(n_target)); r2 = rng.random(n_target)
    w0, w1, w2 = 1 - r1, r1 * (1 - r2), r1 * r2
    P = A[k] * w0[:, None] + Bv[k] * w1[:, None] + C[k] * w2[:, None]
    N = vn[tris[k, 0]] * w0[:, None] + vn[tris[k, 1]] * w1[:, None] + vn[tris[k, 2]] * w2[:, None]
    N /= np.linalg.norm(N, axis=1, keepdims=True)
    pr = accept(P)
    ok = rng.random(n_target) < pr
    return P[ok], N[ok], pr[ok]


def _strands(roots, normals, length, sweep, droop, n_pts, jitter, seed, nw=0.45):
    """Polyline strands: grow along a blend of the normal and a tangent sweep, drooping back onto the scalp."""
    rng = np.random.default_rng(seed)
    n = len(roots)
    sw = np.broadcast_to(np.asarray(sweep, float), (n, 3)).copy()
    sw = sw - (sw * normals).sum(1, keepdims=True) * normals          # tangent
    sw /= np.maximum(np.linalg.norm(sw, axis=1, keepdims=True), 1e-6)
    jit = rng.normal(0, jitter, (n, 3))
    jit = jit - (jit * normals).sum(1, keepdims=True) * normals
    d = normals * nw + sw * 0.9 + jit
    d /= np.linalg.norm(d, axis=1, keepdims=True)
    L = np.asarray(length)[:, None] * rng.uniform(0.75, 1.15, (n, 1))
    pts = []
    for i in range(n_pts):
        t = i / (n_pts - 1)
        pts.append(roots + d * L * t - normals * droop * L * t * t)
    return np.stack(pts, 1)                                        # (n, n_pts, 3)


def _curves_obj(name, P, radius_root, radius_tip, mat, rig, bone):
    n, k, _ = P.shape
    cv = bpy.data.hair_curves.new(name)
    cv.add_curves([k] * n)
    cv.attributes["position"].data.foreach_set("vector", P.reshape(-1).astype(np.float32))
    rad = np.tile(np.linspace(radius_root, radius_tip, k), n).astype(np.float32)
    ra = cv.attributes.get("radius") or cv.attributes.new("radius", "FLOAT", "POINT")
    ra.data.foreach_set("value", rad)
    cv.materials.append(mat)
    ob = bpy.data.objects.new(name, cv)
    rig.users_collection[0].objects.link(ob) if rig.users_collection else bpy.context.scene.collection.objects.link(ob)
    bpy.context.view_layer.update()
    Mw = ob.matrix_world.copy()
    ob.parent = rig; ob.parent_type = "BONE"; ob.parent_bone = bone
    bpy.context.view_layer.update()
    ob.matrix_world = Mw
    return ob


def strand_mat(name, c0, c1):
    m = bpy.data.materials.new(name); m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.5; b.inputs["Specular IOR Level"].default_value = 0.35
    hi = N.new("ShaderNodeHairInfo")
    ramp = N.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (*c0, 1); ramp.color_ramp.elements[1].color = (*c1, 1)
    L.new(hi.outputs["Random"], ramp.inputs["Fac"]); L.new(ramp.outputs["Color"], b.inputs["Base Color"])
    return m


def build_strands(rig, ec, top, mz, beard_fn, hair_front_fn, seed=7):
    body = body_of(rig)
    me = eval_mesh(body); mw = body.matrix_world
    topr = top

    def top_accept(P):
        R = P - ec
        X, Y, Z = np.abs(R[:, 0]), R[:, 1], R[:, 2]
        a = hair_front_fn(P)
        crown = ss(topr - 0.085, topr - 0.050, Z)                 # whole crown width, soft border into the fade
        crown *= 1.0 - ss(0.064, 0.080, X)
        return np.clip(a * crown, 0, 1)
    R, Nn, _ = _tri_samples(me, mw, ec[2] + 0.03, 170000, top_accept, seed)
    rel = R - ec
    # length: 4.5-5 cm at the front/top, shorter towards the crown/back
    taper = ss(topr - 0.085, topr - 0.012, rel[:, 2]) ** 0.8 * (1.0 - ss(0.030, 0.075, np.abs(rel[:, 0])))
    length = (0.034 - 0.012 * ss(0.02, 0.10, rel[:, 1])) * (0.22 + 0.78 * taper)   # tapers into the fade: no crest/shelf
    fr_ = 1.0 - ss(-0.01, 0.04, rel[:, 1])
    sweep = np.stack([0.30 * np.ones(len(R)), 0.85 - 0.45 * fr_, 0.15 + 0.55 * fr_], 1)   # back + slightly to one side; front pushed up
    P = _strands(R, Nn, length, sweep, droop=0.12, n_pts=6, jitter=0.09, seed=seed, nw=0.30)
    hm = strand_mat("host_hair_strands", (0.005, 0.0038, 0.003), (0.016, 0.011, 0.008))
    hair = _curves_obj(rig.name + "_hairstrands", P, 0.00055, 0.00018, hm, rig, "head")
    print("STRANDS hair", len(R))

    def fade_accept(P):
        R_ = P - ec
        X, Y, Z = np.abs(R_[:, 0]), R_[:, 1], R_[:, 2]
        lower = lerp_clamp(Y, 0.075, 0.125, 0.004, -0.070)   # bald at/below the ear top + nape, raised mid fade
        side = ss(lower, topr - 0.062, Z) ** 1.3
        side *= 1.0 - ss(0.079, 0.086, X) * (1.0 - ss(0.005, 0.020, Z))
        side *= np.maximum(ss(0.052, 0.068, X), ss(0.030, 0.060, Y))
        side *= 1.0 - top_accept(P)
        return np.clip(side, 0, 1)
    R2, N2, pr2 = _tri_samples(me, mw, ec[2] - 0.12, 160000, fade_accept, seed + 5)
    L2 = 0.0015 + 0.0050 * pr2
    sw2 = np.tile([0.0, 0.3, 1.0], (len(R2), 1))
    P2 = _strands(R2, N2, L2, sw2, droop=0.2, n_pts=3, jitter=0.25, seed=seed + 6, nw=0.5)
    _curves_obj(rig.name + "_fadestrands", P2, 0.00030, 0.00012, hm, rig, "head")
    print("STRANDS fade", len(R2))

    def beard_accept(P):
        # strands root closer to the lips than the base (smaller mouth opening): the moustache overhangs the upper lip,
        # the lower lip is partly covered -> no clean oval edge
        return np.clip(beard_fn(P, lipscale=0.50) ** 0.9, 0, 1)   # roots keep a ~2 mm skin gap from the lips
    R, Nn, pr = _tri_samples(me, mw, ec[2] - 0.17, 115000, beard_accept, seed + 1)
    rel = R - ec
    X = np.abs(rel[:, 0])
    dens = np.clip(beard_fn(R), 0, 1)
    length = 0.0005 + 0.0050 * dens ** 1.3 + 0.0035 * (1.0 - ss(0.025, 0.055, X)) * ss(mz - 0.010, mz - 0.050, rel[:, 2])   # fuller at the chin, hugging the jaw
    sweep = np.tile([0.0, 0.10, -1.0], (len(R), 1))
    mo = (rel[:, 2] > mz) & (X < 0.032)                                  # moustache: short, combed outwards, stays on the skin
    sweep[mo] = np.stack([np.sign(rel[mo, 0]) * 1.0, np.zeros(mo.sum()), -0.35 * np.ones(mo.sum())], 1)
    length = np.where(mo, 0.0028, length)
    P = _strands(R, Nn, length, sweep, droop=0.45, n_pts=4, jitter=0.22, seed=seed + 2, nw=0.30)
    bm_ = strand_mat("host_beard_strands", (0.006, 0.0045, 0.0035), (0.018, 0.013, 0.010))
    below = rel[:, 2] < mz - 0.004
    objs = []
    if below.any():
        objs.append(_curves_obj(rig.name + "_beardstrands_jaw", P[below], 0.00038, 0.00012, bm_, rig, "jaw"))
    if (~below).any():
        objs.append(_curves_obj(rig.name + "_beardstrands", P[~below], 0.00038, 0.00012, bm_, rig, "head"))
    print("STRANDS beard", len(R))
    bpy.data.meshes.remove(me)
    return hair, objs
