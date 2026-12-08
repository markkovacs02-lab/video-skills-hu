"""kit-v2 sets: three reusable locations, far apart on X so one .blend can hold all of them.

    import sets_v2 as SV
    SV.materials(); SV.world()
    shop = SV.shop(x0=0, kind="salon"|"shop"|"cafe", sign="KATI SZALON")  # interior, front window wall at y=0, back wall y=5
    ws   = SV.workshop(x0=40)                                            # garage/workshop + small office desk
    st   = SV.street(x0=80, sign="KATI SZALON", car=True)                # day street, white Mercedes-AMG E63 S at the kerb
    SV.car_arrive(st["car"], f0, f1, x_from, x_to)                       # drive in along the kerb lane and stop

Each function returns a dict of useful anchor points (Vector) + objects. Plain game-engine look: flat soft light,
simple materials, Poly Haven CC0 textures (assets/polyhaven). The E63 is the Sketchfab CC-BY-4.0 model by Mona x Supercars,
credit line in kit-v2/CREDITS.txt (must go in the post caption).
"""
import os, math
import bpy
from mathutils import Vector
from setkit import mat_basic, mat_tex, mat_wall, mat_checker, mat_image, mat_screen, box, cyl, sphere, plane, area, img

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
PH = os.path.join(ROOT, "assets", "polyhaven")
GEN = os.path.join(ROOT, "assets", "gen")
FONT = os.path.join(ROOT, "assets", "fonts", "Poppins-ExtraBold.ttf")
scene = bpy.context.scene
M = {}


def materials():
    M["plaster_w"] = mat_basic("k_plaster_warm", (0.78, 0.72, 0.64), 0.85)
    M["plaster_c"] = mat_basic("k_plaster_cool", (0.66, 0.70, 0.74), 0.85)
    M["plaster_g"] = mat_basic("k_plaster_green", (0.56, 0.64, 0.58), 0.85)
    M["plaster_y"] = mat_basic("k_plaster_yellow", (0.80, 0.70, 0.45), 0.85)
    M["wall_in"] = mat_wall("k_wall_in", tile_top=1.0, paint=(0.80, 0.78, 0.74), stripe=(0.20, 0.32, 0.45), tiles=False)
    M["ceil"] = mat_basic("k_ceiling", (0.82, 0.82, 0.80), 0.9)
    M["wood"] = mat_tex("k_wood", os.path.join(PH, "fine_grained_wood.jpg"), scale=1.0, rough=0.5, tint=(0.85, 0.75, 0.62))
    M["laminate"] = mat_tex("k_laminate", os.path.join(PH, "laminate_floor_02.jpg"), scale=0.35, rough=0.5, tint=(0.9, 0.86, 0.82))
    M["planks"] = mat_tex("k_planks", os.path.join(PH, "wood_floor_deck.jpg"), scale=0.45, rough=0.6)
    M["concrete"] = mat_tex("k_concrete", os.path.join(PH, "concrete_floor_02.jpg"), scale=0.35, rough=0.8, tint=(0.80, 0.80, 0.82))
    M["asphalt"] = mat_tex("k_asphalt", os.path.join(PH, "asphalt_02.jpg"), scale=0.18, rough=0.85, tint=(0.55, 0.57, 0.60))
    M["brick"] = mat_tex("k_brick", os.path.join(PH, "brick_wall_001.jpg"), scale=0.45, rough=0.8, tint=(0.85, 0.8, 0.8))
    M["alu"] = mat_basic("k_alu", (0.12, 0.13, 0.15), 0.4, metal=0.6)
    M["chrome"] = mat_basic("k_chrome", (0.75, 0.75, 0.78), 0.2, 0.5, metal=1.0)
    M["glass"] = mat_basic("k_glass", (0.70, 0.80, 0.88), 0.05, 0.6, alpha=0.12)
    M["darkglass"] = mat_basic("k_darkglass", (0.10, 0.13, 0.17), 0.1, 0.6)
    M["black"] = mat_basic("k_black", (0.05, 0.05, 0.06), 0.5)
    M["white"] = mat_basic("k_white", (0.85, 0.85, 0.84), 0.6)
    M["paper"] = mat_basic("k_paper", (0.90, 0.90, 0.88), 0.85)
    M["lamp"] = mat_basic("k_lamp", (0.95, 0.95, 0.95), 0.5, emit=((1.0, 0.97, 0.92), 4.0))
    M["winglow"] = mat_basic("k_winglow", (0.75, 0.84, 0.95), 0.1, emit=((0.78, 0.86, 0.97), 1.6))
    M["pot"] = mat_basic("k_pot", (0.55, 0.28, 0.17), 0.6)
    M["leaf"] = mat_basic("k_leaf", (0.14, 0.36, 0.15), 0.6)
    M["mirror"] = mat_basic("k_mirror", (0.62, 0.70, 0.80), 0.08, 0.8, metal=1.0)
    M["red"] = mat_basic("k_red", (0.62, 0.10, 0.08), 0.5)
    M["teal"] = mat_basic("k_teal", (0.10, 0.42, 0.45), 0.5)
    M["mustard"] = mat_basic("k_mustard", (0.78, 0.58, 0.12), 0.5)
    M["tool_red"] = mat_basic("k_tool_red", (0.70, 0.08, 0.06), 0.4, metal=0.3)
    M["kerb"] = mat_basic("k_kerb", (0.62, 0.62, 0.62), 0.8)
    M["lane"] = mat_basic("k_lane", (0.85, 0.85, 0.80), 0.7)
    M["sky"] = mat_basic("k_sky", (0.62, 0.74, 0.90), 1.0, emit=((0.62, 0.74, 0.90), 1.0))
    M["tree"] = mat_basic("k_tree", (0.18, 0.34, 0.14), 0.8)
    M["bark"] = mat_basic("k_bark", (0.25, 0.17, 0.10), 0.9)
    M["phone"] = mat_basic("k_phone", (0.03, 0.03, 0.035), 0.3, 0.5)
    return M


def world(color=(0.62, 0.70, 0.84), strength=0.85):
    w = bpy.data.worlds.new("kit_world"); scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (*color, 1); bg.inputs[1].default_value = strength


def make_sign(text, path=None, bg=(24, 34, 58), fg=(250, 244, 232), accent=(255, 107, 61), w=1600, h=300):
    """Shop sign PNG (Poppins ExtraBold) -> assets/gen/sign_<slug>.png"""
    os.makedirs(GEN, exist_ok=True)
    path = path or os.path.join(GEN, "sign_" + "".join(c for c in text.lower() if c.isalnum())[:24] + ".png")
    try:
        from PIL import Image, ImageDraw, ImageFont
    except ImportError:                       # Blender's python has no PIL: run this same function in the system python3
        import subprocess, json
        code = ("import sys; sys.path.insert(0, %r); import importlib.util as u; s = u.spec_from_file_location('sv', %r); "
                "m = u.module_from_spec(s); import types; sys.modules['bpy'] = types.ModuleType('bpy'); "
                "sys.modules['bpy'].context = types.SimpleNamespace(scene=None); sys.modules['setkit'] = types.ModuleType('setkit'); "
                "[setattr(sys.modules['setkit'], k, None) for k in 'mat_basic mat_tex mat_wall mat_checker mat_image mat_screen box cyl sphere plane area img'.split()]; "
                "sys.modules['mathutils'] = types.SimpleNamespace(Vector=None); s.loader.exec_module(m); "
                "m.make_sign(*%s)") % (os.path.dirname(__file__), os.path.abspath(__file__), json.dumps([text, path, list(bg), list(fg), list(accent), w, h]))
        subprocess.run(["/usr/bin/python3", "-c", code], check=True)
        return path
    bg, fg, accent = tuple(bg), tuple(fg), tuple(accent)
    im = Image.new("RGB", (w, h), bg); d = ImageDraw.Draw(im)
    px = 190
    f = ImageFont.truetype(FONT, px)
    while f.getlength(text) > w - 140:
        px -= 8; f = ImageFont.truetype(FONT, px)
    bb = d.textbbox((0, 0), text, font=f)
    d.text(((w - (bb[2] - bb[0])) / 2 - bb[0], (h - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=fg)
    d.rectangle((0, h - 22, w, h), fill=accent)
    im.save(path)
    return path


def _plant(n, c, s=1.0):
    cyl(n + "_pot", (c[0], c[1], 0.22 * s), 0.18 * s, 0.44 * s, M["pot"])
    for i in range(6):
        a = i * 1.05
        sphere(f"{n}_leaf{i}", (c[0] + 0.15 * s * math.cos(a), c[1] + 0.15 * s * math.sin(a), (0.62 + 0.10 * (i % 3)) * s),
               0.15 * s, M["leaf"], scale=(1, 1, 1.6))


def salon_chair(n, x, y, rotz=0.0):
    objs = [box(n + "_seat", (x, y, 0.55), (0.55, 0.5, 0.12), M["black"], bevel=0.04),
            box(n + "_back", (x, y + 0.27, 0.92), (0.52, 0.10, 0.62), M["black"], bevel=0.04),
            cyl(n + "_pole", (x, y, 0.27), 0.05, 0.5, M["chrome"]), cyl(n + "_base", (x, y, 0.02), 0.28, 0.04, M["chrome"])]
    for dx in (-0.3, 0.3):
        objs.append(box(n + "_arm", (x + dx, y, 0.72), (0.07, 0.45, 0.06), M["black"], bevel=0.02))
    return objs


# ================================================================ 1. small shop / salon interior
def shop(x0=0.0, kind="salon", sign=None, wall=None, counter=True):
    """Room 6 x 5 m (x0-3..x0+3, y 0..5), shop window + glass door in the front wall (y=0, looking out to a bright street
    backdrop), counter on the left, back wall = mirror stations (salon) / shelves (shop) / menu + espresso bar (cafe)."""
    X = x0
    wm = wall or M["wall_in"]
    box("sh_floor", (X, 2.5, -0.05), (6.4, 5.4, 0.1), M["laminate"])
    box("sh_ceil", (X, 2.5, 3.0), (6.4, 5.4, 0.1), M["ceil"])
    box("sh_back", (X, 5.05, 1.5), (6.4, 0.1, 3.0), wm)
    box("sh_left", (X - 3.05, 2.5, 1.5), (0.1, 5.4, 3.0), wm)
    box("sh_right", (X + 3.05, 2.5, 1.5), (0.1, 5.4, 3.0), wm)
    # front wall with window (x -2.6..0.6) and door (x 1.0..2.0)
    box("sh_front_l", (X - 2.8, -0.05, 1.5), (0.4, 0.1, 3.0), wm)
    box("sh_front_sill", (X - 1.0, -0.05, 0.3), (3.2, 0.1, 0.6), wm)
    box("sh_front_top", (X - 0.2, -0.05, 2.7), (5.6, 0.1, 0.6), wm)
    box("sh_front_mid", (X + 0.8, -0.05, 1.2), (0.4, 0.1, 2.4), wm)
    box("sh_front_r", (X + 2.6, -0.05, 1.5), (0.9, 0.1, 3.0), wm)
    box("sh_win_glass", (X - 1.0, -0.05, 1.5), (3.2, 0.02, 1.8), M["glass"])
    box("sh_door_glass", (X + 1.5, -0.05, 1.2), (1.0, 0.02, 2.4), M["glass"])
    for x in (-2.6, 0.6, 1.0, 2.0):
        box("sh_post", (X + x, -0.05, 1.3), (0.05, 0.08, 2.6), M["alu"])
    box("sh_outside", (X, -6.0, 3.0), (14, 0.2, 8.0), M["winglow"])           # bright street backdrop (soft daylight)
    box("sh_outside_walk", (X, -3.0, -0.06), (14, 6.0, 0.1), M["concrete"])
    if sign:
        mat = mat_image("sh_sign_mat", make_sign(sign), emit=0.4)
        plane("sh_sign_in", (X - 1.0, 4.99, 2.55), 2.4, 0.45, mat)  # default plane faces -Y = into the room
    # counter (left) with a till/laptop spot
    CX, CY = X - 1.9, 2.0
    if counter:
        box("sh_counter", (CX, CY, 0.52), (0.7, 1.8, 1.04), M["wood"], bevel=0.01)
        box("sh_counter_top", (CX, CY, 1.06), (0.8, 1.9, 0.04), M["black"], bevel=0.005)
    anchors = dict(counter_top=Vector((CX, CY, 1.08)), counter_front=Vector((CX + 0.75, CY, 0)), door=Vector((X + 1.5, 0.3, 0)),
                   centre=Vector((X, 2.4, 0)), behind_counter=Vector((CX - 0.75, CY, 0)))
    if kind == "salon":
        for k, cx in enumerate((-0.4, 1.6)):
            box(f"st_mirror_frame{k}", (X + cx, 4.97, 1.65), (1.0, 0.04, 1.25), M["black"])
            box(f"st_mirror{k}", (X + cx, 4.94, 1.65), (0.9, 0.02, 1.15), M["mirror"])
            box(f"st_shelf{k}", (X + cx, 4.80, 0.85), (1.1, 0.35, 0.05), M["wood"])
            box(f"st_cab{k}", (X + cx, 4.80, 0.42), (1.1, 0.35, 0.82), M["wood"])
            for j, bm in enumerate((M["teal"], M["red"], M["white"], M["mustard"])):
                cyl(f"bottle{k}{j}", (X + cx - 0.35 + j * 0.22, 4.78, 0.97), 0.035, 0.18 + 0.03 * (j % 2), bm)
            salon_chair(f"chair{k}", X + cx, 3.75)
        anchors["chair"] = Vector((X - 0.4, 3.75, 0)); anchors["chair2"] = Vector((X + 1.6, 3.75, 0))
    elif kind == "cafe":
        box("cafe_bar", (X + 0.6, 4.55, 0.52), (3.6, 0.7, 1.04), M["wood"], bevel=0.01)
        box("cafe_bar_top", (X + 0.6, 4.55, 1.06), (3.7, 0.8, 0.04), M["black"])
        box("cafe_machine", (X + 1.4, 4.65, 1.30), (0.6, 0.45, 0.45), M["chrome"], bevel=0.02)
        for i, (tx, ty) in enumerate(((-0.4, 2.2), (1.2, 2.2))):
            cyl(f"cafe_table{i}", (X + tx, ty, 0.74), 0.38, 0.04, M["white"])
            cyl(f"cafe_tleg{i}", (X + tx, ty, 0.37), 0.04, 0.72, M["alu"])
        anchors["bar"] = Vector((X + 0.6, 4.0, 0))
    elif kind == "home":   # living room: sofa, rug, low table, TV on the back wall, floor lamp
        rug = mat_basic("k_rug", (0.55, 0.30, 0.25), 0.9)
        box("home_rug", (X, 2.8, 0.004), (2.6, 1.8, 0.008), rug)
        sofa = mat_basic("k_sofa", (0.22, 0.30, 0.42), 0.8)
        box("sofa_base", (X, 3.9, 0.22), (2.2, 0.9, 0.44), sofa, bevel=0.05)
        box("sofa_back", (X, 4.30, 0.65), (2.2, 0.22, 0.65), sofa, bevel=0.06)
        for sx in (-1, 1):
            box("sofa_arm", (X + sx * 1.0, 3.9, 0.55), (0.2, 0.9, 0.3), sofa, bevel=0.05)
        box("home_table", (X, 2.75, 0.22), (1.0, 0.55, 0.05), M["wood"])
        for dx in (-0.42, 0.42):
            for dy in (-0.22, 0.22):
                box("home_tleg", (X + dx, 2.75 + dy, 0.10), (0.04, 0.04, 0.20), M["wood"])
        box("tv", (X + 2.2, 2.6, 1.3), (0.06, 1.2, 0.7), M["black"])
        cyl("floorlamp", (X - 1.5, 4.4, 0.8), 0.02, 1.6, M["alu"], verts=10)
        cyl("floorlamp_shade", (X - 1.5, 4.4, 1.62), 0.18, 0.25, M["lamp"])
        anchors["sofa"] = Vector((X, 3.85, 0)); anchors["sofa_z"] = 0.44
    elif kind == "empty":  # flat being painted: bare room, drop sheet on the floor
        box("drop_sheet", (X, 2.6, 0.003), (4.0, 3.0, 0.006), M["paper"])
    else:  # shop: shelves with coloured goods
        for k, cx in enumerate((-0.6, 1.4)):
            box(f"shelf_back{k}", (X + cx, 4.85, 1.1), (1.6, 0.30, 2.2), M["wood"])
            for lvl in range(4):
                z = 0.35 + lvl * 0.48
                box(f"shelf_board{k}{lvl}", (X + cx, 4.70, z), (1.6, 0.36, 0.03), M["white"])
                for j in range(6):
                    m = (M["red"], M["teal"], M["mustard"], M["white"])[(j + lvl + k) % 4]
                    box(f"good{k}{lvl}{j}", (X + cx - 0.65 + j * 0.26, 4.70, z + 0.12), (0.18, 0.22, 0.22), m, bevel=0.01)
        anchors["shelf"] = Vector((X + 0.4, 4.2, 0))
    _plant("sh_plant", (X + 2.6, 4.5), 1.1)
    for i, (lx, ly) in enumerate(((-1.5, 1.5), (1.5, 1.5), (-1.5, 3.8), (1.5, 3.8))):
        cyl(f"sh_lamp{i}", (X + lx, ly, 2.94), 0.22, 0.04, M["lamp"])
    area("sh_key", (X, 2.6, 2.9), (5.5, 4.5), 300, color=(1.0, 0.97, 0.92))
    area("sh_window", (X - 0.5, 0.2, 1.6), (5.0, 2.0), 160, color=(0.88, 0.93, 1.0), rot=(math.radians(-90), 0, 0))
    area("sh_back_fill", (X, 4.8, 1.8), (5.0, 2.0), 50, color=(1.0, 0.95, 0.88), rot=(math.radians(90), 0, 0))
    return anchors


# ================================================================ 2. workshop / office
def workshop(x0=40.0, office=True):
    """Garage workshop 8 x 7 m: brick back wall with tool board, workbench, shelves; small office desk with laptop + phone
    in the front-right corner. Roller door opening on the front (y=0)."""
    X = x0
    box("ws_floor", (X, 3.5, -0.05), (8.4, 7.4, 0.1), M["concrete"])
    box("ws_ceil", (X, 3.5, 3.6), (8.4, 7.4, 0.1), M["ceil"])
    box("ws_back", (X, 7.05, 1.8), (8.4, 0.1, 3.6), M["brick"])
    box("ws_left", (X - 4.05, 3.5, 1.8), (0.1, 7.4, 3.6), M["plaster_c"])
    box("ws_right", (X + 4.05, 3.5, 1.8), (0.1, 7.4, 3.6), M["plaster_c"])
    box("ws_front_l", (X - 3.3, -0.05, 1.8), (1.5, 0.1, 3.6), M["plaster_c"])
    box("ws_front_r", (X + 3.3, -0.05, 1.8), (1.5, 0.1, 3.6), M["plaster_c"])
    box("ws_front_top", (X, -0.05, 3.2), (5.1, 0.1, 0.8), M["plaster_c"])
    box("ws_outside", (X, -7.0, 3.0), (16, 0.2, 8.0), M["winglow"])
    box("ws_apron", (X, -3.5, -0.06), (16, 7.0, 0.1), M["asphalt"])
    # workbench + tool board
    box("ws_bench", (X - 1.5, 6.55, 0.45), (2.6, 0.75, 0.9), M["wood"], bevel=0.01)
    box("ws_board", (X - 1.5, 6.98, 1.55), (2.6, 0.04, 1.1), M["wood"])
    for i in range(9):
        box(f"ws_tool{i}", (X - 2.6 + i * 0.27, 6.94, 1.55 + 0.15 * ((i % 3) - 1)), (0.05, 0.03, 0.35 + 0.1 * (i % 2)), M["tool_red"] if i % 3 == 0 else M["chrome"])
    box("ws_toolbox", (X + 1.2, 6.6, 0.55), (0.9, 0.55, 1.1), M["tool_red"], bevel=0.01)
    for k in range(3):
        box(f"ws_shelf{k}", (X - 3.7, 3.0 + k * 1.3, 1.0), (0.5, 1.1, 2.0), M["alu"])
        for j in range(3):
            box(f"ws_bin{k}{j}", (X - 3.65, 3.0 + k * 1.3, 0.4 + j * 0.6), (0.4, 0.9, 0.3), M["mustard"] if (j + k) % 2 else M["teal"])
    anchors = dict(bench=Vector((X - 1.5, 5.9, 0)), centre=Vector((X, 3.0, 0)), door=Vector((X, 0.4, 0)), bench_top=Vector((X - 1.5, 6.4, 0.92)))
    if office:
        DX, DY = X + 2.9, 2.0
        box("ws_desk", (DX, DY, 0.74), (1.4, 0.75, 0.04), M["wood"])
        for dx in (-0.65, 0.65):
            for dy in (-0.32, 0.32):
                box("ws_desk_leg", (DX + dx, DY + dy, 0.37), (0.04, 0.04, 0.74), M["alu"])
        box("ws_chair_seat", (DX - 0.1, DY - 0.75, 0.47), (0.48, 0.46, 0.08), M["black"], bevel=0.02)
        box("ws_chair_back", (DX - 0.1, DY - 1.0, 0.80), (0.46, 0.06, 0.55), M["black"], bevel=0.02)
        cyl("ws_chair_pole", (DX - 0.1, DY - 0.75, 0.22), 0.03, 0.44, M["chrome"])
        box("ws_phone", (DX + 0.4, DY + 0.1, 0.765), (0.076, 0.158, 0.009), M["phone"], rot=(0, 0, 0.3))
        box("ws_papers", (DX - 0.3, DY + 0.15, 0.765), (0.30, 0.22, 0.012), M["paper"], rot=(0, 0, -0.2))
        anchors.update(desk=Vector((DX, DY, 0)), desk_top=Vector((DX, DY, 0.76)), desk_chair=Vector((DX - 0.1, DY - 0.75, 0)))
    area("ws_key", (X, 3.5, 3.5), (7.0, 6.0), 420, color=(1.0, 0.97, 0.92))
    area("ws_door", (X, 0.3, 1.8), (5.0, 2.5), 220, color=(0.88, 0.93, 1.0), rot=(math.radians(-90), 0, 0))
    return anchors


# ================================================================ 3. day street + white Mercedes-AMG E63 S
def street(x0=80.0, sign=None, car=True, car_x=None, shop_col="plaster_w", car_front=-1):
    """Shop front (facade plane y=0, street y<0): sidewalk y -3.5..0, kerb, road y -12.5..-3.5 (car lane centre y=-4.6),
    buildings across the road, trees, street lamp, sun + sky fill. Car parked kerb-side, front towards +X."""
    X = x0
    def fbox(n, x0_, x1_, z0, z1, mat):
        box(n, (X + (x0_ + x1_) / 2, 0.1, (z0 + z1) / 2), (x1_ - x0_, 0.2, z1 - z0), mat)
    fm = M[shop_col]
    fbox("st_fac_left", -6.0, -3.0, 0, 7.5, fm)
    fbox("st_fac_sill", -3.0, 0.3, 0, 0.6, M["brick"])
    fbox("st_fac_mid", 0.3, 0.6, 0, 7.5, fm)
    fbox("st_fac_right", 1.6, 6.0, 0, 7.5, fm)
    fbox("st_fac_top", -3.0, 1.6, 2.45, 7.5, fm)
    box("st_win", (X - 1.35, 0.02, 1.525), (3.3, 0.04, 1.85), M["darkglass"])
    box("st_door", (X + 1.1, 0.02, 1.2), (1.0, 0.04, 2.4), M["darkglass"])
    for x in (-3.0, 0.3, 0.6, 1.6):
        box("st_post", (X + x, -0.02, 1.3), (0.06, 0.08, 2.6), M["alu"])
    for i in range(-3, 4):
        box(f"st_upwin{i}", (X + i * 1.7, -0.01, 4.2), (0.9, 0.04, 1.2), M["darkglass"])
        box(f"st_upwin2{i}", (X + i * 1.7, -0.01, 6.1), (0.9, 0.04, 1.2), M["darkglass"])
    if sign:
        plane("st_sign", (X - 1.0, -0.03, 2.85), 3.4, 0.64, mat_image("st_sign_mat", make_sign(sign), emit=0.25))
    box("st_nb_l", (X - 11.0, 0.6, 5.0), (10.0, 1.2, 10.0), M["plaster_g"])
    box("st_nb_r", (X + 11.0, 0.6, 4.0), (10.0, 1.2, 8.0), M["plaster_y"])
    for side in (-1, 1):
        for k in range(3):
            for z in (1.6, 4.0, 6.4):
                box(f"st_nbw{side}{k}{z}", (X + side * (7.5 + k * 2.4), -0.01, z), (1.2, 0.04, 1.3), M["darkglass"])
    box("st_walk", (X, -1.75, -0.05), (40, 3.5, 0.1), M["concrete"])
    box("st_kerb", (X, -3.55, -0.02), (40, 0.15, 0.16), M["kerb"])
    box("st_road", (X, -8.0, -0.12), (40, 9.0, 0.1), M["asphalt"])
    for i in range(-9, 10):
        box(f"st_lane{i}", (X + i * 2.0, -8.0, -0.065), (1.0, 0.12, 0.005), M["lane"])
    box("st_walk2", (X, -14.0, -0.05), (40, 3.0, 0.1), M["concrete"])
    box("st_across", (X, -16.0, 4.0), (40, 1.0, 8.0), M["plaster_c"])
    for k in range(-8, 9):
        for z in (1.6, 4.0, 6.4):
            box(f"st_acw{k}{z}", (X + k * 2.3, -15.49, z), (1.1, 0.04, 1.3), M["darkglass"])
    box("st_sky", (X, -30.0, 10.0), (120, 0.5, 40), M["sky"])
    for i, tx in enumerate((-7.5, 6.5)):
        cyl(f"st_trunk{i}", (X + tx, -3.0, 1.2), 0.10, 2.4, M["bark"], verts=12)
        sphere(f"st_crown{i}", (X + tx, -3.0, 3.1), 1.1, M["tree"], scale=(1, 1, 1.2))
    cyl("st_lamp", (X - 4.6, -3.2, 2.3), 0.05, 4.6, M["alu"], verts=12)
    box("st_lamparm", (X - 4.6, -3.6, 4.55), (0.08, 0.9, 0.06), M["alu"])
    _plant("st_plant", (X - 3.4, -0.45), 1.0)
    sun = bpy.data.lights.new("st_sun", "SUN"); sun.energy = 3.2; sun.color = (1.0, 0.96, 0.90); sun.angle = math.radians(2.5)
    so = bpy.data.objects.new("st_sun", sun); so.rotation_euler = (math.radians(52), math.radians(-18), math.radians(-35))
    scene.collection.objects.link(so)
    area("st_fill", (X, -9.0, 5.0), (20.0, 8.0), 1500, color=(0.85, 0.90, 1.0), rot=(math.radians(-62), 0, 0))
    out = dict(door=Vector((X + 1.1, -0.6, 0)), walk=Vector((X, -2.2, 0)), kerb_y=-3.55, lane_y=-4.6, x0=X)
    if car:
        import e63_gltf
        cx = X + 1.0 if car_x is None else car_x
        # car_front=-1: nose towards -X = right-hand traffic in the kerb lane (driver door on the road side); +1: nose +X
        out["car"] = e63_gltf.load_e63("e63", (cx, -4.55), car_front * math.pi / 2, repaint=True, headlights=True, glass=True)
        out["car_x"] = cx; out["car_front"] = car_front
        out["car_nose"] = Vector((cx + car_front * 2.5, -4.55, 0))
        out["car_door"] = Vector((cx + car_front * 0.25, -3.25, 0))   # front door, kerb side
    return out


def car_arrive(car, f0, f1, x_from, x_to, y=-4.55, settle=True):
    """Drive along the lane and brake smoothly to a stop at x_to (ease-out), small nose dip on the stop. Keeps rotz."""
    rz = car.rotation_euler.z
    n = 8
    for i in range(n + 1):
        t = i / n
        e = 1 - (1 - t) ** 2.2
        car.location = (x_from + (x_to - x_from) * e, y, 0); car.keyframe_insert("location", frame=int(round(f0 + (f1 - f0) * t)))
    if settle:
        for f, a in ((f1 - 4, 0.0), (f1, 1.4), (f1 + 4, -0.5), (f1 + 8, 0.0)):
            car.rotation_euler = (math.radians(a), 0, rz); car.keyframe_insert("rotation_euler", frame=f)


def build_all(sign="SAJATBRAND"):
    materials(); world()
    a = dict(shop=shop(0.0, "salon", sign=sign), workshop=workshop(40.0), street=street(80.0, sign=sign))
    return a
