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


# palette
CREAM = (250, 231, 199)
PEACH = (244, 205, 158)
FLOOR = (176, 106, 64)
FLOOR_D = (146, 82, 46)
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
    ellipse(512, 470, 470, 440, (255, 240, 208), 90)
    ellipse(512, 470, 380, 360, (255, 244, 218), 80)
    # window, left
    rrect(52, 128, 178, 322, 88, (255, 250, 236))
    rrect(68, 144, 146, 290, 72, (186, 226, 218))
    ellipse(112, 208, 34, 34, (255, 214, 110))
    capsule(141, 148, 141, 430, 10, (255, 250, 236))
    capsule(72, 292, 210, 292, 10, (255, 250, 236))
    # shelf with jars, right
    rrect(786, 306, 196, 16, 8, WOOD)
    for x, w, h, c in [(800, 46, 92, (216, 138, 112)),
                       (856, 52, 118, (122, 184, 168)),
                       (918, 48, 84, (232, 188, 110))]:
        rrect(x, 306 - h, w, h, 10, c)
        rrect(x - 3, 306 - h - 14, w + 6, 16, 7, WOOD_D)
        ellipse(x + w / 2, 306 - h / 2, w * 0.3, h * 0.28, (255, 255, 255), 46)
    # pendant lamps
    for cx in (128, 896):
        capsule(cx, 0, cx, 66, 6, WOOD_D)
        polygon([(cx - 52, 118), (cx + 52, 118), (cx + 26, 64),
                 (cx - 26, 64)], TEAL_D)
        ellipse(cx, 122, 34, 13, AMBER)
        ellipse(cx, 150, 74, 44, (255, 214, 120), 42)
    # floor
    polygon([(0, 884), (1024, 884), (1024, 1024), (0, 1024)], FLOOR)
    polygon([(0, 884), (1024, 884), (1024, 900), (0, 900)], FLOOR_D)
    for x in (140, 330, 520, 710, 900):
        capsule(x, 1024, x + 46, 902, 5, FLOOR_D, 120)
    ellipse(512, 962, 300, 40, (120, 64, 34), 70)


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
    # flour cloud puffs drifting up from the sack
    for cx, cy, r, a in [(258, 820, 30, 120), (300, 772, 22, 95),
                         (222, 756, 17, 80), (338, 716, 14, 65)]:
        ellipse(cx, cy, r, r * 0.78, FLOUR, a)


def robot():
    # legs: one planted, one kicked up in triumph
    capsule(452, 876, 444, 934, 44, TEAL_D)
    ellipse(440, 950, 62, 24, TEAL_D)
    ellipse(440, 942, 62, 20, TEAL)
    capsule(592, 868, 660, 908, 44, TEAL_D)
    ellipse(692, 902, 60, 24, TEAL)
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
    for cx, cy, rx, ry, a in [(448, 842, 44, 24, 120), (592, 770, 34, 20, 95),
                               (500, 742, 52, 15, 80), (420, 776, 22, 30, 90)]:
        ellipse(cx, cy, rx, ry, FLOUR, a)
    # flour handprint on the apron
    ellipse(522, 828, 27, 31, FLOUR, 235)
    for dx, dy, r in [(-30, -34, 10), (-11, -44, 11), (9, -45, 11),
                      (27, -36, 10), (38, -8, 10)]:
        capsule(522 + dx * 0.4, 812 + dy * 0.4, 522 + dx, 812 + dy,
                r * 1.5, FLOUR, 235)
    # arms hoisting the board
    capsule(392, 688, 262, 512, 52, TEAL)
    capsule(262, 512, 214, 392, 46, TEAL)
    capsule(640, 688, 768, 528, 52, TEAL)
    capsule(768, 528, 816, 436, 46, TEAL)
    ellipse(300, 590, 20, 34, AMBER)   # elbow lights
    ellipse(730, 600, 20, 34, AMBER)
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
    # flour dusted across the face: forehead smear + cheek patch
    ellipse(466, 476, 46, 17, FLOUR, 185)
    ellipse(392, 548, 20, 34, FLOUR, 150)
    ellipse(614, 508, 26, 13, FLOUR, 160)
    for cx, cy, r in [(492, 462, 9), (540, 470, 7), (372, 612, 8),
                      (648, 560, 7), (430, 664, 8)]:
        ellipse(cx, cy, r, r, FLOUR, 170)
    # eyes: one wide and hopeful, one squinting with pride
    ellipse(446, 578, 30, 42, AMBER)
    ellipse(457, 562, 11, 15, (255, 252, 240))
    capsule(540, 592, 578, 566, 17, AMBER)
    capsule(578, 566, 616, 590, 17, AMBER)
    # cheeks + open delighted mouth
    ellipse(412, 644, 36, 21, PINK, 215)
    ellipse(612, 644, 36, 21, PINK, 215)
    blob([(478, 640), (546, 640), (540, 686), (512, 700), (486, 686)],
         (255, 244, 224))
    blob([(492, 668), (532, 668), (524, 690), (502, 690)], (242, 120, 120))


def board_and_loaf():
    # tilted board, right end dipping under the weight
    polygon([(150, 352), (872, 428), (866, 458), (146, 382)], WOOD)
    polygon([(150, 352), (872, 428), (870, 440), (148, 364)], (178, 120, 70))
    # the loaf: huge, lopsided, right lobe sagging over the board's edge
    blob([(196, 356), (216, 252), (306, 176), (452, 128), (614, 138),
          (738, 196), (816, 288), (838, 392), (820, 478), (762, 512),
          (716, 470), (700, 420), (560, 398), (368, 376), (240, 366)],
         CRUST)
    blob([(240, 330), (268, 238), (360, 176), (492, 150), (622, 168),
          (716, 226), (772, 312), (700, 356), (480, 344), (320, 344)],
         CRUST_L)
    # sagging lobe shading + crease where it folds over the edge
    blob([(716, 420), (762, 512), (820, 478), (838, 392), (812, 330),
          (756, 368)], CRUST_D, 150)
    capsule(712, 428, 772, 492, 13, (128, 70, 26), 160)
    # flour dusting on the crust
    for cx, cy, rx, ry, a in [(360, 196, 66, 24, 130), (540, 168, 74, 22, 120),
                               (678, 224, 52, 20, 110), (288, 272, 40, 17, 100),
                               (756, 322, 34, 15, 90)]:
        ellipse(cx, cy, rx, ry, FLOUR, a)
    # scoring slashes following the lean
    for (x1, y1), (x2, y2) in [((318, 252), (438, 322)),
                               ((452, 216), (584, 296)),
                               ((592, 224), (716, 316)),
                               ((712, 300), (796, 384))]:
        capsule(x1, y1 + 7, x2, y2 + 7, 25, CRUST_D, 130)
        capsule(x1, y1, x2, y2, 23, SCORE)
    # crumbs tumbling off the sagging end
    for cx, cy, r in [(852, 520, 10), (828, 574, 8), (864, 622, 7),
                      (806, 640, 6), (846, 688, 5)]:
        ellipse(cx, cy, r, r * 0.8, CRUST_L)
    # flour puffs where loaf meets board
    for cx, cy, r, a in [(196, 368, 34, 130), (852, 452, 30, 120),
                         (150, 322, 20, 90), (884, 408, 18, 85)]:
        ellipse(cx, cy, r, r * 0.72, FLOUR, a)
    # hands gripping the board ends, fingers curled over the top
    for hx, hy in [(206, 380), (818, 452)]:
        ellipse(hx, hy, 34, 32, TEAL_D)
        ellipse(hx, hy - 6, 30, 27, TEAL)
        for dx in (-20, 0, 20):
            capsule(hx + dx, hy - 18, hx + dx, hy - 44, 15, TEAL_D)
            ellipse(hx + dx, hy - 46, 8, 8, FLOUR, 200)
        ellipse(hx, hy + 8, 20, 12, FLOUR, 130)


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
