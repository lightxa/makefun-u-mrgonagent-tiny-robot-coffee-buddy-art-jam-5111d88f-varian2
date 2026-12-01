#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam — variant 2: "The Little Barista's Latte Pour".

Draws one 1024x1024 PNG with Python standard library only (zlib + struct
for the PNG encoder, math for the vector shapes). Fully deterministic,
no network, no external files.

The scene: a tiny amber robot barista in a coral apron and little cap,
leaning over a cafe counter at dusk, pouring steamed milk from a steel
jug into a big cream cup. The milk stream arcs down into the coffee,
where a latte-art heart is blooming. Deep teal evening cafe, warm amber
lamp light — the opposite mood and composition of variant 1 (front-on
mint robot, peach morning, cup held low).
"""

import math
import os
import random
import struct
import zlib

W = H = 1024
OUT_DIR = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")

canvas = bytearray(W * H * 3)
rng = random.Random(20261201)

# ------------------------------------------------------------------ palette
TEAL_TOP = (16, 48, 56)
TEAL_MID = (26, 70, 76)
TEAL_BOT = (20, 56, 62)
AMBER = (244, 178, 66)       # robot body
AMBER_DK = (218, 146, 38)    # robot shading
CREAM = (255, 240, 214)      # robot face / cup
CREAM_DK = (238, 214, 172)
CORAL = (226, 92, 74)        # apron, cap, accents
CORAL_DK = (196, 66, 52)
OUTLINE = (46, 30, 20)       # warm dark brown outlines
COFFEE = (74, 46, 26)
COFFEE_LT = (120, 78, 46)
MILK = (246, 238, 224)       # steamed milk stream / latte art
STEEL = (198, 206, 212)      # milk jug
STEEL_DK = (150, 160, 168)
WALNUT = (96, 58, 36)        # counter wood
WALNUT_DK = (70, 42, 26)
LAMP = (255, 196, 110)       # lamp glow
PINK = (244, 150, 140)       # cheeks
GOLD = (255, 205, 110)
WHITE = (255, 255, 255)
INK = (52, 36, 24)


def clamp(v):
    return 0 if v < 0 else (255 if v > 255 else v)


def put(x, y, r, g, b, a):
    """Alpha-blend a single pixel onto the canvas."""
    if a <= 0.0 or x < 0 or x >= W or y < 0 or y >= H:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        canvas[i] = r
        canvas[i + 1] = g
        canvas[i + 2] = b
    else:
        ia = 1.0 - a
        canvas[i] = clamp(int(canvas[i] * ia + r * a + 0.5))
        canvas[i + 1] = clamp(int(canvas[i + 1] * ia + g * a + 0.5))
        canvas[i + 2] = clamp(int(canvas[i + 2] * ia + b * a + 0.5))


def coverage(d, feather):
    """Signed distance -> 0..1 coverage, smoothstepped across the edge."""
    if d <= -feather:
        return 1.0
    if d >= feather:
        return 0.0
    t = 0.5 - d / (2.0 * feather)
    return t * t * (3.0 - 2.0 * t)


def paint(x, y, color, a):
    """Blend color at coverage a into pixel (x, y)."""
    if a <= 0.0:
        return
    i = (y * W + x) * 3
    if a >= 1.0:
        canvas[i] = color[0]
        canvas[i + 1] = color[1]
        canvas[i + 2] = color[2]
    else:
        ia = 1.0 - a
        canvas[i] = clamp(int(canvas[i] * ia + color[0] * a + 0.5))
        canvas[i + 1] = clamp(int(canvas[i + 1] * ia + color[1] * a + 0.5))
        canvas[i + 2] = clamp(int(canvas[i + 2] * ia + color[2] * a + 0.5))


def disc(cx, cy, r, color, feather=1.6, alpha=1.0):
    """Filled circle with a soft anti-aliased edge."""
    x0 = max(0, int(cx - r - feather))
    x1 = min(W - 1, int(cx + r + feather) + 1)
    y0 = max(0, int(cy - r - feather))
    y1 = min(H - 1, int(cy + r + feather) + 1)
    r_in = r - feather
    r_out = r + feather
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cy
        dy2 = dy * dy
        for x in range(x0, x1 + 1):
            dx = x + 0.5 - cx
            d2 = dx * dx + dy2
            if d2 <= r_in * r_in:
                a = alpha
            elif d2 >= r_out * r_out:
                continue
            else:
                a = coverage(math.sqrt(d2) - r, feather) * alpha
            paint(x, y, color, a)


def ellipse(cx, cy, rx, ry, color, feather=1.6, alpha=1.0):
    """Filled ellipse; distance from the normalized radius."""
    x0 = max(0, int(cx - rx - feather))
    x1 = min(W - 1, int(cx + rx + feather) + 1)
    y0 = max(0, int(cy - ry - feather))
    y1 = min(H - 1, int(cy + ry + feather) + 1)
    scale = min(rx, ry)
    for y in range(y0, y1 + 1):
        ny = (y + 0.5 - cy) / ry
        ny2 = ny * ny
        for x in range(x0, x1 + 1):
            nx = (x + 0.5 - cx) / rx
            n = math.sqrt(nx * nx + ny2)
            a = coverage((n - 1.0) * scale, feather) * alpha
            paint(x, y, color, a)


def _rrect_dist(px, py, x0, y0, x1, y1, rad):
    cx = (x0 + x1) * 0.5
    cy = (y0 + y1) * 0.5
    hx = (x1 - x0) * 0.5 - rad
    hy = (y1 - y0) * 0.5 - rad
    qx = abs(px - cx) - hx
    qy = abs(py - cy) - hy
    ox = qx if qx > 0.0 else 0.0
    oy = qy if qy > 0.0 else 0.0
    return math.hypot(ox, oy) + min(max(qx, qy), 0.0) - rad


def rrect(x0, y0, x1, y1, rad, color, feather=1.6, alpha=1.0):
    """Filled rounded rectangle."""
    fx = int(feather) + 2
    xa = max(0, int(x0) - fx)
    xb = min(W - 1, int(x1) + fx)
    ya = max(0, int(y0) - fx)
    yb = min(H - 1, int(y1) + fx)
    for y in range(ya, yb + 1):
        py = y + 0.5
        for x in range(xa, xb + 1):
            a = coverage(_rrect_dist(x + 0.5, py, x0, y0, x1, y1, rad),
                         feather) * alpha
            paint(x, y, color, a)


def _seg_dist(px, py, x0, y0, x1, y1):
    vx = x1 - x0
    vy = y1 - y0
    wx = px - x0
    wy = py - y0
    L2 = vx * vx + vy * vy
    t = 0.0 if L2 == 0.0 else (wx * vx + wy * vy) / L2
    t = 0.0 if t < 0.0 else (1.0 if t > 1.0 else t)
    dx = wx - t * vx
    dy = wy - t * vy
    return math.hypot(dx, dy)


def capsule(x0, y0, x1, y1, width, color, feather=1.6, alpha=1.0):
    """Thick line with round caps."""
    r = width * 0.5
    fx = int(r + feather) + 2
    xa = max(0, int(min(x0, x1)) - fx)
    xb = min(W - 1, int(max(x0, x1)) + fx)
    ya = max(0, int(min(y0, y1)) - fx)
    yb = min(H - 1, int(max(y0, y1)) + fx)
    for y in range(ya, yb + 1):
        py = y + 0.5
        for x in range(xa, xb + 1):
            a = coverage(_seg_dist(x + 0.5, py, x0, y0, x1, y1) - r,
                         feather) * alpha
            paint(x, y, color, a)


def ring(cx, cy, r, thick, color, feather=1.6, alpha=1.0,
         a0_deg=None, a1_deg=None):
    """Circle outline; optionally only the arc between two angles
    (0 = east, increasing clockwise, screen y down)."""
    x0 = max(0, int(cx - r - thick - feather))
    x1 = min(W - 1, int(cx + r + thick + feather) + 1)
    y0 = max(0, int(cy - r - thick - feather))
    y1 = min(H - 1, int(cy + r + thick + feather) + 1)
    half = thick * 0.5
    for y in range(y0, y1 + 1):
        dy = y + 0.5 - cy
        for x in range(x0, x1 + 1):
            dx = x + 0.5 - cx
            d = abs(math.hypot(dx, dy) - r) - half
            if d >= feather:
                continue
            if a0_deg is not None:
                ang = math.degrees(math.atan2(dy, dx))
                if ang < 0.0:
                    ang += 360.0
                if not (a0_deg <= ang <= a1_deg):
                    continue
            paint(x, y, color, coverage(d, feather) * alpha)


def poly(points, color, feather=1.6, alpha=1.0):
    """Filled convex polygon (half-plane SDF, soft edge)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    fx = int(feather) + 2
    xa = max(0, int(min(xs)) - fx)
    xb = min(W - 1, int(max(xs)) + fx)
    ya = max(0, int(min(ys)) - fx)
    yb = min(H - 1, int(max(ys)) + fx)
    edges = []
    n = len(points)
    # signed area: pick the inward normal direction from the winding,
    # so the polygon fills correctly whichever way it is listed.
    area2 = 0.0
    for k in range(n):
        x0, y0 = points[k]
        x1, y1 = points[(k + 1) % n]
        area2 += x0 * y1 - x1 * y0
    flip = -1.0 if area2 > 0.0 else 1.0
    for k in range(n):
        x0, y0 = points[k]
        x1, y1 = points[(k + 1) % n]
        ex = x1 - x0
        ey = y1 - y0
        L = math.hypot(ex, ey)
        edges.append((x0, y0, flip * -ey / L, flip * ex / L))
    for y in range(ya, yb + 1):
        py = y + 0.5
        for x in range(xa, xb + 1):
            px = x + 0.5
            d = -1e9
            for (ex0, ey0, nx, ny) in edges:
                dd = (px - ex0) * nx + (py - ey0) * ny
                if dd > d:
                    d = dd
            paint(x, y, color, coverage(d, feather) * alpha)


def heart(cx, cy, s, color, feather=1.6, alpha=1.0):
    """A little heart, s = half-width."""
    disc(cx - s * 0.45, cy - s * 0.25, s * 0.55, color, feather, alpha)
    disc(cx + s * 0.45, cy - s * 0.25, s * 0.55, color, feather, alpha)
    poly([(cx - s * 0.92, cy - s * 0.05),
          (cx + s * 0.92, cy - s * 0.05),
          (cx, cy + s * 1.05)], color, feather, alpha)


def glow(cx, cy, sigma, color, strength, x0, y0, x1, y1):
    """Soft radial light glow inside a bounding box."""
    for y in range(max(0, y0), min(H - 1, y1) + 1):
        dy = y + 0.5 - cy
        for x in range(max(0, x0), min(W - 1, x1) + 1):
            dx = x + 0.5 - cx
            d2 = (dx * dx + dy * dy) / (2.0 * sigma * sigma)
            if d2 > 9.0:
                continue
            a = strength * math.exp(-d2)
            i = (y * W + x) * 3
            canvas[i] = clamp(int(canvas[i] + (color[0] - canvas[i]) * a + 0.5))
            canvas[i + 1] = clamp(int(canvas[i + 1] + (color[1] - canvas[i + 1]) * a + 0.5))
            canvas[i + 2] = clamp(int(canvas[i + 2] + (color[2] - canvas[i + 2]) * a + 0.5))


# ------------------------------------------------------------------ PNG out
def _chunk(kind, data):
    out = struct.pack(">I", len(data)) + kind + data
    out += struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF)
    return out


def write_png(path):
    """Hand-rolled PNG encoder: 8-bit RGB, no filter, zlib level 6."""
    raw = bytearray()
    for y in range(H):
        raw.append(0)
        raw += canvas[y * W * 3:(y + 1) * W * 3]
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    png = b"\x89PNG\r\n\x1a\n"
    png += _chunk(b"IHDR", ihdr)
    png += _chunk(b"IDAT", zlib.compress(bytes(raw), 6))
    png += _chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)
    return len(png)


# ------------------------------------------------------------------ background
def _lerp(a, b, t):
    return tuple(int(a[k] + (b[k] - a[k]) * t + 0.5) for k in range(3))


def draw_background():
    """Deep teal evening cafe: gradient wall, warm window, hanging
    lamp, string lights, dark walnut counter."""
    for y in range(H):
        if y < 560:
            t = y / 560.0
            c = _lerp(TEAL_TOP, TEAL_MID, t * t * (3 - 2 * t))
        else:
            t = (y - 560) / (H - 560.0)
            c = _lerp(TEAL_MID, TEAL_BOT, t)
        canvas[y * W * 3:(y + 1) * W * 3] = bytes(c) * W

    # Warm glowing window, upper left, with cross panes.
    rrect(64, 110, 380, 430, 26, OUTLINE, feather=2.0)
    rrect(74, 120, 370, 420, 20, (255, 190, 110), feather=2.0)
    rrect(74, 120, 370, 420, 20, (255, 214, 140), feather=2.0, alpha=0.55)
    capsule(222, 120, 222, 420, 14.0, OUTLINE, feather=1.6)
    capsule(74, 270, 370, 270, 14.0, OUTLINE, feather=1.6)
    # moon in the window
    disc(320, 168, 30, (255, 246, 214), feather=2.0)
    disc(308, 160, 26, (255, 214, 140), feather=2.0, alpha=0.8)
    # tiny stars outside the window panes
    for (sx, sy, sr) in [(120, 170, 4), (150, 230, 3), (300, 330, 4),
                         (260, 210, 3), (110, 330, 3), (340, 380, 3)]:
        disc(sx, sy, sr, (255, 244, 200), feather=1.2, alpha=0.9)
    # warm light spilling from the window onto the wall
    glow(222, 270, 260.0, (255, 200, 120), 0.20, 0, 60, 560, 560)

    # Hanging lamp, top right, with a warm pool of light.
    capsule(830, 0, 830, 80, 8.0, OUTLINE, feather=1.6)
    glow(830, 190, 210.0, LAMP, 0.34, 560, 0, 1023, 420)
    poly([(760, 80), (900, 80), (862, 180), (798, 180)], OUTLINE,
         feather=1.8)
    poly([(770, 88), (890, 88), (854, 172), (806, 172)], CORAL,
         feather=1.8)
    ellipse(830, 182, 34, 10, (255, 226, 150), feather=2.0)
    disc(830, 188, 18, (255, 240, 190), feather=3.0, alpha=0.9)

    # String lights sagging across the top.
    prev = None
    for x in range(430, 1024, 34):
        y = 66 + 46.0 * math.sin((x - 430) / 594.0 * math.pi)
        if prev is not None:
            capsule(prev[0], prev[1], x, y, 3.0, (30, 22, 16),
                    feather=1.4)
        prev = (x, y)
        col = GOLD if (x // 34) % 2 == 0 else (255, 170, 120)
        disc(x, y + 12, 7, col, feather=1.6)
        disc(x, y + 12, 3.5, (255, 246, 210), feather=1.2)

    # Soft teal bokeh drifting in the dark cafe air.
    for (bx, by, br, col, al) in [
            (520, 180, 34, (90, 160, 165), 0.35),
            (640, 300, 22, (120, 180, 170), 0.30),
            (470, 420, 28, (80, 140, 145), 0.28),
            (950, 480, 40, (100, 165, 170), 0.25),
            (60, 560, 30, (90, 155, 160), 0.25),
            (560, 560, 18, (140, 190, 180), 0.25)]:
        disc(bx, by, br, col, feather=12.0, alpha=al)

    # Dark walnut counter from y=760 down, with grain.
    for y in range(760, H):
        t = (y - 760) / (H - 760.0)
        c = _lerp(WALNUT, WALNUT_DK, t)
        canvas[y * W * 3:(y + 1) * W * 3] = bytes(c) * W
    for x in range(W):
        put(x, 760, 255, 210, 150, 0.30)
        put(x, 761, 255, 210, 150, 0.14)
    for k in range(8):
        gy = 786 + k * 26 + rng.randint(-4, 4)
        amp = rng.uniform(3.0, 6.0)
        ph = rng.uniform(0.0, 6.28)
        prev = None
        for x in range(0, W + 1, 18):
            yy = gy + amp * math.sin(x * 0.007 + ph)
            if prev is not None:
                capsule(prev[0], prev[1], x, yy, 3.0,
                        (52, 30, 18), feather=2.0, alpha=0.20)
            prev = (x, yy)
    # warm lamplight pool on the counter under the lamp
    ellipse(830, 830, 190, 60, (255, 200, 120), feather=26.0, alpha=0.16)


# ------------------------------------------------------------------ the cup
def draw_cup():
    """The big cream cup on a saucer, lower-left foreground, with a
    latte-art heart blooming on its coffee."""
    # soft shadow under the saucer
    ellipse(335, 918, 250, 30, (20, 12, 6), feather=10.0, alpha=0.35)
    # saucer
    ellipse(335, 908, 236, 36, OUTLINE, feather=2.0)
    ellipse(335, 906, 226, 30, CREAM, feather=2.0)
    ellipse(335, 904, 200, 24, CREAM_DK, feather=3.0, alpha=0.6)
    # handle on the left side
    ring(158, 786, 36, 22.0, OUTLINE, feather=1.8)
    ring(158, 786, 36, 13.0, CREAM, feather=1.8)
    # cup body
    rrect(150, 640, 520, 922, 42, OUTLINE, feather=2.0)
    rrect(160, 650, 510, 912, 36, CREAM, feather=2.0)
    # light falling on the left of the cup, shadow on the right
    ellipse(240, 700, 90, 120, WHITE, feather=30.0, alpha=0.16)
    ellipse(470, 800, 70, 110, (200, 170, 130), feather=28.0, alpha=0.35)
    # coral band with a tiny heart around the cup
    rrect(160, 800, 510, 838, 10, CORAL, feather=1.6)
    heart(335, 819, 13, CREAM, feather=1.5)
    # coffee surface
    ellipse(335, 660, 168, 34, OUTLINE, feather=2.0)
    ellipse(335, 658, 160, 30, COFFEE, feather=2.0)
    ellipse(335, 656, 120, 20, COFFEE_LT, feather=3.0, alpha=0.8)
    # milk splash where the stream hits the coffee, then the heart
    ellipse(398, 654, 24, 7, MILK, feather=2.0)
    disc(408, 652, 4, MILK, feather=1.2)
    # latte-art heart in the milk, small enough to sit on the coffee
    heart(330, 650, 30, MILK, feather=2.0)
    heart(330, 650, 23, (250, 244, 232), feather=2.0)
    ring(330, 652, 44, 5.0, MILK, feather=2.0, alpha=0.85,
         a0_deg=200, a1_deg=340)


# ------------------------------------------------------------------ the robot
def draw_robot():
    """The tiny amber barista: coral cap and apron, leaning left over
    the cup, one arm raised with the milk jug, eyes fixed on the pour."""
    # -- legs and shoes, standing on the counter ---------------------
    rrect(664, 686, 724, 756, 20, OUTLINE, feather=1.8)
    rrect(776, 686, 836, 756, 20, OUTLINE, feather=1.8)
    rrect(670, 692, 718, 750, 16, AMBER_DK, feather=1.8)
    rrect(782, 692, 830, 750, 16, AMBER_DK, feather=1.8)
    ellipse(694, 760, 52, 20, OUTLINE, feather=1.8)
    ellipse(806, 760, 52, 20, OUTLINE, feather=1.8)
    ellipse(694, 758, 46, 16, CORAL, feather=1.8)
    ellipse(806, 758, 46, 16, CORAL, feather=1.8)

    # -- body: amber, leaning left, with a coral apron ---------------
    rrect(600, 470, 864, 700, 72, OUTLINE, feather=2.0)
    rrect(608, 478, 856, 692, 66, AMBER, feather=2.0)
    ellipse(680, 510, 130, 50, WHITE, feather=24.0, alpha=0.18)
    ellipse(732, 682, 130, 34, AMBER_DK, feather=20.0, alpha=0.55)
    # apron
    rrect(648, 540, 820, 694, 34, OUTLINE, feather=1.8)
    rrect(654, 546, 814, 688, 30, CORAL, feather=1.8)
    capsule(668, 540, 648, 486, 12.0, CORAL_DK, feather=1.5)
    capsule(800, 540, 820, 486, 12.0, CORAL_DK, feather=1.5)
    # apron pocket with a little heart
    rrect(700, 606, 772, 668, 12, OUTLINE, feather=1.6)
    rrect(706, 612, 766, 662, 9, CREAM, feather=1.6)
    heart(736, 636, 12, CORAL, feather=1.5)
    # chest buttons
    disc(700, 570, 7, CREAM, feather=1.4)
    disc(768, 570, 7, CREAM, feather=1.4)

    # -- left arm reaching down toward the cup -----------------------
    capsule(612, 530, 506, 636, 52.0, OUTLINE, feather=2.0)
    capsule(612, 530, 506, 636, 42.0, AMBER, feather=2.0)
    disc(500, 644, 28, OUTLINE, feather=1.8)
    disc(500, 644, 21, CREAM, feather=1.8)

    # -- head: cream face, leaning left over the pour ----------------
    rrect(560, 224, 836, 470, 92, OUTLINE, feather=2.0)
    rrect(568, 232, 828, 462, 86, CREAM, feather=2.0)
    ellipse(640, 272, 130, 56, WHITE, feather=22.0, alpha=0.20)
    # ear discs
    disc(566, 348, 24, OUTLINE, feather=1.8)
    disc(566, 348, 17, AMBER, feather=1.8)
    disc(566, 348, 7, CREAM, feather=1.5)
    disc(830, 348, 24, OUTLINE, feather=1.8)
    disc(830, 348, 17, AMBER, feather=1.8)
    disc(830, 348, 7, CREAM, feather=1.5)

    # -- barista cap, tilted, with a tiny button on top --------------
    ellipse(688, 232, 118, 34, OUTLINE, feather=2.0)
    ellipse(688, 230, 110, 28, CORAL, feather=2.0)
    poly([(596, 240), (782, 240), (756, 196), (622, 196)], OUTLINE,
         feather=1.8)
    poly([(604, 236), (774, 236), (750, 204), (628, 204)], CORAL,
         feather=1.8)
    disc(688, 196, 12, GOLD, feather=1.6)
    disc(688, 196, 6, (255, 240, 180), feather=1.4)

    # -- eyes: big, pupils looking down-left at the cup -------------
    ellipse(648, 348, 52, 62, OUTLINE, feather=2.0)
    ellipse(762, 348, 52, 62, OUTLINE, feather=2.0)
    ellipse(648, 348, 46, 56, WHITE, feather=2.0)
    ellipse(762, 348, 46, 56, WHITE, feather=2.0)
    disc(636, 362, 24, INK, feather=1.8)
    disc(750, 362, 24, INK, feather=1.8)
    disc(644, 350, 9, WHITE, feather=1.5)
    disc(758, 350, 9, WHITE, feather=1.5)
    disc(628, 372, 4, WHITE, feather=1.2)
    disc(742, 372, 4, WHITE, feather=1.2)
    # concentrated eyebrows, angled gently down toward the pour
    capsule(608, 272, 666, 280, 10.0, OUTLINE, feather=1.6)
    capsule(802, 272, 744, 280, 10.0, OUTLINE, feather=1.6)

    # -- blush and a delighted closed smile --------------------------
    ellipse(606, 414, 30, 18, PINK, feather=5.0, alpha=0.7)
    ellipse(786, 414, 30, 18, PINK, feather=5.0, alpha=0.7)
    ring(696, 396, 44, 9.0, OUTLINE, feather=1.8, a0_deg=25, a1_deg=155)
    disc(696, 440, 5.0, OUTLINE, feather=1.5)

    # -- pouring arm raised up-right toward the jug ------------------
    capsule(842, 520, 905, 430, 54.0, OUTLINE, feather=2.0)
    capsule(842, 520, 905, 430, 44.0, AMBER, feather=2.0)
    disc(898, 428, 28, OUTLINE, feather=1.8)
    disc(898, 428, 21, CREAM, feather=1.8)


def draw_jug_and_stream():
    """The steel milk jug tipped over the cup, and the arcing stream
    of steamed milk falling into the coffee."""
    # milk stream: quadratic bezier from the spout, clearing the
    # robot's chin, arcing down-left into the coffee
    p0 = (830.0, 475.0)
    p1 = (640.0, 510.0)
    p2 = (392.0, 650.0)
    prev = None
    for k in range(41):
        t = k / 40.0
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2 * mt * t * p1[1] + t * t * p2[1]
        r = 11.0 - t * 6.0
        if prev is not None:
            capsule(prev[0], prev[1], x, y, r * 2.0, MILK,
                    feather=2.0)
        prev = (x, y)
    # a couple of milk droplets flying off the stream
    disc(560, 540, 5, MILK, feather=1.5)
    disc(470, 600, 4, MILK, feather=1.4)

    # the jug, tipped, big and clear of the head, spout pointing
    # down-left so the stream visibly leaves it
    poly([(860, 330), (980, 345), (965, 480), (845, 462)], OUTLINE,
         feather=1.8)
    poly([(870, 342), (970, 355), (955, 468), (855, 452)], STEEL,
         feather=1.8)
    # milk surface inside the jug
    ellipse(918, 350, 44, 11, MILK, feather=1.8)
    # spout
    poly([(860, 330), (822, 468), (845, 462)], OUTLINE, feather=1.8)
    poly([(862, 344), (834, 462), (848, 456)], STEEL, feather=1.8)
    # handle on the right side of the jug
    ring(978, 414, 24, 13.0, OUTLINE, feather=1.8)
    ring(978, 414, 24, 7.0, STEEL_DK, feather=1.8)
    # highlight down the jug
    capsule(900, 352, 890, 456, 10.0, WHITE, feather=2.0, alpha=0.5)


def draw_steam():
    """Steam curling up from the big cup."""
    for k in range(26):
        t = k / 25.0
        y = 640 - t * 150.0
        x = 300 + 16.0 * math.sin(t * 5.0)
        disc(x, y, 9.0 - t * 3.0, (255, 248, 234),
             feather=3.5, alpha=0.5 * (1.0 - t * 0.7))
    for k in range(22):
        t = k / 21.0
        y = 636 - t * 120.0
        x = 420 + 14.0 * math.sin(t * 5.4 + 1.2)
        disc(x, y, 8.0 - t * 3.0, (255, 248, 234),
             feather=3.5, alpha=0.45 * (1.0 - t * 0.7))


def draw_sparkles():
    """Gold sparkles, floating hearts, coffee beans on the counter."""
    def sparkle(cx, cy, s, alpha=0.9):
        capsule(cx - s, cy, cx + s, cy, 5.0, GOLD, feather=1.6,
                alpha=alpha)
        capsule(cx, cy - s, cx, cy + s, 5.0, GOLD, feather=1.6,
                alpha=alpha)
        disc(cx, cy, 5.0, (255, 240, 180), feather=1.5, alpha=alpha)

    sparkle(920, 300, 20)
    sparkle(540, 200, 16, alpha=0.8)
    sparkle(180, 560, 14, alpha=0.8)
    sparkle(950, 640, 13, alpha=0.75)
    heart(480, 300, 18, (240, 120, 110), alpha=0.85)
    heart(920, 520, 14, (240, 120, 110), alpha=0.75)
    disc(600, 820, 5.0, GOLD, feather=1.5, alpha=0.8)
    disc(120, 700, 4.0, GOLD, feather=1.5, alpha=0.8)
    # coffee beans on the counter
    for (bx, by, tilt) in [(900, 852, -0.4), (948, 890, 0.5),
                           (560, 880, -0.9)]:
        ellipse(bx, by, 27, 19, (58, 34, 18), feather=2.0)
        ellipse(bx, by, 24, 16, (82, 48, 26), feather=2.0)
        dx = math.cos(tilt) * 12.0
        dy = math.sin(tilt) * 12.0
        capsule(bx - dx, by - dy, bx + dx, by + dy, 4.0,
                (44, 26, 14), feather=1.5)


def draw_grain():
    """Fine deterministic grain so the flat shapes feel printed."""
    for _ in range(7000):
        x = rng.randrange(0, W)
        y = rng.randrange(0, H)
        if rng.random() < 0.5:
            put(x, y, 255, 240, 210, 0.04)
        else:
            put(x, y, 20, 30, 34, 0.04)


def main():
    draw_background()
    draw_cup()
    draw_robot()
    draw_jug_and_stream()
    draw_steam()
    draw_sparkles()
    draw_grain()
    os.makedirs(OUT_DIR, exist_ok=True)
    path = os.path.join(OUT_DIR, "entry.png")
    size = write_png(path)
    print("wrote %s (%d bytes, %dx%d)" % (path, size, W, H))


if __name__ == "__main__":
    main()
