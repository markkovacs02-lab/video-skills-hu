import os
"""kit-v2 picture post-processing (= 2feet compose/build.py look): vivid skin-aware grade, optional glare (bloom), PS2-style
pixel pass (720 px nearest, no colour-level reduction). Captions/end card are drawn AFTER this so text stays crisp.

Use in an episode compose (copy of ep05-recepcios/compose): in render.py, wrap the Blender frame before the captions:
    sys.path.insert(0, os.path.expanduser("~/projects/talaljuk-fel/kit-v2/compose")); import kit_post
    im = kit_post.post(scene_frame(s, t), glare=s.get("glare", False))
End card: kit-v2/compose/add_comment_cta_logo.py (comment-keyword CTA 'Írd kommentbe: OLDAL' + SajatBrand logo).

CLI:  python3 kit_post.py still in.png out.png [--glare] [--nopixel]
"""
import sys
import numpy as np
from PIL import Image, ImageFilter

W, H = 1080, 1920
GRADE = dict(sat=1.30, contrast=1.10, warm=(1.035, 1.0, 0.955), lift=-0.012, white=0.97)   # 2feet ep01 final
PIXEL = dict(width=720, levels=256)


def grade(im, G=GRADE):
    a = np.asarray(im.convert("RGB")).astype(np.float32) / 255
    lum = (a * np.array([0.2126, 0.7152, 0.0722])).sum(2, keepdims=True)
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    skin = ((r > g) & (g > b) & (r - b > 0.06) & (r - b < 0.45) & (lum[..., 0] > 0.25)).astype(np.float32)[..., None]
    s_eff = G["sat"] - (G["sat"] - 1.0) * 0.6 * skin
    a = lum + (a - lum) * s_eff
    a = 0.5 + (a - 0.5) * G["contrast"]
    a = a * np.array(G["warm"]) + G["lift"]
    a = a / G["white"]
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def glare(im, thr=0.78, amt=1.2, radius=16):
    a = np.asarray(im).astype(np.float32) / 255
    m = np.clip((a.max(2) - thr) / (1 - thr), 0, 1)[..., None] * a
    m8 = Image.fromarray((m * 255).astype(np.uint8))
    b1 = np.asarray(m8.filter(ImageFilter.GaussianBlur(radius))).astype(np.float32) / 255
    b2 = np.asarray(m8.filter(ImageFilter.GaussianBlur(radius * 3))).astype(np.float32) / 255
    out = 1 - (1 - a) * (1 - np.clip((b1 + 0.6 * b2) * amt, 0, 1))
    return Image.fromarray((out * 255).astype(np.uint8))


def pixel_pass(im, P=PIXEL):
    w0, h0 = im.size
    w = int(P["width"]); h = int(round(w * h0 / w0))
    small = im.resize((w, h), Image.BOX)
    lv = int(P.get("levels", 256))
    if lv < 256:
        a = np.asarray(small).astype(np.float32)
        small = Image.fromarray((np.round(a / 255 * (lv - 1)) / (lv - 1) * 255).clip(0, 255).astype(np.uint8))
    return small.resize((w0, h0), Image.NEAREST)


def post(im, glare_=False, pixel=True, grade_=True):
    im = im.convert("RGB")
    if glare_:
        im = glare(im)
    if grade_:
        im = grade(im)
    if pixel:
        im = pixel_pass(im)
    return im


if __name__ == "__main__" and len(sys.argv) > 3 and sys.argv[1] == "still":
    post(Image.open(sys.argv[2]), glare_="--glare" in sys.argv, pixel="--nopixel" not in sys.argv).save(sys.argv[3])
    print(sys.argv[3])
