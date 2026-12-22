#!/usr/bin/env python3
"""A cat working the night shift as a convenience-store cashier.

Pure standard library. Flat-shape illustration rendered at 2x and
downsampled to a 1024x1024 PNG. Deterministic; no network, no clock.
"""
import math
import os
import struct
import zlib

SS = 2                 # supersampling factor
SIZE = 1024            # final image is SIZE x SIZE
W = H = SIZE * SS


def C(hexstr):
    h = hexstr.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


# Palette: warm store interior against a deep-blue night.
NIGHT = C("#16264f")
NIGHT2 = C("#22376e")
WALL = C("#f7e3bd")
WALL2 = C("#f2d49c")
FLOOR = C("#c98d5f")
TEAL = C("#0e7c86")
TEAL_D = C("#0a5a63")
TEAL_L = C("#35a7b4")
CREAM = C("#fff6e3")
INK = C("#26303e")
CAT = C("#f5a84b")        # orange tabby
CAT_D = C("#dd8430")
CAT_L = C("#ffd9a8")
PINK = C("#f49bb4")
RED = C("#e8483f")
YELLOW = C("#ffc93c")
GREEN = C("#3fae5a")
BLUE = C("#3a7bd5")
PURPLE = C("#8a5fc0")
WHITE = C("#ffffff")
GREY = C("#8b98a8")
GREY_D = C("#4c5866")
BROWN = C("#7a4a2b")


class Canvas:
    def __init__(self):
        self.buf = bytearray(W * H * 3)

    def _span(self, y, x0, x1, col):
        if y < 0 or y >= H:
            return
        x0 = max(0, int(x0))
        x1 = min(W - 1, int(x1))
        if x1 < x0:
            return
        i = (y * W + x0) * 3
        n = x1 - x0 + 1
        self.buf[i:i + n * 3] = bytes(col) * n

    def rect(self, x, y, w, h, col):
        x, y, w, h = x * SS, y * SS, w * SS, h * SS
        for yy in range(int(y), int(y + h)):
            self._span(yy, x, x + w - 1, col)

    def rrect(self, x, y, w, h, r, col):
        self.rect(x + r, y, w - 2 * r, h, col)
        self.rect(x, y + r, w, h - 2 * r, col)
        for cx, cy in ((x + r, y + r), (x + w - r, y + r),
                       (x + r, y + h - r), (x + w - r, y + h - r)):
            self.circle(cx, cy, r, col)

    def circle(self, cx, cy, r, col):
        self.ellipse(cx, cy, r, r, col)

    def ellipse(self, cx, cy, rx, ry, col):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        for yy in range(int(cy - ry), int(cy + ry) + 1):
            t = (yy - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(yy, cx - dx, cx + dx, col)

    def ring(self, cx, cy, rx, ry, thick, col):
        # Ellipse outline drawn as stacked stamps along the rim.
        steps = max(24, int(2 * math.pi * max(rx, ry) / 3))
        for i in range(steps + 1):
            a = 2 * math.pi * i / steps
            self.circle(cx + rx * math.cos(a), cy + ry * math.sin(a),
                        thick / 2, col)

    def poly(self, pts, col):
        pts = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts]
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts)
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if y1 == y2:
                    continue
                if (y1 <= yy < y2) or (y2 <= yy < y1):
                    xs.append(x1 + (yy - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(yy, xs[i], xs[i + 1], col)

    def line(self, x1, y1, x2, y2, thick, col):
        dist = math.hypot(x2 - x1, y2 - y1)
        steps = max(1, int(dist / 2))
        for i in range(steps + 1):
            t = i / steps
            self.circle(x1 + (x2 - x1) * t, y1 + (y2 - y1) * t,
                        thick / 2, col)

    def curve(self, pts, thick, col):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      thick, col)

    def outline_rrect(self, x, y, w, h, r, thick, col):
        self.rrect(x, y, w, h, r, col)
        self.rrect(x + thick, y + thick, w - 2 * thick, h - 2 * thick,
                   max(1, r - thick), WALL)  # caller repaints inside if needed


def shelf(cv, x, y, w, rows, seed):
    """A stocked shelf unit: frame, boards, colourful packets and cans."""
    cv.rrect(x, y, w, rows * 92 + 18, 10, TEAL_D)
    cv.rrect(x + 8, y + 8, w - 16, rows * 92 + 2, 6, C("#fff1d6"))
    cols = [RED, YELLOW, GREEN, BLUE, PURPLE, C("#ff8a3d"), TEAL_L, PINK]
    for r in range(rows):
        by = y + 14 + r * 92
        n = max(3, int(w // 52))
        for i in range(n):
            px = x + 16 + i * ((w - 32) / n)
            col = cols[(seed + r * 3 + i * 2) % len(cols)]
            if (i + r + seed) % 3 == 2:      # a can / bottle
                cv.rrect(px + 6, by + 16, 26, 54, 8, col)
                cv.rect(px + 6, by + 34, 26, 12, WHITE)
                cv.circle(px + 19, by + 40, 6, col)
            else:                            # a snack packet
                cv.rrect(px, by + 8, 40, 62, 7, col)
                cv.rect(px, by + 8, 40, 10, WHITE)
                cv.circle(px + 20, by + 42, 11, WHITE)
                cv.circle(px + 20, by + 42, 6, col)
        cv.rect(x + 8, by + 74, w - 16, 10, TEAL)


def draw(cv):
    # ---- room ------------------------------------------------------------
    cv.rect(0, 0, SIZE, SIZE, WALL)
    cv.rect(0, 0, SIZE, 150, WALL2)
    # hanging sign shapes (stripes only, no text)
    cv.rect(0, 0, SIZE, 44, TEAL)
    cv.rect(0, 44, SIZE, 14, YELLOW)
    cv.rect(0, 58, SIZE, 10, RED)
    for x in range(40, SIZE, 120):
        cv.circle(x, 22, 11, CREAM)

    # night window, upper left: moon and stars
    cv.rrect(36, 92, 252, 252, 16, TEAL_D)
    cv.rrect(48, 104, 228, 228, 10, NIGHT)
    cv.circle(216, 168, 38, C("#ffe9a8"))
    cv.circle(198, 156, 34, NIGHT)
    for sx, sy, sr in ((92, 140, 5), (140, 196, 4), (96, 250, 4),
                       (238, 262, 5), (168, 292, 4), (76, 308, 4)):
        cv.circle(sx, sy, sr, CREAM)
    cv.rect(48, 300, 228, 32, NIGHT2)                    # rooftops
    cv.rect(70, 282, 52, 50, NIGHT2)
    cv.rect(196, 276, 58, 56, NIGHT2)
    for wx, wy in ((86, 296), (104, 312), (214, 292), (232, 310)):
        cv.rect(wx, wy, 9, 11, YELLOW)
    cv.rect(156, 104, 10, 228, TEAL_D)
    cv.rect(48, 212, 228, 10, TEAL_D)

    # shelves behind, right and far left
    shelf(cv, 742, 104, 246, 4, seed=1)
    shelf(cv, 36, 372, 210, 3, seed=4)

    # drink fridge, far right edge behind counter
    # (shelf already fills it; add a glowing fridge strip on the left shelf)
    cv.rrect(258, 372, 96, 300, 12, GREY_D)
    cv.rrect(268, 384, 76, 276, 8, C("#bfe8f2"))
    for r in range(4):
        for i in range(3):
            col = [RED, GREEN, BLUE, YELLOW][(r + i) % 4]
            cv.rrect(276 + i * 24, 396 + r * 66, 16, 44, 6, col)
            cv.rect(276 + i * 24, 396 + r * 66, 16, 8, WHITE)
        cv.rect(268, 446 + r * 66, 76, 6, GREY)

    # wall clock showing three in the morning (hands only)
    cv.circle(512, 138, 44, TEAL_D)
    cv.circle(512, 138, 37, CREAM)
    for k in range(12):
        a = k * math.pi / 6
        r1 = 28 if k % 3 == 0 else 32
        cv.line(512 + r1 * math.sin(a), 138 - r1 * math.cos(a),
                512 + 34 * math.sin(a), 138 - 34 * math.cos(a), 4, INK)
    cv.line(512, 138, 512, 114, 7, INK)                  # minute hand up
    cv.line(512, 138, 536, 138, 9, RED)                  # hour hand at 3
    cv.circle(512, 138, 6, INK)

    # warm ceiling lights
    for lx in (372, 652):
        cv.line(lx, 68, lx, 96, 6, GREY_D)
        cv.poly([(lx - 42, 128), (lx + 42, 128), (lx + 20, 94),
                 (lx - 20, 94)], TEAL)
        cv.ellipse(lx, 132, 34, 10, YELLOW)

    # ---- the cat ---------------------------------------------------------
    cx = 512
    # tail curling up beside the body on the viewer's right, striped tip
    cv.curve([(656, 830), (736, 776), (758, 680), (740, 592), (700, 548)],
             44, CAT)
    cv.curve([(750, 648), (744, 602), (718, 568)], 46, CAT_D)
    cv.circle(702, 552, 23, CAT_D)

    # body in a convenience-store uniform (shirt + teal vest)
    cv.ellipse(cx, 720, 196, 190, CAT)                   # furry body
    cv.poly([(cx - 178, 900), (cx - 150, 600), (cx - 60, 552),
             (cx + 60, 552), (cx + 150, 600), (cx + 178, 900)], TEAL)
    cv.poly([(cx - 62, 552), (cx + 62, 552), (cx + 40, 900),
             (cx - 40, 900)], CREAM)                     # shirt front
    cv.poly([(cx - 62, 552), (cx, 640), (cx + 62, 552), (cx + 30, 540),
             (cx - 30, 540)], WHITE)                     # collar
    cv.rect(cx - 158, 712, 104, 16, YELLOW)              # vest stripes
    cv.rect(cx + 54, 712, 104, 16, YELLOW)
    # name tag high on the chest, clear of both sleeves (dots, no text)
    cv.rrect(cx + 64, 594, 76, 44, 8, WHITE)
    cv.circle(cx + 83, 616, 11, CAT)
    cv.rect(cx + 101, 606, 29, 7, GREY)
    cv.rect(cx + 101, 620, 20, 7, GREY)
    # pocket with a pen, below the name tag
    cv.rrect(cx - 140, 672, 54, 44, 8, TEAL_D)
    cv.line(cx - 108, 684, cx - 100, 654, 9, RED)

    # ears
    for sgn in (-1, 1):
        ex = cx + sgn * 128
        cv.poly([(ex - 66, 300), (ex + sgn * 18, 168), (ex + 74, 286)], CAT)
        cv.poly([(ex - 34, 288), (ex + sgn * 12, 206), (ex + 42, 278)], PINK)

    # big head
    cv.ellipse(cx, 392, 196, 172, CAT)
    cv.ellipse(cx, 452, 128, 96, CAT_L)                 # muzzle / cheeks
    # forehead stripes
    for dx, dy in ((-64, 246), (0, 232), (64, 246)):
        cv.line(cx + dx, dy, cx + dx * 0.8, dy + 42, 15, CAT_D)
    for sgn in (-1, 1):                                 # cheek stripes
        cv.line(cx + sgn * 184, 404, cx + sgn * 150, 414, 13, CAT_D)

    # small store cap perched between the ears, worn like a veteran
    cv.ellipse(cx, 240, 85, 46, TEAL)
    cv.rect(cx - 85, 234, 170, 20, TEAL)
    cv.rect(cx - 85, 242, 170, 10, YELLOW)
    cv.ellipse(cx, 260, 88, 15, TEAL_D)                  # short front brim
    cv.circle(cx, 214, 13, CREAM)
    cv.circle(cx, 214, 7, RED)

    # sleepy half-lidded eyes, deadpan
    for sgn in (-1, 1):
        ex = cx + sgn * 78
        cv.ellipse(ex, 398, 40, 34, WHITE)
        cv.ellipse(ex, 408, 17, 20, INK)
        cv.circle(ex + 6, 400, 6, WHITE)
        cv.ellipse(ex, 372, 44, 26, CAT)                 # heavy eyelid
        cv.line(ex - 42, 392, ex + 42, 392, 8, CAT_D)    # lid line
        cv.line(ex - 44, 348, ex + 40, 340, 10, CAT_D)   # flat brow
        # eye bags
        cv.curve([(ex - 30, 442), (ex, 452), (ex + 30, 442)], 6, CAT_D)

    # nose, flat tired mouth, one fang, whiskers
    cv.poly([(cx - 17, 452), (cx + 17, 452), (cx, 472)], PINK)
    cv.line(cx, 472, cx, 484, 6, INK)
    cv.line(cx - 34, 492, cx + 34, 492, 7, INK)          # straight mouth
    cv.poly([(cx + 18, 492), (cx + 32, 492), (cx + 25, 512)], WHITE)
    for sgn in (-1, 1):
        for dy, tilt in ((-14, -16), (4, 0), (22, 16)):
            cv.line(cx + sgn * 108, 458 + dy, cx + sgn * 202,
                    458 + dy + tilt, 5, C("#c97b3a"))

    # sleeves; the paws themselves are drawn on top of the counter below
    cv.curve([(cx - 148, 648), (cx - 196, 730), (cx - 150, 792)], 64, TEAL)
    # right arm stretched out, holding the barcode scanner over an onigiri
    cv.curve([(cx + 148, 646), (cx + 238, 690), (cx + 316, 684)], 60, TEAL)

    # ---- counter ---------------------------------------------------------
    cv.rect(0, 828, SIZE, 196, TEAL_D)
    cv.rect(0, 828, SIZE, 26, C("#f3d9ae"))              # counter top
    cv.rect(0, 854, SIZE, 12, TEAL_L)
    for x in range(30, SIZE, 96):                        # front panelling
        cv.rrect(x, 892, 66, 104, 10, TEAL)
    cv.rect(0, 996, SIZE, 28, C("#083f46"))

    # till / register on the left of the counter
    cv.rrect(96, 700, 168, 128, 14, GREY_D)
    cv.rrect(112, 648, 136, 86, 12, INK)
    cv.rrect(122, 658, 116, 66, 8, C("#b9f0d8"))
    cv.rect(134, 672, 62, 11, TEAL_D)                    # screen bars, no text
    cv.rect(134, 692, 88, 11, TEAL)
    cv.rect(134, 712, 44, 11, RED)
    cv.rect(168, 734, 24, 22, GREY_D)
    for r in range(3):
        for i in range(4):
            cv.rrect(116 + i * 36, 758 + r * 24, 26, 16, 5,
                     [CREAM, CREAM, YELLOW, RED][i] if r == 0 else CREAM)
    cv.rect(96, 820, 168, 12, INK)

    # coffee cup by the resting paw, steam curling up
    for sx in (304, 328):                                # pale steam curls
        cv.curve([(sx, 730), (sx - 7, 716), (sx - 4, 702), (sx + 5, 690),
                  (sx + 6, 678), (sx - 1, 666)], 6, C("#cfdde2"))
    cv.poly([(288, 750), (342, 750), (334, 828), (296, 828)], WHITE)
    cv.rect(286, 740, 58, 14, BROWN)
    cv.rect(292, 776, 46, 22, RED)
    # left paw flat on the counter, done this ten thousand times
    cv.ellipse(cx - 128, 806, 46, 30, CAT)
    for dx in (-24, 0, 24):
        cv.line(cx - 128 + dx, 830, cx - 128 + dx, 812, 5, CAT_D)

    # items waiting on the counter: milk carton and a snack bag
    cv.poly([(452, 828), (452, 752), (478, 728), (504, 752), (504, 828)],
            WHITE)
    cv.poly([(452, 752), (478, 728), (504, 752)], BLUE)
    cv.rect(452, 782, 52, 22, BLUE)
    cv.circle(478, 793, 8, WHITE)
    cv.rrect(524, 758, 62, 70, 10, PURPLE)
    cv.rect(524, 758, 62, 12, WHITE)
    cv.circle(555, 800, 15, WHITE)
    cv.circle(555, 800, 8, PURPLE)

    # big onigiri on the counter, barcode label wholly on its white face
    cv.poly([(690, 828), (805, 690), (925, 828)], WHITE)
    cv.rrect(785, 798, 40, 30, 6, INK)                   # small nori block
    cv.circle(805, 718, 8, PINK)
    cv.rrect(758, 756, 62, 44, 5, GREY)                  # label outline
    cv.rrect(761, 759, 56, 38, 4, CREAM)                 # barcode label
    for bx, bw in ((767, 6), (777, 3), (784, 9), (797, 4), (805, 7)):
        cv.rect(bx, 764, bw, 28, INK)                    # thick bars
    # handheld scanner raised clear of the apex; long red fan onto the label
    for tx in (770, 782, 794, 806):
        cv.line(756, 646, tx, 754, 6, RED)
    cv.poly([(806, 632), (844, 624), (868, 684), (830, 694)], INK)  # handle
    cv.poly([(728, 598), (830, 614), (822, 660), (724, 648)], INK)  # head
    cv.rrect(736, 612, 38, 26, 6, RED)                   # scan window
    cv.circle(cx + 346, 686, 36, CAT)                    # paw OVER the handle
    for dx in (-16, 2, 20):
        cv.line(cx + 346 + dx, 718, cx + 346 + dx, 700, 5, CAT_D)


def downsample(buf):
    """Average each SSxSS block into one pixel; returns raw scanlines."""
    rows = []
    stride = W * 3
    for y in range(SIZE):
        row = bytearray(1 + SIZE * 3)
        base0 = (y * SS) * stride
        base1 = base0 + stride
        for x in range(SIZE):
            i0 = base0 + x * SS * 3
            i1 = base1 + x * SS * 3
            o = 1 + x * 3
            row[o] = (buf[i0] + buf[i0 + 3] + buf[i1] + buf[i1 + 3]) >> 2
            row[o + 1] = (buf[i0 + 1] + buf[i0 + 4] +
                          buf[i1 + 1] + buf[i1 + 4]) >> 2
            row[o + 2] = (buf[i0 + 2] + buf[i0 + 5] +
                          buf[i1 + 2] + buf[i1 + 5]) >> 2
        rows.append(bytes(row))
    return b"".join(rows)


def write_png(path, raw):
    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


def main():
    cv = Canvas()
    draw(cv)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.umask(0)
    os.makedirs(out_dir, exist_ok=True)
    write_png(os.path.join(out_dir, "entry.png"), downsample(cv.buf))


if __name__ == "__main__":
    main()
