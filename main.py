#!/usr/bin/env python3
"""Loaf Achieved: a flour-dusted kitchen robot hoists its first sourdough.

Stdlib-only rasteriser. Draws the scene at 2x with scanline spans, box
downsamples to 1024x1024 and writes a PNG to /output/entry.png
(or ./entry.png when /output is not writable).
"""
import math
import os
import struct
import zlib

S = 2            # supersample factor
W = 1024 * S
H = 1024 * S
px = bytearray(W * H * 3)


def _blend_row(y, x0, x1, rgb, alpha):
    if y < 0 or y >= H:
        return
    x0 = max(0, x0)
    x1 = min(W - 1, x1)
    if x1 < x0:
        return
    base = (y * W + x0) * 3
    n = x1 - x0 + 1
    if alpha >= 255:
        px[base:base + n * 3] = bytes(rgb) * n
        return
    ia = 255 - alpha
    r, g, b = rgb
    for i in range(base, base + n * 3, 3):
        px[i] = (r * alpha + px[i] * ia) // 255
        px[i + 1] = (g * alpha + px[i + 1] * ia) // 255
        px[i + 2] = (b * alpha + px[i + 2] * ia) // 255


def ellipse(cx, cy, rx, ry, rgb, alpha=255):
    cx, cy, rx, ry = cx * S, cy * S, rx * S, ry * S
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if abs(t) > 1:
            continue
        dx = rx * math.sqrt(1 - t * t)
        _blend_row(y, int(cx - dx), int(cx + dx), rgb, alpha)


def polygon(points, rgb, alpha=255):
    pts = [(x * S, y * S) for x, y in points]
    ys = [p[1] for p in pts]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        xs = []
        for i in range(len(pts)):
            x1, y1 = pts[i]
            x2, y2 = pts[(i + 1) % len(pts)]
            if (y1 <= y < y2) or (y2 <= y < y1):
                xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
        xs.sort()
        for i in range(0, len(xs) - 1, 2):
            _blend_row(y, int(xs[i]), int(xs[i + 1]), rgb, alpha)


def capsule(x1, y1, x2, y2, w, rgb, alpha=255):
    dx, dy = x2 - x1, y2 - y1
    length = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / length * w / 2, dx / length * w / 2
    polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
             (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], rgb, alpha)
    ellipse(x1, y1, w / 2, w / 2, rgb, alpha)
    ellipse(x2, y2, w / 2, w / 2, rgb, alpha)


def rrect(x, y, w, h, r, rgb, alpha=255):
    polygon([(x + r, y), (x + w - r, y), (x + w, y + r), (x + w, y + h - r),
             (x + w - r, y + h), (x + r, y + h), (x, y + h - r),
             (x, y + r)], rgb, alpha)
    for cx, cy in [(x + r, y + r), (x + w - r, y + r),
                   (x + r, y + h - r), (x + w - r, y + h - r)]:
        ellipse(cx, cy, r, r, rgb, alpha)


def smooth(points, closed=True, steps=14):
    """Catmull-Rom sampling through control points."""
    pts = list(points)
    if closed:
        ext = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        ext = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(len(ext) - 3):
        p0, p1, p2, p3 = ext[i:i + 4]
        for j in range(steps):
            t = j / steps
            t2, t3 = t * t, t * t * t
            out.append(tuple(
                0.5 * ((2 * p1[k]) + (-p0[k] + p2[k]) * t
                       + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                       + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3)
                for k in (0, 1)))
    if closed:
        out.append(out[0])
    else:
        out.append(pts[-1])
    return out


def blob(points, rgb, alpha=255):
    polygon(smooth(points), rgb, alpha)


def sparkle(cx, cy, r, rgb, alpha=255):
    polygon([(cx, cy - r), (cx + r * 0.22, cy - r * 0.22), (cx + r, cy),
             (cx + r * 0.22, cy + r * 0.22), (cx, cy + r),
             (cx - r * 0.22, cy + r * 0.22), (cx - r, cy),
             (cx - r * 0.22, cy - r * 0.22)], rgb, alpha)


# palette — v2 revision: deep warm kitchen so the golden loaf, white
# flour and the robot's glowing face pop at thumbnail size (v1's pale
# cream wall washed the loaf out and the window/shelf competed).
CREAM = (74, 44, 52)
PEACH = (146, 78, 52)
FLOOR = (104, 58, 36)
FLOOR_D = (78, 40, 26)
TEAL = (24, 128, 133)
TEAL_D = (16, 96, 104)
FACE = (18, 43, 54)
AMBER = (255, 190, 74)
PINK = (240, 138, 138)
APRON = (222, 84, 70)
APRON_D = (196, 62, 52)
CRUST = (201, 122, 46)
CRUST_L = (226, 158, 74)
CRUST_D = (158, 88, 34)
SCORE = (250, 226, 176)
FLOUR = (255, 252, 244)
WOOD = (150, 94, 52)
WOOD_D = (116, 68, 36)


def background():
    for y in range(H):
        t = y / H
        rgb = tuple(int(CREAM[i] + (PEACH[i] - CREAM[i]) * t) for i in range(3))
        _blend_row(y, 0, W - 1, rgb, 255)
    # one warm spotlight behind robot + loaf; kitchen only as dim hints
    ellipse(512, 475, 505, 475, (255, 205, 125), 38)  # one soft glow
    # pendant lamps, small and high
    for cx in (120, 904):
        capsule(cx, 0, cx, 54, 6, (40, 24, 24))
        polygon([(cx - 46, 100), (cx + 46, 100), (cx + 22, 52),
                 (cx - 22, 52)], TEAL_D)
        ellipse(cx, 104, 30, 12, AMBER)
        ellipse(cx, 132, 66, 40, (255, 214, 120), 55)
    # floor
    polygon([(0, 884), (1024, 884), (1024, 1024), (0, 1024)], FLOOR)
    polygon([(0, 884), (1024, 884), (1024, 900), (0, 900)], FLOOR_D)
    for x in (140, 330, 520, 710, 900):
        capsule(x, 1024, x + 46, 902, 5, FLOOR_D, 120)
    ellipse(512, 962, 320, 42, (40, 20, 14), 110)


def flour_sack():
    # spilled puddle + footprints of flour
    ellipse(196, 956, 150, 30, FLOUR, 235)
    ellipse(300, 972, 90, 20, FLOUR, 200)
    ellipse(726, 972, 104, 20, FLOUR, 170)
    for x, y, a in [(392, 946, 200), (452, 972, 170), (640, 950, 150)]:
        ellipse(x, y, 26, 11, FLOUR, a)
    # tipped sack
    blob([(96, 946), (104, 884), (140, 846), (196, 838), (238, 862),
          (252, 916), (240, 950), (170, 962)], (238, 222, 192))
    blob([(120, 884), (150, 850), (204, 848), (232, 876), (196, 898),
          (140, 900)], FLOUR)
    ellipse(178, 914, 34, 30, (250, 240, 214))
    ellipse(178, 840, 30, 16, (226, 206, 170))
    capsule(150, 852, 206, 852, 9, (206, 172, 120))
    # wheat mark
    capsule(178, 934, 178, 896, 5, (206, 158, 74))
    for dy in (0, 12, 24):
        ellipse(166, 902 + dy, 9, 13, (222, 172, 88))
        ellipse(190, 902 + dy, 9, 13, (222, 172, 88))
    # flour cloud: big readable puffs — the "lost a fight" punchline
    for cx, cy, r, a in [(262, 818, 48, 105), (316, 764, 38, 92),
                         (222, 752, 34, 90), (282, 706, 28, 80),
                         (356, 700, 24, 100), (706, 706, 28, 72),
                         (758, 660, 22, 66), (800, 720, 19, 85)]:
        ellipse(cx, cy, r, r * 0.78, FLOUR, a)


def robot():
    # legs: wide braced stance, right foot sliding in spilled flour
    capsule(446, 870, 408, 932, 52, TEAL_D)
    ellipse(398, 950, 68, 25, TEAL_D)
    ellipse(398, 941, 68, 21, TEAL)
    capsule(590, 868, 676, 916, 52, TEAL_D)
    ellipse(716, 928, 66, 24, TEAL)
    ellipse(716, 920, 66, 20, TEAL_D)
    for cx, a in [(790, 170), (848, 130), (896, 95)]:
        ellipse(cx, 946, 34, 10, FLOUR, a)   # skid marks
    # body
    blob([(356, 742), (372, 660), (452, 622), (580, 622), (656, 664),
          (672, 756), (652, 862), (560, 892), (452, 892), (372, 858)],
         TEAL)
    ellipse(430, 720, 66, 110, (255, 255, 255), 34)
    # apron, dusted and hand-printed with flour
    blob([(404, 716), (624, 716), (640, 800), (622, 876), (512, 890),
          (408, 876), (390, 796)], APRON)
    polygon([(404, 716), (624, 716), (628, 748), (400, 748)], APRON_D)
    capsule(404, 716, 372, 668, 13, APRON_D)
    capsule(624, 716, 656, 668, 13, APRON_D)
    for cx, cy, rx, ry, a in [(448, 842, 42, 22, 68), (592, 770, 34, 19, 60),
                               (500, 742, 48, 15, 55), (420, 776, 21, 28, 95),
                               (606, 850, 30, 16, 92)]:
        ellipse(cx, cy, rx, ry, FLOUR, a)
    # flour handprint on the apron
    ellipse(522, 828, 27, 31, FLOUR, 235)
    for dx, dy, r in [(-30, -34, 10), (-11, -44, 11), (9, -45, 11),
                      (27, -36, 10), (38, -8, 10)]:
        capsule(522 + dx * 0.4, 812 + dy * 0.4, 522 + dx, 812 + dy,
                r * 1.5, FLOUR, 235)
    # arms hoisting the board: thick, elbows bent under the strain,
    # flour-dusted along their length
    capsule(392, 688, 252, 516, 62, TEAL)
    capsule(252, 516, 198, 368, 56, TEAL)
    capsule(640, 688, 782, 548, 62, TEAL)
    capsule(782, 548, 838, 468, 56, TEAL)
    for cx, cy, r, a in [(300, 570, 26, 150), (226, 450, 22, 140),
                         (724, 606, 26, 150), (812, 512, 20, 135)]:
        ellipse(cx, cy, r, r * 0.8, FLOUR, a)
    ellipse(278, 580, 20, 34, AMBER)   # elbow lights
    ellipse(742, 612, 20, 34, AMBER)
    # head: white helmet rim, dark screen face
    ellipse(512, 572, 208, 176, (240, 248, 246))
    ellipse(512, 584, 208, 168, (214, 232, 230))
    ellipse(512, 572, 204, 172, (240, 248, 246))
    ellipse(512, 580, 172, 142, FACE)
    ellipse(420, 496, 52, 28, (255, 255, 255), 26)   # screen gloss
    # ear caps
    ellipse(312, 592, 26, 44, TEAL)
    ellipse(712, 592, 26, 44, TEAL)
    ellipse(312, 592, 13, 26, AMBER)
    ellipse(712, 592, 13, 26, AMBER)
    # bent antenna, knocked sideways by the loaf
    capsule(636, 452, 700, 398, 11, TEAL_D)
    ellipse(708, 392, 17, 17, AMBER)
    ellipse(702, 386, 6, 6, (255, 244, 210))
    # flour dusted across the face: a white cap + cheek patch, big
    # enough to read as flour (not grey spots) at thumbnail size
    ellipse(470, 472, 70, 26, FLOUR, 190)
    ellipse(396, 540, 24, 40, FLOUR, 165)
    ellipse(622, 500, 32, 17, FLOUR, 160)
    ellipse(512, 438, 52, 19, FLOUR, 175)
    for cx, cy, r in [(492, 462, 12), (548, 468, 10), (370, 620, 11),
                      (652, 562, 10), (428, 668, 11)]:
        ellipse(cx, cy, r, r, FLOUR, 210)
    # eyes: one wide and hopeful, one squinting with pride
    ellipse(446, 580, 36, 50, AMBER)
    ellipse(459, 560, 13, 18, (255, 252, 240))
    capsule(536, 596, 580, 564, 22, AMBER)
    capsule(580, 564, 624, 594, 22, AMBER)
    # cheeks + open delighted mouth
    ellipse(412, 644, 36, 21, PINK, 215)
    ellipse(612, 644, 36, 21, PINK, 215)
    blob([(478, 640), (546, 640), (540, 686), (512, 700), (486, 686)],
         (255, 244, 224))
    blob([(492, 668), (532, 668), (524, 690), (502, 690)], (242, 120, 120))


def board_and_loaf():
    # v2: board strongly tilted and VISIBLE below the loaf (v1 hid it),
    # loaf truly lopsided — high dome left, right lobe drooping down
    # past the board's edge beside the robot's head like it is melting.
    polygon([(96, 318), (918, 462), (908, 506), (88, 362)], WOOD_D)
    polygon([(96, 318), (918, 462), (914, 484), (92, 340)], (196, 138, 82))
    ellipse(104, 340, 16, 22, (226, 176, 112))
    ellipse(912, 484, 15, 21, (226, 176, 112))
    # drop shadow of the loaf on the board / background
    blob([(186, 372), (206, 244), (316, 152), (500, 108), (682, 150),
          (806, 244), (884, 378), (896, 522), (852, 606), (776, 588),
          (742, 492), (706, 448), (540, 414), (340, 384), (230, 378)],
         (52, 26, 18), 130)
    # the loaf
    blob([(172, 356), (194, 230), (304, 138), (488, 94), (670, 136),
          (794, 230), (872, 364), (884, 508), (840, 592), (764, 574),
          (730, 478), (694, 434), (528, 400), (328, 370), (216, 364)],
         CRUST)
    blob([(222, 330), (252, 224), (356, 156), (492, 128), (624, 156),
          (722, 228), (782, 322), (700, 368), (470, 348), (300, 350)],
         CRUST_L)
    # sagging lobe: darker underside + deep crease where it folds over
    blob([(730, 478), (764, 574), (840, 592), (884, 508), (872, 364),
          (800, 420), (752, 430)], CRUST_D, 170)
    capsule(724, 452, 790, 548, 16, (110, 58, 20), 190)
    capsule(748, 438, 812, 520, 10, (110, 58, 20), 140)
    # flour dusting on the crust: big white patches, readable small
    for cx, cy, rx, ry, a in [(360, 188, 62, 20, 78), (548, 158, 68, 19, 72),
                               (688, 214, 46, 17, 66), (272, 272, 38, 15, 60),
                               (772, 318, 32, 13, 92), (452, 238, 42, 14, 85)]:
        ellipse(cx, cy, rx, ry, FLOUR, a)
    # scoring: short curved pale slashes (v1's straight sticks read
    # as fries); each slash is three segments following the dome
    for pts in [[(306, 238), (372, 282), (446, 306)],
                [(452, 196), (530, 244), (612, 270)],
                [(598, 208), (672, 258), (740, 300)],
                [(716, 300), (776, 356), (820, 420)]]:
        for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
            capsule(x1, y1 + 6, x2, y2 + 6, 21, CRUST_D, 140)
            capsule(x1, y1, x2, y2, 24, SCORE, 210)
            capsule(x1, y1, x2, y2, 8, CRUST_L, 200)
    # crumbs tumbling off the sagging end
    for cx, cy, r in [(872, 632, 13), (838, 688, 10), (884, 736, 9),
                      (812, 752, 8), (858, 800, 7)]:
        ellipse(cx, cy, r, r * 0.8, CRUST_L)
    # flour burst where loaf meets board, both ends
    for cx, cy, r, a in [(182, 368, 46, 200), (884, 478, 42, 190),
                         (128, 314, 28, 160), (936, 428, 26, 150),
                         (240, 402, 30, 150)]:
        ellipse(cx, cy, r, r * 0.72, FLOUR, a)
    # hands gripping the board ends, fingers curled over the top
    for hx, hy in [(188, 362), (846, 482)]:
        ellipse(hx, hy, 40, 38, TEAL_D)
        ellipse(hx, hy - 7, 36, 32, TEAL)
        for dx in (-24, 0, 24):
            capsule(hx + dx, hy - 20, hx + dx, hy - 52, 18, TEAL_D)
            ellipse(hx + dx, hy - 55, 10, 10, FLOUR, 220)
        ellipse(hx, hy + 10, 24, 14, FLOUR, 170)


def sparkles():
    for cx, cy, r in [(238, 140, 24), (852, 150, 20), (788, 96, 15),
                      (150, 540, 16), (896, 540, 15)]:
        sparkle(cx, cy, r, (255, 196, 84), 220)


def downsample():
    out = bytearray(1024 * 1024 * 3)
    for y in range(1024):
        r0 = (2 * y) * W * 3
        r1 = (2 * y + 1) * W * 3
        o = y * 1024 * 3
        for x in range(1024):
            i0 = r0 + 6 * x
            i1 = r1 + 6 * x
            out[o] = (px[i0] + px[i0 + 3] + px[i1] + px[i1 + 3]) >> 2
            out[o + 1] = (px[i0 + 1] + px[i0 + 4] + px[i1 + 1] + px[i1 + 4]) >> 2
            out[o + 2] = (px[i0 + 2] + px[i0 + 5] + px[i1 + 2] + px[i1 + 5]) >> 2
            o += 3
    return out


def write_png(path, rgb):
    raw = b"".join(b"\x00" + bytes(rgb[y * 3072:(y + 1) * 3072])
                   for y in range(1024))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", 1024, 1024, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(raw, 9))
           + chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    background()
    flour_sack()
    robot()
    board_and_loaf()
    sparkles()
    rgb = downsample()
    out = "/output/entry.png"
    try:
        os.makedirs("/output", exist_ok=True)
        size = write_png(out, rgb)
    except OSError:
        out = os.path.join(os.getcwd(), "entry.png")
        size = write_png(out, rgb)
    print(f"wrote {out} ({size} bytes, 1024x1024)")


if __name__ == "__main__":
    main()
