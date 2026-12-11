#!/usr/bin/env python3
"""One Image: The Fridge at 3 A.M.

Pure-stdlib procedural illustration. A milk-carton night guard catches a
cake slice sneaking around inside an open fridge at 3 a.m. -- flashlight
beam on the culprit, hands up, crumbs everywhere.

No third-party libraries: this file contains its own scanline rasterizer
(supersampled 2x, then box-downsampled for smooth edges) and its own PNG
encoder built on zlib + struct. Deterministic: no randomness, no network.
"""

import math
import os
import struct
import zlib

SIZE = 1024          # final image is SIZE x SIZE
SS = 2               # supersampling factor while drawing
W = SIZE * SS        # internal canvas width/height


# --------------------------------------------------------------------------
# Canvas: RGB bytearray + scanline shape fills (coordinates in final-image
# space; every helper scales by SS internally).
# --------------------------------------------------------------------------
class Canvas:
    def __init__(self):
        self.px = bytearray(W * W * 3)

    def _span(self, y, x0, x1, color, alpha=1.0):
        """Fill one horizontal run on internal row y, x in [x0, x1)."""
        if y < 0 or y >= W:
            return
        x0 = max(0, x0)
        x1 = min(W, x1)
        if x1 <= x0:
            return
        base = (y * W + x0) * 3
        n = x1 - x0
        if alpha >= 1.0:
            self.px[base:base + n * 3] = bytes(color) * n
        else:
            ia = 1.0 - alpha
            r, g, b = color
            px = self.px
            i = base
            for _ in range(n):
                px[i] = int(px[i] * ia + r * alpha)
                px[i + 1] = int(px[i + 1] * ia + g * alpha)
                px[i + 2] = int(px[i + 2] * ia + b * alpha)
                i += 3

    def rect(self, x, y, w, h, color, alpha=1.0):
        x0, x1 = int(x * SS), int((x + w) * SS)
        for yy in range(int(y * SS), int((y + h) * SS)):
            self._span(yy, x0, x1, color, alpha)

    def rrect(self, x, y, w, h, rad, color, alpha=1.0):
        """Rounded rectangle."""
        y0, y1 = int(y * SS), int((y + h) * SS)
        r = rad * SS
        for yy in range(y0, y1):
            # distance into the corner zone, if any
            if yy < y0 + r:
                dy = (y0 + r) - yy
            elif yy >= y1 - r:
                dy = yy - (y1 - r) + 1
            else:
                dy = 0
            if dy > 0:
                inset = r - math.sqrt(max(0.0, r * r - dy * dy))
            else:
                inset = 0.0
            self._span(yy, int(x * SS + inset), int((x + w) * SS - inset),
                       color, alpha)

    def ellipse(self, cx, cy, rx, ry, color, alpha=1.0):
        cyi, ryi = cy * SS, ry * SS
        for yy in range(int(cyi - ryi), int(cyi + ryi) + 1):
            t = (yy - cyi) / ryi
            if abs(t) > 1.0:
                continue
            dx = rx * SS * math.sqrt(1.0 - t * t)
            self._span(yy, int(cx * SS - dx), int(cx * SS + dx), color, alpha)

    def circle(self, cx, cy, r, color, alpha=1.0):
        self.ellipse(cx, cy, r, r, color, alpha)

    def polygon(self, points, color, alpha=1.0):
        pts = [(x * SS, y * SS) for x, y in points]
        ys = [p[1] for p in pts]
        n = len(pts)
        for yy in range(int(min(ys)), int(max(ys)) + 1):
            yc = yy + 0.5
            nodes = []
            for i in range(n):
                x1, y1 = pts[i]
                x2, y2 = pts[(i + 1) % n]
                if (y1 <= yc < y2) or (y2 <= yc < y1):
                    nodes.append(x1 + (yc - y1) * (x2 - x1) / (y2 - y1))
            nodes.sort()
            for i in range(0, len(nodes) - 1, 2):
                self._span(yy, int(nodes[i]), int(nodes[i + 1]), color, alpha)

    def line(self, x1, y1, x2, y2, width, color, alpha=1.0):
        """Thick line with round caps."""
        dx, dy = x2 - x1, y2 - y1
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2.0, dx / length * width / 2.0
        self.polygon([(x1 + nx, y1 + ny), (x2 + nx, y2 + ny),
                      (x2 - nx, y2 - ny), (x1 - nx, y1 - ny)], color, alpha)
        self.circle(x1, y1, width / 2.0, color, alpha)
        self.circle(x2, y2, width / 2.0, color, alpha)

    def arc(self, cx, cy, r, a0, a1, width, color, alpha=1.0):
        """Polyline arc; angles in degrees, 0 = east, growing clockwise."""
        steps = max(8, int(abs(a1 - a0) / 6))
        prev = None
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            p = (cx + r * math.cos(a), cy + r * math.sin(a))
            if prev is not None:
                self.line(prev[0], prev[1], p[0], p[1], width, color, alpha)
            prev = p


def lerp(c1, c2, t):
    return tuple(int(a + (b - a) * t) for a, b in zip(c1, c2))


# Palette -------------------------------------------------------------------
INK = (38, 34, 52)          # outlines / faces
WALL_TOP = (10, 16, 38)     # night kitchen
WALL_BOT = (24, 36, 66)
FLOOR = (16, 22, 44)
GLOW = (255, 196, 92)
FRIDGE = (43, 111, 119)     # teal body
FRIDGE_DK = (30, 82, 90)
DOOR_IN = (196, 226, 224)
INNER_TOP = (255, 240, 196)  # warm fridge interior
INNER_BOT = (255, 214, 140)
SHELF = (255, 252, 240)
SHELF_SH = (232, 190, 120)
WHITE = (255, 255, 255)
MILK_BLUE = (52, 110, 196)
NAVY = (30, 44, 96)
GOLD = (250, 190, 60)
CAKE_PINK = (244, 114, 160)
CAKE_DK = (214, 74, 128)
SPONGE = (255, 203, 116)
CREAM = (255, 248, 232)
RED = (226, 62, 62)
GREEN = (74, 170, 84)
GREEN_DK = (46, 128, 66)
ORANGE = (244, 140, 44)
YELLOW = (250, 204, 72)
BROWN = (146, 92, 52)


def eye(c, cx, cy, r, look_x=0.0, look_y=0.0):
    """Big cartoon eye; pupil offset shows where the character looks."""
    c.ellipse(cx, cy, r, r * 1.15, WHITE)
    c.circle(cx + look_x * r, cy + look_y * r, r * 0.48, INK)
    c.circle(cx + look_x * r + r * 0.16, cy + look_y * r - r * 0.18,
             r * 0.16, WHITE)


def star(c, cx, cy, r, color):
    pts = []
    for i in range(10):
        rad = r if i % 2 == 0 else r * 0.45
        a = math.radians(-90 + i * 36)
        pts.append((cx + rad * math.cos(a), cy + rad * math.sin(a)))
    c.polygon(pts, color)


def draw():
    c = Canvas()

    # -- night kitchen: wall gradient + floor ------------------------------
    for yy in range(0, 884):
        c.rect(0, yy, SIZE, 1, lerp(WALL_TOP, WALL_BOT, yy / 884.0))
    c.rect(0, 884, SIZE, SIZE - 884, FLOOR)
    c.rect(0, 880, SIZE, 5, (8, 12, 28))

    # faint stars / window specks on the wall
    for sx, sy, sr in [(60, 420, 3), (150, 560, 2), (70, 700, 3),
                       (160, 330, 2), (955, 90, 3), (40, 250, 2)]:
        c.circle(sx, sy, sr, (150, 170, 220), alpha=0.55)

    # -- wall clock: exactly 3:00 ------------------------------------------
    c.circle(108, 150, 80, (20, 28, 56))            # rim shadow
    c.circle(104, 146, 80, (240, 200, 96))          # gold rim
    c.circle(104, 146, 68, (248, 248, 240))         # face
    for k in range(12):                              # tick marks
        a = math.radians(k * 30)
        r1 = 54 if k % 3 == 0 else 59
        c.line(104 + r1 * math.cos(a), 146 + r1 * math.sin(a),
               104 + 64 * math.cos(a), 146 + 64 * math.sin(a),
               5 if k % 3 == 0 else 3, INK)
    c.line(104, 146, 104, 96, 9, INK)                # minute hand: up
    c.line(104, 146, 142, 146, 11, INK)              # hour hand: right = 3
    c.circle(104, 146, 8, RED)

    # -- warm glow spilling from the fridge: many concentric pre-blended
    #    ellipses approximate a soft radial gradient with fast slice fills.
    #    Centre is shifted right (open door side) so it never reaches the
    #    clock. ------------------------------------------------------------
    for i in range(14):
        f = i / 13.0
        c.ellipse(545, 515, 455 - 105 * f, 545 - 85 * f,
                  lerp(WALL_BOT, GLOW, 0.03 + 0.27 * f))
    # light pool on the floor (floor is a solid colour, so pre-blend)
    c.polygon([(250, 952), (790, 952), (900, 1024), (140, 1024)],
              lerp(FLOOR, GLOW, 0.30))
    c.polygon([(300, 952), (740, 952), (820, 1024), (220, 1024)],
              lerp(FLOOR, GLOW, 0.45))

    # -- open door (right, swung toward viewer) ----------------------------
    c.polygon([(818, 84), (968, 140), (968, 896), (818, 952)], FRIDGE_DK)
    c.polygon([(830, 104), (954, 156), (954, 880), (830, 930)], DOOR_IN)
    # door shelves with bottles
    for sy in (330, 540, 750):
        c.polygon([(836, sy), (948, sy - 42), (948, sy - 26), (836, sy + 16)],
                  (170, 206, 204))
    # ketchup bottle
    c.polygon([(862, 322), (862, 252), (878, 228), (892, 252), (892, 318)],
              RED)
    c.rect(872, 208, 12, 24, (190, 40, 40))
    eye(c, 877, 282, 8, look_x=-0.4)
    # mustard bottle
    c.polygon([(904, 306), (904, 244), (918, 224), (932, 244), (932, 300)],
              YELLOW)
    c.rect(912, 204, 12, 22, ORANGE)
    eye(c, 918, 268, 8, look_x=-0.4)
    # soda can on middle door shelf
    c.rrect(868, 452, 52, 78, 8, (64, 160, 200))
    c.rect(868, 478, 52, 16, WHITE)
    eye(c, 886, 468, 7, look_x=-0.4)
    eye(c, 904, 468, 7, look_x=-0.4)
    # jar on bottom door shelf
    c.rrect(866, 668, 58, 74, 10, (250, 170, 90))
    c.rect(862, 652, 66, 18, RED)
    eye(c, 886, 700, 7, look_x=-0.4)
    eye(c, 906, 700, 7, look_x=-0.4)

    # -- fridge body + interior --------------------------------------------
    c.rrect(212, 66, 612, 888, 34, FRIDGE)
    c.rrect(212, 66, 612, 888, 34, (255, 255, 255), alpha=0.0)  # no-op keep
    c.rect(228, 82, 580, 14, (120, 190, 196))       # top highlight
    # interior with vertical warm gradient
    for yy in range(96, 928):
        c.rect(240, yy, 556, 1,
               lerp(INNER_TOP, INNER_BOT, (yy - 96) / 832.0))
    c.rect(240, 96, 10, 832, (240, 200, 130))       # inner side shading
    c.rect(786, 96, 10, 832, (240, 200, 130))

    def shelf(y):
        c.rect(240, y + 14, 556, 10, SHELF_SH)      # shadow under shelf
        c.rect(240, y, 556, 15, SHELF)
        c.rect(240, y, 556, 4, WHITE)

    # ================= top shelf: sleepers & hiders =======================
    # egg carton with three sleeping eggs
    for ex in (322, 386, 450):
        c.ellipse(ex, 222, 30, 38, (252, 248, 238))
        c.arc(ex - 12, 222, 8, 20, 160, 4, INK)     # closed eye
        c.arc(ex + 12, 222, 8, 20, 160, 4, INK)
        c.circle(ex, 240, 4, (244, 160, 140))       # cheek
    c.polygon([(282, 252), (492, 252), (478, 300), (296, 300)],
              (206, 170, 128))
    c.rect(282, 252, 210, 12, (226, 194, 152))

    # jam jar watching, carrot hiding behind it
    c.polygon([(588, 300), (612, 196), (636, 300)], ORANGE)   # carrot body
    for gx, gy in [(600, 196), (612, 184), (624, 196)]:
        c.line(612, 210, gx, gy, 9, GREEN)
    eye(c, 604, 238, 9, look_x=-0.45)
    eye(c, 622, 238, 9, look_x=-0.45)
    c.rrect(648, 196, 86, 104, 14, (222, 70, 92))   # jam jar in front
    c.rect(644, 180, 94, 22, (250, 220, 120))
    c.ellipse(691, 252, 30, 34, (246, 130, 150))
    eye(c, 680, 246, 9, look_x=-0.45)
    eye(c, 702, 246, 9, look_x=-0.45)
    c.arc(691, 262, 9, 200, 340, 4, INK)            # worried mouth

    shelf(300)

    # ================= main shelf: the arrest =============================
    # flashlight beam cone, drawn BEHIND the cake: the widening cone is
    # visible around the slice's silhouette while the cake itself keeps
    # full saturated colour (an overlay beam washed it out in v1/v2).
    # Beam origin matches the flashlight head drawn later (x=546, y=470).
    c.polygon([(546, 440), (738, 384), (758, 648), (546, 500)],
              (255, 238, 150), alpha=0.42)
    c.polygon([(546, 455), (716, 424), (728, 616), (546, 485)],
              (255, 248, 190), alpha=0.38)
    HALO = (255, 242, 176)   # approx. beam-over-interior colour, for bite

    # ---- cake slice, caught red-handed (drawn before beam overlay) ----
    # plate
    c.ellipse(664, 632, 122, 20, (190, 214, 228))
    c.ellipse(664, 626, 122, 20, WHITE)
    # slice body: sponge layers with cream stripes
    body = [(576, 624), (576, 452), (752, 560), (752, 624)]
    c.polygon(body, SPONGE)
    c.polygon([(576, 624), (576, 576), (752, 624)], CREAM)
    c.polygon([(576, 540), (752, 612), (752, 624), (576, 556)], CAKE_PINK)
    # pink frosting top (sloped) + drips
    c.polygon([(568, 458), (576, 430), (760, 544), (752, 572)], CAKE_PINK)
    for dx, dy, dr in [(606, 472, 15), (654, 502, 17), (706, 530, 15),
                       (580, 496, 14)]:
        c.circle(dx, dy, dr, CAKE_PINK)
    # outline so the slice silhouette survives at thumbnail size
    edge = (190, 112, 64)
    c.line(576, 452, 576, 624, 7, edge)
    c.line(576, 624, 752, 624, 7, edge)
    c.line(752, 560, 752, 624, 7, edge)
    # cherry on the slope, clear of the bite
    c.line(650, 452, 672, 416, 5, GREEN_DK)
    c.circle(646, 464, 24, RED)
    c.circle(637, 455, 7, (255, 170, 170))
    # bite taken out of the tall corner -- scalloped notch cut in the
    # halo colour, so it reads as missing cake, not a pale blob
    for bx, by, br in [(582, 442, 22), (606, 432, 17), (564, 466, 15)]:
        c.circle(bx, by, br, HALO)
    # guilty face: eyes darting left toward the guard, small "o" mouth
    eye(c, 640, 518, 20, look_x=-0.55, look_y=-0.1)
    eye(c, 686, 530, 20, look_x=-0.55, look_y=-0.1)
    c.line(622, 488, 652, 480, 7, INK)              # raised brows
    c.line(668, 500, 698, 492, 7, INK)
    c.ellipse(660, 562, 11, 14, INK)                # "o" mouth
    c.circle(616, 552, 10, (248, 170, 180))         # blush
    c.circle(706, 564, 10, (248, 170, 180))
    # crumbs around the mouth and on the plate -- the evidence
    for cx_, cy_, cr in [(632, 580, 6), (690, 588, 5), (664, 596, 7),
                         (606, 606, 5), (716, 606, 6), (646, 612, 4),
                         (700, 618, 4), (590, 620, 5)]:
        c.circle(cx_, cy_, cr, BROWN)
    # arms up in surrender (left hand shielding its face from the beam)
    c.line(592, 560, 552, 488, 15, CAKE_DK)
    c.circle(550, 484, 14, CAKE_PINK)
    c.line(736, 586, 782, 516, 15, CAKE_DK)
    c.circle(784, 512, 13, CAKE_PINK)
    # tiptoe feet under the plate
    c.ellipse(620, 652, 20, 9, INK)
    c.ellipse(706, 652, 20, 9, INK)

    # ---- milk-carton night guard ----
    gx = 360                                        # guard centre x
    # legs + shoes (standing on the shelf)
    c.line(gx - 34, 600, gx - 40, 636, 17, NAVY)
    c.line(gx + 34, 600, gx + 40, 636, 17, NAVY)
    c.ellipse(gx - 46, 642, 24, 10, INK)
    c.ellipse(gx + 46, 642, 24, 10, INK)
    # carton body
    c.rrect(gx - 82, 420, 164, 196, 10, WHITE)
    c.rect(gx - 82, 540, 164, 76, MILK_BLUE)        # blue lower band
    c.rect(gx - 82, 420, 16, 196, (222, 232, 244))  # side shading
    # gable top
    c.polygon([(gx - 82, 424), (gx - 40, 356), (gx + 40, 356),
               (gx + 82, 424)], (238, 246, 252))
    c.polygon([(gx - 40, 356), (gx + 40, 356), (gx + 82, 424),
               (gx + 30, 424)], (206, 224, 242))
    c.rect(gx - 42, 344, 84, 16, MILK_BLUE)         # sealed ridge
    # police cap perched on the gable
    c.ellipse(gx, 348, 62, 34, NAVY)
    c.rect(gx - 62, 330, 124, 22, NAVY)
    c.ellipse(gx + 44, 356, 52, 12, (20, 30, 70))   # brim toward cake
    star(c, gx, 334, 13, GOLD)
    # stern face, eyes locked on the cake
    eye(c, gx - 34, 472, 22, look_x=0.5)
    eye(c, gx + 34, 472, 22, look_x=0.5)
    c.line(gx - 56, 440, gx - 16, 452, 9, INK)      # angled brows
    c.line(gx + 56, 440, gx + 16, 452, 9, INK)
    c.line(gx - 20, 522, gx + 24, 518, 8, INK)      # flat unimpressed mouth
    c.circle(gx - 62, 502, 10, (248, 190, 180))
    # badge on the blue band
    star(c, gx - 44, 578, 17, GOLD)
    c.circle(gx + 40, 578, 12, GOLD)                # belt buckle-ish button
    # left arm on hip
    c.line(gx - 80, 500, gx - 128, 548, 17, MILK_BLUE)
    c.line(gx - 128, 548, gx - 92, 584, 17, MILK_BLUE)
    c.circle(gx - 90, 586, 14, WHITE)
    # right arm extended, holding the flashlight
    c.line(gx + 80, 500, gx + 120, 480, 17, MILK_BLUE)
    c.circle(gx + 124, 478, 15, WHITE)

    # flashlight (its beam cone was drawn behind the cake, above)
    fx, fy = gx + 138, 470
    c.polygon([(fx - 26, fy - 16), (fx + 22, fy - 24), (fx + 22, fy + 24),
               (fx - 26, fy + 16)], (70, 76, 96))
    c.polygon([(fx + 22, fy - 24), (fx + 44, fy - 34), (fx + 44, fy + 34),
               (fx + 22, fy + 24)], GOLD)
    c.ellipse(fx + 44, fy, 10, 34, (255, 252, 220))

    shelf(656)

    # ================= bottom shelf: the audience =========================
    # cheese wedge pretending to sleep
    c.polygon([(286, 884), (286, 762), (452, 884)], YELLOW)
    c.polygon([(286, 762), (452, 884), (452, 884), (286, 884)], YELLOW)
    for hx, hy, hr in [(330, 830, 16), (386, 858, 12), (322, 788, 10)]:
        c.circle(hx, hy, hr, (232, 176, 52))
    c.arc(356, 812, 11, 20, 160, 5, INK)            # one closed eye
    # tomato, wide awake
    c.circle(540, 824, 58, RED)
    c.ellipse(518, 800, 16, 22, (248, 120, 110))
    for lx in (516, 540, 564):
        c.line(540, 772, lx, 748, 10, GREEN)
    eye(c, 520, 818, 13, look_x=0.2, look_y=-0.5)
    eye(c, 560, 818, 13, look_x=0.2, look_y=-0.5)
    c.ellipse(540, 852, 9, 11, INK)
    # pickle jar
    c.rrect(646, 736, 104, 148, 16, (196, 232, 196))
    c.rect(640, 716, 116, 26, GREEN_DK)
    for px_, py_ in [(676, 800), (716, 786), (694, 846)]:
        c.ellipse(px_, py_, 17, 40, GREEN)
        c.ellipse(px_ - 5, py_ - 12, 5, 14, (140, 210, 140))
    eye(c, 680, 772, 10, look_x=-0.3, look_y=-0.4)
    eye(c, 714, 772, 10, look_x=-0.3, look_y=-0.4)

    shelf(884)

    # fridge feet + floor shadow
    c.ellipse(518, 962, 320, 22, (6, 10, 24), alpha=0.55)
    c.rect(268, 950, 44, 18, FRIDGE_DK)
    c.rect(724, 950, 44, 18, FRIDGE_DK)

    return c


def downsample(canvas):
    """Box-average the supersampled canvas down to SIZE x SIZE RGB bytes."""
    src = canvas.px
    out = bytearray(SIZE * SIZE * 3)
    row = W * 3
    inv = 1.0 / (SS * SS)
    for y in range(SIZE):
        s0 = (y * SS) * row
        d0 = y * SIZE * 3
        for x in range(SIZE):
            i = s0 + x * SS * 3
            j = d0 + x * 3
            r = g = b = 0
            for dy in range(SS):
                k = i + dy * row
                for _ in range(SS):
                    r += src[k]
                    g += src[k + 1]
                    b += src[k + 2]
                    k += 3
            out[j] = int(r * inv)
            out[j + 1] = int(g * inv)
            out[j + 2] = int(b * inv)
    return bytes(out)


def png_bytes(rgb):
    """Encode SIZE x SIZE RGB bytes as a PNG (filter 0 rows, zlib)."""
    raw = bytearray()
    stride = SIZE * 3
    for y in range(SIZE):
        raw.append(0)
        raw += rgb[y * stride:(y + 1) * stride]

    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    ihdr = struct.pack(">IIBBBBB", SIZE, SIZE, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n"
            + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
            + chunk(b"IEND", b""))


def main():
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"
    os.makedirs(out_dir, exist_ok=True)
    data = png_bytes(downsample(draw()))
    path = os.path.join(out_dir, "entry.png")
    with open(path, "wb") as fh:
        fh.write(data)
    os.chmod(path, 0o644)


if __name__ == "__main__":
    main()
