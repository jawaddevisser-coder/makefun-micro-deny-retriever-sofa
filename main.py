#!/usr/bin/env python3
"""Deny Everything: a golden retriever enthroned in exploded cushion fluff.

Stdlib-only editorial cartoon renderer. Draws bold vector-style shapes into a
2x supersampled RGB buffer, box-downsamples to 1024x1024, and writes a PNG
with zlib+struct. No Pillow, no assets, fully deterministic.
"""
import math
import os
import struct
import zlib

W = H = 1024
SS = 2
IW, IH = W * SS, H * SS

# Limited punchy palette.
INK = (58, 36, 24)          # warm dark-brown outline
WALL = (248, 231, 196)      # pale peach cream
WALL_SHADE = (238, 211, 165)
FLOOR = (196, 120, 74)      # warm terracotta boards
FLOOR_DARK = (168, 96, 58)
RUG = (178, 62, 58)         # muted red
RUG_RING = (226, 170, 110)
SOFA = (20, 105, 108)       # deep teal
SOFA_LIGHT = (38, 138, 140)
SOFA_DARK = (13, 74, 80)
SOFA_SEAM = (10, 58, 64)
GOLD = (232, 164, 62)       # retriever coat
GOLD_LIGHT = (247, 197, 105)
GOLD_DARK = (196, 122, 36)  # ears / shading
CREAM = (252, 236, 200)     # muzzle, chest, paws
FLUFF = (255, 253, 248)
FLUFF_SHADE = (196, 216, 228)
FLUFF_LINE = (176, 200, 216)
RED = (205, 52, 48)         # collar
NOSE = (46, 30, 28)
PINK = (226, 140, 132)


class Canvas:
    def __init__(self):
        self.buf = bytearray(IW * IH * 3)

    def _span(self, y, x0, x1, color):
        if y < 0 or y >= IH:
            return
        x0 = max(0, x0)
        x1 = min(IW - 1, x1)
        if x1 < x0:
            return
        row = y * IW * 3
        n = x1 - x0 + 1
        self.buf[row + x0 * 3: row + (x1 + 1) * 3] = bytes(color) * n

    def fill_all(self, color):
        self.buf[:] = bytes(color) * (IW * IH)

    def rect(self, x0, y0, x1, y1, color):
        for y in range(int(y0 * SS), int(y1 * SS) + 1):
            self._span(y, int(x0 * SS), int(x1 * SS), color)

    def ellipse(self, cx, cy, rx, ry, color):
        cx, cy, rx, ry = cx * SS, cy * SS, rx * SS, ry * SS
        y0, y1 = int(cy - ry), int(cy + ry)
        for y in range(y0, y1 + 1):
            t = (y - cy) / ry
            if abs(t) > 1:
                continue
            dx = rx * math.sqrt(1 - t * t)
            self._span(y, int(cx - dx), int(cx + dx), color)

    def circle(self, cx, cy, r, color):
        self.ellipse(cx, cy, r, r, color)

    def polygon(self, pts, color):
        """Scanline polygon fill; pts in 1024-space."""
        p = [(x * SS, y * SS) for x, y in pts]
        ys = [q[1] for q in p]
        y0, y1 = int(min(ys)), int(max(ys))
        n = len(p)
        for y in range(y0, y1 + 1):
            xs = []
            for i in range(n):
                x_a, y_a = p[i]
                x_b, y_b = p[(i + 1) % n]
                if (y_a <= y < y_b) or (y_b <= y < y_a):
                    xs.append(x_a + (y - y_a) * (x_b - x_a) / (y_b - y_a))
            xs.sort()
            for i in range(0, len(xs) - 1, 2):
                self._span(y, int(xs[i]), int(xs[i + 1]), color)

    def rot_ellipse(self, cx, cy, rx, ry, deg, color, steps=40):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(steps):
            t = 2 * math.pi * i / steps
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polygon(pts, color)
        return pts

    def rounded_rect(self, x0, y0, x1, y1, r, color):
        self.rect(x0 + r, y0, x1 - r, y1, color)
        self.rect(x0, y0 + r, x1, y1 - r, color)
        for cx, cy in ((x0 + r, y0 + r), (x1 - r, y0 + r),
                       (x0 + r, y1 - r), (x1 - r, y1 - r)):
            self.circle(cx, cy, r, color)

    def line(self, x0, y0, x1, y1, width, color):
        """Thick line as a quad with round caps."""
        dx, dy = x1 - x0, y1 - y0
        length = math.hypot(dx, dy) or 1.0
        nx, ny = -dy / length * width / 2, dx / length * width / 2
        self.polygon([(x0 + nx, y0 + ny), (x1 + nx, y1 + ny),
                      (x1 - nx, y1 - ny), (x0 - nx, y0 - ny)], color)
        self.circle(x0, y0, width / 2, color)
        self.circle(x1, y1, width / 2, color)

    def polyline(self, pts, width, color):
        for i in range(len(pts) - 1):
            self.line(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1],
                      width, color)

    def curve(self, p0, p1, p2, width, color, steps=28):
        """Quadratic bezier stroke."""
        pts = []
        for i in range(steps + 1):
            t = i / steps
            x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
            y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
            pts.append((x, y))
        self.polyline(pts, width, color)
        return pts

    def outline_ellipse(self, cx, cy, rx, ry, width, color, deg=0):
        a = math.radians(deg)
        ca, sa = math.cos(a), math.sin(a)
        pts = []
        for i in range(49):
            t = 2 * math.pi * i / 48
            ex, ey = rx * math.cos(t), ry * math.sin(t)
            pts.append((cx + ex * ca - ey * sa, cy + ex * sa + ey * ca))
        self.polyline(pts, width, color)

    def outline_polygon(self, pts, width, color):
        self.polyline(list(pts) + [pts[0]], width, color)

    def outlined_ellipse(self, cx, cy, rx, ry, fill, width=7, deg=0,
                         ink=INK):
        self.rot_ellipse(cx, cy, rx + width / 2, ry + width / 2, deg, ink)
        self.rot_ellipse(cx, cy, rx, ry, deg, fill)

    def outlined_polygon(self, pts, fill, width=7, ink=INK):
        self.polygon(pts, fill)
        self.outline_polygon(pts, width, ink)


def cloud(cv, cx, cy, scale, shade=True):
    """One puffy stuffing clump: overlapping circles, blue-grey under-shade."""
    lobes = [(-46, 10, 34), (-18, -16, 40), (20, -20, 44), (52, 6, 34),
             (8, 16, 42), (-58, 24, 24), (64, 24, 24)]
    if shade:
        for dx, dy, r in lobes:
            cv.circle(cx + dx * scale, cy + (dy + 9) * scale, r * scale,
                      FLUFF_SHADE)
    for dx, dy, r in lobes:
        cv.circle(cx + dx * scale, cy + dy * scale, r * scale, FLUFF)
    # Two short strand creases so the white reads as stuffing, not snow.
    cv.curve((cx - 44 * scale, cy + 22 * scale),
             (cx - 24 * scale, cy + 8 * scale),
             (cx - 2 * scale, cy + 18 * scale), 3 * scale + 1.2,
             FLUFF_LINE)
    cv.curve((cx + 18 * scale, cy + 30 * scale),
             (cx + 38 * scale, cy + 16 * scale),
             (cx + 58 * scale, cy + 26 * scale), 3 * scale + 1.2,
             FLUFF_LINE)


def puff(cv, cx, cy, r):
    cv.circle(cx, cy + r * 0.22, r, FLUFF_SHADE)
    cv.circle(cx - r * 0.45, cy + r * 0.1, r * 0.62, FLUFF)
    cv.circle(cx + r * 0.42, cy + r * 0.08, r * 0.66, FLUFF)
    cv.circle(cx, cy - r * 0.28, r * 0.78, FLUFF)
    cv.curve((cx - r * 0.42, cy + r * 0.28), (cx, cy + r * 0.02),
             (cx + r * 0.42, cy + r * 0.24), max(2.6, r * 0.11),
             FLUFF_LINE)


def draw_room(cv):
    cv.fill_all(WALL)
    # Wallpaper dots, very quiet.
    for row, y in enumerate(range(46, 700, 92)):
        for x in range(52 + (46 if row % 2 else 0), 1024, 92):
            cv.circle(x, y, 5, WALL_SHADE)
    # Crooked picture frame, knocked askew by the explosion.
    frame = [(96, 92), (268, 66), (292, 224), (120, 252)]
    cv.outlined_polygon(frame, (250, 244, 224), 10)
    inner = [(122, 112), (252, 92), (270, 206), (140, 228)]
    cv.polygon(inner, (174, 214, 220))
    # A paw print portrait inside it.
    cv.ellipse(198, 178, 30, 24, INK)
    for dx, dy in ((-38, -26), (-14, -40), (14, -40), (38, -26)):
        cv.ellipse(198 + dx, 178 + dy, 11, 15, INK)
    # Second frame, also tilted the other way, with a bone.
    frame2 = [(760, 70), (928, 96), (908, 238), (742, 212)]
    cv.outlined_polygon(frame2, (250, 244, 224), 10)
    cv.polygon([(782, 94), (904, 114), (890, 214), (766, 194)],
               (246, 214, 168))
    cv.line(806, 168, 866, 132, 20, FLUFF)
    for cx, cy in ((800, 158), (802, 180), (864, 122), (874, 142)):
        cv.circle(cx, cy, 15, FLUFF)
    cv.line(806, 168, 866, 132, 5, FLUFF_LINE)
    # Skirting + floor.
    cv.rect(0, 786, 1024, 806, WALL_SHADE)
    cv.rect(0, 806, 1024, 1024, FLOOR)
    for y in (852, 902, 956):
        cv.line(0, y, 1024, y, 5, FLOOR_DARK)
    for x, y in ((180, 806), (520, 852), (850, 806), (330, 902),
                 (700, 902), (120, 956), (610, 956), (920, 902)):
        cv.line(x, y, x - 26, y + 46, 5, FLOOR_DARK)
    # Rug under the sofa.
    cv.ellipse(512, 946, 452, 92, INK)
    cv.ellipse(512, 942, 444, 86, RUG)
    cv.ellipse(512, 942, 386, 66, RUG_RING)
    cv.ellipse(512, 942, 356, 56, RUG)


def draw_sofa(cv):
    # Backrest.
    cv.rounded_rect(128, 330, 896, 700, 74, INK)
    cv.rounded_rect(137, 339, 887, 691, 68, SOFA)
    cv.rounded_rect(160, 356, 864, 520, 58, SOFA_LIGHT)
    cv.rounded_rect(176, 370, 848, 506, 48, SOFA)
    # Tufting buttons on the back.
    for x in (258, 386, 640, 768):
        for y in (418, 478):
            cv.circle(x, y, 9, SOFA_DARK)
            cv.circle(x - 3, y - 3, 3, SOFA_LIGHT)
    # Seat base.
    cv.rounded_rect(118, 648, 906, 812, 42, INK)
    cv.rounded_rect(127, 657, 897, 803, 36, SOFA)
    # Short wooden legs.
    for x in (176, 806):
        cv.outlined_polygon([(x, 800), (x + 42, 800), (x + 36, 858),
                             (x + 6, 858)], (110, 66, 38), 6)
    # Intact left seat cushion.
    cv.rounded_rect(196, 606, 448, 716, 36, INK)
    cv.rounded_rect(205, 615, 439, 707, 30, SOFA_LIGHT)
    cv.rounded_rect(224, 628, 420, 678, 24, (56, 158, 158))
    # Right cushion: still there, but its corner is chewed and sagging.
    cv.rounded_rect(576, 606, 828, 716, 36, INK)
    cv.rounded_rect(585, 615, 819, 707, 30, SOFA_LIGHT)
    cv.rounded_rect(604, 628, 800, 678, 24, (56, 158, 158))
    # Arms, big and round, in front of the backrest sides.
    for x0, x1 in ((84, 248), (776, 940)):
        cv.rounded_rect(x0, 486, x1, 806, 72, INK)
        cv.rounded_rect(x0 + 9, 495, x1 - 9, 797, 64, SOFA)
        cv.ellipse((x0 + x1) / 2, 540, (x1 - x0) / 2 - 16, 52, SOFA_LIGHT)
        cv.ellipse((x0 + x1) / 2, 532, (x1 - x0) / 2 - 34, 36,
                   (56, 158, 158))
    # The exploded middle: dark cavity with a jagged torn-fabric ring.
    cx, cy = 512, 716
    jag = []
    for i in range(30):
        t = 2 * math.pi * i / 30
        r = 248 if i % 2 == 0 else 176
        jag.append((cx + r * 1.34 * math.cos(t), cy + r * 0.5 * math.sin(t)))
    cv.outlined_polygon(jag, SOFA_DARK, 7)
    jag2 = []
    for i in range(30):
        t = 2 * math.pi * i / 30 + 0.1
        r = 204 if i % 2 == 0 else 146
        jag2.append((cx + r * 1.34 * math.cos(t), cy + r * 0.48 * math.sin(t)))
    cv.polygon(jag2, SOFA)
    # Torn fabric flaps hanging off the burst seam.
    flaps = [
        [(300, 672), (238, 716), (316, 736), (352, 700)],
        [(724, 672), (792, 710), (714, 740), (678, 700)],
        [(420, 756), (396, 824), (478, 796), (478, 752)],
        [(604, 756), (640, 820), (556, 798), (550, 752)],
    ]
    for flap in flaps:
        cv.outlined_polygon(flap, SOFA_LIGHT, 6)
        cv.polyline(flap[:3], 4, SOFA_SEAM)
    # A loose spring poking out of the wreckage, left of the dog.
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((330 + 54 * t + 16 * math.sin(t * math.pi * 6),
                    700 - 92 * t))
    cv.polyline(pts, 7, (120, 128, 138))
    cv.polyline(pts, 3, (196, 204, 214))
    # Burst-seam stitching dashes along the seat front.
    for x in range(280, 760, 44):
        cv.line(x, 786, x + 20, 786, 5, CREAM)


def tapered_curve(cv, p0, p1, p2, r0, r1, fill, ink=INK, steps=26):
    """A tail / limb: stamped circles shrinking along a bezier, ink first."""
    pts = []
    for i in range(steps + 1):
        t = i / steps
        x = (1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * p1[0] + t * t * p2[0]
        y = (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * p1[1] + t * t * p2[1]
        pts.append((x, y, r0 + (r1 - r0) * t))
    for x, y, r in pts:
        cv.circle(x, y, r + 4, ink)
    for x, y, r in pts:
        cv.circle(x, y, r, fill)


def draw_dog(cv):
    # Tail sweeping proudly across the right cushion, tip up.
    tapered_curve(cv, (618, 706), (790, 742), (852, 622), 40, 24, GOLD_LIGHT)
    tapered_curve(cv, (618, 712), (782, 744), (846, 636), 26, 13, GOLD)
    # Haunches splayed either side of the fluff throne.
    cv.outlined_ellipse(382, 682, 104, 88, GOLD, 8, deg=24)
    cv.outlined_ellipse(642, 682, 104, 88, GOLD, 8, deg=-24)
    cv.rot_ellipse(368, 664, 66, 48, 24, GOLD_LIGHT)
    cv.rot_ellipse(656, 664, 66, 48, -24, GOLD_LIGHT)
    # Torso: chest out, sitting bolt upright like royalty.
    torso = [(420, 430), (604, 430), (648, 640), (622, 752),
             (402, 752), (376, 640)]
    cv.outlined_polygon(torso, GOLD, 8)
    cv.ellipse(512, 566, 132, 168, GOLD)
    # Front legs planted straight down in the fluff, paws together.
    for cx in (458, 566):
        cv.rounded_rect(cx - 34, 556, cx + 34, 772, 32, INK)
        cv.rounded_rect(cx - 27, 563, cx + 27, 765, 26, GOLD_LIGHT)
        cv.ellipse(cx, 768, 46, 30, INK)
        cv.ellipse(cx, 764, 40, 25, CREAM)
        for dx in (-20, 0, 20):
            cv.line(cx + dx, 752, cx + dx, 766, 4, INK)
    # Cream chest bib, wide and rounded, over the tops of the legs.
    cv.ellipse(512, 572, 86, 128, CREAM)
    cv.polygon([(448, 500), (576, 500), (590, 580), (434, 580)], CREAM)
    for sign in (-1, 1):
        cv.polygon([(512 + sign * 78, 560), (512 + sign * 104, 606),
                    (512 + sign * 72, 622)], CREAM)
    # Hind paws turned out at the front corners, pads showing.
    for cx, deg in ((330, -18), (694, 18)):
        cv.outlined_ellipse(cx, 772, 62, 38, CREAM, 7, deg=deg)
        cv.rot_ellipse(cx, 778, 24, 16, deg, PINK)
        for dx, dy in ((-34, -16), (-12, -26), (12, -26), (34, -16)):
            cv.ellipse(cx + dx, 772 + dy, 10, 13, PINK)
    # Floppy ears behind the head, darker gold, long retriever style.
    for cx, deg in ((356, 14), (668, -14)):
        cv.outlined_ellipse(cx, 372, 62, 148, GOLD_DARK, 8, deg=deg)
        cv.rot_ellipse(cx, 386, 36, 112, deg, (214, 146, 58))
        cv.curve((cx - 18, 292), (cx - 30, 390), (cx - 8, 478), 6,
                 (170, 102, 30))
        cv.curve((cx + 16, 296), (cx + 24, 392), (cx + 10, 472), 6,
                 (170, 102, 30))
    # Head: broad, chin high.
    cv.outlined_ellipse(512, 318, 178, 162, GOLD, 9)
    cv.ellipse(512, 262, 132, 96, GOLD_LIGHT)
    # Soft cheek fur where head meets ears.
    for sign in (-1, 1):
        cv.rot_ellipse(512 + sign * 152, 408, 34, 58, sign * 18, GOLD)
    # Red collar with a gold tag, peeking under the chin.
    cv.curve((408, 452), (512, 512), (616, 452), 34, INK)
    cv.curve((408, 450), (512, 508), (616, 450), 24, RED)
    cv.circle(512, 508, 24, INK)
    cv.circle(512, 508, 19, (246, 198, 74))
    cv.circle(512, 508, 8, (214, 158, 40))
    # Muzzle: big cream block, nose high and proud.
    cv.outlined_ellipse(512, 398, 104, 76, CREAM, 7)
    cv.ellipse(512, 378, 72, 46, (255, 246, 224))
    nose = [(472, 356), (552, 356), (540, 396), (512, 410), (484, 396)]
    cv.outlined_polygon(nose, NOSE, 6)
    cv.ellipse(492, 368, 16, 9, (140, 116, 108))
    # Mouth: a tiny smug smirk, off to one side. Nothing happened.
    cv.line(512, 410, 512, 432, 6, INK)
    cv.curve((512, 432), (536, 448), (566, 436), 7, INK)
    cv.curve((512, 432), (492, 444), (472, 438), 6, INK)
    # Whisker dots.
    for dx, dy in ((-58, 398), (-42, 414), (58, 398), (42, 414)):
        cv.circle(512 + dx, dy, 4, GOLD_DARK)
    # Eyes: half-lidded, sliding sideways. The classic denial side-eye.
    for cx in (438, 586):
        cv.ellipse(cx, 312, 34, 30, INK)
        cv.ellipse(cx, 312, 29, 25, (255, 252, 244))
        # Pupil pushed hard to the viewer's left, away from the wreckage.
        cv.circle(cx - 13, 316, 15, NOSE)
        cv.circle(cx - 18, 310, 5, (255, 255, 255))
        # Heavy upper lid sloping down: unbothered.
        lid = [(cx - 36, 296), (cx + 36, 286), (cx + 34, 306),
               (cx - 30, 314)]
        cv.polygon(lid, GOLD)
        cv.line(cx - 36, 300, cx + 36, 290, 8, INK)
    # Brows raised high in innocence, one higher than the other.
    cv.curve((402, 262), (438, 238), (478, 254), 11, GOLD_DARK)
    cv.curve((548, 248), (588, 222), (624, 242), 11, GOLD_DARK)
    # A dusting of fluff worn like a crown, plus one clump on an ear.
    puff(cv, 512, 152, 40)
    puff(cv, 452, 168, 27)
    puff(cv, 576, 166, 29)
    puff(cv, 676, 470, 26)
    # One incriminating wisp still stuck to the corner of the mouth.
    puff(cv, 574, 446, 17)


def draw_fluff(cv):
    # Cream stitching dashes along the torn seam at the mound's foot.
    for x, y in ((286, 776), (356, 800), (668, 800), (738, 776)):
        cv.line(x - 10, y, x + 10, y + 6, 5, CREAM)
    # A loose spring boinging out of the wreckage beside the right haunch.
    pts = []
    for i in range(41):
        t = i / 40
        pts.append((742 + 26 * t + 14 * math.sin(t * math.pi * 6),
                    712 - 100 * t))
    cv.polyline(pts, 7, (120, 128, 138))
    cv.polyline(pts, 3, (205, 213, 222))
    # Low front spill over the seat edge, below the planted paws so the
    # legs, hind paws and torn cushion ring stay readable.
    cloud(cv, 300, 834, 0.98)
    cloud(cv, 724, 834, 0.98)
    cloud(cv, 512, 856, 1.1)
    puff(cv, 408, 812, 28)
    puff(cv, 616, 812, 28)
    # Airborne clumps still settling from the blast.
    for cx, cy, r in ((168, 392, 34), (252, 300, 26), (150, 520, 24),
                      (856, 392, 34), (776, 292, 25), (878, 524, 24),
                      (330, 196, 22), (700, 192, 23), (512, 84, 20),
                      (212, 160, 18), (822, 152, 18), (96, 660, 22),
                      (932, 660, 22)):
        puff(cv, cx, cy, r)
    # Tiny stray wisps everywhere.
    for cx, cy, r in ((196, 452, 11), (828, 452, 11), (300, 120, 10),
                      (724, 116, 10), (408, 96, 9), (624, 92, 9),
                      (120, 300, 10), (908, 306, 10), (262, 700, 12),
                      (766, 704, 12)):
        puff(cv, cx, cy, r)
    # Floor drifts and a guilty paw-print trail through the fluff.
    cloud(cv, 196, 918, 1.05)
    cloud(cv, 828, 918, 1.05)
    cloud(cv, 512, 962, 1.25)
    for cx, cy, deg in ((392, 936, -14), (452, 972, 10), (572, 972, -10),
                        (632, 936, 14)):
        cv.rot_ellipse(cx, cy, 20, 15, deg, FLUFF_SHADE)
        for dx, dy in ((-22, -14), (-8, -22), (8, -22), (22, -14)):
            cv.ellipse(cx + dx, cy + dy, 6, 8, FLUFF_SHADE)


def downsample(buf):
    """2x2 box filter from the supersampled buffer to 1024x1024 RGB rows."""
    rows = []
    stride = IW * 3
    for y in range(H):
        top = (2 * y) * stride
        bot = top + stride
        row = bytearray(W * 3)
        for x in range(W):
            i = 6 * x
            j = 3 * x
            row[j] = (buf[top + i] + buf[top + i + 3] +
                      buf[bot + i] + buf[bot + i + 3] + 2) >> 2
            row[j + 1] = (buf[top + i + 1] + buf[top + i + 4] +
                          buf[bot + i + 1] + buf[bot + i + 4] + 2) >> 2
            row[j + 2] = (buf[top + i + 2] + buf[top + i + 5] +
                          buf[bot + i + 2] + buf[bot + i + 5] + 2) >> 2
        rows.append(bytes(row))
    return rows


def png_bytes(rows):
    def chunk(tag, data):
        return (struct.pack(">I", len(data)) + tag + data +
                struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF))

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", W, H, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) +
            chunk(b"IDAT", zlib.compress(raw, 9)) + chunk(b"IEND", b""))


def render():
    cv = Canvas()
    draw_room(cv)
    draw_sofa(cv)
    # The throne mound and rear drifts sit on the sofa behind the dog;
    # only the low front spill is drawn after it.
    cloud(cv, 512, 726, 1.75)
    cloud(cv, 262, 648, 0.92)
    cloud(cv, 762, 648, 0.92)
    cloud(cv, 322, 566, 0.68)
    cloud(cv, 702, 566, 0.68)
    draw_dog(cv)
    draw_fluff(cv)
    return png_bytes(downsample(cv.buf))


def main():
    data = render()
    here = os.path.dirname(os.path.abspath(__file__))
    candidates = []
    env_dir = os.environ.get("MAKEFUN_OUTPUT_DIR")
    if env_dir:
        candidates.append(os.path.join(env_dir, "entry.png"))
    candidates.append("/output/entry.png")
    candidates.append(os.path.join(here, "entry.png"))
    for path in candidates:
        try:
            parent = os.path.dirname(path)
            if parent:
                os.makedirs(parent, exist_ok=True)
            with open(path, "wb") as fh:
                fh.write(data)
            return
        except OSError:
            continue


if __name__ == "__main__":
    main()
