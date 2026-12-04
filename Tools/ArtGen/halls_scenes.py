"""
Etheraion (3-3), furniture of the ten rooms. Every object stands in ONE location of the zone and nowhere else
(where: Assets/Scripts/Core/Levels/HallsScenery.cs).

Writes Assets/Resources/Art/Backgrounds/Scenes/Etheraion/<name>.png and Art/Previews/halls_scenes.png (x3 sheet).
Run:  python Tools/ArtGen/halls_scenes.py
"""
import math
import random
import os
from PIL import Image, ImageDraw
from pixel import hexc, Canvas, sheet
from world import ramp, part, save, trim, OUT, IRON, WOOD, GOLD, BONE, CRIM
from kingdom import MARBLE, PLATE, AZURE, NAVY, VEST, SKIN, ROYAL, ERMINE, eye

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
COPPER = ramp("#f0a66a", "#b8683a", "#74371f")
STONE = ramp("#b9b4c4", "#85808f", "#565162")
PITCH = ramp("#5c4a58", "#35272f", "#1e151c")
LEAF = ramp("#8db46a", "#527a48", "#2f4c34")
OAK = ramp("#c49a62", "#8f6238", "#5a3a22")
ROSE = ramp("#f0b0b8", "#c4707e", "#854454")
SKY = ramp("#c8e4f4", "#86b4d4", "#527ca4")
FLAME = hexc("#ffc85a")
HOT = hexc("#fff3b0")
BLOOD = hexc("#8a1e34")
WINE = hexc("#5a1428")

ITEMS = {}


# The hero is 29 px tall. Everything is drawn in roomy coordinates and laid down at a person's size: a table to
# the waist, a bed and a piano as tall as a man. Monuments are left bigger.
SCALE = 0.58
SIZES = dict(horseman_statue=0.8, stone_hand=0.75, faceless_king=0.75, sheeted_statue=0.72, toppled_king=0.72, broken_coach=0.62,
             sedan_chair=0.62, tall_clock=0.6, canopy_bed=0.56, great_oven=0.56, great_hearth=0.6, grand_piano=0.54, harp=0.56,
             wax_dancers=0.56, fallen_chandelier=0.62, banquet_table=0.6, high_chair=0.52, rocking_horse=0.46, cradle=0.42, toy_palace=0.42,
             toy_soldiers=0.5, unfinished_portrait=0.56, cut_portrait=0.5, painters_ladder=0.62, kneeling_armor=0.58, ballista=0.7,
             black_standard=0.75, lion_bones=0.62, heirs_chairs=0.5, telescope=0.5, glass_tower=0.6, tun_stack=0.62, star_mobile=0.55,
             globe=0.5, cracked_bust=0.6, potted_palm=0.62, grindstone=0.55, black_candles=0.6, prayer_candles=0.65, masks=0.6)


class Pen:
    """ImageDraw in the roomy coordinates."""
    def __init__(s, img, k):
        s.d, s.k = ImageDraw.Draw(img), k

    def _pts(s, p):
        p = list(p)
        if p and not isinstance(p[0], (tuple, list)):
            p = list(zip(p[::2], p[1::2]))
        return [(round(x * s.k), round(y * s.k)) for x, y in p]

    def point(s, p, fill=None):
        s.d.point(s._pts(p), fill=fill)

    def line(s, p, fill=None, width=1):
        s.d.line(s._pts(p), fill=fill, width=max(1, round(width * s.k)))

    def polygon(s, p, fill=None, outline=None):
        s.d.polygon(s._pts(p), fill=fill, outline=outline)

    def _box(s, p):
        (a, b), (c, d) = s._pts(p)
        return [a, b, max(a, c), max(b, d)]

    def rectangle(s, p, fill=None, outline=None):
        s.d.rectangle(s._box(p), fill=fill, outline=outline)

    def ellipse(s, p, fill=None, outline=None):
        s.d.ellipse(s._box(p), fill=fill, outline=outline)

    def pieslice(s, p, a, b, fill=None):
        s.d.pieslice(s._box(p), a, b, fill=fill)

    def arc(s, p, a, b, fill=None):
        s.d.arc(s._box(p), a, b, fill=fill)


class P:
    """One sprite: every call is a shaded, outlined part laid over the ones before; `d` draws bare details."""
    def __init__(s, w, h, k=1.0):
        s.k = k
        s.c = Canvas(math.ceil(w * k) + 2, math.ceil(h * k) + 2)

    def _box(s, x0, y0, x1, y1):
        a, b = round(x0 * s.k), round(y0 * s.k)
        return a, b, max(a, round((x1 + 1) * s.k) - 1), max(b, round((y1 + 1) * s.k) - 1)

    def r(s, x0, y0, x1, y1, col):
        part(s.c, lambda t: t.rect(*s._box(x0, y0, x1, y1), col))
        return s

    def e(s, x0, y0, x1, y1, col):
        part(s.c, lambda t: t.ell(*s._box(x0, y0, x1, y1), col))
        return s

    def p(s, pts, col):
        part(s.c, lambda t: t.poly([(round(x * s.k), round(y * s.k)) for x, y in pts], col))
        return s

    def l(s, pts, col, w=1):
        part(s.c, lambda t: t.line([(round(x * s.k), round(y * s.k)) for x, y in pts], col, max(1, round(w * s.k))))
        return s

    def legs(s, xs, y0, y1, col, w=2):
        for x in xs:
            s.r(x, y0, x + w, y1, col)
        return s

    @property
    def d(s):
        return Pen(s.c.img, s.k)

    def candle(s, x, y, h=6):
        x, y, h = round(x * s.k), round(y * s.k), max(3, round(h * s.k))
        part(s.c, lambda t: t.rect(x, y - h, x + 1, y, BONE))
        s.c.d.point([(x, y - h - 2), (x + 1, y - h - 2)], fill=FLAME)
        s.c.d.point([(x, y - h - 3), (x, y - h - 1), (x + 1, y - h - 1)], fill=HOT)
        return s


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def skull(s, x, y):
    s.e(x, y, x + 7, y + 6, BONE).r(x + 2, y + 5, x + 5, y + 7, BONE)
    s.d.point([(x + 2, y + 3), (x + 5, y + 3), (x + 2, y + 4), (x + 5, y + 4)], fill=OUT)


# ------------------------------------------------------------------ 1: the vestibule, left in a hurry
@item(44, 88)
def tall_clock(s):
    s.r(8, 80, 35, 87, WOOD).r(11, 34, 32, 80, OAK).r(8, 28, 35, 34, WOOD).r(9, 8, 34, 29, OAK)
    s.p([(7, 9), (21, 0), (36, 9)], WOOD).e(13, 10, 30, 27, BONE)
    for a in range(12):
        s.d.point((21.5 + 6.5 * math.cos(a * math.pi / 6), 18.5 + 6.5 * math.sin(a * math.pi / 6)), fill=OUT)
    s.d.line([(21, 18), (21, 13)], fill=OUT)
    s.d.line([(21, 18), (18, 21)], fill=OUT)
    s.r(15, 40, 28, 74, PITCH)
    s.d.line([(21, 41), (21, 62)], fill=GOLD)
    s.d.line([(25, 41), (25, 54)], fill=hexc("#b38f2e"))
    s.e(18, 60, 25, 67, GOLD)
    s.d.line([(17, 42), (17, 72)], fill=hexc("#6a5a68"))


@item(74, 52)
def luggage_pile(s):
    s.p([(22, 14), (22, 7), (27, 3), (31, 7), (31, 14)], GOLD)
    for x in (24, 27, 29):
        s.d.line([(x, 8), (x, 13)], fill=OUT)
    s.r(10, 14, 34, 30, ROYAL).r(10, 14, 34, 18, AZURE).r(20, 18, 24, 22, GOLD)
    s.r(4, 30, 36, 51, OAK).r(4, 30, 36, 34, WOOD).r(9, 30, 12, 51, CRIM).r(28, 30, 31, 51, CRIM)
    s.r(38, 36, 68, 51, WOOD).r(38, 36, 68, 39, OAK).r(50, 38, 56, 43, GOLD)
    s.p([(36, 36), (42, 22), (60, 20), (70, 36)], VEST).p([(44, 26), (58, 24), (72, 44), (64, 48)], CRIM)
    s.e(42, 14, 54, 24, OAK).r(37, 21, 57, 23, OAK)
    s.d.line([(43, 20), (53, 20)], fill=CRIM)


@item(66, 78)
def sedan_chair(s):
    s.l([(0, 48), (65, 48)], WOOD, 2)
    s.p([(14, 18), (18, 8), (33, 3), (48, 8), (52, 18)], CRIM).r(14, 18, 52, 70, ROYAL).r(12, 68, 54, 73, GOLD).r(12, 16, 54, 20, GOLD)
    s.r(20, 24, 46, 44, PITCH).p([(20, 24), (30, 24), (25, 36), (20, 44)], CRIM).p([(46, 24), (37, 24), (42, 36), (46, 44)], CRIM)
    s.legs((14, 49), 73, 77, GOLD).e(27, 50, 39, 62, GOLD)
    eye(s.d, 33, 56, AZURE, True)
    s.e(30, 0, 36, 5, GOLD)


@item(48, 66)
def cloak_stand(s):
    s.l([(24, 4), (24, 62)], OAK, 3).l([(12, 65), (24, 58), (36, 65)], OAK, 2).l([(12, 8), (24, 14), (36, 8)], OAK, 2)
    s.p([(11, 8), (17, 10), (22, 48), (6, 50)], CRIM).p([(34, 9), (38, 8), (43, 40), (30, 42)], NAVY).p([(19, 16), (27, 16), (30, 36), (18, 38)], VEST)
    s.e(18, 0, 30, 6, PITCH).r(14, 5, 34, 7, PITCH)


@item(58, 44)
def guest_desk(s):
    s.r(4, 20, 53, 43, WOOD).r(1, 16, 56, 21, OAK).r(10, 26, 26, 38, OAK).r(31, 26, 47, 38, OAK)
    s.p([(14, 15), (26, 12), (38, 15), (38, 17), (26, 14), (14, 17)], BONE)
    s.d.point([(17, 15), (20, 15), (29, 15), (32, 15), (34, 15)], fill=OUT)
    s.candle(50, 16, 8).e(42, 12, 46, 16, NAVY)
    s.d.line([(44, 12), (49, 3)], fill=BONE)
    s.e(6, 10, 12, 15, GOLD)


@item(96, 48)
def toppled_king(s):
    s.r(2, 34, 22, 47, MARBLE).r(0, 43, 25, 47, MARBLE).r(6, 24, 11, 34, STONE).r(14, 27, 18, 34, STONE)
    s.l([(58, 28), (70, 14)], MARBLE, 4).e(67, 8, 74, 15, MARBLE)
    s.p([(30, 32), (46, 24), (66, 26), (70, 46), (32, 47)], MARBLE).p([(30, 36), (40, 30), (46, 47), (30, 47)], STONE)
    s.e(78, 33, 92, 47, MARBLE).p([(80, 35), (79, 28), (83, 32), (86, 27), (88, 32), (92, 30), (91, 36)], GOLD)
    s.d.line([(83, 40), (86, 40)], fill=OUT)
    s.d.point([(85, 43), (86, 43), (84, 38)], fill=hexc("#82d7f0"))
    s.d.line([(50, 26), (46, 35), (50, 46)], fill=OUT)
    s.r(26, 45, 28, 47, MARBLE).r(73, 45, 75, 47, MARBLE)


# ------------------------------------------------------------------ 2: kitchens and back stairs
@item(92, 96)
def great_oven(s):
    s.p([(28, 34), (36, 0), (56, 0), (64, 34)], STONE).r(6, 34, 86, 95, STONE).r(2, 32, 90, 39, STONE)
    for y in range(44, 92, 8):
        for x in range(8 + (y // 8 % 2) * 6, 76, 13):
            s.d.line([(x, y), (x + 8, y)], fill=hexc("#565162"))
    s.e(22, 46, 70, 100, PITCH).r(22, 72, 70, 95, PITCH)
    s.p([(30, 94), (28, 80), (35, 86), (38, 70), (45, 84), (50, 72), (54, 85), (62, 78), (61, 94)], hexc("#e0662a"))
    s.d.polygon([(35, 94), (36, 86), (40, 90), (45, 80), (49, 90), (55, 86), (56, 94)], fill=FLAME)
    s.d.polygon([(42, 94), (45, 87), (49, 94)], fill=HOT)
    s.l([(45, 47), (45, 58)], IRON).p([(34, 58), (57, 58), (54, 73), (37, 73)], PITCH).r(32, 56, 59, 59, IRON)
    s.r(8, 25, 18, 32, COPPER).e(70, 22, 84, 32, COPPER).l([(84, 27), (90, 25)], COPPER)


@item(70, 50)
def butcher_block(s):
    s.e(26, 34, 44, 49, COPPER).e(28, 33, 42, 38, WINE)
    s.legs((6, 58), 24, 49, WOOD, 4).r(2, 18, 67, 26, OAK)
    s.p([(10, 18), (12, 9), (24, 6), (36, 9), (40, 18)], ROSE).e(34, 10, 44, 18, ROSE)
    s.d.line([(16, 10), (20, 17)], fill=BONE)
    s.d.line([(22, 9), (26, 17)], fill=BONE)
    s.r(50, 8, 58, 14, IRON).l([(58, 9), (65, 9)], WOOD, 2)
    for x, y in ((6, 31), (30, 32), (34, 29)):
        s.d.line([(x, 22), (x, y)], fill=BLOOD)


@item(112, 62)
def laundry_line(s):
    s.p([(46, 50), (66, 50), (63, 61), (49, 61)], OAK).e(48, 45, 64, 53, VEST)
    s.l([(4, 8), (4, 61)], WOOD, 3).l([(107, 8), (107, 61)], WOOD, 3).l([(0, 10), (10, 10)], WOOD, 2).l([(102, 10), (111, 10)], WOOD, 2)
    s.d.line([(5, 10), (30, 13), (56, 14), (82, 13), (106, 10)], fill=BONE)
    s.p([(12, 12), (38, 14), (36, 46), (24, 43), (13, 46)], VEST).p([(44, 14), (60, 14), (58, 32), (46, 32)], AZURE)
    s.p([(66, 14), (70, 14), (73, 34), (63, 34)], CRIM).p([(78, 13), (98, 11), (97, 40), (88, 37), (79, 41)], ERMINE)
    eye(s.d, 88, 24, AZURE, True)


@item(52, 48)
def flour_sacks(s):
    s.e(13, 4, 35, 28, VEST).e(2, 20, 24, 47, VEST).e(24, 24, 46, 47, VEST)
    s.r(21, 1, 27, 6, VEST).r(10, 18, 15, 22, VEST).r(32, 21, 38, 26, VEST)
    eye(s.d, 24, 14, AZURE)
    s.p([(38, 47), (43, 40), (50, 47)], ERMINE)


@item(40, 62)
def dumbwaiter(s):   # in the wall
    s.r(2, 0, 37, 61, WOOD).r(7, 6, 32, 54, PITCH)
    s.d.line([(19, 6), (19, 26)], fill=BONE)
    s.d.line([(21, 6), (21, 26)], fill=BONE)
    s.r(8, 26, 31, 29, OAK).r(8, 50, 31, 53, OAK).l([(9, 29), (9, 50)], OAK).l([(30, 29), (30, 50)], OAK)
    s.e(13, 39, 26, 52, GOLD).r(11, 48, 28, 50, GOLD).e(18, 36, 21, 40, GOLD)


@item(58, 34)
def pot_rack(s):   # hangs
    s.l([(10, 0), (10, 12)], IRON).l([(47, 0), (47, 12)], IRON).r(2, 11, 55, 13, IRON)
    for x in (8, 22, 36, 49):
        s.d.line([(x, 14), (x, 17)], fill=BONE)
    s.e(3, 17, 14, 28, COPPER).e(16, 18, 29, 25, PITCH).r(22, 25, 23, 33, PITCH).r(32, 16, 41, 25, COPPER).e(45, 18, 53, 32, LEAF)


# ------------------------------------------------------------------ 3: the long gallery
@item(84, 96)
def horseman_statue(s):
    s.r(8, 78, 72, 95, MARBLE).r(4, 89, 76, 95, MARBLE).r(26, 81, 54, 87, GOLD)
    s.l([(19, 48), (10, 60), (12, 68)], STONE, 4)
    s.l([(24, 56), (22, 78)], STONE, 5).l([(31, 58), (34, 78)], STONE, 4).l([(54, 56), (64, 64), (60, 72)], STONE, 4).l([(50, 58), (52, 78)], STONE, 4)
    s.e(18, 40, 58, 62, STONE)
    s.p([(48, 46), (62, 24), (70, 22), (78, 34), (70, 36), (58, 56)], STONE)
    s.p([(34, 46), (36, 22), (48, 22), (50, 46)], MARBLE).l([(44, 44), (46, 60)], MARBLE, 4)
    s.r(38, 19, 46, 22, STONE).l([(47, 26), (58, 14)], MARBLE, 4).l([(59, 0), (59, 18)], GOLD, 1)
    s.d.line([(36, 80), (33, 88), (37, 94)], fill=OUT)
    s.d.point([(70, 27)], fill=OUT)


@item(46, 62)
def unfinished_portrait(s):
    s.l([(8, 61), (20, 4)], OAK, 2).l([(38, 61), (26, 4)], OAK, 2).r(6, 42, 40, 45, OAK).r(9, 8, 37, 42, BONE)
    d = s.d
    d.polygon([(12, 41), (17, 25), (29, 25), (34, 41)], fill=hexc("#5a68b4"))
    d.ellipse([18, 11, 28, 24], fill=SKIN)
    d.point([(20, 10), (23, 9), (26, 10)], fill=GOLD)
    d.line([(18, 12), (28, 12)], fill=GOLD)
    d.line([(20, 17), (21, 17)], fill=OUT)
    d.line([(14, 12), (15, 30)], fill=hexc("#a99e86"))
    s.e(0, 46, 9, 50, OAK)
    s.d.point([(2, 47)], fill=hexc("#de5050"))
    s.d.point([(5, 47)], fill=AZURE)


@item(42, 66)
def sheeted_statue(s):
    s.r(6, 54, 35, 65, STONE)
    s.p([(21, 2), (27, 6), (28, 16), (34, 24), (36, 56), (30, 53), (25, 58), (18, 54), (12, 58), (5, 55), (8, 26), (14, 16), (15, 6)], VEST)
    for pts in ([(19, 14), (15, 34), (17, 50)], [(25, 16), (29, 38), (27, 52)], [(21, 28), (22, 46)]):
        s.d.line(pts, fill=hexc("#a99e86"))
    s.d.line([(12, 25), (30, 25)], fill=WOOD, width=2)


@item(58, 60)
def leaning_frames(s):
    s.p([(22, 4), (54, 8), (52, 58), (18, 58)], GOLD).p([(26, 9), (49, 12), (48, 53), (23, 53)], LEAF)
    s.d.ellipse([34, 18, 42, 28], fill=hexc("#e8a787"))
    s.d.polygon([(28, 52), (32, 30), (43, 30), (46, 52)], fill=hexc("#3e0e1d"))
    s.p([(4, 24), (30, 28), (28, 59), (0, 59)], WOOD).p([(7, 28), (26, 31), (25, 55), (4, 55)], SKY)
    s.d.polygon([(5, 54), (12, 42), (18, 48), (24, 40), (25, 54)], fill=hexc("#39584a"))
    s.p([(34, 40), (57, 46), (54, 59), (32, 59)], GOLD).p([(37, 45), (53, 49), (51, 56), (36, 56)], PITCH)


@item(54, 74)
def cut_portrait(s):   # on the wall: the prince, his face cut out
    s.r(1, 1, 52, 69, GOLD).r(5, 5, 48, 65, CRIM)
    d = s.d
    d.polygon([(10, 64), (14, 40), (39, 40), (44, 64)], fill=ROYAL)
    d.line([(26, 40), (26, 64)], fill=GOLD)
    d.polygon([(14, 42), (26, 48), (39, 42), (36, 37), (17, 37)], fill=ERMINE)
    d.ellipse([18, 13, 35, 38], fill=SKIN)
    d.polygon([(17, 22), (18, 11), (35, 11), (36, 22), (31, 16), (22, 16)], fill=hexc("#432818"))
    d.polygon([(17, 18), (30, 14), (37, 20), (34, 34), (24, 38), (19, 30)], fill=OUT)
    d.polygon([(19, 20), (29, 17), (34, 21), (32, 32), (25, 35), (21, 29)], fill=hexc("#6a4428"))
    d.line([(34, 34), (40, 46)], fill=OUT)
    d.polygon([(24, 38), (28, 37), (27, 46)], fill=SKIN)
    s.r(18, 69, 35, 72, GOLD)


@item(44, 100)
def painters_ladder(s):
    s.l([(8, 99), (16, 2)], OAK, 2).l([(36, 99), (26, 2)], OAK, 2)
    for i in range(8):
        y = 12 + i * 11
        s.l([(16 - y * 8 / 97, y), (26 + y * 10 / 97, y)], OAK, 2)
    s.r(12, 24, 33, 26, WOOD).p([(20, 24), (28, 24), (27, 15), (21, 15)], IRON)
    s.d.line([(21, 16), (27, 16)], fill=hexc("#3b7a5a"))
    s.d.line([(21, 18), (20, 23)], fill=hexc("#3b7a5a"))
    s.d.line([(30, 26), (30, 34)], fill=hexc("#3b7a5a"))
    s.p([(10, 70), (20, 68), (22, 86), (14, 90)], VEST)


# ------------------------------------------------------------------ 4: the ballroom
@item(104, 80)
def grand_piano(s):
    s.p([(26, 42), (30, 10), (62, 2), (94, 12), (98, 40)], PITCH)
    s.d.line([(34, 38), (38, 14), (62, 7), (88, 16)], fill=hexc("#8a6a3a"))
    s.l([(70, 40), (64, 16)], OAK, 1)
    s.legs((16, 60, 90), 55, 79, PITCH, 4)
    s.p([(12, 42), (98, 42), (100, 54), (12, 56)], PITCH).r(4, 44, 24, 50, PITCH)
    s.d.rectangle([5, 44, 22, 46], fill=BONE)
    for x in range(6, 22, 3):
        s.d.point([(x, 44), (x, 45)], fill=OUT)
    s.p([(20, 42), (22, 28), (36, 28), (36, 42)], OAK)
    s.d.polygon([(23, 39), (24, 30), (33, 30), (33, 39)], fill=BONE)
    for y in (32, 35, 38):
        s.d.line([(25, y), (31, y)], fill=hexc("#6b7290"))
    s.candle(44, 42, 8)
    s.legs((3, 15), 67, 79, OAK, 2).r(2, 62, 18, 67, CRIM)


@item(124, 62)
def fallen_chandelier(s):
    s.e(10, 24, 112, 54, GOLD).e(18, 29, 104, 50, NAVY)
    s.l([(16, 40), (60, 18), (106, 40)], GOLD, 2).l([(60, 18), (60, 46)], GOLD, 2).l([(62, 0), (58, 8), (66, 13), (60, 20)], IRON, 1)
    for x, y in ((8, 38), (24, 48), (46, 54), (76, 54), (100, 47), (112, 36)):
        s.r(x, y - 2, x + 5, y + 1, GOLD).r(x + 1, y - 9, x + 3, y - 3, BONE)
    for x, y in ((24, 37), (46, 43), (100, 36)):
        s.d.point([(x + 2, y + 1), (x + 2, y)], fill=FLAME)
    rnd = random.Random(4)
    for _ in range(30):
        x, y = rnd.randint(2, 121), rnd.randint(54, 61)
        s.d.line([(x, y), (x + rnd.randint(-1, 2), y - rnd.randint(0, 3))], fill=rnd.choice([SKY, hexc("#fbf7ee"), hexc("#86b6ee")]))


@item(84, 58)
def orchestra_chairs(s):
    s.p([(46, 10), (49, 10), (49, 28), (46, 28)], GOLD).r(46, 26, 62, 30, CRIM).legs((46, 60), 31, 57, GOLD, 1)
    s.p([(4, 10), (7, 10), (7, 28), (4, 28)], GOLD).r(4, 26, 20, 30, CRIM).legs((4, 18), 31, 57, GOLD, 1)
    s.p([(22, 26), (26, 18), (34, 22), (34, 30), (38, 40), (34, 56), (22, 56), (18, 42), (24, 34)], COPPER).l([(27, 20), (22, 2)], PITCH, 2)
    s.d.line([(28, 22), (28, 50)], fill=BONE)
    s.d.point([(25, 40), (25, 42), (32, 40), (32, 42)], fill=OUT)
    s.l([(72, 56), (72, 26)], IRON, 1).p([(62, 14), (81, 12), (80, 26), (64, 27)], OAK).p([(65, 14), (73, 12), (72, 24), (66, 25)], BONE)
    s.l([(66, 57), (72, 50), (79, 57)], IRON, 1)


@item(46, 78)
def harp(s):
    s.p([(36, 74), (42, 70), (14, 6), (8, 10)], GOLD).l([(10, 8), (6, 30), (10, 72)], GOLD, 4).l([(10, 8), (22, 3), (28, 11), (38, 8)], GOLD, 4)
    for i, x in enumerate(range(13, 31, 3)):
        s.d.line([(x, 10), (x, 22 + i * 8)], fill=BONE)
    s.r(5, 71, 42, 77, OAK).e(2, 2, 12, 12, GOLD)


@item(56, 66)
def glass_tower(s):
    s.p([(4, 46), (52, 46), (54, 65), (46, 62), (36, 65), (24, 62), (14, 65), (2, 63)], VEST)
    for row, (n, y) in enumerate(((5, 38), (4, 29), (3, 20), (2, 11), (1, 2))):
        for i in range(n):
            x = 28 - n * 4 + i * 8
            if (row, i) in ((2, 2), (3, 1)):
                continue
            s.d.polygon([(x + 1, y), (x + 6, y), (x + 4, y + 4), (x + 3, y + 4)], fill=hexc("#c8e4f4"), outline=hexc("#527ca4"))
            s.d.line([(x + 3, y + 4), (x + 3, y + 7)], fill=hexc("#86b4d4"))
            s.d.line([(x + 2, y + 7), (x + 5, y + 7)], fill=hexc("#c8e4f4"))
            s.d.point((x + 3, y + 1), fill=hexc("#ffd87a"))


@item(62, 64)
def wax_dancers(s):
    s.l([(17, 22), (8, 16), (4, 8)], ROSE, 2).l([(48, 26), (56, 18), (58, 10)], PITCH, 2)
    s.p([(8, 63), (14, 34), (27, 30), (36, 63)], ROSE).p([(16, 35), (17, 18), (27, 18), (27, 34)], ROSE)
    s.e(17, 6, 26, 17, BONE).p([(16, 10), (18, 3), (26, 4), (27, 9)], OAK)
    s.p([(36, 63), (36, 22), (50, 22), (52, 46), (48, 63)], PITCH).e(38, 8, 47, 20, BONE).p([(37, 11), (39, 5), (47, 5), (48, 12)], PITCH)
    s.l([(26, 22), (34, 17), (40, 24)], ERMINE, 2)
    s.d.line([(18, 11), (25, 11)], fill=GOLD, width=2)
    s.d.line([(38, 13), (46, 13)], fill=BLOOD, width=2)
    s.d.point([(20, 12), (23, 12), (40, 14), (44, 14)], fill=OUT)
    s.d.line([(42, 25), (42, 40)], fill=GOLD)


# ------------------------------------------------------------------ 5: the solar and the prince's nursery
@item(54, 50)
def rocking_horse(s):
    s.l([(16, 45), (18, 28)], OAK, 3).l([(36, 45), (34, 28)], OAK, 3).l([(4, 41), (14, 47), (38, 47), (48, 41)], CRIM, 3)
    s.l([(13, 22), (6, 32)], OAK, 3).e(12, 18, 40, 32, VEST).p([(32, 26), (38, 6), (48, 8), (52, 16), (44, 18), (40, 30)], VEST)
    s.p([(38, 6), (34, 4), (29, 20), (34, 22)], OAK).p([(20, 18), (30, 18), (28, 25), (22, 25)], CRIM)
    s.d.point([(45, 11)], fill=OUT)
    s.d.line([(50, 14), (44, 18), (30, 19)], fill=BLOOD)


@item(86, 92)
def canopy_bed(s):
    s.r(8, 66, 76, 84, WOOD).e(10, 48, 34, 66, ERMINE).r(10, 58, 74, 74, AZURE).p([(30, 56), (74, 56), (76, 86), (60, 81), (44, 87), (30, 81)], AZURE)
    for x, y in ((40, 66), (56, 72), (66, 62), (46, 78)):
        s.d.point([(x, y), (x + 1, y), (x, y - 1), (x - 1, y), (x, y + 1)], fill=GOLD)
    s.e(20, 42, 24, 46, OAK).e(26, 42, 30, 46, OAK).e(20, 44, 30, 53, OAK)
    s.d.point([(23, 48), (27, 48)], fill=OUT)
    s.legs((4, 76), 10, 91, OAK, 4).p([(1, 12), (7, 2), (78, 2), (84, 12)], ROYAL).r(1, 10, 84, 15, GOLD)
    s.p([(5, 15), (18, 15), (12, 40), (14, 70), (6, 76)], ROYAL).p([(80, 15), (64, 15), (70, 34), (80, 52)], ROYAL)


@item(62, 58)
def toy_palace(s):
    s.r(5, 28, 57, 57, MARBLE).r(1, 16, 14, 57, MARBLE).r(47, 16, 60, 57, MARBLE).r(23, 10, 38, 57, MARBLE)
    for x0, x1, y in ((1, 14, 16), (47, 60, 16), (23, 38, 10)):
        s.p([(x0 - 1, y), ((x0 + x1) // 2, y - 10), (x1 + 1, y)], AZURE)
    s.r(27, 42, 34, 57, WOOD)
    for x, y in ((6, 22), (52, 22), (29, 18), (17, 36), (42, 36), (6, 38)):
        s.d.rectangle([x, y, x + 3, y + 5], fill=hexc("#ffd87a"), outline=OUT)
    s.d.polygon([(48, 40), (54, 36), (60, 42), (60, 52), (52, 50)], fill=OUT)
    s.l([(50, 46), (58, 40)], WOOD, 1)


@item(64, 24)
def toy_soldiers(s):
    for i, x in enumerate((2, 13, 24, 35)):
        s.legs((x + 1, x + 4), 17, 23, IRON, 0).r(x + 1, 8, x + 5, 17, AZURE if i != 2 else CRIM).e(x + 1, 2, x + 5, 8, SKIN).r(x + 1, 0, x + 5, 3, PITCH)
    s.p([(46, 17), (56, 15), (58, 20), (48, 23)], AZURE).e(57, 16, 62, 22, SKIN)


@item(50, 72)
def telescope(s):
    s.l([(24, 34), (10, 71)], OAK, 2).l([(24, 34), (38, 71)], OAK, 2).l([(24, 34), (24, 68)], OAK, 2)
    s.p([(4, 42), (8, 47), (34, 26), (30, 20)], COPPER).p([(29, 19), (35, 27), (48, 14), (42, 6)], GOLD).e(20, 30, 28, 38, GOLD)


@item(58, 58)
def cradle(s):
    s.l([(6, 50), (14, 56), (44, 56), (52, 50)], WOOD, 3).p([(38, 26), (42, 4), (54, 8), (54, 28)], VEST)
    s.p([(10, 22), (40, 22), (42, 30), (12, 30)], SKY).p([(4, 26), (54, 26), (46, 51), (12, 51)], OAK)
    s.e(20, 31, 36, 46, GOLD)
    eye(s.d, 28, 38, AZURE, True)
    s.d.line([(23, 34), (34, 44)], fill=OUT)
    s.d.line([(34, 34), (23, 44)], fill=OUT)


@item(48, 42)
def star_mobile(s):   # hangs
    s.l([(23, 0), (23, 8)], BONE).r(4, 8, 42, 9, GOLD)
    for x, y in ((8, 22), (18, 31), (30, 19), (39, 30)):
        s.d.line([(x, 10), (x, y)], fill=BONE)
        s.p([(x, y - 1), (x + 2, y + 2), (x + 5, y + 3), (x + 2, y + 5), (x, y + 9), (x - 2, y + 5), (x - 5, y + 3), (x - 2, y + 2)], GOLD if x != 18 else SKY)


# ------------------------------------------------------------------ 6: the royal court at table
@item(164, 54)
def banquet_table(s):
    for x in (8, 40, 76, 112, 146):
        s.r(x, 30, x + 5, 53, WOOD)
    s.p([(0, 24), (163, 24), (163, 40), (150, 36), (136, 42), (118, 36), (100, 42), (80, 37), (62, 42), (44, 36), (24, 42), (10, 36), (0, 40)], CRIM)
    s.r(0, 22, 163, 25, VEST)
    s.e(12, 10, 34, 22, COPPER).e(30, 8, 42, 18, COPPER).e(40, 13, 44, 17, hexc("#de5050")).r(8, 20, 46, 22, GOLD)
    s.d.point([(36, 11)], fill=OUT)
    s.e(57, 3, 63, 10, BLOOD).e(53, 8, 59, 15, BLOOD).e(60, 8, 67, 15, LEAF).p([(54, 22), (56, 14), (64, 14), (66, 22)], GOLD)
    skull(s, 74, 14)
    s.candle(90, 22, 10).candle(95, 22, 7).r(87, 20, 99, 22, GOLD)
    s.p([(105, 13), (112, 13), (110, 22), (107, 22)], GOLD).p([(117, 22), (126, 18), (130, 20), (128, 22)], GOLD)
    s.d.line([(116, 23), (110, 25)], fill=WINE)
    s.d.line([(116, 25), (115, 37)], fill=WINE)
    s.e(136, 12, 156, 22, OAK).r(133, 20, 159, 22, GOLD)
    for x in (139, 144, 149):
        s.d.line([(x, 14), (x + 3, 18)], fill=hexc("#5a3a22"))


@item(90, 100)
def great_hearth(s):
    s.r(8, 22, 80, 99, MARBLE).r(2, 16, 86, 26, MARBLE).r(1, 92, 88, 99, STONE).r(13, 30, 19, 92, STONE).r(70, 30, 76, 92, STONE).r(24, 44, 65, 92, PITCH)
    s.p([(36, 16), (36, 3), (40, 8), (44, 1), (48, 8), (52, 3), (52, 16)], GOLD).e(37, 26, 52, 40, GOLD)
    eye(s.d, 44, 33, AZURE, True)
    s.l([(28, 90), (60, 84)], WOOD, 4).l([(30, 84), (62, 90)], WOOD, 4)
    s.p([(30, 88), (32, 74), (37, 80), (43, 62), (48, 78), (54, 70), (58, 88)], hexc("#e0662a"))
    s.d.polygon([(36, 88), (39, 80), (44, 72), (48, 82), (52, 88)], fill=FLAME)
    s.d.polygon([(42, 88), (44, 80), (47, 88)], fill=HOT)


@item(64, 86)
def puppet_booth(s):
    s.r(4, 40, 57, 85, CRIM)
    for x in range(8, 57, 12):
        s.d.rectangle([x, 42, x + 4, 84], fill=VEST)
    s.r(2, 36, 59, 42, GOLD).r(8, 14, 53, 36, PITCH)
    s.p([(34, 30), (44, 27), (46, 32), (36, 36)], CRIM).e(43, 28, 50, 34, SKIN)
    s.r(18, 24, 24, 36, ROYAL).e(17, 17, 25, 25, SKIN)
    s.d.line([(18, 18), (24, 18)], fill=GOLD)
    s.d.point([(18, 17), (21, 16), (24, 17)], fill=GOLD)
    s.d.line([(21, 14), (21, 16)], fill=BONE)
    s.p([(8, 15), (16, 15), (12, 26), (8, 36)], CRIM).p([(53, 15), (45, 15), (49, 26), (53, 36)], CRIM)
    s.p([(2, 14), (30, 1), (60, 14)], ROYAL).r(2, 12, 59, 15, GOLD)


@item(58, 78)
def wine_fountain(s):
    s.r(24, 28, 32, 62, MARBLE).e(2, 54, 54, 77, MARBLE).e(6, 55, 50, 66, WINE)
    s.r(26, 12, 30, 30, MARBLE).e(12, 26, 44, 40, MARBLE).e(15, 27, 41, 34, WINE).e(20, 8, 36, 16, GOLD).p([(24, 8), (28, 1), (32, 8)], GOLD)
    for x in (13, 28, 43):
        s.d.line([(x, 33), (x, 60)], fill=BLOOD)
    s.d.line([(22, 14), (20, 29)], fill=BLOOD)
    s.d.line([(35, 14), (36, 29)], fill=BLOOD)


@item(42, 74)
def high_chair(s):
    s.p([(6, 4), (20, 0), (34, 4), (34, 50), (6, 50)], OAK).r(10, 10, 30, 46, CRIM)
    eye(s.d, 20, 22, AZURE, True)
    s.legs((4, 33), 54, 73, OAK, 3).r(3, 48, 37, 54, OAK).r(5, 45, 35, 49, CRIM).r(2, 34, 6, 50, OAK).r(34, 34, 38, 50, OAK)
    s.e(1, 30, 7, 36, GOLD).e(33, 30, 39, 36, GOLD)


@item(66, 60)
def stag_trophy(s):   # wall
    s.p([(20, 24), (44, 24), (44, 44), (32, 58), (20, 44)], OAK)
    s.l([(28, 26), (20, 16), (8, 12), (4, 2)], BONE, 2).l([(36, 26), (44, 16), (56, 12), (60, 2)], BONE, 2)
    s.l([(18, 15), (18, 5)], BONE, 2).l([(46, 15), (46, 5)], BONE, 2)
    s.e(20, 26, 27, 31, COPPER).e(37, 26, 44, 31, COPPER).p([(26, 26), (38, 26), (36, 46), (32, 51), (28, 46)], COPPER)
    s.d.point([(28, 34), (36, 34), (31, 49), (33, 49)], fill=OUT)


# ------------------------------------------------------------------ 7: the undercroft
@item(118, 86)
def tun_stack(s):
    for x, y, rr in ((21, 12, 18), (60, 14, 17), (2, 47, 18), (40, 47, 18), (78, 47, 18)):
        s.e(x, y, x + rr * 2, y + rr * 2, OAK).e(x + 3, y + 3, x + rr * 2 - 3, y + rr * 2 - 3, WOOD)
        for k in range(8, rr * 2 - 4, 6):
            s.d.line([(x + k, y + 8), (x + k, y + rr * 2 - 8)], fill=hexc("#432818"))
        s.r(x + rr - 2, y + rr, x + rr + 2, y + rr + 4, IRON)
    s.d.line([(58, 70), (58, 84)], fill=BLOOD)
    s.d.line([(52, 84), (66, 84)], fill=BLOOD)


@item(92, 50)
def open_tomb(s):
    s.p([(78, 10), (89, 12), (85, 49), (80, 49)], STONE)
    s.r(6, 26, 76, 49, STONE).r(2, 44, 80, 49, STONE)
    skull(s, 20, 16)
    s.l([(30, 24), (38, 14)], BONE, 2).r(4, 22, 78, 28, STONE)
    for x in (12, 34, 56):
        s.r(x, 32, x + 13, 42, MARBLE)
    eye(s.d, 41, 37, AZURE, True)
    s.p([(48, 22), (80, 4), (88, 8), (58, 28)], MARBLE)


@item(64, 70)
def alchemy_still(s):
    s.legs((6, 52), 49, 69, OAK, 3).r(4, 44, 58, 49, OAK)
    s.l([(20, 8), (34, 5), (42, 22)], COPPER, 2).p([(14, 20), (17, 8), (21, 8), (24, 20)], COPPER).e(8, 18, 28, 42, COPPER).r(14, 41, 24, 44, IRON)
    s.r(40, 20, 46, 26, SKY).e(34, 24, 52, 44, SKY)
    s.d.pieslice([36, 26, 50, 42], 0, 180, fill=hexc("#5fae5a"))
    s.d.point([(40, 31), (46, 36), (43, 38)], fill=hexc("#c8f4a0"))
    s.r(27, 54, 31, 60, LEAF).e(24, 58, 34, 69, LEAF)


@item(46, 62)
def chained_bones(s):   # on the wall
    s.r(4, 1, 8, 4, IRON).r(36, 1, 40, 4, IRON)
    for y in range(5, 16, 3):
        s.d.rectangle([5, y, 6, y + 1], fill=IRON)
        s.d.rectangle([38, y, 39, y + 1], fill=IRON)
    s.l([(6, 16), (12, 28), (20, 24)], BONE, 2).l([(38, 16), (32, 28), (24, 24)], BONE, 2).l([(22, 22), (22, 44)], BONE, 2)
    for y in (26, 30, 34):
        s.l([(15, y), (29, y)], BONE, 1)
    s.l([(17, 44), (27, 44)], BONE, 3).l([(18, 46), (14, 60)], BONE, 2).l([(26, 46), (29, 60)], BONE, 2)
    skull(s, 18, 12)


@item(72, 48)
def burst_cask(s):
    s.p([(8, 14), (40, 8), (48, 24), (44, 44), (10, 46), (2, 30)], OAK).p([(40, 8), (48, 12), (52, 28), (48, 42), (44, 44), (38, 26)], PITCH)
    s.l([(14, 13), (11, 45)], IRON, 2).l([(30, 10), (30, 44)], IRON, 2)
    s.d.ellipse([40, 42, 71, 47], fill=WINE)
    s.d.line([(48, 44), (60, 44)], fill=BLOOD)
    s.l([(50, 30), (64, 42)], OAK, 3).l([(54, 41), (69, 45)], OAK, 2)


@item(60, 64)
def coffin_stack(s):
    for y, x, col in ((46, 2, WOOD), (30, 5, OAK), (14, 1, WOOD)):
        s.p([(x, y + 4), (x + 10, y), (x + 50, y + 2), (x + 53, y + 8), (x + 50, y + 14), (x + 10, y + 15), (x, y + 12)], col)
        s.d.line([(x + 14, y + 7), (x + 28, y + 7)], fill=GOLD)
        s.d.line([(x + 20, y + 4), (x + 20, y + 10)], fill=GOLD)
    s.candle(36, 14, 7)


# ------------------------------------------------------------------ 8: the kingsguard's barracks
@item(72, 66)
def weapon_rack(s):
    s.legs((2, 64), 8, 65, WOOD, 3).r(2, 14, 67, 17, WOOD).r(2, 48, 67, 51, WOOD)
    s.l([(11, 4), (11, 62)], IRON, 1).l([(57, 4), (57, 62)], IRON, 1)
    s.p([(11, 1), (14, 7), (11, 13), (8, 7)], PLATE).p([(57, 3), (66, 1), (66, 15), (57, 11)], PLATE)
    s.r(22, 16, 25, 50, PLATE).r(18, 12, 29, 14, GOLD).r(22, 5, 25, 12, WOOD)
    s.e(33, 20, 51, 46, AZURE)
    eye(s.d, 42, 33, AZURE, True)


@item(50, 66)
def training_dummy(s):
    s.l([(10, 64), (24, 58), (38, 64)], WOOD, 3).r(21, 30, 26, 62, WOOD).l([(6, 26), (42, 22)], WOOD, 3)
    s.e(13, 18, 34, 48, VEST).e(16, 2, 31, 18, VEST)
    for x in (20, 26):
        s.d.line([(x, 8), (x + 2, 10)], fill=OUT)
        s.d.line([(x + 2, 8), (x, 10)], fill=OUT)
    s.d.line([(18, 28), (28, 26)], fill=BLOOD)
    s.d.line([(16, 36), (30, 40)], fill=hexc("#6a4428"))
    s.l([(26, 32), (45, 10)], PLATE, 2).l([(40, 8), (48, 15)], GOLD, 1)


@item(64, 70)
def bunk_beds(s):
    for y in (28, 58):
        s.r(2, y, 59, y + 4, WOOD).r(6, y - 6, 55, y, AZURE if y == 28 else VEST).e(6, y - 9, 18, y, ERMINE)
    s.p([(30, 22), (54, 22), (52, 42), (44, 38), (34, 44)], AZURE).r(18, 62, 40, 69, OAK)
    s.legs((2, 56), 4, 69, WOOD, 3)


@item(58, 46)
def dice_table(s):
    s.l([(16, 45), (28, 39), (40, 45)], WOOD, 3).r(25, 22, 30, 41, WOOD).e(6, 14, 50, 25, OAK)
    s.r(14, 16, 17, 19, BONE).r(20, 18, 23, 21, BONE)
    s.d.point([(15, 17), (21, 19), (22, 20)], fill=OUT)
    s.e(30, 13, 34, 16, GOLD).e(33, 15, 37, 18, GOLD).r(40, 8, 45, 17, PLATE)
    s.legs((2, 10), 35, 45, OAK, 1).e(1, 32, 13, 37, OAK).p([(44, 45), (48, 34), (56, 37), (55, 45)], OAK)


@item(46, 52)
def kneeling_armor(s):
    s.p([(12, 20), (4, 48), (14, 48), (17, 24)], AZURE).l([(14, 36), (10, 49), (22, 49)], PLATE, 4).l([(26, 36), (34, 43), (33, 49)], PLATE, 4)
    s.e(10, 18, 30, 39, PLATE).e(14, 5, 28, 20, PLATE).l([(37, 10), (37, 50)], PLATE, 2).l([(32, 18), (42, 18)], GOLD, 2).l([(28, 24), (37, 30)], PLATE, 4)
    s.d.line([(16, 13), (26, 13)], fill=OUT)
    eye(s.d, 20, 28, AZURE)


@item(98, 56)
def war_table(s):
    s.e(60, 46, 74, 55, PLATE).legs((6, 84), 31, 55, WOOD, 5).r(2, 24, 93, 31, OAK)
    s.p([(8, 24), (12, 18), (80, 18), (88, 24)], BONE)
    s.d.line([(20, 22), (34, 19), (48, 22), (62, 20)], fill=hexc("#527ca4"))
    s.d.polygon([(64, 23), (70, 20), (78, 23)], fill=hexc("#527a48"))
    for x, col in ((24, AZURE), (36, CRIM), (44, CRIM), (70, GOLD)):
        s.l([(x, 8), (x, 20)], OAK, 1).p([(x + 1, 7), (x + 9, 10), (x + 1, 13)], col)
    s.l([(54, 20), (58, 5)], PLATE, 1).p([(83, 14), (90, 14), (91, 24), (82, 24)], GOLD)


@item(90, 62)
def ballista(s):
    s.l([(60, 59), (54, 34)], WOOD, 4).e(12, 36, 36, 60, WOOD).e(20, 44, 28, 52, IRON).l([(8, 46), (74, 24)], OAK, 5)
    s.l([(56, 3), (66, 14), (66, 36), (76, 50)], WOOD, 4)
    s.d.line([(56, 4), (28, 38), (76, 50)], fill=BONE)
    s.l([(26, 38), (80, 18)], IRON, 2).p([(77, 14), (87, 15), (81, 23)], PLATE)


# ------------------------------------------------------------------ 9: the way to the throne
@item(142, 94)
def broken_coach(s):
    s.l([(96, 78), (138, 62)], WOOD, 3)
    s.p([(30, 62), (34, 28), (46, 14), (94, 22), (104, 40), (100, 80), (40, 74)], ERMINE)
    s.p([(34, 28), (46, 12), (94, 20), (106, 40), (98, 38), (90, 28), (48, 22), (40, 32)], GOLD)
    s.p([(50, 32), (66, 34), (66, 54), (50, 52)], PITCH).p([(74, 36), (92, 40), (92, 58), (74, 55)], PITCH).p([(50, 32), (59, 33), (55, 45), (50, 52)], CRIM)
    s.p([(30, 64), (100, 74), (102, 84), (34, 78)], GOLD).p([(62, 14), (63, 3), (69, 8), (73, 1), (78, 9), (84, 4), (84, 18)], GOLD)
    s.e(6, 48, 50, 92, GOLD).e(11, 53, 45, 87, NAVY)
    for a in range(6):
        s.l([(28, 70), (28 + 15 * math.cos(a * 1.047), 70 + 15 * math.sin(a * 1.047))], GOLD, 1)
    s.e(94, 76, 134, 93, GOLD).e(100, 79, 128, 90, NAVY).l([(101, 84), (127, 85)], GOLD, 1).l([(115, 79), (113, 90)], GOLD, 1)


@item(44, 74)
def crown_case(s):
    s.r(12, 48, 31, 73, MARBLE).r(8, 66, 35, 73, MARBLE).r(8, 44, 35, 50, GOLD).e(12, 35, 31, 45, CRIM)
    s.d.ellipse([15, 36, 28, 40], outline=hexc("#3e0e1d"))
    g = Image.new("RGBA", s.c.img.size)
    Pen(g, s.k).polygon([(9, 10), (22, 10), (26, 16), (28, 22), (34, 26), (34, 44), (9, 44)], fill=(190, 225, 250, 60))
    s.c.img.alpha_composite(g)
    s.d.line([(34, 44), (34, 26), (28, 22), (26, 16), (22, 10), (9, 10), (9, 44)], fill=hexc("#86b4d4"))
    s.d.line([(13, 14), (13, 32)], fill=hexc("#c8e4f4"))
    s.d.line([(2, 73), (6, 71)], fill=hexc("#c8e4f4"))
    s.d.line([(37, 72), (41, 69)], fill=hexc("#c8e4f4"))


@item(84, 66)
def stone_hand(s):
    for x, y, w in ((22, 8, 8), (33, 1, 8), (44, 4, 8), (54, 13, 7)):
        s.p([(x, 40), (x + 1, y + 3), (x + w // 2, y), (x + w - 1, y + 3), (x + w, 40)], MARBLE)
    s.p([(22, 65), (18, 42), (24, 32), (58, 32), (64, 46), (58, 65)], MARBLE).p([(22, 54), (5, 40), (3, 31), (9, 31), (26, 45)], MARBLE)
    s.e(30, 38, 50, 52, GOLD)
    eye(s.d, 40, 45, AZURE, True)
    s.d.line([(56, 34), (52, 44), (56, 52), (52, 64)], fill=OUT)
    s.r(67, 58, 74, 65, MARBLE).r(76, 61, 81, 65, STONE).r(8, 60, 15, 65, STONE)


@item(66, 42)
def offerings(s):
    s.l([(30, 24), (28, 9)], LEAF, 1).l([(32, 24), (36, 8)], LEAF, 1).e(24, 4, 31, 11, ROSE).e(33, 2, 40, 9, CRIM)
    s.p([(40, 41), (42, 32), (60, 32), (62, 41)], OAK).p([(42, 32), (44, 22), (58, 22), (60, 32)], GOLD)
    for x, y in ((8, 23), (13, 21), (16, 24)):
        s.e(x, y, x + 5, y + 5, GOLD)
    s.e(2, 25, 24, 41, GOLD).p([(26, 41), (28, 24), (35, 24), (38, 41)], AZURE)
    s.candle(24, 41, 5).candle(39, 41, 9)


@item(56, 94)
def faceless_king(s):
    s.r(8, 78, 46, 93, MARBLE).r(4, 87, 50, 93, MARBLE).r(16, 81, 38, 86, GOLD)
    s.l([(50, 22), (50, 78)], GOLD, 1).p([(12, 78), (16, 36), (22, 28), (34, 28), (40, 38), (44, 78)], MARBLE).p([(20, 78), (24, 42), (34, 42), (34, 78)], STONE)
    s.p([(20, 14), (19, 3), (24, 9), (27, 1), (31, 9), (36, 3), (35, 14)], GOLD).e(20, 10, 35, 30, MARBLE)
    s.d.polygon([(22, 15), (33, 15), (34, 23), (28, 27), (22, 23)], fill=hexc("#565162"))
    for x, y in ((24, 17), (29, 19), (26, 22), (31, 16)):
        s.d.line([(x, y), (x + 2, y + 1)], fill=OUT)
    s.l([(38, 38), (49, 48)], MARBLE, 4)


@item(62, 62)
def torn_tapestry(s):   # wall
    s.p([(3, 3), (56, 3), (56, 40), (50, 52), (44, 34), (38, 59), (32, 42), (26, 50), (16, 30), (10, 46), (3, 36)], ROYAL).r(1, 1, 58, 4, GOLD)
    s.e(20, 10, 40, 26, GOLD)
    eye(s.d, 30, 18, AZURE, True)
    s.d.line([(5, 7), (54, 7)], fill=GOLD)


# ------------------------------------------------------------------ 10: before the last stair
@item(66, 48)
def headsmans_block(s):
    s.r(14, 26, 46, 47, WOOD).e(14, 18, 46, 31, OAK)
    s.d.ellipse([22, 21, 33, 26], fill=BLOOD)
    s.d.line([(20, 28), (20, 42)], fill=BLOOD)
    s.d.line([(36, 29), (36, 38)], fill=BLOOD)
    s.l([(38, 26), (58, 2)], OAK, 2).p([(28, 12), (42, 16), (44, 27), (32, 26)], PLATE)
    s.p([(48, 47), (50, 36), (64, 36), (62, 47)], OAK)


@item(94, 72)
def heirs_chairs(s):
    # three little thrones for three sons: one split, one draped in black, one never sat upon
    for x, col, h in ((2, CRIM, 24), (34, PITCH, 8), (66, ROYAL, 18)):
        s.legs((x, x + 21), 57, 71, GOLD, 3).p([(x, h + 6), (x + 12, h), (x + 24, h + 6), (x + 24, 52), (x, 52)], GOLD).r(x + 4, h + 9, x + 20, 46, col).r(x - 1, 50, x + 25, 57, GOLD)
    s.d.line([(14, 24), (11, 36), (15, 48), (12, 71)], fill=OUT, width=2)
    s.p([(33, 8), (46, 4), (60, 10), (62, 54), (56, 48), (48, 62), (40, 50), (32, 58)], PITCH)


@item(92, 48)
def petitions(s):
    rnd = random.Random(10)
    sheets = []
    for _ in range(46):
        x = rnd.randint(4, 74)
        h = max(1, int(34 * (1 - abs(x - 40) / 44)))
        sheets.append((45 - rnd.randint(0, h), x))
    for y, x in sorted(sheets):
        w = rnd.randint(6, 13)
        if rnd.random() < 0.5:
            s.r(x, y - 2, x + w, y + 1, BONE)
            s.d.point([(x + w // 2, y - 1), (x + w // 2, y)], fill=BLOOD)
        else:
            s.p([(x, y - 2), (x + w, y - 4), (x + w + 2, y), (x + 2, y + 1)], VEST)
            s.d.line([(x + 3, y - 1), (x + w - 2, y - 2)], fill=hexc("#6b7290"))


@item(104, 74)
def lion_bones(s):
    s.l([(94, 4), (94, 72)], IRON, 4).e(90, 1, 99, 9, GOLD)
    s.l([(66, 50), (72, 64), (64, 72)], BONE, 2).l([(34, 58), (24, 69), (34, 72)], BONE, 2).l([(82, 60), (87, 72)], BONE, 1)
    s.l([(18, 56), (36, 44), (62, 44), (82, 60)], BONE, 3)
    for x in range(34, 64, 6):
        s.l([(x, 45), (x - 3, 56), (x + 1, 66)], BONE, 1)
    s.p([(18, 42), (28, 46), (29, 62), (22, 67), (14, 56)], OAK).e(4, 46, 24, 64, BONE).p([(4, 58), (1, 66), (12, 70), (20, 62)], BONE)
    s.d.ellipse([9, 51, 13, 56], fill=OUT)
    s.d.line([(5, 64), (6, 68)], fill=hexc("#fff6e0"))
    for i in range(12):
        s.d.rectangle([32 + i * 5, 69 + (i % 2), 35 + i * 5, 70 + (i % 2)], fill=IRON, outline=OUT)


@item(62, 94)
def black_standard(s):
    s.l([(8, 1), (8, 90)], OAK, 3).r(4, 4, 56, 6, GOLD)
    s.p([(10, 7), (54, 7), (54, 64), (48, 56), (42, 72), (34, 60), (26, 76), (18, 62), (10, 70)], PITCH)
    s.p([(22, 32), (22, 20), (27, 26), (32, 18), (37, 26), (42, 20), (42, 32)], GOLD)
    s.d.line([(19, 40), (45, 16)], fill=hexc("#de5050"), width=2)
    s.r(2, 88, 15, 93, STONE)


# ------------------------------------------------------------------ small things, three kinds to a room
@item(28, 46)
def potted_palm(s):
    s.l([(14, 34), (14, 18)], OAK, 2)
    for pts in ([(14, 18), (4, 14), (1, 24)], [(14, 18), (24, 14), (27, 24)], [(14, 18), (8, 6), (3, 6)], [(14, 18), (20, 5), (25, 7)], [(14, 18), (14, 3)]):
        s.l(pts, LEAF, 3)
    s.p([(6, 32), (22, 32), (19, 45), (9, 45)], COPPER)


@item(26, 24)
def hat_boxes(s):
    s.r(3, 12, 22, 23, ROSE).r(1, 10, 24, 14, VEST).r(7, 2, 19, 10, AZURE).r(5, 1, 21, 4, GOLD)


@item(20, 36)
def umbrella_stand(s):
    s.l([(8, 22), (5, 4)], WOOD, 2).l([(12, 22), (16, 2)], CRIM, 3).r(5, 20, 15, 35, GOLD)


@item(32, 22)
def onion_crate(s):
    for x in (4, 12, 20):
        s.e(x, 2, x + 8, 11, COPPER)
    s.r(1, 9, 30, 21, OAK)
    s.d.line([(2, 15), (29, 15)], fill=WOOD)


@item(34, 22)
def pumpkins(s):
    s.e(1, 6, 19, 21, hexc("#b8683a")).e(16, 10, 32, 21, hexc("#b8683a")).l([(10, 7), (12, 2)], LEAF, 2)
    s.d.line([(10, 8), (10, 20)], fill=hexc("#74371f"))


@item(26, 46)
def broom_bucket(s):
    s.l([(18, 2), (10, 34)], WOOD, 2).p([(8, 32), (14, 33), (14, 45), (3, 45)], GOLD).p([(12, 34), (25, 34), (23, 45), (14, 45)], IRON)


@item(26, 36)
def cracked_bust(s):
    s.r(6, 26, 20, 35, MARBLE).p([(4, 26), (8, 18), (18, 18), (22, 26)], MARBLE).e(8, 4, 18, 18, MARBLE)
    s.d.polygon([(13, 3), (19, 3), (19, 11), (14, 9)], fill=(0, 0, 0, 0))
    s.d.line([(13, 3), (14, 9), (18, 11)], fill=OUT)


@item(34, 18)
def rolled_canvases(s):
    s.r(2, 11, 30, 16, VEST).r(6, 6, 33, 11, BONE).r(4, 1, 26, 6, VEST)
    s.d.point([(30, 13), (33, 8), (26, 3)], fill=CRIM)


@item(26, 26)
def paint_stool(s):
    s.legs((3, 20), 14, 25, OAK, 1).r(1, 11, 24, 14, OAK).r(4, 5, 9, 11, AZURE).r(12, 6, 16, 11, CRIM)
    s.l([(19, 11), (22, 1)], WOOD, 1)


@item(36, 18)
def masks(s):
    for x, y, c in ((1, 8, GOLD), (12, 4, VEST), (22, 8, ROSE)):
        s.e(x, y, x + 12, y + 9, c)
        s.d.point([(x + 3, y + 4), (x + 4, y + 4), (x + 8, y + 4), (x + 9, y + 4)], fill=OUT)


@item(40, 26)
def toppled_chair(s):
    s.r(3, 18, 26, 22, GOLD).r(22, 4, 26, 24, CRIM).l([(26, 8), (38, 6)], GOLD, 2).l([(26, 22), (38, 24)], GOLD, 2)


@item(34, 26)
def bottles(s):
    s.r(4, 10, 10, 25, LEAF).r(6, 3, 8, 10, LEAF).r(13, 13, 19, 25, LEAF).r(15, 6, 17, 13, LEAF).r(20, 19, 29, 25, LEAF).r(28, 21, 33, 23, LEAF)


@item(34, 26)
def toy_blocks(s):
    s.r(2, 15, 12, 25, AZURE).r(13, 15, 23, 25, GOLD).r(7, 4, 17, 14, CRIM).r(25, 18, 32, 25, LEAF)
    s.d.line([(10, 7), (14, 11)], fill=BONE)


@item(30, 28)
def book_pile(s):
    for y, x, c in ((23, 1, CRIM), (18, 4, AZURE), (13, 2, LEAF), (8, 6, GOLD)):
        s.r(x, y, x + 21, y + 4, c)
    s.p([(8, 8), (14, 3), (22, 3), (26, 8)], BONE)


@item(28, 44)
def globe(s):
    s.r(12, 28, 15, 40, OAK).r(6, 39, 21, 43, OAK).e(3, 5, 25, 27, SKY)
    s.d.polygon([(8, 10), (15, 9), (17, 16), (11, 20)], fill=LEAF)
    s.d.polygon([(18, 18), (22, 16), (21, 22)], fill=LEAF)
    s.d.arc([1, 3, 27, 29], 250, 110, fill=GOLD)


@item(32, 24)
def bread_basket(s):
    s.e(4, 4, 16, 14, OAK).e(13, 3, 27, 14, COPPER).p([(1, 12), (30, 12), (26, 23), (5, 23)], OAK)


@item(50, 26)
def tipped_bench(s):
    s.r(4, 10, 46, 14, OAK).l([(10, 14), (4, 25)], WOOD, 3).l([(38, 10), (46, 2)], WOOD, 3).l([(40, 14), (44, 25)], WOOD, 3)


@item(26, 30)
def ale_keg(s):
    s.r(4, 4, 21, 29, OAK).r(3, 9, 22, 11, IRON).r(3, 22, 22, 24, IRON).e(5, 1, 20, 7, WOOD)


@item(32, 28)
def cellar_crates(s):
    s.r(1, 12, 18, 27, WOOD).r(14, 16, 30, 27, OAK)
    s.d.line([(2, 13), (17, 26)], fill=OAK)
    s.candle(8, 12, 5)


@item(36, 24)
def bone_heap(s):
    s.l([(3, 20), (20, 14)], BONE, 2).l([(14, 22), (32, 16)], BONE, 2)
    skull(s, 4, 10)
    skull(s, 18, 13)
    skull(s, 12, 3)


@item(30, 30)
def urns(s):
    s.e(2, 8, 16, 28, COPPER).r(6, 3, 12, 8, COPPER).e(15, 15, 28, 29, STONE).r(19, 11, 24, 16, STONE)


@item(34, 24)
def boots_helm(s):
    s.r(2, 8, 7, 20, PITCH).r(2, 18, 11, 23, PITCH).r(11, 8, 16, 20, PITCH).r(11, 18, 20, 23, PITCH).e(19, 10, 32, 23, PLATE)
    s.d.line([(21, 17), (30, 17)], fill=OUT)


@item(26, 42)
def arrow_barrel(s):
    for x in (6, 11, 16, 20):
        s.l([(x, 20), (x + 1, 3)], OAK, 1).r(x, 1, x + 2, 5, VEST if x % 2 else AZURE)
    s.r(4, 18, 21, 41, WOOD).r(3, 24, 22, 26, IRON)


@item(38, 34)
def grindstone(s):
    s.l([(4, 33), (14, 16)], WOOD, 3).l([(34, 33), (24, 16)], WOOD, 3).e(8, 3, 30, 25, STONE).e(16, 11, 22, 17, IRON)


@item(40, 24)
def marble_chunks(s):
    s.p([(2, 23), (5, 9), (18, 5), (23, 23)], MARBLE).p([(24, 23), (27, 15), (37, 17), (39, 23)], MARBLE)
    s.d.line([(9, 10), (12, 20)], fill=hexc("#9c9484"))


@item(34, 26)
def wreath(s):
    s.e(4, 2, 28, 25, LEAF).e(10, 8, 22, 19, NAVY)
    for x, y in ((5, 8), (14, 1), (24, 9), (20, 20), (8, 19)):
        s.e(x, y, x + 4, y + 4, ROSE)


@item(32, 22)
def prayer_candles(s):
    for x, h in ((3, 8), (9, 13), (15, 6), (21, 10), (27, 5)):
        s.candle(x, 21, h)


@item(44, 22)
def flag_heap(s):
    s.l([(4, 18), (42, 4)], WOOD, 2).p([(2, 21), (8, 10), (20, 8), (34, 14), (38, 21)], ROYAL).p([(14, 21), (20, 13), (32, 16), (34, 21)], CRIM)


@item(30, 20)
def broken_crowns(s):
    s.p([(1, 19), (2, 8), (6, 13), (9, 6), (12, 13), (15, 9), (16, 19)], GOLD).p([(16, 19), (19, 10), (23, 15), (28, 11), (28, 19)], GOLD)
    s.d.point([(8, 16), (22, 17)], fill=hexc("#de5050"))


@item(34, 34)
def black_candles(s):
    for x, h in ((4, 14), (11, 22), (18, 10), (25, 17)):
        s.r(x, 33 - h, x + 3, 33, PITCH)
        s.d.point([(x + 1, 31 - h), (x + 2, 31 - h), (x + 1, 30 - h)], fill=hexc("#ff7a4a"))


def on_stand(img, kind):
    """A wall piece set on the floor, for a room with no wall to hang it on: a post for a trophy, an easel for a picture."""
    w, h = img.size
    post = 26 if kind == "post" else 14
    s = P(max(w, 24), h + post, 1.0)
    cx = s.c.w // 2
    if kind == "post":
        s.r(cx - 7, h + post - 4, cx + 7, h + post - 1, WOOD).r(cx - 2, h - 4, cx + 2, h + post - 4, OAK).r(cx - 5, h + post - 7, cx + 5, h + post - 4, OAK)
    else:
        s.l([(cx - 4, h - 20), (cx - w // 2 + 2, h + post - 1)], OAK, 2).l([(cx + 4, h - 20), (cx + w // 2 - 2, h + post - 1)], OAK, 2)
        s.l([(cx, h - 24), (cx + 2, h + post - 1)], WOOD, 2).r(cx - w // 2 + 1, h - 2, cx + w // 2 - 1, h, OAK)
    s.c.img.alpha_composite(img, ((s.c.w - w) // 2, 0))
    return s.c.img


STANDS = {"stag_trophy": "post", "cut_portrait": "easel", "torn_tapestry": "post", "chained_bones": "post", "pot_rack": "post"}


def main():
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        if name in STANDS:
            stood = trim(on_stand(img, STANDS[name]))
            save(stood, f"Backgrounds/Scenes/Etheraion/{name}_stand.png")
            out.append((name + "_stand", "", stood))
        save(img, f"Backgrounds/Scenes/Etheraion/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 7, bg="#1c2244").save(os.path.join(ROOT, "Art", "Previews", "halls_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
