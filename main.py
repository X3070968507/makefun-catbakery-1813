#!/usr/bin/env python3
"""A cat secretly running a Christmas bakery.

Stdlib-only rasterizer (zlib/struct PNG) drawing a warm storybook scene:
a chef-hat cat caught mid-shift in a glowing festive bakery at night,
one paw raised in a "shh", tray of gingerbread in the other, ovens lit,
flour-dusted counter, Christmas tree, garlands and a snowy window.
Writes /output/entry.png (MAKEFUN_OUTPUT_DIR) at 1024x1024.
"""
import math
import os
import random
import struct
import zlib

W = H = 1024
buf = bytearray(W * H * 3)


def clamp(v):
    return 0 if v < 0 else 255 if v > 255 else int(v)


def blend(c, a):
    return c, a


def px(x, y, color, alpha=1.0):
    if 0 <= x < W and 0 <= y < H:
        i = (y * W + x) * 3
        if alpha >= 1.0:
            buf[i], buf[i + 1], buf[i + 2] = color
        else:
            buf[i] = clamp(buf[i] * (1 - alpha) + color[0] * alpha)
            buf[i + 1] = clamp(buf[i + 1] * (1 - alpha) + color[1] * alpha)
            buf[i + 2] = clamp(buf[i + 2] * (1 - alpha) + color[2] * alpha)


def rect(x0, y0, x1, y1, color, alpha=1.0):
    for y in range(max(0, int(y0)), min(H, int(y1))):
        for x in range(max(0, int(x0)), min(W, int(x1))):
            px(x, y, color, alpha)


def ellipse(cx, cy, rx, ry, color, alpha=1.0):
    for y in range(max(0, int(cy - ry)), min(H, int(cy + ry) + 1)):
        t = (y - cy) / ry if ry else 0
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(max(0.0, 1 - t * t))
        for x in range(max(0, int(cx - dx)), min(W, int(cx + dx) + 1)):
            px(x, y, color, alpha)


def circle(cx, cy, r, color, alpha=1.0):
    ellipse(cx, cy, r, r, color, alpha)


def ring(cx, cy, r, thick, color, alpha=1.0):
    for y in range(max(0, int(cy - r - thick)), min(H, int(cy + r + thick) + 1)):
        for x in range(max(0, int(cx - r - thick)), min(W, int(cx + r + thick) + 1)):
            d = math.hypot(x - cx, y - cy)
            if abs(d - r) <= thick / 2:
                px(x, y, color, alpha)


def polygon(points, color, alpha=1.0):
    ys = [p[1] for p in points]
    for y in range(max(0, int(min(ys))), min(H, int(max(ys)) + 1)):
        nodes = []
        n = len(points)
        for i in range(n):
            x1, y1 = points[i]
            x2, y2 = points[(i + 1) % n]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            for x in range(max(0, int(nodes[i])), min(W, int(nodes[i + 1]) + 1)):
                px(x, y, color, alpha)


def line(x0, y0, x1, y1, thick, color, alpha=1.0):
    steps = max(2, int(math.hypot(x1 - x0, y1 - y0) * 2))
    for i in range(steps + 1):
        t = i / steps
        circle(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t, thick / 2, color, alpha)


def rrect(x0, y0, x1, y1, r, color, alpha=1.0):
    rect(x0 + r, y0, x1 - r, y1, color, alpha)
    rect(x0, y0 + r, x1, y1 - r, color, alpha)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r), (x0 + r, y1 - r), (x1 - r, y1 - r)):
        circle(cx, cy, r, color, alpha)


def gradient(y0, y1, top, bottom, x0=0, x1=W):
    for y in range(max(0, y0), min(H, y1)):
        t = (y - y0) / max(1, y1 - y0)
        c = tuple(clamp(top[i] + (bottom[i] - top[i]) * t) for i in range(3))
        rect(x0, y, x1, y + 1, c)


# --- tiny 5x7 bitmap font (only glyphs the signs need) ---
FONT = {
    "A": [0x3F, 0x48, 0x48, 0x48, 0x3F], "B": [0x7F, 0x49, 0x49, 0x49, 0x36],
    "C": [0x3E, 0x41, 0x41, 0x41, 0x22], "D": [0x7F, 0x41, 0x41, 0x22, 0x1C],
    "E": [0x7F, 0x49, 0x49, 0x49, 0x41], "F": [0x7F, 0x48, 0x48, 0x48, 0x40],
    "G": [0x3E, 0x41, 0x49, 0x49, 0x7A], "H": [0x7F, 0x08, 0x08, 0x08, 0x7F],
    "I": [0x00, 0x41, 0x7F, 0x41, 0x00], "K": [0x7F, 0x08, 0x14, 0x22, 0x41],
    "L": [0x7F, 0x01, 0x01, 0x01, 0x01], "M": [0x7F, 0x20, 0x10, 0x20, 0x7F],
    "N": [0x7F, 0x10, 0x08, 0x04, 0x7F], "O": [0x3E, 0x41, 0x41, 0x41, 0x3E],
    "P": [0x7F, 0x48, 0x48, 0x48, 0x30], "R": [0x7F, 0x48, 0x4C, 0x4A, 0x39],
    "S": [0x31, 0x49, 0x49, 0x49, 0x46], "T": [0x40, 0x40, 0x7F, 0x40, 0x40],
    "U": [0x7E, 0x01, 0x01, 0x01, 0x7E], "W": [0x7E, 0x01, 0x0E, 0x01, 0x7E],
    "Y": [0x70, 0x08, 0x07, 0x08, 0x70], " ": [0, 0, 0, 0, 0],
    ".": [0, 0, 1, 0, 0], "!": [0, 0, 0x7D, 0, 0], "'": [0, 0x60, 0x60, 0, 0],
    "-": [8, 8, 8, 8, 8],
}


def text(s, cx, y, scale, color, alpha=1.0):
    w = len(s) * 6 * scale - scale
    x = cx - w // 2
    for ch in s.upper():
        glyph = FONT.get(ch, FONT[" "])
        for col, bits in enumerate(glyph):
            for row in range(7):
                if bits & (1 << (6 - row)):
                    rect(x + col * scale, y + row * scale,
                         x + (col + 1) * scale, y + (row + 1) * scale, color, alpha)
        x += 6 * scale


def star(cx, cy, r, color, alpha=1.0):
    pts = []
    for i in range(10):
        ang = -math.pi / 2 + i * math.pi / 5
        rad = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
    polygon(pts, color, alpha)


def glow(cx, cy, r, color, strength=0.35):
    for i in range(6, 0, -1):
        circle(cx, cy, r * i / 6, color, strength / 6)


# palette
INK = (43, 26, 32)
CREAM = (255, 243, 214)
GOLD = (255, 190, 70)
RED = (190, 42, 48)
GREEN = (34, 110, 66)
WOOD = (122, 72, 40)
WOOD_D = (84, 46, 26)
CAT = (242, 150, 64)
CAT_D = (205, 105, 38)
CAT_L = (255, 214, 160)


def draw_room(rng):
    gradient(0, 760, (58, 34, 52), (122, 62, 52))          # warm night wall
    gradient(760, H, (96, 54, 34), (60, 32, 22))            # floor
    for x in range(0, W, 128):                              # floor boards
        line(x, 760, x - 90, H, 4, (40, 22, 16), 0.5)
    for y in (820, 900, 970):
        line(0, y, W, y, 3, (40, 22, 16), 0.35)
    # rug
    ellipse(512, 940, 380, 62, (140, 40, 48))
    ellipse(512, 940, 330, 48, (170, 62, 58))
    ellipse(512, 940, 270, 34, (140, 40, 48))
    # wallpaper dots
    for _ in range(260):
        circle(rng.uniform(0, W), rng.uniform(0, 740), rng.uniform(1.5, 3.5),
               (255, 210, 150), 0.10)


def draw_window(rng):
    # arched snowy window, right of centre behind tree
    rrect(700, 70, 960, 420, 90, WOOD_D)
    rrect(716, 86, 944, 404, 78, (24, 38, 78))
    gradient(86, 404, (18, 30, 70), (52, 74, 128), 716, 944)
    circle(872, 150, 38, (255, 244, 200))                   # moon
    circle(856, 140, 34, (30, 44, 92))
    for _ in range(90):                                     # snow / stars
        circle(rng.uniform(725, 935), rng.uniform(95, 395), rng.uniform(1.5, 4),
               (255, 255, 255), rng.uniform(0.5, 1.0))
    ellipse(830, 410, 130, 34, (235, 242, 255))             # snowdrift sill
    line(830, 90, 830, 400, 12, WOOD_D)
    line(720, 245, 940, 245, 12, WOOD_D)
    # wreath on window
    ring(830, 245, 52, 26, GREEN)
    for i in range(14):
        a = i * 2 * math.pi / 14
        circle(830 + 52 * math.cos(a), 245 + 52 * math.sin(a), 7, RED)
    circle(830, 300, 10, GOLD)


def draw_oven():
    # brick oven, left, glowing
    rrect(36, 300, 330, 790, 26, (104, 52, 44))
    rng = random.Random(7)
    for y in range(320, 780, 44):
        line(44, y, 322, y, 4, (70, 34, 30), 0.7)
        for x in range(60 + (y // 44 % 2) * 40, 320, 80):
            line(x, y, x, y + 40, 4, (70, 34, 30), 0.7)
    rrect(36, 268, 330, 322, 18, WOOD_D)                    # mantel
    # arched mouth
    ellipse(183, 520, 112, 150, (30, 16, 14))
    rect(71, 520, 295, 690, (30, 16, 14))
    glow(183, 590, 150, (255, 140, 40), 0.5)
    ellipse(183, 600, 92, 96, (255, 122, 30))
    ellipse(183, 630, 70, 66, (255, 176, 52))
    ellipse(183, 660, 44, 40, (255, 222, 110))
    for i, (fx, fh) in enumerate(((128, 90), (168, 130), (208, 105), (240, 75))):
        polygon([(fx - 20, 680), (fx, 680 - fh), (fx + 20, 680)],
                (255, 150 + i * 18, 40), 0.9)
    rect(92, 668, 274, 688, (52, 28, 18))                   # logs
    rect(110, 646, 256, 664, (66, 36, 20))
    # bread inside on a peel
    for bx in (130, 183, 236):
        ellipse(bx, 560, 30, 18, (232, 168, 88))
        line(bx - 14, 552, bx + 14, 552, 4, (190, 120, 54))
    # chimney smoke curls + stockings on mantel
    for i in range(5):
        ring(120 + i * 16, 240 - i * 34, 16 + i * 5, 7, (230, 225, 235), 0.35)
    for sx, col in ((90, RED), (183, GREEN), (276, RED)):
        polygon([(sx - 20, 322), (sx + 20, 322), (sx + 20, 386),
                 (sx + 44, 404), (sx + 30, 430), (sx - 20, 404)], col)
        rect(sx - 20, 322, sx + 20, 342, CREAM)


def draw_shelves(rng):
    # shelves with jars, cakes, bread (upper left-centre)
    for sy in (150, 262):
        rect(370, sy + 74, 690, sy + 90, WOOD)
        rect(370, sy + 90, 690, sy + 98, WOOD_D)
    # jars top shelf
    for jx, col in ((400, (220, 70, 70)), (462, (245, 190, 80)),
                    (524, (120, 190, 110)), (586, (240, 140, 170))):
        rrect(jx, sy0 := 168, jx + 44, 224, 8, col)
        rect(jx - 3, 156, jx + 47, 172, WOOD_D)
        rect(jx + 7, 180, jx + 15, 214, (255, 255, 255), 0.35)
    # little cakes lower shelf
    for cx, col in ((415, (255, 205, 220)), (500, (255, 240, 210)), (590, (190, 230, 200))):
        ellipse(cx, 330, 42, 12, (220, 220, 230))
        rect(cx - 34, 296, cx + 34, 330, col)
        ellipse(cx, 296, 34, 12, (255, 255, 255))
        circle(cx, 282, 9, RED)
        line(cx, 282, cx + 8, 268, 4, GREEN)
    # hanging sign
    line(430, 40, 470, 84, 5, INK)
    line(600, 40, 560, 84, 5, INK)
    rrect(372, 82, 658, 140, 14, (70, 40, 28))
    rrect(380, 90, 650, 132, 10, (255, 238, 200))
    text("SECRET BAKERY", 515, 100, 3, (140, 44, 40))


def draw_garland(rng):
    cols = [RED, GOLD, (90, 200, 140), (120, 180, 255), (255, 150, 200)]
    for sag_y, base in ((26, 0),):
        pts = []
        for x in range(-20, W + 21, 8):
            y = base + 34 + 46 * math.sin((x / W) * math.pi * 3) ** 2
            pts.append((x, y))
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            line(x1, y1, x2, y2, 7, GREEN)
        for i, (x, y) in enumerate(pts[::4]):
            glow(x, y + 14, 20, cols[i % len(cols)], 0.55)
            circle(x, y + 14, 8, cols[i % len(cols)])
            circle(x - 3, y + 11, 3, (255, 255, 255), 0.9)


def draw_tree(rng):
    cx = 878
    rect(cx - 20, 800, cx + 20, 880, WOOD_D)
    rrect(cx - 66, 862, cx + 66, 916, 12, (150, 44, 48))
    for i, (ty, tw) in enumerate(((300, 96), (420, 138), (550, 178), (680, 214))):
        polygon([(cx, ty - 130), (cx - tw, ty + 110), (cx + tw, ty + 110)],
                (26 + i * 6, 96 + i * 8, 58))
        for _ in range(26):                                 # needles
            nx = rng.uniform(cx - tw * 0.85, cx + tw * 0.85)
            ny = rng.uniform(ty - 60, ty + 100)
            line(nx, ny, nx + rng.uniform(-14, 14), ny + 16, 4, (52, 150, 88), 0.6)
    cols = [RED, GOLD, (255, 150, 200), (140, 210, 255), (255, 240, 180)]
    for i in range(46):
        ty = rng.uniform(240, 780)
        spread = 40 + (ty - 200) * 0.26
        x = cx + rng.uniform(-spread, spread)
        glow(x, ty, 16, cols[i % len(cols)], 0.5)
        circle(x, ty, 8, cols[i % len(cols)])
        circle(x - 3, ty - 3, 3, (255, 255, 255), 0.95)
    star(cx, 196, 34, GOLD)
    glow(cx, 196, 52, GOLD, 0.45)
    # gifts
    for gx, gy, col in ((760, 902, RED), (838, 924, GREEN), (928, 900, (70, 110, 190))):
        rrect(gx - 42, gy - 34, gx + 42, gy + 34, 8, col)
        rect(gx - 8, gy - 34, gx + 8, gy + 34, GOLD)
        rect(gx - 42, gy - 8, gx + 42, gy + 8, GOLD)


def draw_counter(rng):
    # long counter across the bottom centre, flour-dusted
    rect(150, 800, 760, 990, WOOD)
    for x in range(190, 760, 96):
        rrect(x, 850, x + 70, 950, 10, WOOD_D, 0.55)
    rect(128, 768, 782, 812, (168, 104, 62))                # top slab
    rect(128, 768, 782, 782, (205, 140, 92))
    for _ in range(420):                                    # flour dust
        circle(rng.uniform(145, 765), rng.uniform(772, 806),
               rng.uniform(1.5, 5), (255, 252, 244), rng.uniform(0.35, 0.95))
    ellipse(300, 792, 66, 13, (255, 252, 244), 0.9)         # flour pile
    ellipse(640, 794, 52, 11, (255, 252, 244), 0.85)
    # rolling pin
    line(196, 762, 330, 746, 30, (222, 176, 120))
    line(176, 765, 202, 762, 13, WOOD_D)
    line(326, 747, 356, 743, 13, WOOD_D)
    # bowl of icing + spoon
    ellipse(700, 756, 52, 30, (90, 140, 190))
    ellipse(700, 742, 52, 15, (255, 240, 248))
    line(716, 742, 762, 700, 10, (200, 205, 215))
    # cupcakes row
    for cx, col in ((430, (255, 170, 200)), (500, (170, 230, 200)), (570, (255, 220, 150))):
        polygon([(cx - 30, 742), (cx + 30, 742), (cx + 20, 782), (cx - 20, 782)], (196, 120, 70))
        ellipse(cx, 736, 34, 20, col)
        ellipse(cx, 720, 22, 15, col)
        circle(cx, 704, 8, RED)
    # CLOSED sign hanging on counter front (the secret!)
    line(420, 812, 452, 848, 5, INK)
    line(560, 812, 528, 848, 5, INK)
    rrect(408, 846, 572, 922, 12, (70, 40, 28))
    rrect(416, 854, 564, 914, 9, (255, 238, 200))
    text("CLOSED", 490, 866, 5, (150, 40, 40))
    text("SHH...", 490, 898, 2, (120, 80, 50))


def draw_cat():
    cx, cy = 505, 470                                       # head centre
    # tail curling round the counter, striped, tip up
    pts = [(640, 760), (720, 790), (768, 740), (752, 660), (700, 620)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        line(x1, y1, x2, y2, 46, CAT)
    for tx, ty in ((742, 762), (762, 700), (726, 640)):
        circle(tx, ty, 24, CAT_D, 0.75)
    circle(700, 618, 27, CAT_L)
    # body in apron
    ellipse(505, 700, 168, 178, CAT)
    polygon([(412, 596), (598, 596), (648, 852), (362, 852)], (255, 248, 235))
    polygon([(412, 596), (598, 596), (612, 660), (398, 660)], RED)   # scarf band
    rrect(452, 740, 558, 822, 14, (245, 232, 210))          # apron pocket
    line(452, 740, 558, 740, 6, (210, 190, 160))
    star(505, 782, 20, GOLD)                                # pocket star cookie
    for bx in (470, 505, 540):                              # buttons
        circle(bx, 628, 7, GOLD)
    # left arm holding tray out (viewer left)
    line(392, 660, 268, 612, 62, CAT)
    circle(258, 608, 38, CAT)
    ellipse(212, 576, 118, 22, (205, 210, 220))             # tray
    ellipse(212, 568, 118, 20, (235, 240, 248))
    for gx in (140, 212, 284):                              # gingerbread men
        circle(gx, 516, 19, (176, 106, 54))
        rrect(gx - 15, 532, gx + 15, 570, 10, (176, 106, 54))
        line(gx - 14, 542, gx - 34, 556, 13, (176, 106, 54))
        line(gx + 14, 542, gx + 34, 556, 13, (176, 106, 54))
        circle(gx - 7, 512, 3.5, CREAM)
        circle(gx + 7, 512, 3.5, CREAM)
        circle(gx, 544, 4, RED)
        circle(gx, 558, 4, GREEN)
    # ears
    polygon([(cx - 148, cy - 96), (cx - 168, cy - 238), (cx - 44, cy - 160)], CAT)
    polygon([(cx + 148, cy - 96), (cx + 168, cy - 238), (cx + 44, cy - 160)], CAT)
    polygon([(cx - 138, cy - 120), (cx - 148, cy - 204), (cx - 72, cy - 152)], (255, 170, 180))
    polygon([(cx + 138, cy - 120), (cx + 148, cy - 204), (cx + 72, cy - 152)], (255, 170, 180))
    # head
    ellipse(cx, cy, 178, 158, CAT)
    ellipse(cx, cy + 62, 108, 82, CAT_L)                    # muzzle patch
    for sx in (-120, -72, 72, 120):                         # forehead stripes
        line(cx + sx, cy - 148, cx + sx * 0.92, cy - 104, 15, CAT_D, 0.85)
    for sx, sy in ((-160, 8), (-152, 52), (160, 8), (152, 52)):
        line(cx + sx, cy + sy, cx + sx * 0.78, cy + sy + 8, 13, CAT_D, 0.8)
    # chef hat
    rect(cx - 118, cy - 196, cx + 118, cy - 138, (248, 248, 252))
    rect(cx - 118, cy - 152, cx + 118, cy - 138, (222, 226, 238))
    for hx, hr in ((-92, 62), (-34, 78), (34, 80), (94, 60)):
        circle(cx + hx, cy - 212, hr, (252, 252, 255))
    circle(cx, cy - 252, 66, (255, 255, 255))
    for hx in (-70, 0, 70):
        line(cx + hx, cy - 196, cx + hx, cy - 146, 6, (225, 230, 242))
    star(cx + 128, cy - 238, 20, GOLD)                      # hat star pin
    # flour smudge on cheek + nose
    ellipse(cx - 118, cy + 74, 34, 20, (255, 252, 244), 0.75)
    polygon([(cx - 17, cy + 34), (cx + 17, cy + 34), (cx, cy + 54)], (232, 96, 120))
    # mouth: small "o" of surprise behind the shh paw
    ellipse(cx + 44, cy + 86, 15, 19, (120, 50, 56))
    line(cx - 4, cy + 56, cx - 30, cy + 78, 6, INK)
    # wide caught-in-the-act eyes looking at viewer
    for ex in (cx - 72, cx + 72):
        ellipse(ex, cy - 26, 40, 48, (255, 255, 255))
        ellipse(ex, cy - 20, 27, 36, (58, 140, 84))
        ellipse(ex, cy - 20, 13, 27, (22, 30, 26))
        circle(ex - 11, cy - 42, 10, (255, 255, 255))
        circle(ex + 10, cy - 6, 5, (255, 255, 255), 0.9)
    line(cx - 112, cy - 92, cx - 40, cy - 104, 11, CAT_D)   # raised brows
    line(cx + 112, cy - 92, cx + 40, cy - 104, 11, CAT_D)
    ellipse(cx - 132, cy + 46, 30, 17, (255, 150, 150), 0.55)   # blush
    ellipse(cx + 132, cy + 46, 30, 17, (255, 150, 150), 0.55)
    # whiskers
    for side in (-1, 1):
        for i, dy in enumerate((-6, 14, 34)):
            line(cx + side * 92, cy + 52 + dy, cx + side * 212, cy + 34 + dy * 1.7,
                 5, (255, 250, 240), 0.9)
    # red neckerchief knot
    polygon([(cx - 34, 592), (cx + 34, 592), (cx, 656)], RED)
    circle(cx, 594, 15, (160, 30, 38))
    # right arm raised after the face: paw pressed to the mouth, "shh!"
    line(630, 690, 622, 584, 64, CAT)
    circle(618, 566, 42, CAT)
    circle(618, 566, 42, CAT_D, 0.0)
    for i in range(3):                                      # toe beans
        circle(598 + i * 20, 538, 9, (255, 170, 180))
    ellipse(618, 572, 17, 13, (255, 170, 180))
    text("SHH!", 742, 448, 3, (255, 238, 200))               # whispered aside


def draw_mice():
    # two tiny mouse helpers with a candy cane / flour sack
    for mx, my, flip in ((232, 928, 1), (700, 940, -1)):
        ellipse(mx, my, 44, 34, (168, 160, 172))
        circle(mx + flip * 40, my - 22, 27, (178, 170, 182))
        circle(mx + flip * 26, my - 46, 15, (178, 170, 182))
        circle(mx + flip * 26, my - 46, 8, (255, 190, 200))
        circle(mx + flip * 52, my - 28, 5, INK)
        circle(mx + flip * 66, my - 16, 6, (255, 150, 170))
        line(mx - flip * 42, my + 8, mx - flip * 96, my - 14, 7, (255, 180, 190))
        polygon([(mx - 20, my - 52), (mx + 20, my - 52), (mx, my - 96)], RED)  # santa hat
        circle(mx, my - 98, 10, (255, 255, 255))
        rect(mx - 22, my - 56, mx + 22, my - 44, (255, 255, 255))
    # candy cane held between them
    line(300, 900, 300, 792, 22, (255, 255, 255))
    for i in range(5):
        line(289, 880 - i * 22, 311, 868 - i * 22, 11, RED)
    ring(326, 792, 26, 19, (255, 255, 255))
    line(312, 772, 330, 786, 10, RED)
    line(344, 780, 352, 798, 10, RED)
    # flour sack
    rrect(612, 876, 676, 962, 18, (238, 226, 200))
    ellipse(644, 880, 32, 12, (255, 252, 244))
    text("FLOUR", 644, 912, 2, (150, 110, 70))



def draw_details(rng):
    """Storytelling pass: midnight clock, flour paw-prints, steam, counter lights."""
    # wall clock at midnight -- the secret shift nobody sees
    circle(168, 158, 74, WOOD_D)
    circle(168, 158, 62, (255, 244, 218))
    for i in range(12):
        a = i * math.pi / 6
        circle(168 + 50 * math.sin(a), 158 - 50 * math.cos(a), 5 if i % 3 else 7, INK)
    line(168, 158, 168, 112, 9, INK)                        # minute hand: 12
    line(168, 158, 176, 124, 11, RED)                       # hour hand: just past 12
    circle(168, 158, 8, GOLD)
    text("MIDNIGHT", 168, 248, 2, (255, 220, 170))
    # flour paw-prints trailing across the counter and floor
    for px_, py_, sc in ((368, 792, 1.0), (618, 798, 0.9), (252, 962, 1.2), (420, 986, 1.1)):
        ellipse(px_, py_, 13 * sc, 10 * sc, (255, 252, 244), 0.85)
        for dx in (-14, -5, 5, 14):
            circle(px_ + dx * sc, py_ - 13 * sc, 4.5 * sc, (255, 252, 244), 0.85)
    # steam curls over the fresh cupcakes and gingerbread tray
    for sx, sy in ((430, 676), (500, 668), (570, 676), (212, 452)):
        for i in range(4):
            ring(sx + (10 if i % 2 else -10), sy - i * 26, 11 + i * 3, 6,
                 (255, 250, 240), 0.38 - i * 0.07)
    # fairy lights strung along the counter front
    cols = [RED, GOLD, (90, 200, 140), (255, 150, 200)]
    pts = [(150 + i * 38, 830 + 12 * math.sin(i * 1.1)) for i in range(17)]
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        line(x1, y1, x2, y2, 4, GREEN)
    for i, (x, y) in enumerate(pts):
        glow(x, y + 9, 15, cols[i % 4], 0.5)
        circle(x, y + 9, 6, cols[i % 4])
    # scattered crumbs and a dropped star cookie by the mice
    for _ in range(60):
        circle(rng.uniform(160, 750), rng.uniform(784, 806), rng.uniform(1.5, 3.5),
               (196, 138, 76), 0.8)
    star(352, 956, 17, (222, 164, 92))
    star(352, 956, 10, (240, 196, 128))


def vignette():
    for y in range(H):
        for x in range(0, W, 4):
            d = math.hypot(x - 512, y - 500) / 760
            if d > 0.72:
                a = min(0.42, (d - 0.72) * 1.1)
                for dx in range(4):
                    px(x + dx, y, (20, 10, 18), a)
    glow(505, 520, 430, (255, 190, 110), 0.16)              # warm centre light


def write_png(path):
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += buf[y * W * 3:(y + 1) * W * 3]

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


def main():
    rng = random.Random(20261223)
    draw_room(rng)
    draw_window(rng)
    draw_shelves(rng)
    draw_oven()
    draw_tree(rng)
    draw_cat()
    draw_counter(rng)
    draw_mice()
    draw_details(rng)
    draw_garland(rng)
    vignette()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    size = write_png(os.path.join(out_dir, "entry.png"))
    print(f"entry.png {W}x{H} {size} bytes")


if __name__ == "__main__":
    main()
