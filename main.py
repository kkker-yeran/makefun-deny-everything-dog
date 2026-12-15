#!/usr/bin/env python3
"""Deny Everything: The Golden Retriever Sofa Cushion Contest.

A procedural editorial cartoon drawn with only the Python standard library.
The scene is rendered at 2x into an RGB pixel buffer, box-downsampled for
smooth edges, and written with a small hand-written PNG encoder.
"""

import argparse
import math
import os
import random
import struct
import zlib

W = H = 1024
SS = 2                      # supersampling factor
IW, IH = W * SS, H * SS

# ---------------------------------------------------------------- palette
INK       = (59, 42, 32)     # warm dark brown outline
WALL_TOP  = (250, 238, 214)
WALL_BOT  = (242, 216, 178)
FLOOR     = (183, 128, 84)
FLOOR_D   = (158, 106, 66)
RUG       = (168, 74, 74)
RUG_IN    = (190, 96, 84)
RUG_LINE  = (232, 196, 150)
TEAL      = (47, 127, 134)
TEAL_L    = (74, 155, 158)
TEAL_XL   = (104, 178, 175)
TEAL_D    = (33, 95, 104)
TEAL_XD   = (24, 72, 82)
LINING    = (214, 230, 222)
MUSTARD   = (226, 170, 66)
MUSTARD_D = (196, 140, 44)
GOLD      = (231, 169, 79)
GOLD_L    = (242, 190, 99)
GOLD_D    = (198, 132, 54)
GOLD_XD   = (166, 104, 40)
CREAM     = (255, 240, 208)
CREAM_D   = (244, 219, 172)
FLUFF     = (255, 253, 248)
FLUFF_SH  = (230, 235, 238)
FLUFF_OL  = (176, 184, 190)
NOSE      = (52, 36, 34)
PINK      = (244, 170, 150)
RED       = (192, 57, 57)
RED_D     = (156, 40, 44)
WOOD      = (110, 72, 44)
WHITE     = (255, 255, 255)


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


class Canvas:
    """RGB pixel buffer; all public coordinates are in 1024-space."""

    def __init__(self):
        self.buf = bytearray(IW * IH * 3)

    # -- low level ------------------------------------------------------
    def _hline(self, y, x1, x2, color):
        if y < 0 or y >= IH:
            return
        x1 = max(0, x1)
        x2 = min(IW - 1, x2)
        if x2 < x1:
            return
        i = (y * IW + x1) * 3
        n = x2 - x1 + 1
        self.buf[i:i + n * 3] = bytes(color) * n

    # -- shapes ---------------------------------------------------------
    def rect(self, x1, y1, x2, y2, color):
        for y in range(int(y1 * SS), int(y2 * SS)):
            self._hline(y, int(x1 * SS), int(x2 * SS) - 1, color)

    def ellipse(self, cx, cy, rx, ry, color, outline=None, ow=5):
        if outline is not None:
            self.ellipse(cx, cy, rx + ow, ry + ow, outline)
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._hline(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color, outline=None, ow=5):
        self.ellipse(cx, cy, r, r, color, outline, ow)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, outline=None, ow=5):
        if outline is not None:
            self.rot_ellipse(cx, cy, rx + ow, ry + ow, deg, outline)
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        reach = math.hypot(rx, ry) * SS
        cxp, cyp = cx * SS, cy * SS
        for y in range(int(cyp - reach), int(cyp + reach) + 1):
            if y < 0 or y >= IH:
                continue
            dy = (y - cyp) / SS
            row = y * IW * 3
            for x in range(int(cxp - reach), int(cxp + reach) + 1):
                if x < 0 or x >= IW:
                    continue
                dx = (x - cxp) / SS
                u = dx * ca + dy * sa
                v = -dx * sa + dy * ca
                if (u / rx) ** 2 + (v / ry) ** 2 <= 1.0:
                    i = row + x * 3
                    self.buf[i:i + 3] = bytes(color)

    def polygon(self, pts, color, outline=None, ow=5):
        pts_p = [(x * SS, y * SS) for x, y in pts]
        ys = [p[1] for p in pts_p]
        for y in range(int(min(ys)), int(max(ys)) + 1):
            xs = []
            n = len(pts_p)
            for i in range(n):
                x1, y1 = pts_p[i]
                x2, y2 = pts_p[(i + 1) % n]
                if (y1 <= y < y2) or (y2 <= y < y1):
                    xs.append(x1 + (y - y1) * (x2 - x1) / (y2 - y1))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._hline(y, int(xs[i]), int(xs[i + 1]), color)
        if outline is not None:
            self.polyline(list(pts) + [pts[0]], ow, outline)

    def rrect(self, x1, y1, x2, y2, r, color, outline=None, ow=5):
        pts = []
        for cx, cy, a0 in ((x2 - r, y1 + r, -90), (x2 - r, y2 - r, 0),
                           (x1 + r, y2 - r, 90), (x1 + r, y1 + r, 180)):
            for k in range(9):
                a = math.radians(a0 + k * 11.25)
                pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
        self.polygon(pts, color, outline, ow)

    def line(self, p1, p2, width, color):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        steps = max(2, int(dist / max(1.5, width * 0.35)))
        for i in range(steps + 1):
            t = i / steps
            self.circle(p1[0] + (p2[0] - p1[0]) * t,
                        p1[1] + (p2[1] - p1[1]) * t, width / 2, color)

    def polyline(self, pts, width, color):
        for a, b in zip(pts, pts[1:]):
            self.line(a, b, width, color)

    def arc(self, cx, cy, rx, ry, a1, a2, width, color):
        steps = max(8, int(abs(a2 - a1) / 4))
        pts = []
        for i in range(steps + 1):
            a = math.radians(a1 + (a2 - a1) * i / steps)
            pts.append((cx + rx * math.cos(a), cy + ry * math.sin(a)))
        self.polyline(pts, width, color)

    def dashed(self, p1, p2, width, color, dash=13, gap=9):
        dist = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
        ux, uy = (p2[0] - p1[0]) / dist, (p2[1] - p1[1]) / dist
        d = 0.0
        while d < dist:
            e = min(dist, d + dash)
            self.line((p1[0] + ux * d, p1[1] + uy * d),
                      (p1[0] + ux * e, p1[1] + uy * e), width, color)
            d = e + gap

    # -- composite ------------------------------------------------------
    def cloud(self, cx, cy, s, seed, shade=True):
        """A puff of stuffing: overlapping circles, outline only outside."""
        rng = random.Random(seed)
        blobs = [(0, 0, 1.0)]
        for _ in range(7):
            ang = rng.uniform(0, math.tau)
            blobs.append((math.cos(ang) * rng.uniform(0.35, 0.85),
                          math.sin(ang) * rng.uniform(0.2, 0.5),
                          rng.uniform(0.45, 0.75)))
        for dx, dy, r in blobs:                      # outline pass
            self.circle(cx + dx * s, cy + dy * s, r * s + 4, FLUFF_OL)
        for dx, dy, r in blobs:                      # fill pass
            self.circle(cx + dx * s, cy + dy * s, r * s, FLUFF)
        if shade:                                    # soft underside
            self.ellipse(cx, cy + 0.44 * s, 0.48 * s, 0.13 * s, FLUFF_SH)
            self.ellipse(cx - 0.25 * s, cy - 0.28 * s, 0.3 * s, 0.16 * s, WHITE)

    def downsample(self):
        out = bytearray(W * H * 3)
        src = self.buf
        for y in range(H):
            r0 = (2 * y) * IW * 3
            r1 = r0 + IW * 3
            o = y * W * 3
            for x in range(W):
                i0 = r0 + 6 * x
                i1 = r1 + 6 * x
                j = o + 3 * x
                out[j]     = (src[i0]     + src[i0 + 3] + src[i1]     + src[i1 + 3]) >> 2
                out[j + 1] = (src[i0 + 1] + src[i0 + 4] + src[i1 + 1] + src[i1 + 4]) >> 2
                out[j + 2] = (src[i0 + 2] + src[i0 + 5] + src[i1 + 2] + src[i1 + 5]) >> 2
        return out


# ------------------------------------------------------------------- scene
def draw_room(c):
    for y in range(0, 692, 2):                       # wall gradient
        c.rect(0, y, 1024, y + 2, lerp(WALL_TOP, WALL_BOT, y / 692))
    c.rect(0, 692, 1024, 1024, FLOOR)
    for y in (752, 816, 888, 964):                   # plank seams
        c.line((0, y), (1024, y), 4, FLOOR_D)
    for x, y1, y2 in ((240, 692, 752), (700, 692, 752), (120, 752, 816),
                      (560, 752, 816), (900, 752, 816), (350, 816, 888),
                      (800, 816, 888), (180, 888, 964), (640, 888, 964),
                      (430, 964, 1024), (880, 964, 1024)):
        c.line((x, y1), (x, y2), 4, FLOOR_D)
    c.rect(0, 668, 1024, 694, (255, 248, 232))       # baseboard
    c.line((0, 668), (1024, 668), 4, (214, 190, 152))

    # crooked picture, knocked askew by the blast
    frame = [(84, 96), (286, 74), (302, 232), (100, 254)]
    c.polygon(frame, WOOD, INK, 5)
    inner = [(104, 112), (268, 94), (280, 216), (118, 234)]
    c.polygon(inner, (168, 216, 228))
    c.circle(232, 132, 20, MUSTARD)
    c.polygon([(112, 228), (170, 158), (224, 228)], (110, 168, 110))
    c.polygon([(176, 224), (232, 168), (276, 212), (276, 224)], (88, 148, 96))

    # paw-print poster, also tilted the other way
    poster = [(748, 70), (928, 92), (914, 252), (734, 230)]
    c.polygon(poster, (255, 250, 238), INK, 5)
    c.ellipse(830, 188, 34, 27, GOLD_D)
    for dx, dy in ((-46, -34), (-16, -52), (16, -52), (46, -34)):
        c.ellipse(830 + dx, 188 + dy, 14, 19, GOLD_D)

    # rug
    c.ellipse(512, 892, 452, 118, RUG, INK, 5)
    c.ellipse(512, 892, 398, 96, RUG_IN)
    c.ellipse(512, 892, 398, 96, RUG_IN)
    c.arc(512, 892, 356, 80, 0, 360, 5, RUG_LINE)
    c.arc(512, 892, 300, 62, 0, 360, 4, RUG_LINE)


def draw_sofa(c):
    c.ellipse(512, 856, 420, 52, (120, 70, 44))      # contact shadow
    # backrest + back cushions
    c.rrect(128, 348, 896, 668, 64, TEAL, TEAL_XD, 6)
    c.rrect(168, 382, 420, 626, 44, TEAL_L, TEAL_XD, 5)
    c.rrect(604, 382, 856, 626, 44, TEAL_L, TEAL_XD, 5)
    c.rrect(404, 372, 620, 620, 44, TEAL_XL, TEAL_XD, 5)   # centre, behind dog
    for x in (262, 354, 670, 762):                   # tuft buttons
        for y in (452, 548):
            c.circle(x, y, 8, TEAL_D)
    # askew throw pillow, right
    c.rot_ellipse(742, 560, 86, 86, 18, MUSTARD, MUSTARD_D, 6)
    c.rot_ellipse(742, 560, 58, 58, 18, (238, 188, 92))
    c.circle(742, 560, 9, MUSTARD_D)
    # seat base + intact side cushions
    c.rrect(176, 636, 848, 836, 36, TEAL_D, TEAL_XD, 6)
    c.rrect(222, 624, 436, 736, 30, TEAL_L, TEAL_XD, 5)
    c.rrect(588, 624, 802, 736, 30, TEAL_L, TEAL_XD, 5)
    c.dashed((244, 716), (414, 716), 4, TEAL_D)
    c.dashed((610, 716), (780, 716), 4, TEAL_D)
    # arms
    c.rrect(70, 512, 232, 838, 58, TEAL, TEAL_XD, 6)
    c.rrect(792, 512, 954, 838, 58, TEAL, TEAL_XD, 6)
    c.ellipse(151, 540, 72, 40, TEAL_L)
    c.ellipse(873, 540, 72, 40, TEAL_L)
    # legs
    for x in (196, 788):
        c.polygon([(x, 828), (x + 40, 828), (x + 34, 880), (x + 6, 880)], WOOD, INK, 4)


def draw_explosion_back(c):
    """Torn cushion shell + the great drift of stuffing behind the dog."""
    # burst cushion base the dog is planted in
    shell = [(318, 736), (360, 688), (420, 722), (470, 680), (540, 718),
             (596, 682), (650, 720), (706, 692), (724, 760), (690, 812),
             (330, 812), (300, 770)]
    c.polygon(shell, TEAL_XL, TEAL_XD, 6)
    c.polygon([(348, 748), (430, 716), (512, 744), (596, 716), (678, 748),
               (656, 792), (372, 792)], LINING)
    # jagged burst seam, front and centre
    seam = [(372, 772), (414, 748), (448, 776), (486, 750), (522, 778),
            (560, 750), (596, 776), (636, 752), (664, 774)]
    c.polyline(seam, 7, TEAL_XD)
    # torn fabric flaps flung outward
    c.polygon([(330, 720), (238, 656), (262, 744), (318, 782)], TEAL, TEAL_XD, 5)
    c.polygon([(306, 706), (252, 664), (272, 726)], LINING)
    c.polygon([(694, 720), (788, 650), (764, 742), (708, 784)], TEAL, TEAL_XD, 5)
    c.polygon([(720, 706), (776, 660), (756, 724)], LINING)
    c.polygon([(430, 700), (398, 612), (470, 656), (486, 706)], TEAL_L, TEAL_XD, 5)
    c.polygon([(596, 700), (632, 610), (560, 654), (544, 706)], TEAL_L, TEAL_XD, 5)
    # stuffing drift behind / around where the dog sits
    for cx, cy, s, seed in ((330, 726, 62, 11), (420, 752, 74, 12),
                            (512, 736, 82, 13), (606, 752, 74, 14),
                            (696, 726, 62, 15), (262, 768, 48, 16),
                            (762, 768, 48, 17), (512, 786, 88, 18)):
        c.cloud(cx, cy, s, seed)
    # stuffing erupting up behind the shoulders
    for cx, cy, s, seed in ((352, 612, 44, 21), (672, 612, 44, 22),
                            (316, 540, 32, 23), (708, 540, 32, 24)):
        c.cloud(cx, cy, s, seed)


def draw_dog(c):
    # tail, curled proudly around the right side, tip cream
    c.polyline([(640, 724), (726, 756), (782, 724), (796, 664)], 52, INK)
    c.polyline([(640, 724), (726, 756), (782, 724), (796, 664)], 40, GOLD)
    c.cloud(798, 652, 30, 31, shade=False)
    c.ellipse(796, 656, 22, 30, CREAM)

    # haunches
    c.ellipse(382, 706, 92, 104, GOLD, INK, 6)
    c.ellipse(642, 706, 92, 104, GOLD, INK, 6)
    c.ellipse(366, 726, 52, 66, GOLD_D)
    c.ellipse(658, 726, 52, 66, GOLD_D)
    # hind paws peeking out sideways
    c.ellipse(330, 800, 58, 30, GOLD_L, INK, 5)
    c.ellipse(694, 800, 58, 30, GOLD_L, INK, 5)
    for x in (312, 340, 676, 704):
        c.line((x, 786), (x, 806), 4, GOLD_XD)

    # body
    c.ellipse(512, 632, 168, 188, GOLD, INK, 6)
    c.ellipse(408, 640, 44, 120, GOLD_D)             # side shading
    c.ellipse(616, 640, 44, 120, GOLD_D)
    c.ellipse(512, 560, 128, 104, GOLD_L)            # lit chest mass
    # cream chest ruff, zig-zag bottom edge
    ruff = [(512, 512), (576, 548), (600, 612), (566, 648), (584, 700),
            (536, 724), (512, 688), (488, 724), (440, 700), (458, 648),
            (424, 612), (448, 548)]
    c.polygon(ruff, CREAM)
    c.ellipse(512, 606, 66, 92, CREAM)

    # front legs, planted straight and correct, as if nothing happened
    for x in (448, 576):
        c.rrect(x - 34, 640, x + 34, 800, 30, GOLD_L, INK, 6)
        c.ellipse(x, 802, 46, 28, CREAM, INK, 5)     # paw
        for dx in (-16, 0, 16):
            c.line((x + dx, 788), (x + dx, 808), 4, GOLD_XD)

    # collar + tag
    c.arc(512, 486, 104, 62, 18, 162, 26, RED_D)
    c.arc(512, 486, 104, 62, 18, 162, 18, RED)
    c.circle(512, 556, 20, MUSTARD, MUSTARD_D, 4)
    c.circle(512, 556, 7, MUSTARD_D)

    # ears first (behind head), long and floppy
    c.rot_ellipse(356, 398, 60, 138, 16, GOLD_D, INK, 6)
    c.rot_ellipse(668, 398, 60, 138, -16, GOLD_D, INK, 6)
    c.rot_ellipse(362, 420, 34, 96, 16, GOLD_XD)
    c.rot_ellipse(662, 420, 34, 96, -16, GOLD_XD)
    for x, y, a in ((338, 330, 70), (330, 400, 80), (686, 330, 110), (694, 400, 100)):
        ex = x + 34 * math.cos(math.radians(a))
        ey = y + 34 * math.sin(math.radians(a))
        c.line((x, y), (ex, ey), 5, GOLD_XD)

    # head
    c.ellipse(512, 358, 172, 156, GOLD_L, INK, 6)
    c.ellipse(512, 282, 118, 66, (246, 204, 122))    # forehead light
    # head tuft
    c.polygon([(462, 224), (486, 176), (508, 218), (532, 172), (550, 220),
               (574, 188), (566, 238), (470, 244)], GOLD, INK, 5)
    # cheeks
    c.ellipse(404, 438, 56, 44, GOLD)
    c.ellipse(620, 438, 56, 44, GOLD)
    c.ellipse(398, 462, 30, 18, PINK)
    c.ellipse(626, 462, 30, 18, PINK)

    # muzzle
    c.ellipse(512, 452, 98, 70, CREAM, INK, 5)
    c.ellipse(512, 478, 62, 34, CREAM_D)
    # nose
    c.ellipse(512, 420, 40, 28, NOSE, INK, 4)
    c.ellipse(496, 410, 13, 8, (128, 104, 100))
    # mouth: one calm, unbothered, slightly smug line
    c.line((512, 446), (512, 472), 6, INK)
    c.arc(486, 462, 27, 20, 15, 150, 6, INK)
    c.arc(540, 460, 27, 20, 30, 168, 6, INK)
    # tiny tongue tip peeking out: caught, but still denying everything
    c.ellipse(532, 488, 14, 17, (238, 130, 140), INK, 4)
    c.line((532, 478), (532, 498), 3, (198, 92, 104))
    # a single fang of innocence? no -- just whisker dots
    for dx, dy in ((-52, 448), (-38, 462), (52, 448), (38, 462)):
        c.circle(512 + dx, dy, 3, GOLD_XD)

    # eyes, gazing serenely off to the left at nothing in particular
    for cx in (442, 582):
        c.ellipse(cx, 348, 36, 40, WHITE, INK, 5)
        c.circle(cx - 16, 344, 17, (92, 58, 34))     # iris, looking away
        c.circle(cx - 16, 344, 9, NOSE)              # pupil
        c.circle(cx - 22, 336, 5, WHITE)             # catchlight
        c.ellipse(cx, 316, 40, 26, GOLD_L)           # heavy, unbothered lid
        c.arc(cx, 338, 38, 30, 195, 345, 8, INK)     # lid line
    # raised, blameless eyebrows
    c.arc(442, 292, 40, 22, 200, 335, 9, GOLD_XD)
    c.arc(582, 292, 40, 22, 205, 340, 9, GOLD_XD)

    # fur strokes on the chest sides
    rng = random.Random(7)
    for _ in range(26):
        side = rng.choice((-1, 1))
        x = 512 + side * rng.uniform(96, 140)
        y = rng.uniform(560, 720)
        c.line((x, y), (x + side * 8, y + 26), 4, GOLD_D)


def draw_fluff_everywhere(c):
    # foreground drift burying the base of the dog and its paws
    for cx, cy, s, seed in ((372, 812, 56, 41), (512, 828, 66, 42),
                            (652, 812, 56, 43), (268, 828, 40, 44),
                            (756, 828, 40, 45)):
        c.cloud(cx, cy, s, seed)
    # the ripped-open cushion cover itself, front and centre, seam burst
    c.polygon([(316, 782), (238, 716), (206, 772), (238, 846), (300, 830), (344, 856)], TEAL, TEAL_XD, 6)
    c.polygon([(302, 786), (250, 744), (232, 782), (254, 826), (300, 812), (326, 834)], LINING)
    c.dashed((244, 760), (300, 830), 4, TEAL_XD)
    c.polygon([(708, 782), (786, 716), (818, 772), (786, 846), (724, 830), (680, 856)], TEAL, TEAL_XD, 6)
    c.polygon([(722, 786), (774, 744), (792, 782), (770, 826), (724, 812), (698, 834)], LINING)
    c.dashed((780, 760), (724, 830), 4, TEAL_XD)
    cover = [(368, 884), (424, 846), (472, 878), (526, 848), (580, 880),
             (634, 850), (668, 890), (618, 922), (412, 922), (356, 906)]
    c.polygon(cover, TEAL_L, TEAL_XD, 6)
    c.polygon([(398, 886), (512, 862), (626, 886), (600, 908), (426, 908)], LINING)
    burst = [(404, 892), (448, 868), (486, 894), (526, 870), (564, 894),
             (604, 872), (632, 892)]
    c.polyline(burst, 6, TEAL_XD)
    c.dashed((392, 912), (632, 912), 4, TEAL_D)
    # evidence worn on the dog itself
    c.cloud(560, 196, 30, 51)                        # on top of the head
    c.cloud(352, 318, 22, 52)                        # stuck to an ear
    c.cloud(556, 430, 17, 53, shade=False)           # on the nose, denied
    c.cloud(640, 596, 24, 54)                        # on the shoulder
    c.cloud(452, 796, 20, 55)                        # stuck to a front paw
    c.cloud(512, 548, 15, 56, shade=False)           # caught on the collar tag
    # still airborne
    for cx, cy, s, seed in ((238, 420, 30, 61), (788, 420, 30, 62),
                            (196, 300, 22, 63), (828, 300, 22, 64),
                            (300, 210, 18, 65), (726, 196, 18, 66),
                            (150, 560, 24, 67), (876, 560, 24, 68),
                            (404, 140, 15, 69), (636, 128, 15, 70)):
        c.cloud(cx, cy, s, seed, shade=False)
    # settled all over the floor and rug
    for cx, cy, s, seed in ((150, 902, 34, 71), (300, 940, 40, 72),
                            (512, 952, 44, 73), (724, 940, 40, 74),
                            (876, 902, 34, 75), (216, 856, 26, 76),
                            (808, 856, 26, 77), (404, 898, 28, 78),
                            (620, 898, 28, 79)):
        c.cloud(cx, cy, s, seed)
    # tiny drifting motes
    rng = random.Random(99)
    for _ in range(70):
        x = rng.uniform(70, 954)
        y = rng.uniform(90, 880)
        if 350 < x < 674 and 200 < y < 540:          # keep the face clear
            continue
        r = rng.uniform(3, 8)
        c.circle(x, y, r + 2, FLUFF_OL)
        c.circle(x, y, r, FLUFF)


def render():
    c = Canvas()
    draw_room(c)
    # a throw pillow that did not survive the incident, on the floor
    c.rot_ellipse(150, 830, 78, 58, -24, MUSTARD, MUSTARD_D, 6)
    c.rot_ellipse(150, 830, 50, 34, -24, (238, 188, 92))
    draw_sofa(c)
    draw_explosion_back(c)
    draw_dog(c)
    draw_fluff_everywhere(c)
    return c.downsample()


# ---------------------------------------------------------------- PNG out
def write_png(path, pixels):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data
                + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = bytearray()
    stride = W * 3
    for y in range(H):
        raw.append(0)                                # filter: none
        raw += pixels[y * stride:(y + 1) * stride]
    png = (b"\x89PNG\r\n\x1a\n"
           + chunk(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0))
           + chunk(b"IDAT", zlib.compress(bytes(raw), 9))
           + chunk(b"IEND", b""))
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    with open(path, "wb") as fh:
        fh.write(png)
    return len(png)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--output", default="/output/entry.png",
                    help="where to write the PNG (default /output/entry.png)")
    args = ap.parse_args()
    size = write_png(args.output, render())
    print(f"wrote {args.output} ({W}x{H}, {size} bytes)")


if __name__ == "__main__":
    main()
