#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A program that writes ONE image: the inside of a fridge at 3 a.m.,
where the food is living its secret night life.

The joke: the butter is on night-shift patrol. Wearing a little guard's
cap and holding a torch, it sweeps a beam of light across the shelf --
and catches the chocolate cake red-handed, mid-bite, crumbs all over
its face, fork still stuck in it. One frame, one gag, readable at
thumbnail size.

Everything is drawn in code with Pillow: no external assets, no
network, no randomness. Running `python3 main.py` always writes the
exact same PNG bytes (fixed geometry, fixed palette, fixed seed).

Entry for make.fun's "One Image: The Fridge at 3 A.M." bounty.
"""

import argparse
import hashlib
import random

from PIL import Image, ImageDraw, ImageFont

# Fixed seed: the program is fully deterministic by construction, but
# the seed is pinned anyway so nothing can ever drift between runs.
random.seed(30403)

W, H = 1024, 1024
OUT = "fridge-3am.png"

# ---------------------------------------------------------------- palette
DEEP_TOP = (13, 42, 58)        # fridge interior, top
DEEP_BOT = (5, 17, 27)         # fridge interior, bottom
WALL = (22, 58, 76)            # back wall panel
WALL_EDGE = (34, 80, 102)
SHELF = (46, 96, 120)
SHELF_EDGE = (70, 130, 158)
GLOW = (255, 214, 130)         # warm fridge-light
GLOW_SOFT = (255, 232, 170)
BEAM = (255, 226, 150)
BUTTER = (255, 205, 60)
BUTTER_DARK = (224, 168, 30)
BUTTER_WRAPPER = (214, 58, 58)
CAP = (30, 46, 74)
CAP_BRIM = (18, 30, 52)
CAKE = (94, 58, 32)
CAKE_DARK = (70, 40, 22)
FROST = (255, 214, 222)
FROST_DARK = (232, 168, 182)
CRUMB = (120, 78, 44)
PLATE = (226, 234, 238)
INK = (24, 24, 28)
WHITE = (255, 255, 255)
MILK = (240, 244, 246)
MILK_BLUE = (90, 140, 190)
EGG = (250, 240, 210)
JAR_GREEN = (120, 170, 90)
JAM = (178, 52, 74)

FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def rr(draw, box, radius, **kw):
    """Rounded rectangle."""
    draw.rounded_rectangle(box, radius=radius, **kw)


def eye(draw, cx, cy, r, look_dx=0, look_dy=0, worried=False):
    """A wide, caught-in-the-act eye."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=WHITE,
                 outline=INK, width=2)
    px, py = cx + look_dx, cy + look_dy
    draw.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45],
                 fill=INK)
    draw.ellipse([px - r * 0.18, py - r * 0.28, px + r * 0.12, py + r * 0.02],
                 fill=WHITE)
    if worried:
        # raised, worried eyebrow
        draw.arc([cx - r - 4, cy - r - 12, cx + r + 4, cy + r - 2],
                 start=200, end=340, fill=INK, width=3)


def draw_background(img):
    """Dark fridge interior, back wall, two shelves, warm light halo."""
    draw = ImageDraw.Draw(img)
    # Vertical gradient, top to bottom.
    for y in range(H):
        t = y / (H - 1)
        col = tuple(int(DEEP_TOP[i] + (DEEP_BOT[i] - DEEP_TOP[i]) * t)
                    for i in range(3))
        draw.line([(0, y), (W, y)], fill=col)
    # Back wall panel.
    rr(draw, [70, 60, W - 70, H - 60], 36, fill=WALL, outline=WALL_EDGE,
       width=4)
    # Cool moon-ish wash from the top-left (the fridge light is off-centre).
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for r, a in ((430, 26), (330, 34), (230, 46), (140, 60)):
        od.ellipse([512 - r, 120 - r, 512 + r, 120 + r],
                   fill=(255, 220, 140, a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay)
              .convert("RGB"), (0, 0))


def draw_light(img):
    """The fridge light: a glowing bulb hanging top-centre."""
    draw = ImageDraw.Draw(img)
    # Cord.
    draw.line([(512, 60), (512, 108)], fill=(10, 20, 30), width=6)
    # Halo rings.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    for r, a in ((120, 30), (85, 55), (55, 90)):
        od.ellipse([512 - r, 132 - r, 512 + r, 132 + r],
                   fill=(255, 222, 140, a))
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay)
              .convert("RGB"), (0, 0))
    draw = ImageDraw.Draw(img)
    # Socket + bulb.
    rr(draw, [492, 100, 532, 128], 6, fill=(60, 66, 72))
    draw.ellipse([478, 122, 546, 190], fill=GLOW, outline=(255, 240, 190),
                 width=3)
    draw.ellipse([496, 136, 528, 168], fill=GLOW_SOFT)


def draw_clock(draw):
    """Tiny wall clock reading 3:00 -- the only text in the image."""
    font = ImageFont.truetype(FONT_PATH, 34)
    rr(draw, [800, 92, 928, 150], 12, fill=(10, 24, 34),
       outline=(90, 140, 170), width=3)
    draw.text((864, 121), "3:00", font=font, fill=(140, 230, 190),
              anchor="mm")


def draw_shelf(draw, y):
    """A glass shelf bar with a highlight."""
    rr(draw, [70, y, W - 70, y + 26], 10, fill=SHELF)
    draw.line([(78, y + 5), (W - 78, y + 5)], fill=SHELF_EDGE, width=3)


def draw_milk_carton(draw):
    """A milk carton dozing on the top shelf (background character)."""
    x0, y0 = 150, 300
    # Body.
    rr(draw, [x0, y0, x0 + 110, y0 + 170], 10, fill=MILK,
       outline=(180, 190, 198), width=3)
    # Gable top.
    draw.polygon([(x0, y0), (x0 + 110, y0), (x0 + 88, y0 - 42),
                  (x0 + 22, y0 - 42)], fill=MILK,
                 outline=(180, 190, 198))
    draw.line([(x0 + 22, y0 - 42), (x0 + 88, y0 - 42)],
              fill=(150, 160, 170), width=4)
    # Label band.
    draw.rectangle([x0, y0 + 60, x0 + 110, y0 + 118], fill=MILK_BLUE)
    draw.ellipse([x0 + 38, y0 + 72, x0 + 72, y0 + 106], fill=WHITE)
    # Closed, sleeping eyes (two little curves) and a small "z".
    draw.arc([x0 + 26, y0 + 26, x0 + 48, y0 + 44], start=200, end=340,
             fill=INK, width=3)
    draw.arc([x0 + 62, y0 + 26, x0 + 84, y0 + 44], start=200, end=340,
             fill=INK, width=3)
    font = ImageFont.truetype(FONT_PATH, 26)
    draw.text((x0 + 118, y0 - 30), "z", font=font, fill=(170, 200, 220))
    draw.text((x0 + 132, y0 - 58), "z", font=font, fill=(140, 175, 200))


def draw_eggs(draw):
    """An egg carton on the top shelf, eggs peeking out, watching."""
    x0, y0 = 700, 330
    rr(draw, [x0, y0 + 60, x0 + 210, y0 + 140], 12, fill=(206, 178, 132),
       outline=(160, 132, 92), width=3)
    for i, ex in enumerate((x0 + 22, x0 + 92, x0 + 162)):
        draw.ellipse([ex, y0, ex + 52, y0 + 74], fill=EGG,
                     outline=(200, 184, 150), width=2)
        # One eye each, all staring at the scene below.
        draw.ellipse([ex + 16, y0 + 26, ex + 30, y0 + 40], fill=INK)
        draw.ellipse([ex + 19, y0 + 29, ex + 25, y0 + 35], fill=WHITE)


def draw_jars(draw):
    """Background jars: pickles (left) and jam (right), framing the scene."""
    # Pickle jar, top shelf left of the light.
    rr(draw, [330, 330, 420, 470], 14, fill=(190, 210, 200),
       outline=(140, 165, 150), width=3)
    rr(draw, [338, 330, 412, 352], 8, fill=(120, 130, 120))
    for i, (jx, jy) in enumerate(((352, 380), (378, 400), (356, 420))):
        draw.ellipse([jx, jy, jx + 34, jy + 44], fill=JAR_GREEN,
                     outline=(70, 110, 50), width=2)
        draw.line([(jx + 8, jy + 14), (jx + 26, jy + 14)], fill=(70, 110, 50),
                  width=2)
        draw.line([(jx + 8, jy + 26), (jx + 26, jy + 26)], fill=(70, 110, 50),
                  width=2)
    # Jam jar, bottom shelf far right.
    rr(draw, [920, 660, 986, 800], 12, fill=(200, 120, 130),
       outline=(150, 80, 90), width=3)
    rr(draw, [926, 660, 980, 680], 6, fill=(90, 60, 60))
    rr(draw, [936, 710, 970, 760], 6, fill=JAM)


def draw_butter(img):
    """The night-shift butter guard, torch in hand, on the left."""
    draw = ImageDraw.Draw(img)
    x0, y0 = 150, 560          # body top-left
    bw, bh = 130, 250
    # Dish.
    draw.ellipse([x0 - 22, y0 + bh - 6, x0 + bw + 22, y0 + bh + 34],
                 fill=PLATE, outline=(180, 188, 194), width=3)
    # Body: a standing stick of butter.
    rr(draw, [x0, y0, x0 + bw, y0 + bh], 22, fill=BUTTER,
       outline=BUTTER_DARK, width=4)
    # Wrapper band with the butter's name.
    draw.rectangle([x0, y0 + 150, x0 + bw, y0 + 200], fill=BUTTER_WRAPPER)
    font = ImageFont.truetype(FONT_PATH, 22)
    draw.text((x0 + bw // 2, y0 + 175), "BUTTER", font=font,
              fill=WHITE, anchor="mm")
    # Soft shading on the body's right edge.
    draw.rectangle([x0 + bw - 18, y0 + 24, x0 + bw - 6, y0 + bh - 24],
                   fill=(255, 224, 120))
    # Face: stern guard eyes + flat mouth.
    eye(draw, x0 + 42, y0 + 78, 13, look_dx=5)
    eye(draw, x0 + 88, y0 + 78, 13, look_dx=5)
    draw.line([(x0 + 48, y0 + 116), (x0 + 82, y0 + 116)], fill=INK, width=4)
    # Guard's cap.
    rr(draw, [x0 - 8, y0 - 34, x0 + bw + 8, y0 + 6], 14, fill=CAP)
    draw.rectangle([x0 - 16, y0 - 6, x0 + bw + 16, y0 + 10], fill=CAP_BRIM)
    # Tiny cap badge (a star).
    cx, cy = x0 + bw // 2, y0 - 14
    draw.polygon([(cx, cy - 9), (cx + 3, cy - 3), (cx + 9, cy - 2),
                  (cx + 4, cy + 3), (cx + 6, cy + 9), (cx, cy + 5),
                  (cx - 6, cy + 9), (cx - 4, cy + 3), (cx - 9, cy - 2),
                  (cx - 3, cy - 3)], fill=(255, 210, 80))
    # Arm reaching right, holding the torch.
    draw.line([(x0 + bw - 6, y0 + 130), (x0 + bw + 52, y0 + 118)],
              fill=BUTTER_DARK, width=14)
    draw.ellipse([x0 + bw + 44, y0 + 104, x0 + bw + 66, y0 + 126],
                 fill=BUTTER, outline=BUTTER_DARK, width=3)
    # Torch: small cylinder pointing right.
    tx, ty = x0 + bw + 62, y0 + 112
    rr(draw, [tx, ty - 10, tx + 52, ty + 10], 8, fill=(70, 76, 84),
       outline=(40, 44, 50), width=2)
    draw.ellipse([tx + 48, ty - 12, tx + 60, ty + 12], fill=GLOW,
                 outline=(255, 240, 190), width=2)
    # Beam: a warm cone of light from the torch to the cake.
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.polygon([(tx + 56, ty - 8), (tx + 56, ty + 8), (700, 668),
                (700, 832)], fill=BEAM + (150,))
    od.polygon([(tx + 56, ty - 4), (tx + 56, ty + 4), (700, 700),
                (700, 800)], fill=BEAM + (200,))
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay)
              .convert("RGB"), (0, 0))


def draw_cake(img):
    """The chocolate cake, caught mid-bite, on the right."""
    draw = ImageDraw.Draw(img)
    x0, y0 = 620, 600          # cake body top-left
    cw, ch = 280, 190
    # Plate.
    draw.ellipse([x0 - 40, y0 + ch - 10, x0 + cw + 40, y0 + ch + 46],
                 fill=PLATE, outline=(180, 188, 194), width=3)
    # Cake body.
    rr(draw, [x0, y0, x0 + cw, y0 + ch], 26, fill=CAKE,
       outline=CAKE_DARK, width=4)
    # Frosting top with drips.
    draw.rectangle([x0, y0, x0 + cw, y0 + 52], fill=FROST)
    for dx in (30, 90, 150, 210, 255):
        draw.ellipse([x0 + dx, y0 + 40, x0 + dx + 26, y0 + 78],
                     fill=FROST)
    draw.line([(x0, y0 + 52), (x0 + cw, y0 + 52)], fill=FROST_DARK, width=3)
    # The bite: a big chunk missing from the top-right, crumbs everywhere.
    draw.pieslice([x0 + cw - 118, y0 - 56, x0 + cw + 56, y0 + 118],
                  start=300, end=60, fill=DEEP_TOP)
    draw.arc([x0 + cw - 118, y0 - 56, x0 + cw + 56, y0 + 118],
             start=300, end=60, fill=CAKE_DARK, width=5)
    # Crumbs knocked loose by the bite, stuck to the frosting edge.
    for cx, cy in ((x0 + cw - 96, y0 + 8), (x0 + cw - 78, y0 + 30),
                   (x0 + cw - 58, y0 + 4)):
        draw.ellipse([cx, cy, cx + 11, cy + 9], fill=CRUMB)
    # Crumbs: on the plate, on the shelf, one stuck to the cake's cheek.
    crumb_spots = [(560, 806), (590, 822), (640, 812), (700, 828),
                   (760, 816), (860, 806), (880, 830), (540, 780),
                   (905, 780), (668, 700), (700, 664)]
    for cx, cy in crumb_spots:
        draw.ellipse([cx, cy, cx + 12, cy + 9], fill=CRUMB)
    # Fork stuck in the top, leaning guilty.
    draw.line([(x0 + 56, y0 - 64), (x0 + 98, y0 + 34)], fill=(208, 214, 220),
              width=9)
    draw.line([(x0 + 44, y0 - 76), (x0 + 56, y0 - 64)], fill=(208, 214, 220),
              width=7)
    draw.line([(x0 + 54, y0 - 78), (x0 + 66, y0 - 66)], fill=(208, 214, 220),
              width=7)
    draw.line([(x0 + 64, y0 - 80), (x0 + 76, y0 - 68)], fill=(208, 214, 220),
              width=7)
    # Face: two wide eyes staring into the beam, open guilty mouth.
    eye(draw, x0 + 96, y0 + 118, 17, look_dx=-8, worried=True)
    eye(draw, x0 + 172, y0 + 118, 17, look_dx=-8, worried=True)
    draw.ellipse([x0 + 118, y0 + 148, x0 + 152, y0 + 172], fill=(60, 20, 16),
                 outline=INK, width=2)
    # A crumb stuck on the cheek + a sweat drop.
    draw.ellipse([x0 + 196, y0 + 150, x0 + 208, y0 + 159], fill=CRUMB)
    draw.polygon([(x0 + 236, y0 + 78), (x0 + 226, y0 + 98),
                  (x0 + 246, y0 + 98)], fill=(170, 210, 235))
    draw.ellipse([x0 + 226, y0 + 90, x0 + 246, y0 + 106],
                 fill=(170, 210, 235))


def draw_foreground(img):
    """Soft shadow under the main shelf scene + vignette."""
    overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    od = ImageDraw.Draw(overlay)
    od.ellipse([120, 830, 950, 900], fill=(0, 0, 0, 70))
    # Vignette corners.
    for r, a in ((760, 18), (700, 12)):
        od.ellipse([-r // 2, -r // 2, W + r // 2, H + r // 2],
                   outline=(0, 0, 0, a), width=90)
    img.paste(Image.alpha_composite(img.convert("RGBA"), overlay)
              .convert("RGB"), (0, 0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=OUT, help="output PNG path")
    args = parser.parse_args()

    img = Image.new("RGB", (W, H), DEEP_TOP)
    draw_background(img)
    draw_light(img)
    draw = ImageDraw.Draw(img)
    draw_clock(draw)
    # Top shelf (y=470) holds the sleeping milk, the pickles, the eggs.
    draw_shelf(draw, 470)
    draw_milk_carton(draw)
    draw_jars(draw)
    draw_eggs(draw)
    # Bottom shelf (y=850) is the crime scene.
    draw_shelf(draw, 850)
    draw_butter(img)
    draw_cake(img)
    draw_foreground(img)

    img.save(args.out, format="PNG")
    with open(args.out, "rb") as fh:
        digest = hashlib.sha256(fh.read()).hexdigest()
    print(f"wrote {args.out} ({W}x{H}) sha256={digest}")


if __name__ == "__main__":
    main()
