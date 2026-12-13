#!/usr/bin/env python3
"""One Image: The Cat Is Innocent.

A flat-vector cartoon drawn entirely with code: an orange tabby sits primly
under a spotlight, eyes closed in perfect serenity, wearing the goldfish
bowl on its head like an astronaut helmet. The goldfish swims beside its
cheek, wet pawprints lead from the empty side table to the cat, and a
small tilted halo completes the alibi.

Rendered at 2x and box-downsampled to 1024x1024 for clean edges.
Writes entry.png into MAKEFUN_OUTPUT_DIR (default /output).
"""

import math
import os
import struct
import zlib

S = 2                      # supersample factor
W = H = 1024 * S           # canvas, design space is 1024x1024
buf = bytearray(W * H * 3)


def _span(y, x0, x1, rgb, alpha):
    """Fill one horizontal span (canvas pixels) with optional blending."""
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    i = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 1.0:
        buf[i:i + n * 3] = bytes(rgb) * n
    else:
        r, g, b = rgb
        ia = 1.0 - alpha
        for k in range(i, i + n * 3, 3):
            buf[k] = int(r * alpha + buf[k] * ia)
            buf[k + 1] = int(g * alpha + buf[k + 1] * ia)
            buf[k + 2] = int(b * alpha + buf[k + 2] * ia)


def ellipse(cx, cy, rx, ry, rgb, alpha=1.0):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _span(y, int(cx - dx), int(cx + dx), rgb, alpha)


def circle(cx, cy, r, rgb, alpha=1.0):
    ellipse(cx, cy, r, r, rgb, alpha)


def polygon(points, rgb, alpha=1.0):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        nodes = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                nodes.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        nodes.sort()
        for i in range(0, len(nodes) - 1, 2):
            _span(y, int(nodes[i]), int(nodes[i + 1]), rgb, alpha)


def rrect(x0, y0, x1, y1, r, rgb, alpha=1.0):
    polygon([(x0 + r, y0), (x1 - r, y0), (x1, y0 + r), (x1, y1 - r),
              (x1 - r, y1), (x0 + r, y1), (x0, y1 - r), (x0, y0 + r)], rgb, alpha)
    ellipse(x0 + r, y0 + r, r, r, rgb, alpha)
    ellipse(x1 - r, y0 + r, r, r, rgb, alpha)
    ellipse(x0 + r, y1 - r, r, r, rgb, alpha)
    ellipse(x1 - r, y1 - r, r, r, rgb, alpha)


def stroke_path(points, width, rgb, alpha=1.0):
    """Thick polyline: stamp small circles along each segment."""
    r = width / 2
    for i in range(len(points) - 1):
        x1, y1 = points[i]
        x2, y2 = points[i + 1]
        steps = max(2, int(math.hypot(x2 - x1, y2 - y1) * S / 2))
        for k in range(steps + 1):
            t = k / steps
            circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t, r, rgb, alpha)


def arc(cx, cy, rx, ry, a0, a1, width, rgb, alpha=1.0, tilt=0.0):
    pts = []
    steps = max(8, int(abs(a1 - a0) * max(rx, ry) * S / 3))
    ct, st = math.cos(tilt), math.sin(tilt)
    for k in range(steps + 1):
        a = a0 + (a1 - a0) * k / steps
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * ct - y * st, cy + x * st + y * ct))
    stroke_path(pts, width, rgb, alpha)


def circle_segment(cx, cy, r, y_top, rgb, alpha):
    """Fill the part of a circle below y_top (the water in the bowl)."""
    cxp, cyp, rp = cx * S, cy * S, r * S
    for y in range(int(y_top * S), int(cyp + rp) + 1):
        t = (y - cyp) / rp
        if abs(t) > 1:
            continue
        dx = rp * math.sqrt(1 - t * t)
        _span(y, int(cxp - dx), int(cxp + dx), rgb, alpha)


# ---------------------------------------------------------------- palette
WALL_TOP = (18, 42, 66)
WALL_BOT = (10, 26, 42)
SPOT = (44, 92, 122)
FLOOR = (122, 79, 48)
FLOOR_DK = (96, 60, 36)
CAT = (242, 160, 61)
CAT_DK = (214, 118, 34)
CREAM = (253, 238, 218)
PINK = (244, 141, 155)
INK = (43, 30, 24)
WATER = (110, 205, 232)
GLASS = (207, 238, 247)
FISH = (255, 122, 41)
FISH_DK = (232, 88, 22)
GOLD = (255, 217, 77)
WOOD = (150, 102, 62)
WOOD_DK = (116, 76, 44)
WET = (70, 110, 140)

CX = 580          # cat centre x
HEAD_Y = 435      # cat head centre y
BOWL_R = 262


def background():
    for y in range(H):
        t = y / H
        rgb = tuple(int(WALL_TOP[i] + (WALL_BOT[i] - WALL_TOP[i]) * t)
                    for i in range(3))
        _span(y, 0, W - 1, rgb, 1.0)
    # spotlight cone
    polygon([(CX - 70, 0), (CX + 70, 0), (CX + 400, 880), (CX - 400, 880)],
            SPOT, 0.55)
    polygon([(CX - 40, 0), (CX + 40, 0), (CX + 300, 880), (CX - 300, 880)],
            SPOT, 0.45)
    # floor with planks
    polygon([(0, 852), (1024, 852), (1024, 1024), (0, 1024)], FLOOR)
    for i, y in enumerate(range(892, 1024, 44)):
        polygon([(0, y), (1024, y), (1024, y + 5), (0, y + 5)], FLOOR_DK)
    for x in range(90, 1024, 210):
        polygon([(x, 852), (x + 5, 852), (x - 26, 1024), (x - 31, 1024)],
                 FLOOR_DK)
    polygon([(0, 838), (1024, 838), (1024, 854), (0, 854)], (8, 20, 32))
    # pool of light on the floor
    ellipse(CX, 945, 380, 62, (255, 226, 160), 0.16)


def side_table():
    # the bowl's old home: small table, empty but for a wet ring
    polygon([(96, 600), (128, 600), (118, 880), (92, 880)], WOOD_DK)
    polygon([(268, 600), (300, 600), (306, 880), (280, 880)], WOOD_DK)
    ellipse(198, 588, 150, 34, WOOD)
    ellipse(198, 580, 150, 34, (172, 120, 76))
    arc(198, 578, 92, 20, 0, 2 * math.pi, 7, WET, 0.75)
    arc(198, 578, 70, 15, 0, 2 * math.pi, 4, WET, 0.45)


def pawprint(x, y, angle, scale=1.0):
    ca, sa = math.cos(angle), math.sin(angle)

    def rot(dx, dy):
        return (x + (dx * ca - dy * sa) * scale,
                y + (dx * sa + dy * ca) * scale)

    mx, my = rot(0, 6)
    ellipse(mx, my, 17 * scale, 13 * scale, WET, 0.8)
    for dx, dy in ((-20, -12), (0, -18), (20, -12)):
        tx, ty = rot(dx, dy)
        ellipse(tx, ty, 8 * scale, 10 * scale, WET, 0.8)


def paw_trail():
    # wet prints wandering from the table to the cat, getting fresher
    pawprint(262, 574, 0.5, 0.75)          # one left on the tabletop itself
    trail = [(222, 928, 1.2), (300, 884, 1.0), (366, 946, 1.3)]
    for i, (x, y, a) in enumerate(trail):
        pawprint(x, y, a, 1.05 + 0.1 * i)


def cat_body():
    # haunches and pear-shaped body
    ellipse(CX - 168, 872, 105, 92, CAT)
    ellipse(CX + 168, 872, 105, 92, CAT)
    ellipse(CX, 772, 205, 228, CAT)
    ellipse(CX, 812, 138, 168, CREAM)
    # side stripes
    for sx in (-1, 1):
        for i, yy in enumerate((700, 756, 812)):
            stroke_path([(CX + sx * (196 - i * 8), yy),
                         (CX + sx * (150 - i * 8), yy + 16)], 14, CAT_DK)
    # front legs pressed neatly together, paws side by side
    rrect(CX - 78, 748, CX - 6, 946, 34, CAT)
    rrect(CX + 6, 748, CX + 78, 946, 34, CAT)
    for sx in (-1, 1):
        for yy in (800, 852):
            stroke_path([(CX + sx * 70, yy), (CX + sx * 16, yy)], 11, CAT_DK)
        ellipse(CX + sx * 42, 950, 46, 24, CREAM)
        for dx in (-16, 0, 16):
            stroke_path([(CX + sx * 42 + dx, 938),
                         (CX + sx * 42 + dx, 954)], 5, CAT_DK)
    # tail wrapped around the front, cream tip tucked by the paws
    pts = []
    for k in range(41):
        t = k / 40
        a = -0.85 + t * 2.75
        pts.append((CX + 248 * math.cos(a), 912 + 58 * math.sin(a)))
    stroke_path(pts, 58, CAT)
    for t in (0.3, 0.48, 0.66):
        a = -0.85 + t * 2.75
        x, y = CX + 248 * math.cos(a), 912 + 58 * math.sin(a)
        stroke_path([(x, y - 24), (x, y + 24)], 13, CAT_DK)
    tx, ty = pts[-1]
    circle(tx, ty, 29, CREAM)


def cat_head():
    # ears first so the head circle overlaps their bases
    for sx in (-1, 1):
        polygon([(CX + sx * 62, HEAD_Y - 128), (CX + sx * 158, HEAD_Y - 232),
                 (CX + sx * 178, HEAD_Y - 78)], CAT)
        polygon([(CX + sx * 92, HEAD_Y - 118), (CX + sx * 146, HEAD_Y - 192),
                 (CX + sx * 156, HEAD_Y - 96)], PINK)
    circle(CX, HEAD_Y, 178, CAT)
    # forehead stripes
    for dx in (-52, 0, 52):
        stroke_path([(CX + dx, HEAD_Y - 168), (CX + dx, HEAD_Y - 112)],
                    15, CAT_DK)
    # cheek stripes
    for sx in (-1, 1):
        for i, yy in enumerate((HEAD_Y + 18, HEAD_Y + 56)):
            stroke_path([(CX + sx * 172, yy), (CX + sx * 118, yy + 10)],
                        13, CAT_DK)
    # cream muzzle
    ellipse(CX, HEAD_Y + 78, 98, 66, CREAM)
    # serene closed eyes: calm downward arcs
    for sx in (-1, 1):
        arc(CX + sx * 72, HEAD_Y - 22, 40, 30, math.radians(15),
            math.radians(165), 11, INK)
    # pink nose and the tiniest smug smile
    polygon([(CX - 17, HEAD_Y + 52), (CX + 17, HEAD_Y + 52),
             (CX, HEAD_Y + 74)], PINK)
    arc(CX - 20, HEAD_Y + 76, 20, 15, math.radians(10), math.radians(160),
        7, INK)
    arc(CX + 20, HEAD_Y + 76, 20, 15, math.radians(20), math.radians(170),
        7, INK)
    # whiskers, a little droopy from the damp
    for sx in (-1, 1):
        for i, dy in enumerate((-6, 14, 34)):
            stroke_path([(CX + sx * 66, HEAD_Y + 62 + dy),
                         (CX + sx * 196, HEAD_Y + 44 + dy + i * 10)], 6,
                        (255, 255, 255), 0.9)


def goldfish(x, y):
    # body, tail, fin; face turned to the viewer in mild alarm
    polygon([(x + 52, y), (x + 108, y - 44), (x + 108, y + 44)], FISH_DK)
    ellipse(x, y, 66, 46, FISH)
    ellipse(x + 6, y + 16, 44, 26, (255, 170, 92))
    polygon([(x - 2, y - 40), (x + 34, y - 66), (x + 44, y - 34)], FISH_DK)
    arc(x + 26, y, 26, 34, math.radians(100), math.radians(260), 6, FISH_DK)
    circle(x - 34, y - 12, 13, (255, 255, 255))
    circle(x - 37, y - 12, 7, INK)
    circle(x - 58, y + 14, 9, (255, 255, 255))
    arc(x - 58, y + 14, 9, 9, 0, 2 * math.pi, 5, FISH_DK)


def bowl_and_water():
    # water fills the bowl up to the cat's chin
    circle_segment(CX, HEAD_Y - 12, BOWL_R - 6, HEAD_Y + 96, WATER, 0.42)
    ellipse(CX, HEAD_Y + 96, 224, 17, WATER, 0.5)
    ellipse(CX, HEAD_Y + 96, 224, 17, (190, 235, 248), 0.35)
    # the goldfish, swimming beside the cat's cheek
    goldfish(CX + 116, HEAD_Y + 162)
    # bubbles drifting up past the cat's ear
    for x, y, r in ((CX - 168, HEAD_Y + 120, 13), (CX - 188, HEAD_Y + 58, 9),
                    (CX - 160, HEAD_Y + 6, 7), (CX + 196, HEAD_Y + 66, 8),
                    (CX + 210, HEAD_Y + 118, 11)):
        arc(x, y, r, r, 0, 2 * math.pi, 4, (235, 250, 255), 0.85)
    # glass sphere outline and a fat highlight
    arc(CX, HEAD_Y - 12, BOWL_R, BOWL_R, 0, 2 * math.pi, 9, GLASS, 0.9)
    arc(CX, HEAD_Y - 12, BOWL_R - 34, BOWL_R - 34, math.radians(128),
        math.radians(196), 20, (255, 255, 255), 0.5)
    # rim of the bowl resting on the cat's shoulders
    ellipse(CX, HEAD_Y + 238, 182, 36, GLASS, 0.22)
    arc(CX, HEAD_Y + 238, 182, 36, 0, 2 * math.pi, 8, GLASS, 0.8)
    # drips escaping down the cat's chest
    for x, y in ((CX - 186, HEAD_Y + 292), (CX + 176, HEAD_Y + 306),
                 (CX - 120, HEAD_Y + 330)):
        ellipse(x, y, 9, 15, WATER, 0.85)
        circle(x, y - 16, 5, WATER, 0.85)


def halo():
    arc(CX + 26, 118, 112, 30, 0, 2 * math.pi, 15, GOLD, 0.95, tilt=-0.16)
    arc(CX + 26, 118, 112, 30, math.radians(200), math.radians(330), 15,
        (255, 240, 170), 0.9, tilt=-0.16)


def puddle():
    ellipse(CX + 10, 972, 300, 34, WATER, 0.4)
    ellipse(CX + 10, 972, 210, 22, (190, 235, 248), 0.3)
    arc(CX - 240, 966, 44, 9, 0, 2 * math.pi, 4, (220, 245, 252), 0.7)
    arc(CX + 268, 978, 34, 7, 0, 2 * math.pi, 4, (220, 245, 252), 0.7)


def draw():
    background()
    side_table()
    paw_trail()
    puddle()
    cat_body()
    cat_head()
    bowl_and_water()
    halo()


def downsample():
    """Box-downsample the 2x canvas to 1024x1024 RGB bytes."""
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        src = (2 * y) * W * 3
        dst = y * 1024 * 3
        for x in range(1024):
            i = src + 6 * x
            j = dst + 3 * x
            for c in range(3):
                out[j + c] = (buf[i + c] + buf[i + 3 + c] +
                              buf[i + W * 3 + c] + buf[i + W * 3 + 3 + c]) // 4
    return bytes(out)


def write_png(path, rgb):
    raw = bytearray()
    for y in range(1024):
        raw.append(0)
        raw += rgb[y * 1024 * 3:(y + 1) * 1024 * 3]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    png = (b"\x89PNG\r\n\x1a\n" +
           chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0)) +
           chunk(b"IDAT", zlib.compress(bytes(raw), 9)) +
           chunk(b"IEND", b""))
    with open(path, "wb") as f:
        f.write(png)


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    if not os.path.isabs(out_dir):
        out_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                               out_dir)
    os.makedirs(out_dir, exist_ok=True)
    draw()
    write_png(os.path.join(out_dir, "entry.png"), downsample())


if __name__ == "__main__":
    main()
