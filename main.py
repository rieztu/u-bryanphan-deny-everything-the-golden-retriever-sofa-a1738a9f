#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa.

One editorial-cartoon PNG, drawn procedurally with the Python standard
library only (own bytearray rasterizer, supersampled, PNG written via
zlib/struct): a golden retriever sits proudly and perfectly calm in the
middle of an exploded sofa cushion, white stuffing everywhere. No
caption -- the torn seams, the fluff, the posture and the face tell the
whole story.
"""
import math
import os
import random
import struct
import zlib

W, H = 1600, 1200
SS = 2  # supersampling factor; box-downscaled at the end
CW, CH = W * SS, H * SS
pixels = bytearray(CW * CH * 3)
rng = random.Random(20261215)

# palette
WALL = (247, 232, 203)
WALL_D = (238, 218, 182)
FLOOR = (183, 128, 84)
FLOOR_D = (160, 108, 68)
RUG = (176, 84, 74)
RUG_D = (150, 66, 60)
SOFA = (74, 128, 132)
SOFA_D = (54, 102, 108)
SOFA_L = (98, 152, 154)
SOFA_UNDER = (138, 190, 192)  # pale underside of ripped fabric
SOFA_XD = (40, 80, 86)
FLUFF = (255, 252, 244)
FLUFF_S = (228, 222, 206)
FLUFF_CURL = (216, 208, 188)
GOLD = (233, 168, 76)
GOLD_D = (201, 128, 44)
GOLD_XD = (168, 100, 32)
GOLD_L = (240, 186, 102)
CREAM = (255, 238, 205)
INK = (58, 40, 28)
WHITE = (255, 252, 244)
BLUSH = (242, 182, 150)
SHADOW = (146, 96, 74)


# ---------------------------------------------------------------- raster
def span(y, x0, x1, color):
    """Fill one horizontal run in supersampled coordinates."""
    if y < 0 or y >= CH:
        return
    x0 = max(0, x0)
    x1 = min(CW, x1)
    if x1 <= x0:
        return
    i = (y * CW + x0) * 3
    pixels[i:i + (x1 - x0) * 3] = bytes(color) * (x1 - x0)


def rect(x0, y0, x1, y1, color):
    for y in range(int(y0 * SS), int(y1 * SS)):
        span(y, int(x0 * SS), int(x1 * SS), color)


def _ellipse_fill(cx, cy, rx, ry, color):
    cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
    if rx <= 0 or ry <= 0:
        return
    for y in range(int(cy - ry), int(cy + ry) + 1):
        t = (y - cy) / ry
        if -1.0 <= t <= 1.0:
            dx = rx * math.sqrt(1.0 - t * t)
            span(y, int(cx - dx), int(cx + dx) + 1, color)


def ell(cx, cy, rx, ry, fill, outline=None, width=4):
    if outline is not None:
        _ellipse_fill(cx, cy, rx, ry, outline)
        _ellipse_fill(cx, cy, rx - width, ry - width, fill)
    else:
        _ellipse_fill(cx, cy, rx, ry, fill)


def _rrect_fill(x0, y0, x1, y1, r, color):
    r = min(r, (x1 - x0) / 2, (y1 - y0) / 2)
    rect(x0 + r, y0, x1 - r, y1, color)
    rect(x0, y0 + r, x1, y1 - r, color)
    for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                   (x0 + r, y1 - r), (x1 - r, y1 - r)):
        _ellipse_fill(cx, cy, r, r, color)


def rrect(x0, y0, x1, y1, r, fill, outline=None, width=5):
    if outline is not None:
        _rrect_fill(x0, y0, x1, y1, r, outline)
        _rrect_fill(x0 + width, y0 + width, x1 - width, y1 - width,
                    max(1, r - width), fill)
    else:
        _rrect_fill(x0, y0, x1, y1, r, fill)


def seg(p, q, color, width):
    dist = math.hypot(q[0] - p[0], q[1] - p[1])
    steps = max(1, int(dist / max(1.0, width / 3.0)))
    for i in range(steps + 1):
        t = i / steps
        _ellipse_fill(p[0] + (q[0] - p[0]) * t,
                      p[1] + (q[1] - p[1]) * t,
                      width / 2, width / 2, color)


def line(pts, color, width=5):
    for p, q in zip(pts, pts[1:]):
        seg(p, q, color, width)


def curve(p0, p1, p2, color, width=5):
    prev = p0
    for i in range(1, 41):
        t = i / 40
        pt = ((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0],
              (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1])
        seg(prev, pt, color, width)
        prev = pt


def arc(cx, cy, rx, ry, start_deg, end_deg, color, width=2):
    steps = max(28, int((rx + ry) * abs(end_deg - start_deg) / 90))
    for i in range(steps + 1):
        a = math.radians(start_deg + (end_deg - start_deg) * i / steps)
        _ellipse_fill(cx + rx * math.cos(a), cy + ry * math.sin(a),
                      width / 2, width / 2, color)


def poly(pts, fill, outline=None, width=4):
    scaled = [(x * SS, y * SS) for x, y in pts]
    ys = [p[1] for p in scaled]
    for y in range(int(min(ys)), int(max(ys)) + 1):
        crossings = []
        for (ax, ay), (bx, by) in zip(scaled, scaled[1:] + scaled[:1]):
            if ay != by and min(ay, by) <= y < max(ay, by):
                crossings.append(ax + (y - ay) * (bx - ax) / (by - ay))
        crossings.sort()
        for a, b in zip(crossings[::2], crossings[1::2]):
            span(y, int(a), int(b) + 1, fill)
    if outline is not None:
        line(list(pts) + [pts[0]], outline, width)


# ---------------------------------------------------------------- pieces
def fluff(cx, cy, r, seed, shadow=True):
    """A cloud of cushion stuffing: overlapping lobes, shaded underside."""
    local = random.Random(seed)
    lobes = []
    for _ in range(9):
        a = local.uniform(0, math.tau)
        dist = local.uniform(0, r * 0.55)
        lobes.append((cx + dist * math.cos(a),
                      cy + dist * math.sin(a) * 0.7,
                      r * local.uniform(0.42, 0.68)))
    if shadow:
        for x, y, lr in lobes:
            ell(x, y + lr * 0.28, lr, lr * 0.82, FLUFF_S)
    for x, y, lr in lobes:
        ell(x, y, lr, lr * 0.85, FLUFF)
    # a few faint curls so it reads as stuffing, not snow
    for x, y, lr in lobes[::4]:
        arc(x, y + lr * 0.09, lr * 0.4, lr * 0.31, 210, 430, FLUFF_CURL, 2)


def torn_flap(cx, cy, w, h, angle, fill=SOFA_UNDER):
    """Jagged triangle of ripped cushion fabric pointing outward."""
    a = math.radians(angle)
    ux, uy = math.cos(a), math.sin(a)
    px, py = -uy, ux
    pts = [(cx - px * w / 2, cy - py * w / 2)]
    steps = 5
    for i in range(1, steps):
        t = i / steps
        jag = (1 if i % 2 else -1) * w * 0.10
        pts.append((cx + ux * h * t + px * (w / 2 * (1 - t) + jag),
                    cy + uy * h * t + py * (w / 2 * (1 - t) + jag)))
    pts.append((cx + ux * h, cy + uy * h))
    for i in range(steps - 1, 0, -1):
        t = i / steps
        jag = (-1 if i % 2 else 1) * w * 0.10
        pts.append((cx + ux * h * t - px * (w / 2 * (1 - t) + jag),
                    cy + uy * h * t - py * (w / 2 * (1 - t) + jag)))
    pts.append((cx + px * w / 2, cy + py * w / 2))
    poly(pts, fill, SOFA_XD, 4)


def stitches(x0, y0, x1, y1, n=9):
    for i in range(n):
        t0, t1 = i / n, (i + 0.55) / n
        line([(x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0),
              (x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1)], CREAM, 4)


def room():
    rect(0, 0, W, 880, WALL)
    rect(0, 880, W, H, FLOOR)
    for x in range(0, W, 200):
        line([(x, 880), (x - 60, H)], FLOOR_D, 4)
    line([(0, 980), (W, 980)], FLOOR_D, 4)
    line([(0, 1090), (W, 1090)], FLOOR_D, 4)
    rect(0, 852, W, 884, WALL_D)
    # crooked picture frame: even the wall art gave up
    cx, cy, w, h, ang = 238, 238, 250, 190, math.radians(-7)
    corners = []
    for dx, dy in ((-w / 2, -h / 2), (w / 2, -h / 2),
                   (w / 2, h / 2), (-w / 2, h / 2)):
        corners.append((cx + dx * math.cos(ang) - dy * math.sin(ang),
                        cy + dx * math.sin(ang) + dy * math.cos(ang)))
    poly(corners, (255, 248, 230), INK, 7)
    ell(cx - 30, cy - 18, 52, 40, (240, 196, 110))       # little sun
    poly([(cx - 95, cy + 62), (cx - 20, cy - 5), (cx + 40, cy + 62)],
         (140, 180, 140))
    poly([(cx + 5, cy + 62), (cx + 70, cy + 8), (cx + 100, cy + 62)],
         (110, 158, 116))
    # rug
    ell(800, 1052, 640, 118, RUG_D)
    ell(800, 1042, 640, 118, RUG)
    ell(800, 1042, 520, 88, (190, 100, 88))


def sofa():
    ell(800, 1010, 620, 70, SHADOW)
    # backrest
    rrect(215, 330, 1385, 800, 70, SOFA, SOFA_XD, 6)
    # two intact back cushions flanking the blast zone
    rrect(262, 372, 585, 720, 48, SOFA_L, SOFA_XD, 5)
    rrect(1015, 372, 1338, 720, 48, SOFA_L, SOFA_XD, 5)
    stitches(292, 402, 292, 690)
    stitches(1308, 402, 1308, 690)
    for cx in (423, 1176):  # tufting buttons
        for cy in (480, 610):
            ell(cx, cy, 13, 13, SOFA_D, SOFA_XD, 3)
    # centre back cushion: split open, stuffing bulging out behind the dog
    rrect(600, 372, 1000, 730, 48, SOFA_D, SOFA_XD, 5)
    fluff(800, 520, 215, seed=11)
    fluff(640, 640, 140, seed=12)
    fluff(965, 640, 140, seed=13)
    fluff(575, 760, 105, seed=14)
    fluff(1030, 760, 105, seed=15)
    # ripped slits in the "intact" cushions too, stuffing escaping
    for sx, cy in ((430, 545), (1170, 545)):
        jag = [(sx - 78, cy), (sx - 45, cy - 20), (sx - 14, cy + 6),
               (sx + 18, cy - 18), (sx + 48, cy + 5), (sx + 78, cy - 10),
               (sx + 48, cy + 22), (sx + 16, cy + 9), (sx - 16, cy + 25),
               (sx - 48, cy + 10)]
        poly(jag, SOFA_XD)
        fluff(sx, cy + 4, 72, seed=60 + sx // 100)
    torn_flap(648, 470, 150, 190, 205)
    torn_flap(955, 465, 150, 195, -25)
    torn_flap(800, 395, 170, 150, -90)
    # arms
    rrect(150, 545, 335, 945, 65, SOFA, SOFA_XD, 6)
    rrect(1265, 545, 1450, 945, 65, SOFA, SOFA_XD, 6)
    ell(242, 568, 96, 52, SOFA_L, SOFA_XD, 5)
    ell(1358, 568, 96, 52, SOFA_L, SOFA_XD, 5)
    # seat base + surviving side seat cushions
    rrect(215, 760, 1385, 985, 45, SOFA, SOFA_XD, 6)
    rrect(300, 712, 590, 830, 38, SOFA_L, SOFA_XD, 5)
    rrect(1010, 712, 1300, 830, 38, SOFA_L, SOFA_XD, 5)
    # little wooden feet
    for x in (300, 1245):
        poly([(x, 975), (x + 55, 975), (x + 45, 1035), (x + 10, 1035)],
             (110, 72, 44), INK, 4)
    # the exploded middle seat: a crater of fluff the dog reigns from
    ell(800, 825, 265, 78, SOFA_XD)
    fluff(800, 800, 230, seed=21)
    fluff(620, 838, 130, seed=22)
    fluff(985, 838, 130, seed=23)
    torn_flap(575, 800, 130, 170, 168)
    torn_flap(1030, 800, 130, 175, 12)
    torn_flap(700, 872, 150, 130, 78)
    torn_flap(910, 872, 150, 135, 102)
    # ripped seam gaping across the seat front, stitches snapped
    jag = [(560, 905), (640, 882), (715, 908), (800, 884), (885, 908),
           (960, 882), (1040, 905), (960, 932), (880, 910), (800, 936),
           (720, 910), (640, 934)]
    poly(jag, SOFA_XD)
    fluff(800, 912, 95, seed=24)
    stitches(575, 952, 760, 952, n=6)
    stitches(845, 952, 1030, 952, n=6)


def dog():
    cx = 800
    # tail sweeping out to the right, tapered, unbothered
    tail = []
    for i in range(26):
        t = i / 25
        tail.append(((1 - t) ** 2 * 950 + 2 * (1 - t) * t * 1160 + t * t * 1248,
                     (1 - t) ** 2 * 850 + 2 * (1 - t) * t * 885 + t * t * 752,
                     40 - 17 * t))
    for x, y, r in tail:
        ell(x, y, r + 3, (r + 3) * 0.9, GOLD_XD)
    for x, y, r in tail:
        ell(x, y, r, r * 0.9, GOLD)
    for x, y, r in tail[20:]:  # pale feathery tip
        ell(x, y, r * 0.62, r * 0.52, CREAM)
    # haunches splayed either side, planted in the wreckage
    ell(cx - 205, 815, 125, 105, GOLD, GOLD_XD, 5)
    ell(cx + 205, 815, 125, 105, GOLD, GOLD_XD, 5)
    ell(cx - 258, 888, 78, 38, GOLD, GOLD_XD, 5)   # hind paws
    ell(cx + 258, 888, 78, 38, GOLD, GOLD_XD, 5)
    for sx in (-1, 1):
        for k in (-28, 0, 28):
            line([(cx + sx * 265 + k, 862), (cx + sx * 265 + k, 892)],
                 GOLD_XD, 5)
    # upright, proud torso
    ell(cx, 655, 195, 240, GOLD, GOLD_XD, 5)
    ell(cx, 700, 128, 185, CREAM)                  # chest
    for i in range(5):                             # chest fluff zigzag
        y = 560 + i * 52
        poly([(cx - 62, y), (cx, y + 42), (cx + 62, y), (cx, y + 18)], CREAM)
    # front legs ramrod straight, paws together: a statue of innocence
    for sx in (-1, 1):
        rrect(cx + sx * 108 - 42, 690, cx + sx * 108 + 42, 905, 40,
              GOLD, GOLD_XD, 5)
        ell(cx + sx * 108, 905, 62, 36, CREAM, GOLD_XD, 5)
        for k in (-22, 22):
            line([(cx + sx * 108 + k, 884), (cx + sx * 108 + k, 916)],
                 GOLD_XD, 5)
    # a tuft of evidence stuck to one front paw
    fluff(cx - 150, 918, 42, seed=31)
    # ---- head: serene, chin up, denying everything ----
    # floppy ears
    ell(cx - 168, 395, 72, 150, GOLD_D, GOLD_XD, 5)
    ell(cx + 168, 395, 72, 150, GOLD_D, GOLD_XD, 5)
    ell(cx - 168, 425, 42, 105, GOLD_XD)
    ell(cx + 168, 425, 42, 105, GOLD_XD)
    ell(cx, 385, 178, 165, GOLD, GOLD_XD, 5)
    ell(cx, 300, 130, 78, GOLD_L)                  # forehead light
    # muzzle
    ell(cx, 472, 108, 80, CREAM, GOLD_XD, 4)
    ell(cx, 428, 46, 34, INK)                      # nose
    ell(cx - 14, 418, 14, 9, WHITE)
    line([(cx, 460), (cx, 486)], INK, 6)
    curve((cx, 486), (cx - 34, 508), (cx - 68, 494), INK, 6)
    curve((cx, 486), (cx + 34, 508), (cx + 68, 494), INK, 6)
    # one small tuft hanging from the corner of the mouth. Coincidence.
    fluff(cx + 90, 520, 44, seed=32)
    # calm half-lidded eyes, looking straight at you. Nothing happened.
    for sx in (-1, 1):
        ex = cx + sx * 82
        ell(ex, 378, 30, 30, WHITE, INK, 4)
        ell(ex, 382, 16, 16, (96, 58, 30))
        ell(ex, 382, 8, 8, INK)
        ell(ex + 5, 375, 4, 4, WHITE)
        poly([(ex - 34, 376), (ex + 34, 376), (ex + 30, 342),
              (ex - 30, 342)], GOLD)               # heavy relaxed lid
        line([(ex - 34, 374), (ex + 34, 374)], INK, 6)
        curve((ex - 38, 322), (ex, 306), (ex + 38, 322), GOLD_XD, 8)
    # cheek blush of pure composure
    ell(cx - 128, 452, 30, 18, BLUSH)
    ell(cx + 128, 452, 30, 18, BLUSH)
    # the crown: a blob of stuffing perched on his head
    fluff(cx + 58, 218, 62, seed=33)


def aftermath():
    # fluff piles spilling onto the rug and floor
    for cx, cy, r, seed in ((330, 985, 105, 41), (520, 1035, 85, 42),
                            (1090, 1030, 90, 43), (1290, 975, 110, 44),
                            (800, 1075, 95, 45), (180, 1060, 70, 46),
                            (1430, 1065, 72, 47)):
        fluff(cx, cy, r, seed=seed)
    # stuffing draped over both sofa arms
    fluff(250, 545, 78, seed=48)
    fluff(1360, 540, 84, seed=49)
    # floating tufts still drifting down all over the room
    spots = [(150, 180, 46), (420, 120, 38), (620, 170, 52), (1010, 130, 44),
             (1250, 190, 56), (1460, 320, 48), (120, 430, 42), (1490, 620, 40),
             (520, 300, 34), (1100, 320, 36), (330, 640, 40), (1280, 700, 38),
             (700, 90, 34), (905, 95, 30), (90, 760, 44), (1520, 850, 46)]
    for i, (cx, cy, r) in enumerate(spots):
        fluff(cx, cy, r, seed=100 + i)
    # a few stray single feathers of stuffing near the floor
    for i in range(26):
        x = rng.uniform(90, 1510)
        y = rng.uniform(930, 1140)
        fluff(x, y, rng.uniform(16, 30), seed=300 + i, shadow=False)


# ---------------------------------------------------------------- output
def downscale():
    out = bytearray(W * H * 3)
    stride = CW * 3
    for y in range(H):
        src = (y * SS) * stride
        dst = y * W * 3
        for x in range(W):
            i = src + x * SS * 3
            j = dst + x * 3
            out[j] = (pixels[i] + pixels[i + 3] +
                      pixels[i + stride] + pixels[i + stride + 3]) // 4
            out[j + 1] = (pixels[i + 1] + pixels[i + 4] +
                          pixels[i + stride + 1] +
                          pixels[i + stride + 4]) // 4
            out[j + 2] = (pixels[i + 2] + pixels[i + 5] +
                          pixels[i + stride + 2] +
                          pixels[i + stride + 5]) // 4
    return bytes(out)


def write_png(path, rgb):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + rgb[y * W * 3:(y + 1) * W * 3]
                   for y in range(H))
    blob = (b"\x89PNG\r\n\x1a\n" +
            chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)) +
            chunk(b"IDAT", zlib.compress(raw, 9)) +
            chunk(b"IEND", b""))
    with open(path, "wb") as fh:
        fh.write(blob)


def main():
    room()
    sofa()
    dog()
    aftermath()
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downscale())


if __name__ == "__main__":
    main()
