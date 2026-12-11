#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

A program that writes ONE image: the inside of a fridge at 3 a.m.,
where the food is living its secret night life.

The joke: the butter is on night-shift patrol. Wearing a little guard's
cap and holding a torch, it sweeps a beam of light across the shelf --
and catches the chocolate cake red-handed, mid-bite, crumbs all over
its face, fork still stuck in it. One frame, one gag, readable at
thumbnail size.

Everything is drawn in code with the Python standard library only
(no Pillow, no third-party imports): a small software rasterizer
(rects, ellipses, polygons, thick lines, arcs, a tiny bitmap font)
plus a hand-rolled PNG encoder (zlib + struct). No external assets,
no network, no randomness. Running `python3 main.py` always writes
the exact same PNG bytes (fixed geometry, fixed palette).

The output goes to $MAKEFUN_OUTPUT_DIR when set (the grader sets it
to /output and runs from a read-only working directory), otherwise
to the current directory. The file is chmodded 0644 before exit.

Entry for make.fun's "One Image: The Fridge at 3 A.M." bounty.
"""

import argparse
import hashlib
import math
import os
import struct
import zlib

W, H = 1024, 1024
OUT_NAME = "fridge-3am.png"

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


# ---------------------------------------------------------------- canvas
class Canvas:
    """A plain RGB canvas with a small software rasterizer."""

    def __init__(self, w, h, bg):
        self.w = w
        self.h = h
        self.pix = bytearray(w * h * 3)
        r, g, b = bg
        for i in range(0, w * h * 3, 3):
            self.pix[i] = r
            self.pix[i + 1] = g
            self.pix[i + 2] = b

    def set(self, x, y, col):
        if 0 <= x < self.w and 0 <= y < self.h:
            i = (y * self.w + x) * 3
            self.pix[i] = col[0]
            self.pix[i + 1] = col[1]
            self.pix[i + 2] = col[2]

    def blend(self, x, y, col, alpha):
        """Blend col over the pixel with alpha 0..255."""
        if alpha <= 0 or not (0 <= x < self.w and 0 <= y < self.h):
            return
        if alpha >= 255:
            self.set(x, y, col)
            return
        i = (y * self.w + x) * 3
        a = alpha / 255.0
        self.pix[i] = int(self.pix[i] + (col[0] - self.pix[i]) * a + 0.5)
        self.pix[i + 1] = int(self.pix[i + 1] + (col[1] - self.pix[i + 1]) * a + 0.5)
        self.pix[i + 2] = int(self.pix[i + 2] + (col[2] - self.pix[i + 2]) * a + 0.5)

    def hline(self, x0, x1, y, col):
        if y < 0 or y >= self.h:
            return
        x0 = max(0, x0)
        x1 = min(self.w - 1, x1)
        i = (y * self.w + x0) * 3
        for _ in range(x1 - x0 + 1):
            self.pix[i] = col[0]
            self.pix[i + 1] = col[1]
            self.pix[i + 2] = col[2]
            i += 3

    def rect(self, x0, y0, x1, y1, col):
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            self.hline(x0, x1, y, col)

    def disc(self, cx, cy, r, col):
        """Filled circle (also used as the brush for thick lines)."""
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            self.hline(cx - dx, cx + dx, y, col)

    def disc_blend(self, cx, cy, r, col, alpha):
        r = int(r)
        for y in range(cy - r, cy + r + 1):
            dy = y - cy
            dx = int(math.sqrt(max(0, r * r - dy * dy)))
            for x in range(cx - dx, cx + dx + 1):
                self.blend(x, y, col, alpha)

    def ellipse(self, box, col, outline=None, width=1):
        """Filled ellipse over [x0, y0, x1, y1] (inclusive, Pillow-style)."""
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = int(rx * math.sqrt(1 - t * t))
            self.hline(int(cx - dx), int(cx + dx), y, col)
        if outline is not None:
            self.ellipse_outline(box, outline, width)

    def ellipse_outline(self, box, col, width=1):
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        steps = int(2 * math.pi * max(rx, ry)) + 8
        for s in range(steps + 1):
            a = 2 * math.pi * s / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, width // 2), col)

    def arc(self, box, start_deg, end_deg, col, width=1):
        """Ellipse arc, angles in degrees, 0 = 3 o'clock, clockwise."""
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        start = math.radians(start_deg)
        end = math.radians(end_deg)
        if end <= start:
            end += 2 * math.pi
        steps = max(8, int((end - start) * max(rx, ry)))
        for s in range(steps + 1):
            a = start + (end - start) * s / steps
            x = int(cx + rx * math.cos(a))
            y = int(cy + ry * math.sin(a))
            self.disc(x, y, max(1, width // 2), col)

    def polygon(self, points, col):
        """Filled polygon (even-odd scanline fill)."""
        pts = [(int(x), int(y)) for x, y in points]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                self.hline(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])), y, col)

    def polygon_blend(self, points, col, alpha):
        pts = [(int(x), int(y)) for x, y in points]
        if len(pts) < 3:
            return
        ys = [p[1] for p in pts]
        for y in range(max(0, min(ys)), min(self.h - 1, max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x0, y0 = pts[i]
                x1, y1 = pts[(i + 1) % n]
                if (y0 <= y < y1) or (y1 <= y < y0):
                    xs.append(x0 + (y - y0) * (x1 - x0) / (y1 - y0))
            xs.sort()
            for k in range(0, len(xs) - 1, 2):
                for x in range(int(math.ceil(xs[k])), int(math.floor(xs[k + 1])) + 1):
                    self.blend(x, y, col, alpha)

    def pieslice(self, box, start_deg, end_deg, col):
        """Filled ellipse sector, angles like arc()."""
        x0, y0, x1, y1 = [int(v) for v in box]
        cx = (x0 + x1) / 2.0
        cy = (y0 + y1) / 2.0
        rx = (x1 - x0) / 2.0
        ry = (y1 - y0) / 2.0
        if rx <= 0 or ry <= 0:
            return
        start = math.radians(start_deg) % (2 * math.pi)
        end = math.radians(end_deg) % (2 * math.pi)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            for x in range(max(0, x0), min(self.w, x1 + 1)):
                nx = (x - cx) / rx
                ny = (y - cy) / ry
                if nx * nx + ny * ny > 1:
                    continue
                a = math.atan2(y - cy, x - cx) % (2 * math.pi)
                if start <= end:
                    inside = start <= a <= end
                else:
                    inside = a >= start or a <= end
                if inside:
                    self.set(x, y, col)

    def rounded_rect(self, box, radius, col, outline=None, width=1):
        """Filled rounded rectangle; outline drawn as a stroked edge."""
        x0, y0, x1, y1 = [int(v) for v in box]
        r = int(radius)
        for y in range(max(0, y0), min(self.h, y1 + 1)):
            dy = 0
            if y < y0 + r:
                dy = (y0 + r) - y
            elif y > y1 - r:
                dy = y - (y1 - r)
            if dy >= r:
                continue
            dx = int(math.sqrt(max(0, r * r - dy * dy))) if dy else r
            if y0 + r <= y <= y1 - r:
                self.hline(x0, x1, y, col)
            else:
                self.hline(x0 + r - dx, x1 - r + dx, y, col)
        if outline is not None:
            # Stroke the four edges and the four corner arcs.
            for y in range(y0, y0 + width):
                self.hline(x0 + r, x1 - r, y, outline)
                self.hline(x0 + r, x1 - r, y1 - y + y0, outline)
            for x in range(x0, x0 + width):
                self.rect(x, y0 + r, x, y1 - r, outline)
                self.rect(x1 - x + x0, y0 + r, x1 - x + x0, y1 - r, outline)
            for (ccx, ccy, a0, a1) in ((x0 + r, y0 + r, 180, 270),
                                       (x1 - r, y0 + r, 270, 360),
                                       (x0 + r, y1 - r, 90, 180),
                                       (x1 - r, y1 - r, 0, 90)):
                self.arc([ccx - r, ccy - r, ccx + r, ccy + r],
                         a0, a1, outline, width)

    def line(self, x0, y0, x1, y1, col, width=1):
        """Thick line drawn as a chain of discs along the segment."""
        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        steps = max(1, int(dist * 2) + 1)
        rad = max(1, width // 2)
        for s in range(steps + 1):
            t = s / steps
            self.disc(int(x0 + dx * t), int(y0 + dy * t), rad, col)


# ---------------------------------------------------------------- bitmap font
# Tiny 5x7 bitmap font: only the characters this image needs.
# Each glyph is 7 rows of 5 bits, top row first.
FONT = {
    "0": ["01110", "10001", "10011", "10101", "11001", "10001", "01110"],
    "3": ["01110", "10001", "00001", "00110", "00001", "10001", "01110"],
    ":": ["00000", "00100", "00000", "00000", "00000", "00100", "00000"],
    "B": ["11110", "10001", "10001", "11110", "10001", "10001", "11110"],
    "U": ["10001", "10001", "10001", "10001", "10001", "10001", "01110"],
    "T": ["11111", "00100", "00100", "00100", "00100", "00100", "00100"],
    "E": ["11111", "10000", "10000", "11110", "10000", "10000", "11111"],
    "R": ["11110", "10001", "10001", "11110", "10100", "10010", "10001"],
    "z": ["00000", "00000", "11111", "00010", "00100", "01000", "11111"],
}


def draw_text(cv, cx, cy, text, scale, col):
    """Draw text centred on (cx, cy) with the bitmap font."""
    widths = [5 * scale + scale for _ in text]
    total = sum(widths) - scale
    x = cx - total // 2
    top = cy - (7 * scale) // 2
    for ch in text:
        glyph = FONT.get(ch)
        if glyph is None:
            x += 6 * scale
            continue
        for row, bits in enumerate(glyph):
            for col_i, bit in enumerate(bits):
                if bit == "1":
                    cv.rect(x + col_i * scale, top + row * scale,
                            x + col_i * scale + scale - 1,
                            top + row * scale + scale - 1, col)
        x += 6 * scale


# ---------------------------------------------------------------- PNG encoder
def write_png(path, cv):
    """Encode the canvas as a PNG (filter 0, zlib) and write it."""
    raw = bytearray()
    stride = cv.w * 3
    for y in range(cv.h):
        raw.append(0)
        raw += cv.pix[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        out = struct.pack(">I", len(data)) + tag + data
        out += struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        return out

    ihdr = struct.pack(">IIBBBBB", cv.w, cv.h, 8, 2, 0, 0, 0)
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", ihdr)
           + chunk(b"IDAT", zlib.compress(bytes(raw), 6))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    os.chmod(path, 0o644)
    return hashlib.sha256(png).hexdigest()


# ---------------------------------------------------------------- scene
def eye(cv, cx, cy, r, look_dx=0, look_dy=0, worried=False):
    """A wide, caught-in-the-act eye."""
    cv.ellipse([cx - r, cy - r, cx + r, cy + r], WHITE, outline=INK, width=2)
    px, py = cx + look_dx, cy + look_dy
    pr = int(r * 0.45)
    cv.ellipse([px - pr, py - pr, px + pr, py + pr], INK)
    hr = max(1, int(r * 0.18))
    cv.ellipse([px - hr, py - int(r * 0.28), px + hr, py + int(r * 0.02)], WHITE)
    if worried:
        cv.arc([cx - r - 4, cy - r - 12, cx + r + 4, cy + r - 2],
               200, 340, INK, width=3)


def draw_background(cv):
    """Dark fridge interior, back wall, warm light wash."""
    for y in range(H):
        t = y / (H - 1)
        col = tuple(int(DEEP_TOP[i] + (DEEP_BOT[i] - DEEP_TOP[i]) * t)
                    for i in range(3))
        cv.hline(0, W - 1, y, col)
    cv.rounded_rect([70, 60, W - 70, H - 60], 36, WALL,
                    outline=WALL_EDGE, width=4)
    # Cool moon-ish wash from the top-left (the fridge light is off-centre).
    for r, a in ((430, 26), (330, 34), (230, 46), (140, 60)):
        cv.disc_blend(512, 120, r, (255, 220, 140), a)


def draw_light(cv):
    """The fridge light: a glowing bulb hanging top-centre."""
    cv.line(512, 60, 512, 108, (10, 20, 30), width=6)
    for r, a in ((120, 30), (85, 55), (55, 90)):
        cv.disc_blend(512, 132, r, (255, 222, 140), a)
    cv.rounded_rect([492, 100, 532, 128], 6, (60, 66, 72))
    cv.ellipse([478, 122, 546, 190], GLOW, outline=(255, 240, 190), width=3)
    cv.ellipse([496, 136, 528, 168], GLOW_SOFT)


def draw_clock(cv):
    """Tiny wall clock reading 3:00 -- the only text in the image."""
    cv.rounded_rect([800, 92, 928, 150], 12, (10, 24, 34),
                    outline=(90, 140, 170), width=3)
    draw_text(cv, 864, 121, "3:00", 5, (140, 230, 190))


def draw_shelf(cv, y):
    """A glass shelf bar with a highlight."""
    cv.rounded_rect([70, y, W - 70, y + 26], 10, SHELF)
    cv.line(78, y + 5, W - 78, y + 5, SHELF_EDGE, width=3)


def draw_milk_carton(cv):
    """A milk carton dozing on the top shelf (background character)."""
    x0, y0 = 150, 300
    cv.rounded_rect([x0, y0, x0 + 110, y0 + 170], 10, MILK,
                    outline=(180, 190, 198), width=3)
    cv.polygon([(x0, y0), (x0 + 110, y0), (x0 + 88, y0 - 42),
                (x0 + 22, y0 - 42)], MILK)
    cv.line(x0 + 22, y0 - 42, x0 + 88, y0 - 42, (150, 160, 170), width=4)
    cv.line(x0, y0, x0 + 22, y0 - 42, (180, 190, 198), width=3)
    cv.line(x0 + 110, y0, x0 + 88, y0 - 42, (180, 190, 198), width=3)
    cv.rect(x0, y0 + 60, x0 + 110, y0 + 118, MILK_BLUE)
    cv.ellipse([x0 + 38, y0 + 72, x0 + 72, y0 + 106], WHITE)
    # Closed, sleeping eyes (two little curves) and a small "z".
    cv.arc([x0 + 26, y0 + 26, x0 + 48, y0 + 44], 200, 340, INK, width=3)
    cv.arc([x0 + 62, y0 + 26, x0 + 84, y0 + 44], 200, 340, INK, width=3)
    draw_text(cv, x0 + 124, y0 - 22, "z", 3, (170, 200, 220))
    draw_text(cv, x0 + 138, y0 - 50, "z", 3, (140, 175, 200))


def draw_eggs(cv):
    """An egg carton on the top shelf, eggs peeking out, watching."""
    x0, y0 = 700, 330
    cv.rounded_rect([x0, y0 + 60, x0 + 210, y0 + 140], 12, (206, 178, 132),
                    outline=(160, 132, 92), width=3)
    for ex in (x0 + 22, x0 + 92, x0 + 162):
        cv.ellipse([ex, y0, ex + 52, y0 + 74], EGG,
                   outline=(200, 184, 150), width=2)
        # One eye each, all staring at the scene below.
        cv.ellipse([ex + 16, y0 + 26, ex + 30, y0 + 40], INK)
        cv.ellipse([ex + 19, y0 + 29, ex + 25, y0 + 35], WHITE)


def draw_jars(cv):
    """Background jars: pickles (left) and jam (right), framing the scene."""
    # Pickle jar, top shelf left of the light.
    cv.rounded_rect([330, 330, 420, 470], 14, (190, 210, 200),
                    outline=(140, 165, 150), width=3)
    cv.rounded_rect([338, 330, 412, 352], 8, (120, 130, 120))
    for (jx, jy) in ((352, 380), (378, 400), (356, 420)):
        cv.ellipse([jx, jy, jx + 34, jy + 44], JAR_GREEN,
                   outline=(70, 110, 50), width=2)
        cv.line(jx + 8, jy + 14, jx + 26, jy + 14, (70, 110, 50), width=2)
        cv.line(jx + 8, jy + 26, jx + 26, jy + 26, (70, 110, 50), width=2)
    # Jam jar, bottom shelf far right.
    cv.rounded_rect([920, 660, 986, 800], 12, (200, 120, 130),
                    outline=(150, 80, 90), width=3)
    cv.rounded_rect([926, 660, 980, 680], 6, (90, 60, 60))
    cv.rounded_rect([936, 710, 970, 760], 6, JAM)


def draw_butter(cv):
    """The night-shift butter guard, torch in hand, on the left."""
    x0, y0 = 150, 560          # body top-left
    bw, bh = 130, 250
    # Dish.
    cv.ellipse([x0 - 22, y0 + bh - 6, x0 + bw + 22, y0 + bh + 34],
               PLATE, outline=(180, 188, 194), width=3)
    # Body: a standing stick of butter.
    cv.rounded_rect([x0, y0, x0 + bw, y0 + bh], 22, BUTTER,
                    outline=BUTTER_DARK, width=4)
    # Wrapper band with the butter's name.
    cv.rect(x0, y0 + 150, x0 + bw, y0 + 200, BUTTER_WRAPPER)
    draw_text(cv, x0 + bw // 2, y0 + 175, "BUTTER", 3, WHITE)
    # Soft shading on the body's right edge.
    cv.rect(x0 + bw - 18, y0 + 24, x0 + bw - 6, y0 + bh - 24,
            (255, 224, 120))
    # Face: stern guard eyes + flat mouth.
    eye(cv, x0 + 42, y0 + 78, 13, look_dx=5)
    eye(cv, x0 + 88, y0 + 78, 13, look_dx=5)
    cv.line(x0 + 48, y0 + 116, x0 + 82, y0 + 116, INK, width=4)
    # Guard's cap.
    cv.rounded_rect([x0 - 8, y0 - 34, x0 + bw + 8, y0 + 6], 14, CAP)
    cv.rect(x0 - 16, y0 - 6, x0 + bw + 16, y0 + 10, CAP_BRIM)
    # Tiny cap badge (a star).
    cx, cy = x0 + bw // 2, y0 - 14
    cv.polygon([(cx, cy - 9), (cx + 3, cy - 3), (cx + 9, cy - 2),
                (cx + 4, cy + 3), (cx + 6, cy + 9), (cx, cy + 5),
                (cx - 6, cy + 9), (cx - 4, cy + 3), (cx - 9, cy - 2),
                (cx - 3, cy - 3)], (255, 210, 80))
    # Arm reaching right, holding the torch.
    cv.line(x0 + bw - 6, y0 + 130, x0 + bw + 52, y0 + 118,
            BUTTER_DARK, width=14)
    cv.ellipse([x0 + bw + 44, y0 + 104, x0 + bw + 66, y0 + 126],
               BUTTER, outline=BUTTER_DARK, width=3)
    # Torch: small cylinder pointing right.
    tx, ty = x0 + bw + 62, y0 + 112
    cv.rounded_rect([tx, ty - 10, tx + 52, ty + 10], 8, (70, 76, 84),
                    outline=(40, 44, 50), width=2)
    cv.ellipse([tx + 48, ty - 12, tx + 60, ty + 12], GLOW,
               outline=(255, 240, 190), width=2)
    # Beam: a warm cone of light from the torch to the cake.
    cv.polygon_blend([(tx + 56, ty - 8), (tx + 56, ty + 8), (700, 668),
                      (700, 832)], BEAM, 150)
    cv.polygon_blend([(tx + 56, ty - 4), (tx + 56, ty + 4), (700, 700),
                      (700, 800)], BEAM, 200)


def draw_cake(cv):
    """The chocolate cake, caught mid-bite, on the right."""
    x0, y0 = 620, 600          # cake body top-left
    cw, ch = 280, 190
    # Plate.
    cv.ellipse([x0 - 40, y0 + ch - 10, x0 + cw + 40, y0 + ch + 46],
               PLATE, outline=(180, 188, 194), width=3)
    # Cake body.
    cv.rounded_rect([x0, y0, x0 + cw, y0 + ch], 26, CAKE,
                    outline=CAKE_DARK, width=4)
    # Frosting top with drips.
    cv.rect(x0, y0, x0 + cw, y0 + 52, FROST)
    for dx in (30, 90, 150, 210, 255):
        cv.ellipse([x0 + dx, y0 + 40, x0 + dx + 26, y0 + 78], FROST)
    cv.line(x0, y0 + 52, x0 + cw, y0 + 52, FROST_DARK, width=3)
    # The bite: a big chunk missing from the top-right, crumbs everywhere.
    cv.pieslice([x0 + cw - 118, y0 - 56, x0 + cw + 56, y0 + 118],
                300, 60, DEEP_TOP)
    cv.arc([x0 + cw - 118, y0 - 56, x0 + cw + 56, y0 + 118],
           300, 60, CAKE_DARK, width=5)
    # Crumbs knocked loose by the bite, stuck to the frosting edge.
    for cx, cy in ((x0 + cw - 96, y0 + 8), (x0 + cw - 78, y0 + 30),
                   (x0 + cw - 58, y0 + 4)):
        cv.ellipse([cx, cy, cx + 11, cy + 9], CRUMB)
    # Crumbs: on the plate, on the shelf, one stuck to the cake's cheek.
    crumb_spots = [(560, 806), (590, 822), (640, 812), (700, 828),
                   (760, 816), (860, 806), (880, 830), (540, 780),
                   (905, 780), (668, 700), (700, 664)]
    for cx, cy in crumb_spots:
        cv.ellipse([cx, cy, cx + 12, cy + 9], CRUMB)
    # Fork stuck in the top, leaning guilty.
    cv.line(x0 + 56, y0 - 64, x0 + 98, y0 + 34, (208, 214, 220), width=9)
    cv.line(x0 + 44, y0 - 76, x0 + 56, y0 - 64, (208, 214, 220), width=7)
    cv.line(x0 + 54, y0 - 78, x0 + 66, y0 - 66, (208, 214, 220), width=7)
    cv.line(x0 + 64, y0 - 80, x0 + 76, y0 - 68, (208, 214, 220), width=7)
    # Face: two wide eyes staring into the beam, open guilty mouth.
    eye(cv, x0 + 96, y0 + 118, 17, look_dx=-8, worried=True)
    eye(cv, x0 + 172, y0 + 118, 17, look_dx=-8, worried=True)
    cv.ellipse([x0 + 118, y0 + 148, x0 + 152, y0 + 172], (60, 20, 16),
               outline=INK, width=2)
    # A crumb stuck on the cheek + a sweat drop.
    cv.ellipse([x0 + 196, y0 + 150, x0 + 208, y0 + 159], CRUMB)
    cv.polygon([(x0 + 236, y0 + 78), (x0 + 226, y0 + 98),
                (x0 + 246, y0 + 98)], (170, 210, 235))
    cv.ellipse([x0 + 226, y0 + 90, x0 + 246, y0 + 106],
               (170, 210, 235))


def draw_foreground(cv):
    """Soft shadow under the main shelf scene + vignette."""
    for y in range(830, 901):
        for x in range(120, 951):
            nx = (x - 535) / 415.0
            ny = (y - 865) / 35.0
            if nx * nx + ny * ny <= 1:
                cv.blend(x, y, (0, 0, 0), 70)
    # Vignette: gently darken the corners so the centre reads first.
    for y in range(H):
        ny = (y - H / 2) / (H / 2)
        for x in range(W):
            nx = (x - W / 2) / (W / 2)
            d = nx * nx + ny * ny
            if d > 1.15:
                cv.blend(x, y, (0, 0, 0), min(48, int((d - 1.15) * 90)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default=None,
                        help="output PNG path (default: "
                             "$MAKEFUN_OUTPUT_DIR/fridge-3am.png, "
                             "or ./fridge-3am.png)")
    args = parser.parse_args()

    if args.out:
        out_path = args.out
    else:
        out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", ".")
        out_path = os.path.join(out_dir, OUT_NAME)

    cv = Canvas(W, H, DEEP_TOP)
    draw_background(cv)
    draw_light(cv)
    draw_clock(cv)
    # Top shelf (y=470) holds the sleeping milk, the pickles, the eggs.
    draw_shelf(cv, 470)
    draw_milk_carton(cv)
    draw_jars(cv)
    draw_eggs(cv)
    # Bottom shelf (y=850) is the crime scene.
    draw_shelf(cv, 850)
    draw_butter(cv)
    draw_cake(cv)
    draw_foreground(cv)

    digest = write_png(out_path, cv)
    print(f"wrote {out_path} ({W}x{H}) sha256={digest}")


if __name__ == "__main__":
    main()
