#!/usr/bin/env python3
"""Draw one endearing kitten picture and write it to /output/entry.png.

The picture is painted procedurally with only the Python standard library:
a ginger kitten with big glossy eyes peeks over a mint blanket, one paw
reaching toward the viewer, beside a ball of yarn whose loose strand curls
into a small heart.  Shapes are blended with smooth edges so the result
reads as a finished, warm illustration at a glance.
"""

import math
import os
import random
import struct
import zlib

W = 1024
H = 1024

# Canvas: RGB bytes, row-major.
canvas = bytearray(W * H * 3)


def clamp01(v):
    return 0.0 if v < 0.0 else 1.0 if v > 1.0 else v


def smoothstep(edge0, edge1, x):
    t = clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def blend(x, y, color, alpha):
    if alpha <= 0.0 or x < 0 or y < 0 or x >= W or y >= H:
        return
    if alpha > 1.0:
        alpha = 1.0
    i = (y * W + x) * 3
    inv = 1.0 - alpha
    canvas[i] = int(canvas[i] * inv + color[0] * alpha + 0.5)
    canvas[i + 1] = int(canvas[i + 1] * inv + color[1] * alpha + 0.5)
    canvas[i + 2] = int(canvas[i + 2] * inv + color[2] * alpha + 0.5)


def set_px(x, y, color):
    i = (y * W + x) * 3
    canvas[i] = color[0]
    canvas[i + 1] = color[1]
    canvas[i + 2] = color[2]


def lerp(a, b, t):
    return a + (b - a) * t


def lerp_color(c1, c2, t):
    return (lerp(c1[0], c2[0], t), lerp(c1[1], c2[1], t), lerp(c1[2], c2[2], t))


def ellipse(cx, cy, rx, ry, color, alpha=1.0, soft=2.5, angle=0.0):
    """Filled ellipse with a soft edge; color may be a callable (u, v) -> rgb."""
    ca = math.cos(angle)
    sa = math.sin(angle)
    ext = max(rx, ry) + soft + 2
    x0 = max(0, int(cx - ext))
    x1 = min(W - 1, int(cx + ext))
    y0 = max(0, int(cy - ext))
    y1 = min(H - 1, int(cy + ext))
    for y in range(y0, y1 + 1):
        dy = y - cy
        for x in range(x0, x1 + 1):
            dx = x - cx
            lx = dx * ca + dy * sa
            ly = -dx * sa + dy * ca
            d = math.sqrt((lx / rx) ** 2 + (ly / ry) ** 2)
            cover = 1.0 - smoothstep(1.0 - soft / min(rx, ry), 1.0, d)
            if cover <= 0.0:
                continue
            col = color(lx / rx, ly / ry) if callable(color) else color
            blend(x, y, col, alpha * cover)


def circle(cx, cy, r, color, alpha=1.0, soft=2.5):
    ellipse(cx, cy, r, r, color, alpha, soft)


def triangle(p1, p2, p3, color, alpha=1.0, soft=3.0):
    """Filled triangle via signed distances to its three edges."""

    def edge(ax, ay, bx, by, px, py):
        return (px - ax) * (by - ay) - (py - ay) * (bx - ax)

    area = edge(p1[0], p1[1], p2[0], p2[1], p3[0], p3[1])
    if area == 0:
        return
    x0 = max(0, int(min(p1[0], p2[0], p3[0]) - soft - 2))
    x1 = min(W - 1, int(max(p1[0], p2[0], p3[0]) + soft + 2))
    y0 = max(0, int(min(p1[1], p2[1], p3[1]) - soft - 2))
    y1 = min(H - 1, int(max(p1[1], p2[1], p3[1]) + soft + 2))
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            w0 = edge(p2[0], p2[1], p3[0], p3[1], x, y) / area
            w1 = edge(p3[0], p3[1], p1[0], p1[1], x, y) / area
            w2 = edge(p1[0], p1[1], p2[0], p2[1], x, y) / area
            m = min(w0, w1, w2)
            cover = smoothstep(-0.01, 0.01 + soft / 300.0, m)
            if cover > 0.0:
                blend(x, y, color, alpha * cover)


def line(x1, y1, x2, y2, width, color, alpha=1.0):
    """Thick line segment with round caps."""
    ext = width + 3
    x0 = max(0, int(min(x1, x2) - ext))
    x_hi = min(W - 1, int(max(x1, x2) + ext))
    y0 = max(0, int(min(y1, y2) - ext))
    y_hi = min(H - 1, int(max(y1, y2) + ext))
    dx = x2 - x1
    dy = y2 - y1
    length2 = dx * dx + dy * dy or 1.0
    for y in range(y0, y_hi + 1):
        for x in range(x0, x_hi + 1):
            t = clamp01(((x - x1) * dx + (y - y1) * dy) / length2)
            px = x1 + t * dx
            py = y1 + t * dy
            d = math.hypot(x - px, y - py)
            cover = 1.0 - smoothstep(width * 0.5 - 1.2, width * 0.5 + 1.2, d)
            if cover > 0.0:
                blend(x, y, color, alpha * cover)


def curve(points, width, color, alpha=1.0):
    for a, b in zip(points, points[1:]):
        line(a[0], a[1], b[0], b[1], width, color, alpha)


def heart(cx, cy, size, color, alpha=1.0):
    """Small heart from two circles and a downward triangle."""
    r = size * 0.52
    circle(cx - r * 0.82, cy - r * 0.35, r, color, alpha, 2.0)
    circle(cx + r * 0.82, cy - r * 0.35, r, color, alpha, 2.0)
    triangle(
        (cx - size * 0.92, cy - r * 0.1),
        (cx + size * 0.92, cy - r * 0.1),
        (cx, cy + size * 1.05),
        color,
        alpha,
        2.0,
    )


def background():
    top = (255, 214, 178)
    mid = (255, 232, 205)
    bottom = (255, 244, 224)
    for y in range(H):
        t = y / (H - 1)
        col = lerp_color(top, mid, t * 2) if t < 0.5 else lerp_color(mid, bottom, (t - 0.5) * 2)
        row = (int(col[0]), int(col[1]), int(col[2]))
        for x in range(W):
            # Gentle radial light behind the kitten.
            d = math.hypot(x - 512, y - 430) / 760.0
            glow = max(0.0, 1.0 - d) * 14
            set_px(
                x,
                y,
                (
                    min(255, row[0] + int(glow)),
                    min(255, row[1] + int(glow)),
                    min(255, row[2] + int(glow * 0.7)),
                ),
            )
    # Soft bokeh dots, kept away from the face.
    rng = random.Random(20261203)
    for _ in range(26):
        x = rng.uniform(30, 994)
        y = rng.uniform(30, 620)
        if math.hypot(x - 512, y - 470) < 330:
            continue
        r = rng.uniform(9, 34)
        circle(x, y, r, (255, 255, 246), alpha=0.20, soft=r * 0.8)
    # Warm sunbeam wedge from the upper left.
    for y in range(H):
        for x in range(W):
            beam = max(0.0, 1.0 - abs((x * 0.55 + y * 0.85) - 330) / 300.0)
            if beam > 0.0:
                blend(x, y, (255, 240, 190), beam * 0.10)


def blanket():
    # Mint blanket across the bottom with a soft top rim.
    def blanket_color(u, v):
        return lerp_color((150, 214, 196), (104, 183, 170), clamp01((v + 1) / 2))

    ellipse(512, 1080, 760, 330, blanket_color, 1.0, 4.0)
    ellipse(512, 792, 760, 46, (196, 238, 222), 0.55, 18.0)
    # Knit rows: short dashes in a slightly deeper mint.
    for row_y in range(842, 1010, 34):
        for x in range(46, 990, 44):
            offset = 22 if ((row_y // 34) % 2) else 0
            line(x + offset, row_y, x + offset + 20, row_y + 7, 5, (88, 165, 154), 0.35)
    # A few tiny cream dots on the blanket.
    rng = random.Random(77)
    for _ in range(40):
        circle(rng.uniform(40, 984), rng.uniform(830, 1000), rng.uniform(3, 6), (240, 255, 246), 0.35, 2.0)


def ears_and_head():
    ginger = (244, 164, 92)
    ginger_dark = (222, 128, 62)
    cream = (255, 226, 185)

    # Ears behind the head, slightly tilted for a curious look.
    triangle((252, 330), (316, 128), (446, 262), ginger, 1.0, 4.0)
    triangle((782, 318), (706, 118), (586, 256), ginger, 1.0, 4.0)
    triangle((292, 302), (330, 176), (412, 262), (255, 178, 178), 1.0, 3.0)
    triangle((742, 292), (700, 168), (622, 254), (255, 178, 178), 1.0, 3.0)
    # Ear tufts.
    line(318, 140, 300, 104, 7, ginger_dark, 0.8)
    line(704, 132, 724, 98, 7, ginger_dark, 0.8)

    # Head with a soft top-light gradient.
    def head_color(u, v):
        base = lerp_color((255, 196, 126), (240, 152, 80), clamp01((v + 1) / 2))
        light = max(0.0, 1.0 - math.hypot(u + 0.25, v + 0.35)) * 22
        return (min(255, base[0] + light), min(255, base[1] + light), min(255, base[2] + light * 0.6))

    ellipse(512, 486, 322, 286, head_color, 1.0, 4.0)

    # Cheek fluff: lighter scallops at the jaw.
    for cx, cy, r in ((252, 580, 62), (300, 646, 54), (772, 580, 62), (724, 646, 54)):
        circle(cx, cy, r, (250, 180, 104), 0.9, 6.0)

    # Forehead stripes.
    for dx, tilt in ((-92, -0.25), (-34, -0.08), (30, 0.08), (92, 0.25)):
        ellipse(512 + dx, 268, 17, 54, ginger_dark, 0.55, 5.0, angle=tilt)
    # Side stripes.
    for sx, sy, ang in ((238, 470, 0.5), (250, 536, 0.35), (786, 470, -0.5), (774, 536, -0.35)):
        ellipse(sx, sy, 44, 13, ginger_dark, 0.45, 5.0, angle=ang)

    # Cream muzzle and chin.
    ellipse(512, 624, 168, 104, cream, 1.0, 5.0)
    ellipse(512, 700, 92, 52, (255, 238, 210), 0.9, 6.0)

    # Fur texture: short seeded strokes over the head, clipped by the head shape.
    rng = random.Random(4242)
    for _ in range(340):
        ang = rng.uniform(0, math.tau)
        rad = math.sqrt(rng.uniform(0.05, 0.92))
        x = 512 + math.cos(ang) * rad * 300
        y = 486 + math.sin(ang) * rad * 264
        if math.hypot(x - 512, y - 624) < 150:
            continue
        tone = (255, 214, 150) if rng.random() < 0.5 else (228, 138, 72)
        line(x, y, x + rng.uniform(-7, 7), y + rng.uniform(6, 13), 2.6, tone, 0.16)


def face():
    # Blush first, under the eyes.
    ellipse(300, 586, 58, 30, (255, 150, 140), 0.42, 14.0)
    ellipse(724, 586, 58, 30, (255, 150, 140), 0.42, 14.0)

    # Big glossy eyes, looking slightly up toward the viewer.
    for cx in (392, 632):
        ellipse(cx, 486, 66, 80, (255, 250, 240), 1.0, 3.0)
        ellipse(cx, 494, 52, 66, (146, 84, 32), 1.0, 3.0)
        ellipse(cx, 500, 38, 52, (74, 40, 18), 1.0, 3.0)
        ellipse(cx, 504, 26, 38, (24, 14, 10), 1.0, 2.0)
        circle(cx - 16, 462, 17, (255, 255, 255), 0.98, 2.0)
        circle(cx + 14, 526, 8, (255, 255, 255), 0.85, 2.0)
        circle(cx + 4, 448, 5, (255, 255, 255), 0.7, 1.5)
        # Upper eyelid line and two tiny lashes.
        curve(
            [
                (cx - 58, 454),
                (cx - 44, 434),
                (cx - 24, 420),
                (cx + 2, 414),
                (cx + 28, 420),
                (cx + 46, 434),
                (cx + 56, 450),
            ],
            7,
            (90, 48, 24),
            0.85,
        )
        line(cx - 56, 450, cx - 74, 436, 5, (90, 48, 24), 0.8)
        line(cx + 54, 440, cx + 70, 428, 5, (90, 48, 24), 0.8)
    # Very soft, gently raised brows.
    curve([(348, 388), (374, 376), (402, 372), (430, 378)], 7, (196, 108, 52), 0.38)
    curve([(596, 378), (624, 372), (652, 376), (678, 388)], 7, (196, 108, 52), 0.38)

    # Pink nose and a small open smile.
    triangle((478, 588), (546, 588), (512, 626), (244, 120, 138), 1.0, 3.0)
    ellipse(512, 594, 34, 16, (255, 158, 168), 0.9, 3.0)
    line(512, 626, 512, 640, 6, (150, 74, 60), 0.9)
    curve([(512, 640), (500, 652), (484, 658), (468, 654)], 6, (150, 74, 60), 0.9)
    curve([(512, 640), (524, 652), (540, 658), (556, 654)], 6, (150, 74, 60), 0.9)
    # Tiny tongue tip for extra warmth.
    ellipse(512, 668, 22, 13, (255, 150, 158), 0.95, 3.0)

    # Whiskers.
    whisker = (255, 252, 244)
    for pts in (
        [(430, 612), (330, 596), (238, 584)],
        [(432, 632), (336, 636), (246, 646)],
        [(594, 612), (694, 596), (786, 584)],
        [(592, 632), (688, 636), (778, 646)],
    ):
        curve(pts, 5, whisker, 0.85)


def paw_and_yarn():
    # Reaching paw over the blanket rim, toe beans showing.
    def paw_color(u, v):
        return lerp_color((255, 202, 132), (242, 158, 84), clamp01((v + 1) / 2))

    ellipse(716, 790, 118, 92, paw_color, 1.0, 4.0, angle=-0.25)
    ellipse(716, 806, 52, 38, (255, 170, 168), 0.95, 3.0)
    for dx, dy in ((-62, -34), (-22, -52), (22, -52), (62, -34)):
        ellipse(716 + dx, 790 + dy, 19, 24, (255, 170, 168), 0.95, 3.0)
    # A second, smaller paw resting on the rim at the left.
    ellipse(322, 822, 88, 62, paw_color, 1.0, 4.0, angle=0.15)
    ellipse(322, 838, 36, 25, (255, 170, 168), 0.9, 3.0)
    for dx in (-42, -14, 14, 42):
        ellipse(322 + dx, 796, 13, 16, (255, 170, 168), 0.85, 3.0)

    # Ball of yarn at the lower left.
    circle(176, 866, 78, (232, 112, 132), 1.0, 4.0)
    for pts in (
        [(116, 826), (176, 852), (238, 830)],
        [(108, 866), (176, 884), (244, 862)],
        [(128, 906), (182, 922), (232, 900)],
        [(150, 800), (164, 866), (146, 928)],
        [(206, 800), (198, 868), (218, 924)],
    ):
        curve(pts, 7, (196, 74, 98), 0.65)
    circle(150, 838, 16, (255, 190, 198), 0.55, 8.0)

    # Loose yarn strand curling from the ball into a small heart.
    curve(
        [
            (240, 900),
            (282, 920),
            (326, 924),
            (362, 910),
            (386, 886),
            (392, 862),
            (386, 846),
        ],
        7,
        (232, 112, 132),
        0.95,
    )
    heart(400, 820, 36, (244, 120, 140), 0.98)
    circle(386, 806, 7, (255, 210, 214), 0.9, 2.0)


def vignette():
    for y in range(H):
        for x in range(W):
            d = math.hypot(x - 512, y - 512) / 724.0
            shade = smoothstep(0.72, 1.05, d) * 0.16
            if shade > 0.0:
                blend(x, y, (120, 70, 40), shade)


def write_png(path):
    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)
        raw.extend(canvas[y * stride:(y + 1) * stride])
    compressed = zlib.compress(bytes(raw), 9)

    def chunk(kind, data):
        body = kind + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", compressed)
    png += chunk(b"IEND", b"")
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    blanket()
    ears_and_head()
    face()
    paw_and_yarn()
    vignette()

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    try:
        os.makedirs(out_dir, exist_ok=True)
        out_path = os.path.join(out_dir, "entry.png")
        write_png(out_path)
    except OSError:
        write_png("entry.png")


if __name__ == "__main__":
    main()
