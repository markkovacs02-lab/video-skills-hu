#!/usr/bin/env python3
"""Carousel (c), nexus 3495/3498: "5 dolog, amitől a weboldalad érdeklődőt hoz", 6 slides 1080x1350 from real screenshots
of the local demo build (rec/c_full.png, rec/c_chat.png) + the paid hero photo on the cover. Output out/het1/carousel/"""
import os
from PIL import Image, ImageDraw, ImageFilter, ImageFont

R = os.path.dirname(os.path.abspath(__file__)); os.chdir(R)
FONTS = os.path.expanduser("~/video-assets/fonts")
FX, FS = f"{FONTS}/Poppins-ExtraBold.ttf", f"{FONTS}/Poppins-SemiBold.ttf"
W, H = 1080, 1350; ACC, BG, GREY = (255, 212, 0), (17, 19, 23), (170, 172, 180)
OUT = "out/het1/carousel"; os.makedirs(OUT, exist_ok=True)
full = Image.open("rec/c_full.png").convert("RGB")
chat = Image.open("rec/c_chat.png").convert("RGB")

def wrap(d, text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        if d.textlength((cur + " " + w).strip(), font=font) <= maxw: cur = (cur + " " + w).strip()
        else: lines.append(cur); cur = w
    return lines + [cur]

def text_block(d, y, text, font, fill, maxw=W - 140, gap=10):
    for ln in wrap(d, text, font, maxw): d.text((70, y), ln, font=font, fill=fill); y += font.size + gap
    return y

def footer(d, n):
    f = ImageFont.truetype(FS, 26)
    d.text((70, H - 70), "sajatbrand.hu", font=f, fill=ACC)
    if n: s = f"{n}/5"; d.text((W - 70 - d.textlength(s, font=f), H - 70), s, font=f, fill=GREY)

def shot_card(img, y0, maxh, ring=None):
    s = min((W - 180) / img.width, maxh / img.height); im = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS)
    if ring:
        d = ImageDraw.Draw(im); x0, y0r, x1, y1 = [int(v * s) for v in ring]; d.rounded_rectangle((x0 - 10, y0r - 10, x1 + 10, y1 + 10), 22, outline=ACC, width=8)
    m = Image.new("L", im.size, 0); ImageDraw.Draw(m).rounded_rectangle((0, 0, im.width - 1, im.height - 1), 28, fill=255)
    return im, m, ((W - im.width) // 2, y0)

def slide(n, title, sub, img, ring=None, note="Bemutató oldal, kitalált cég"):
    c = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(c)
    d.text((70, 70), f"{n}.", font=ImageFont.truetype(FX, 60), fill=ACC)
    y = text_block(d, 150, title, ImageFont.truetype(FX, 54), (255, 255, 255), gap=6)
    y = text_block(d, y + 14, sub, ImageFont.truetype(FS, 32), GREY, gap=8)
    im, m, (x, y0) = shot_card(img, y + 40, H - (y + 40) - 150, ring)
    sh = Image.new("RGBA", (im.width + 60, im.height + 60), (0, 0, 0, 0)); ImageDraw.Draw(sh).rounded_rectangle((30, 40, im.width + 30, im.height + 40), 30, fill=(0, 0, 0, 150))
    c.paste(sh.filter(ImageFilter.GaussianBlur(18)), (x - 30, y0 - 30), sh.filter(ImageFilter.GaussianBlur(18)))
    c.paste(im, (x, y0), m)
    f = ImageFont.truetype(FS, 22); d.text(((W - d.textlength(note, font=f)) / 2, y0 + im.height + 16), note, font=f, fill=(120, 122, 130))
    footer(d, n); c.save(f"{OUT}/{n + 1:02d}.png"); return c

# cover: the hero photo (4:5, already paid), dark gradient, title
cov = Image.open("../sajatbrand-kepek/gen/hero45_a.png").convert("RGB").resize((W, H), Image.LANCZOS)
g = Image.new("L", (1, H)); [g.putpixel((0, y), int(255 * max(0, min(1, (y - 380) / 620)) ** 1.2 * 0.92)) for y in range(H)]
cov = Image.composite(Image.new("RGB", (W, H), BG), cov, g.resize((W, H))); d = ImageDraw.Draw(cov)
y = text_block(d, 820, "5 dolog, amitől", ImageFont.truetype(FX, 76), (255, 255, 255), gap=0)
y = text_block(d, y, "a weboldalad", ImageFont.truetype(FX, 76), (255, 255, 255), gap=0)
y = text_block(d, y, "érdeklődőt hoz", ImageFont.truetype(FX, 76), ACC, gap=0)
d.text((70, y + 24), "Szakiknak, kisvállalkozóknak. Lapozz!", font=ImageFont.truetype(FS, 32), fill=(225, 226, 230))
f = ImageFont.truetype(FS, 22); t = "AI-generált kép"; d.rounded_rectangle((W - 70 - d.textlength(t, font=f) - 24, 40, W - 70, 80), 14, fill=(0, 0, 0))
d.text((W - 70 - d.textlength(t, font=f) - 12, 45), t, font=f, fill=(220, 220, 225)); footer(d, 0); cov.save(f"{OUT}/01.png")

slide(1, "Az első képernyőn látszik, mit csinálsz és hol.", "Nem „minőségi munka”, hanem: generálkivitelezés, Budapest és Pest megye.", full.crop((0, 0, 780, 1200)))
slide(2, "Egy feltűnő gomb: ajánlatkérés.", "Ne kelljen keresgélni, hova kattintson.", full.crop((0, 560, 780, 1300)), ring=(40, 1002 - 560, 740, 1114 - 560))
slide(3, "Számok, amik bizalmat adnak.", "Hány éve csinálod, hány munkát adtál át, mennyi a garancia.", full.crop((0, 1240, 780, 1690)))
slide(4, "Valódi munkák, előtte és utána.", "A saját fotóid többet mondanak minden szövegnél.", full.crop((0, 3890, 780, 4462)))
slide(5, "Este is kérhet ajánlatot, pár gombbal.", "Nem kell hosszú űrlap. Reggel minden adat nálad van.", chat.crop((0, 0, 780, 1640)))

# CTA
c = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(c)
y = text_block(d, 330, "Ilyen oldalt építek neked.", ImageFont.truetype(FX, 72), (255, 255, 255), gap=4)
y = text_block(d, y + 20, "Ajánlatkérővel, mobilra, a saját fotóiddal.", ImageFont.truetype(FS, 36), GREY)
d.text((70, y + 14), "Weboldal Google Cégprofillal: 150 000 Ft-tól", font=ImageFont.truetype(FX, 40), fill=(255, 255, 255)); y += 60
fp = ImageFont.truetype(FX, 72); w = d.textlength("sajatbrand.hu", font=fp) + 100
d.rounded_rectangle(((W - w) / 2, y + 90, (W + w) / 2, y + 220), 65, fill=ACC); d.text(((W - w) / 2 + 50, y + 106), "sajatbrand.hu", font=fp, fill=BG)
d.text((70, y + 290), "Minta Név, SajatBrand", font=ImageFont.truetype(FS, 30), fill=GREY)
footer(d, 0); c.save(f"{OUT}/07.png")

sheet = Image.new("RGB", (4 * 270 + 50, 2 * 338 + 30), (40, 40, 44))
for i in range(7):
    im = Image.open(f"{OUT}/{i + 1:02d}.png").resize((270, 338)); sheet.paste(im, (10 + (i % 4) * 280, 10 + (i // 4) * 348))
sheet.save(f"{OUT}/contact.jpg", quality=85); print("slides", sorted(os.listdir(OUT)))
