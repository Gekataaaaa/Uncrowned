"""
Weeping Hollows (1-2), what lies in its ten locations: wells, weirs, drowned roads, the Mother's lair. Every big
object stands in ONE location and nowhere else; the small things belong to one location (ZoneScenery.cs).
Same kit as Etheraion and the Pit (halls_scenes.py, pit_scenes.py).

Writes Assets/Resources/Art/Backgrounds/Scenes/Hollows/<name>.png and Art/Previews/hollows_scenes.png.
Run:  python Tools/ArtGen/hollows_scenes.py
"""
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT, IRON, WOOD, BONE, RUST, CLOTH, ASH, TEAL, GOLD, CRIM
from halls_scenes import P, STONE, PITCH, OAK, LEAF, FLAME, skull, on_stand
from pit_scenes import ROCK, DIRT, RAG, MOSS, PALE, rope

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SLATE = ramp("#8a9ab0", "#5a6a82", "#3a4658")
WET = ramp("#7aa0a8", "#4e7078", "#304850")
WATER = hexc("#3a7088")
FOAM = hexc("#9fe0e8")
REED = ramp("#a8b46a", "#6e7a44", "#44502a")
SILK = ramp("#f4f0f4", "#c8c0cc", "#8e8698")

ITEMS = {}
SCALE = 0.58
SIZES = dict(weeping_statue=0.68, waterwheel=0.62, wellhead=0.6, drowned_wardrobe=0.6, sunken_cart=0.6, fallen_tree=0.62,
             vanity_mirror=0.6, silk_cocoon=0.6, ferry_punt=0.6)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def tears(s, x, y0, y1):
    s.d.line([(x * s.k, y0 * s.k), (x * s.k, y1 * s.k)], fill=FOAM)


# ------------------------------------------------------------------ 1: the shallow hollows
@item(50, 96)
def weeping_statue(s):
    """A mourner in stone, hood over her face, hands to her eyes; the damp runs down her cheeks for ever."""
    s.r(8, 84, 42, 95, SLATE).r(12, 80, 38, 84, WET)
    s.p([(10, 80), (12, 44), (14, 32), (36, 32), (38, 44), (40, 80)], SLATE)
    s.e(16, 8, 34, 32, WET).p([(14, 30), (16, 16), (25, 6), (34, 16), (36, 30)], WET)
    s.e(18, 14, 32, 30, SLATE)
    s.p([(16, 30), (24, 24), (34, 30), (32, 40), (18, 40)], WET)
    tears(s, 22, 30, 78)
    tears(s, 29, 30, 70)
    s.d.line([(16 * s.k, 50 * s.k), (34 * s.k, 50 * s.k)], fill=hexc("#3a4658"))


@item(70, 36)
def washing_stones(s):
    s.p([(0, 35), (4, 26), (24, 22), (30, 35)], WET).p([(26, 35), (30, 24), (52, 22), (58, 35)], ROCK)
    s.p([(6, 26), (22, 22), (26, 30), (8, 32)], RAG).p([(34, 24), (50, 22), (52, 30), (36, 30)], CLOTH)
    s.e(54, 14, 70, 32, WOOD).e(57, 17, 67, 24, WATER)


@item(24, 22)
def lost_doll(s):
    s.e(6, 0, 16, 9, PALE).p([(4, 8), (18, 8), (22, 21), (0, 21)], CRIM)
    s.d.point([(round(9 * s.k), round(4 * s.k)), (round(13 * s.k), round(4 * s.k))], fill=OUT)
    s.l([(4, 2), (0, 12)], hexc("#6a3a1c"), 1)


@item(42, 60)
def prayer_ribbons(s):
    s.r(2, 2, 40, 6, WOOD)
    for i, c in enumerate((CRIM, TEAL, RAG, GOLD, CLOTH)):
        x = 6 + i * 7
        s.p([(x, 6), (x + 4, 6), (x + 5, 30 + (i * 13) % 26), (x + 2, 34 + (i * 13) % 26), (x - 1, 30 + (i * 13) % 26)], c)


@item(26, 30)
def cracked_jug(s):
    s.e(2, 8, 24, 29, DIRT).r(8, 2, 18, 9, DIRT).e(18, 4, 26, 14, DIRT)
    s.d.line([(10 * s.k, 12 * s.k), (14 * s.k, 20 * s.k), (11 * s.k, 27 * s.k)], fill=OUT)
    tears(s, 12, 28, 30)


# ------------------------------------------------------------------ 2: trenches roofed with planks
@item(56, 66)
def sluice_gate(s):
    s.r(2, 4, 10, 65, WOOD).r(46, 4, 54, 65, WOOD).r(0, 0, 56, 6, OAK)
    s.r(10, 24, 46, 58, OAK)
    for y in (30, 38, 46):
        s.d.line([(10 * s.k, y * s.k), (46 * s.k, y * s.k)], fill=hexc("#432818"))
    s.l([(28, 6), (28, 24)], IRON, 2).e(22, 0, 34, 10, IRON)
    s.r(10, 58, 46, 65, WATER)


@item(30, 80)
def bucket_chain(s):
    s.e(9, 0, 21, 12, IRON)
    for y in range(10, 60, 6):
        s.e(12 + (y // 6) % 2, y, 18 + (y // 6) % 2, y + 7, RUST)
    s.p([(4, 62), (26, 62), (23, 79), (7, 79)], WOOD).r(4, 66, 26, 68, IRON)
    tears(s, 15, 79, 80)


@item(66, 28)
def plank_stack(s):
    for i, y in enumerate((20, 14, 8, 2)):
        s.r(2 + i * 3, y, 60 + i * 2, y + 5, (WOOD, OAK)[i % 2])
    s.l([(0, 27), (66, 27)], WET, 1)


@item(46, 30)
def eel_trap(s):
    s.p([(2, 15), (14, 2), (40, 4), (46, 15), (40, 26), (14, 28)], REED)
    for x in range(10, 42, 6):
        s.d.line([(x * s.k, 4 * s.k), (x * s.k, 27 * s.k)], fill=hexc("#44502a"))
    s.e(0, 8, 10, 22, PITCH)


@item(30, 44)
def waders(s):
    s.p([(4, 0), (12, 0), (12, 34), (18, 38), (18, 43), (2, 43)], DIRT).p([(16, 4), (26, 4), (24, 34), (30, 38), (30, 43), (16, 43)], DIRT)
    s.r(2, 0, 28, 4, CLOTH)


# ------------------------------------------------------------------ 3: the mourners' hill
@item(70, 34)
def mourners_bench(s):
    s.r(2, 14, 68, 19, WOOD).l([(8, 33), (10, 19)], WOOD, 3).l([(62, 33), (60, 19)], WOOD, 3)
    s.p([(14, 14), (18, 4), (26, 2), (30, 14)], CLOTH).p([(40, 14), (44, 6), (52, 6), (56, 14)], RAG)


@item(54, 34)
def candle_shelf(s):
    s.r(0, 26, 54, 31, WOOD).l([(6, 31), (12, 34)], WOOD, 2).l([(48, 31), (42, 34)], WOOD, 2)
    for x, h in ((6, 8), (12, 14), (19, 6), (26, 18), (34, 10), (41, 12), (48, 7)):
        s.candle(x, 26, h)


@item(86, 44)
def funeral_bier(s):
    s.r(6, 24, 80, 30, WOOD).l([(12, 43), (14, 30)], WOOD, 3).l([(74, 43), (72, 30)], WOOD, 3)
    s.p([(10, 24), (16, 12), (30, 8), (70, 10), (78, 24)], SILK)
    s.e(14, 8, 26, 18, SILK)
    for x in (30, 44, 58):
        s.d.line([(x * s.k, 11 * s.k), ((x + 4) * s.k, 23 * s.k)], fill=hexc("#8e8698"))
    s.e(40, 4, 52, 12, REED)


@item(30, 24)
def reed_wreath(s):
    s.e(2, 2, 28, 23, REED).e(8, 7, 22, 18, (0, 0, 0, 0))
    for x, y in ((4, 8), (14, 1), (23, 9)):
        s.e(x, y, x + 4, y + 4, PALE)


# ------------------------------------------------------------------ 4: the well
@item(76, 96)
def wellhead(s):
    s.e(4, 70, 72, 95, SLATE).r(4, 66, 72, 82, SLATE).e(4, 60, 72, 74, WET).e(12, 63, 64, 71, PITCH)
    s.l([(10, 66), (12, 6)], WOOD, 4).l([(66, 66), (64, 6)], WOOD, 4).p([(4, 10), (38, 0), (72, 10), (66, 14), (10, 14)], OAK)
    s.r(14, 22, 62, 28, WOOD).l([(62, 25), (72, 25), (72, 36)], IRON, 2)
    rope(s, [(38, 28), (38, 54)])
    s.p([(32, 52), (44, 52), (42, 62), (34, 62)], WOOD)


@item(26, 50)
def rope_bucket(s):
    rope(s, [(13, 0), (13, 30)])
    s.l([(5, 32), (13, 26), (21, 32)], IRON, 1)
    s.p([(3, 32), (23, 32), (20, 49), (6, 49)], WOOD).r(3, 36, 23, 38, IRON)
    tears(s, 13, 49, 50)


@item(40, 14)
def wishing_coins(s):
    s.p([(0, 13), (6, 6), (30, 4), (40, 13)], WET)
    for x, y in ((8, 5), (14, 3), (20, 6), (26, 4), (31, 7), (12, 8)):
        s.e(x, y, x + 5, y + 3, GOLD)


@item(44, 40)
def cracked_bell(s):
    s.p([(10, 34), (12, 14), (22, 4), (32, 14), (34, 34), (40, 39), (4, 39)], RUST)
    s.e(18, 0, 26, 6, RUST)
    s.d.line([(26 * s.k, 10 * s.k), (22 * s.k, 22 * s.k), (28 * s.k, 34 * s.k)], fill=OUT)
    s.e(18, 34, 26, 40, IRON)


@item(52, 34)
def moss_stone(s):
    s.p([(0, 33), (6, 14), (24, 4), (42, 8), (52, 33)], SLATE).p([(6, 16), (24, 6), (40, 10), (36, 18), (14, 22)], MOSS)
    tears(s, 30, 18, 32)


# ------------------------------------------------------------------ 5: three floors of wet planks, the fishers' camp
@item(70, 70)
def net_rack(s):
    s.l([(6, 69), (8, 4)], WOOD, 3).l([(64, 69), (62, 4)], WOOD, 3).l([(4, 6), (66, 6)], WOOD, 2)
    for x in range(10, 62, 5):
        s.l([(x, 7), (x + 2, 48 + (x * 7) % 10)], RAG, 1)
    for y in range(14, 54, 6):
        s.d.line([(9 * s.k, y * s.k), (61 * s.k, (y + 2) * s.k)], fill=hexc("#7a6c54"))
    for x in (18, 40):
        s.e(x, 50, x + 6, 56, GOLD)


@item(90, 34)
def upturned_boat(s):
    s.p([(0, 33), (8, 14), (30, 4), (60, 4), (82, 14), (90, 33)], WOOD)
    for x in (20, 36, 52, 68):
        s.d.line([(x * s.k, 6 * s.k), ((x - 4) * s.k, 32 * s.k)], fill=hexc("#432818"))
    s.r(4, 30, 86, 33, OAK)
    s.d.polygon([(40 * s.k, 14 * s.k), (48 * s.k, 12 * s.k), (46 * s.k, 22 * s.k)], fill=PITCH)


@item(32, 22)
def net_heap(s):
    s.p([(0, 21), (4, 10), (14, 4), (26, 6), (32, 21)], RAG)
    for x in range(4, 30, 4):
        s.d.line([(x * s.k, 8 * s.k), ((x + 3) * s.k, 20 * s.k)], fill=hexc("#4e4434"))
    s.e(20, 2, 26, 8, GOLD)


@item(24, 90)
def lantern_pole(s):
    s.r(10, 8, 13, 89, WOOD).r(6, 84, 18, 89, WET).l([(12, 8), (20, 8)], WOOD, 2)
    s.r(15, 9, 23, 22, TEAL).p([(14, 9), (19, 5), (24, 9)], IRON)
    s.d.rectangle([17 * s.k, 12 * s.k, 21 * s.k, 19 * s.k], fill=hexc("#c8f4ff"))


# ------------------------------------------------------------------ 6: the bank and the drop
@item(110, 46)
def fallen_tree(s):
    """A dead tree come down from the bank, roots and all."""
    s.l([(20, 30), (100, 38)], WOOD, 8).l([(70, 36), (86, 20), (96, 14)], WOOD, 3).l([(54, 34), (60, 22)], WOOD, 2)
    for a in range(-3, 4):
        s.l([(16, 30), (16 - 14 * math.cos(a / 3), 30 + 14 * math.sin(a / 3))], WOOD, 2)
    s.e(4, 18, 26, 44, DIRT)
    s.p([(84, 14), (100, 6), (108, 16), (96, 20)], MOSS)


@item(70, 66)
def fisher_skeleton(s):
    s.r(2, 50, 34, 65, ROCK)
    s.l([(18, 50), (20, 34)], BONE, 2).l([(20, 34), (30, 44)], BONE, 2).l([(18, 50), (30, 56), (34, 64)], BONE, 2)
    skull(s, 16, 26)
    s.p([(14, 24), (19, 18), (25, 24)], RAG)
    s.l([(28, 42), (68, 2)], WOOD, 1)
    s.d.line([(68 * s.k, 2 * s.k), (68 * s.k, 60 * s.k)], fill=hexc("#c8c0cc"))


@item(40, 50)
def reed_clump(s):
    for x, h, lean in ((4, 40, -3), (10, 48, 2), (16, 36, -1), (22, 46, 4), (28, 38, 1), (34, 30, 3)):
        s.l([(x, 49), (x + lean, 49 - h)], REED, 2)
        if h > 40:
            s.e(x + lean - 2, 49 - h, x + lean + 2, 49 - h + 8, DIRT)


@item(30, 52)
def stone_marker(s):
    s.p([(4, 51), (6, 8), (15, 0), (24, 8), (26, 51)], SLATE)
    s.e(10, 14, 20, 24, WET)
    s.d.line([(12 * s.k, 30 * s.k), (18 * s.k, 30 * s.k)], fill=OUT)
    s.d.line([(11 * s.k, 36 * s.k), (19 * s.k, 36 * s.k)], fill=OUT)
    s.p([(4, 44), (10, 36), (18, 40), (26, 51), (4, 51)], MOSS)


# ------------------------------------------------------------------ 7: walls and weirs
@item(84, 84)
def waterwheel(s):
    s.r(0, 74, 84, 83, SLATE)
    s.e(10, 2, 74, 66, WOOD).e(16, 8, 68, 60, (0, 0, 0, 0))
    for a in range(10):
        t = a * math.pi / 5
        cx, cy = 42 + 30 * math.cos(t), 34 + 30 * math.sin(t)
        s.l([(42, 34), (cx, cy)], OAK, 2)
        s.l([(cx - 5 * math.sin(t), cy + 5 * math.cos(t)), (cx + 5 * math.sin(t), cy - 5 * math.cos(t))], WOOD, 3)
    s.e(36, 28, 48, 40, IRON).l([(42, 66), (42, 74)], WOOD, 4)
    s.d.line([(14 * s.k, 50 * s.k), (24 * s.k, 74 * s.k)], fill=FOAM)


@item(62, 30)
def mill_stones(s):
    s.e(0, 6, 34, 29, STONE).e(12, 13, 22, 22, PITCH)
    s.p([(30, 29), (36, 4), (44, 0), (52, 4), (58, 29)], STONE).r(42, 6, 46, 26, PITCH)


@item(46, 46)
def valve_wheel(s):
    s.r(18, 30, 28, 46, IRON).e(4, 0, 42, 38, IRON).e(9, 5, 37, 33, (0, 0, 0, 0)).e(18, 14, 28, 24, RUST)
    for a in range(4):
        t = a * math.pi / 2 + 0.4
        s.l([(23, 19), (23 + 16 * math.cos(t), 19 + 16 * math.sin(t))], IRON, 2)


@item(54, 30)
def wet_grain_sacks(s):
    s.p([(0, 29), (2, 10), (10, 4), (20, 6), (24, 29)], RAG).p([(20, 29), (24, 12), (34, 8), (44, 10), (50, 29)], RAG)
    s.d.point([(round(48 * s.k), round(27 * s.k)), (round(50 * s.k), round(28 * s.k)), (round(46 * s.k), round(28 * s.k))], fill=hexc("#e0c878"))
    tears(s, 30, 22, 30)


# ------------------------------------------------------------------ 8: islands over the flooded road
@item(90, 54)
def sunken_cart(s):
    s.p([(0, 53), (6, 30), (60, 24), (70, 53)], WOOD).p([(6, 32), (58, 26), (62, 40), (8, 46)], OAK)
    s.e(54, 18, 88, 52, WOOD).e(60, 24, 82, 46, PITCH).e(68, 32, 74, 38, WOOD)
    for a in range(6):
        t = a * math.pi / 3
        s.l([(71, 35), (71 + 12 * math.cos(t), 35 + 12 * math.sin(t))], WOOD, 1)
    s.r(0, 44, 90, 53, WATER)
    s.d.line([(0, 44 * s.k), (90 * s.k, 44 * s.k)], fill=FOAM)


@item(30, 54)
def milestone(s):
    s.p([(4, 53), (4, 12), (15, 2), (26, 12), (26, 53)], STONE)
    for y, w in ((18, 10), (24, 6), (34, 8)):
        s.d.line([((15 - w / 2) * s.k, y * s.k), ((15 + w / 2) * s.k, y * s.k)], fill=OUT)
    s.r(0, 46, 30, 53, WATER)


@item(36, 80)
def ferry_bell(s):
    s.r(16, 10, 20, 79, WOOD).l([(18, 10), (30, 10)], WOOD, 2)
    s.p([(24, 12), (36, 12), (34, 26), (26, 26)], RUST).e(28, 26, 32, 30, IRON)
    rope(s, [(30, 30), (30, 50), (24, 58)])


@item(100, 34)
def ferry_punt(s):
    s.p([(0, 18), (100, 18), (92, 33), (8, 33)], WOOD).r(8, 18, 92, 22, OAK)
    s.l([(70, 18), (88, 0)], WOOD, 2).r(30, 12, 50, 18, RAG)
    s.d.line([(4 * s.k, 33 * s.k), (96 * s.k, 33 * s.k)], fill=FOAM)


# ------------------------------------------------------------------ 9: everything the Mother has drowned
@item(52, 86)
def drowned_wardrobe(s):
    s.p([(4, 85), (2, 6), (48, 0), (50, 85)], WOOD).r(8, 10, 24, 80, OAK).p([(28, 8), (46, 4), (50, 70), (32, 78)], OAK)
    s.e(20, 40, 24, 44, GOLD).e(30, 40, 34, 44, GOLD)
    s.p([(8, 70), (24, 64), (24, 80), (8, 80)], MOSS)
    s.p([(26, 30), (34, 26), (36, 60), (28, 64)], CLOTH)


@item(54, 60)
def fallen_church_bell(s):
    s.p([(4, 58), (8, 30), (16, 14), (28, 6), (40, 14), (48, 30), (52, 58)], RUST)
    s.p([(10, 54), (44, 54), (42, 58), (12, 58)], RUST)
    s.e(22, 0, 34, 10, RUST)
    s.p([(12, 40), (24, 30), (40, 40), (24, 50)], MOSS)


@item(70, 40)
def tangled_nets(s):
    s.p([(0, 39), (8, 18), (30, 8), (54, 12), (70, 39)], RAG)
    for i in range(10):
        s.d.line([((4 + i * 7) * s.k, 14 * s.k), ((i * 7) * s.k, 38 * s.k)], fill=hexc("#4e4434"))
    s.l([(20, 30), (36, 20), (50, 26)], BONE, 2)
    skull(s, 44, 16)
    s.e(10, 6, 18, 14, GOLD)


@item(66, 60)
def broken_gate(s):
    s.r(2, 4, 10, 59, STONE).r(56, 4, 64, 59, STONE)
    s.p([(10, 12), (34, 8), (36, 58), (10, 58)], (0, 0, 0, 0))
    for x in range(12, 34, 5):
        s.l([(x, 58), (x, 12 - (x - 12) // 6)], IRON, 1)
    s.l([(10, 14), (34, 10)], IRON, 2).l([(10, 40), (34, 40)], IRON, 2)
    s.l([(38, 56), (54, 30)], IRON, 2).l([(42, 58), (56, 36)], IRON, 1)
    s.r(0, 52, 66, 59, WATER)


# ------------------------------------------------------------------ 10: the drowned stair, the Mother's lair
@item(44, 72)
def silk_cocoon(s):
    s.l([(22, 0), (22, 12)], SILK, 1)
    s.p([(22, 10), (34, 18), (38, 40), (30, 66), (22, 71), (14, 66), (6, 40), (10, 18)], SILK)
    for y in range(20, 66, 7):
        s.d.line([(9 * s.k, y * s.k), (35 * s.k, (y + 4) * s.k)], fill=hexc("#8e8698"))
    s.d.polygon([(20 * s.k, 24 * s.k), (26 * s.k, 24 * s.k), (24 * s.k, 32 * s.k)], fill=hexc("#5a4a58"))


@item(60, 60)
def web_corner(s):
    for a in range(5):
        t = a * math.pi / 8
        s.l([(0, 0), (58 * math.cos(t), 58 * math.sin(t))], SILK, 1)
    for r in (14, 26, 38, 50):
        pts = [(r * math.cos(a * math.pi / 8), r * math.sin(a * math.pi / 8)) for a in range(5)]
        s.l(pts, SILK, 1)


@item(76, 30)
def wrapped_victim(s):
    s.p([(0, 29), (6, 14), (22, 8), (60, 10), (74, 20), (76, 29)], SILK)
    for x in range(12, 70, 8):
        s.d.line([(x * s.k, 10 * s.k), ((x + 4) * s.k, 28 * s.k)], fill=hexc("#8e8698"))
    s.l([(64, 14), (76, 4)], BONE, 2)


@item(50, 40)
def egg_sac(s):
    s.p([(0, 39), (6, 26), (24, 20), (44, 24), (50, 39)], SILK)
    for x, y in ((8, 14), (18, 8), (28, 12), (36, 18), (14, 22), (26, 22)):
        s.e(x, y, x + 10, y + 10, PALE)
    s.l([(24, 8), (24, 0)], SILK, 1)


@item(52, 90)
def vanity_mirror(s):
    """The Mother's mirror: she was a woman once. The glass is wept through."""
    s.r(4, 60, 48, 66, WOOD).l([(8, 89), (10, 66)], WOOD, 3).l([(44, 89), (42, 66)], WOOD, 3)
    s.e(8, 0, 44, 56, GOLD).e(12, 4, 40, 52, SLATE)
    s.d.line([(26 * s.k, 8 * s.k), (22 * s.k, 26 * s.k), (30 * s.k, 44 * s.k)], fill=hexc("#c8f4ff"))
    s.e(14, 56, 26, 62, PALE).r(32, 54, 40, 60, CRIM)
    s.p([(6, 66), (20, 66), (24, 84), (12, 80)], SILK)


# ------------------------------------------------------------------ small things
@item(30, 10)
def wet_pebbles(s):
    for x, w in ((0, 9), (8, 7), (16, 10), (24, 6)):
        s.e(x, 9 - w // 2 - 1, x + w, 9, WET)


@item(26, 10)
def snail_shells(s):
    for x in (0, 9, 18):
        s.e(x, 2, x + 8, 9, PALE)
        s.d.arc([(x + 2) * s.k, 4 * s.k, (x + 6) * s.k, 8 * s.k], 0, 300, fill=hexc("#8a7086"))


@item(24, 22)
def short_reeds(s):
    for x, h in ((2, 16), (7, 21), (12, 14), (17, 19), (21, 12)):
        s.l([(x, 21), (x + 1, 21 - h)], REED, 1)


@item(26, 14)
def rusty_hooks(s):
    for x in (2, 10, 18):
        s.d.arc([x * s.k, 4 * s.k, (x + 6) * s.k, 12 * s.k], 0, 220, fill=hexc("#8a4524"))
    s.l([(0, 2), (26, 2)], RAG, 1)


@item(22, 12)
def rope_knot(s):
    s.e(0, 2, 12, 11, RAG).e(8, 4, 20, 11, RAG).l([(18, 6), (22, 2)], RAG, 1)


@item(28, 10)
def fish_bones(s):
    s.l([(2, 6), (22, 6)], BONE, 1).p([(20, 2), (28, 6), (20, 10)], BONE)
    for x in (6, 10, 14, 18):
        s.d.line([(x * s.k, 2 * s.k), (x * s.k, 10 * s.k)], fill=hexc("#e3d6b8"))


@item(22, 12)
def tallow_stubs(s):
    s.candle(3, 11, 4).candle(10, 11, 7).candle(17, 11, 3)


@item(30, 8)
def petals(s):
    for x, y in ((0, 4), (6, 2), (12, 5), (19, 3), (25, 5)):
        s.e(x, y, x + 5, y + 3, CRIM)


@item(26, 10)
def prayer_beads(s):
    for i in range(8):
        x = 2 + i * 3
        s.e(x, 4 + int(3 * math.sin(i)), x + 3, 7 + int(3 * math.sin(i)), (OAK, BONE)[i % 2])


@item(20, 8)
def coin_scatter(s):
    for x, y in ((0, 4), (6, 2), (11, 5), (15, 3)):
        s.e(x, y, x + 5, y + 3, GOLD)


@item(28, 8)
def chain_bit(s):
    for x in range(0, 24, 5):
        s.e(x, 1 + (x // 5) % 2 * 2, x + 6, 6 + (x // 5) % 2 * 2, RUST)


@item(28, 12)
def moss_tuft(s):
    s.p([(0, 11), (4, 4), (12, 2), (20, 4), (28, 11)], MOSS)


@item(24, 12)
def cork_floats(s):
    for x in (0, 8, 16):
        s.e(x, 3, x + 7, 11, (GOLD, CRIM, GOLD)[x // 8])


@item(30, 12)
def tar_pot(s):
    s.e(4, 2, 22, 11, IRON).r(6, 2, 20, 5, PITCH).l([(20, 4), (30, 0)], WOOD, 1)


@item(40, 12)
def driftwood(s):
    s.l([(0, 8), (20, 6), (38, 9)], WOOD, 3).l([(20, 6), (26, 0)], WOOD, 1)


@item(16, 10)
def bird_skull(s):
    s.e(0, 2, 9, 9, BONE).p([(8, 4), (16, 6), (8, 8)], BONE)
    s.d.point([(round(4 * s.k), round(5 * s.k))], fill=OUT)


@item(30, 14)
def cogs(s):
    for x, r in ((0, 6), (12, 4), (20, 5)):
        s.e(x, 12 - 2 * r, x + 2 * r, 12, IRON)
        s.e(x + r - 1, 12 - r - 1, x + r + 1, 12 - r + 1, PITCH)


@item(36, 10)
def short_planks(s):
    s.r(0, 5, 20, 9, WOOD).r(12, 1, 34, 5, OAK)


@item(18, 16)
def lantern_glass(s):
    s.r(3, 4, 15, 15, TEAL).r(2, 2, 16, 4, IRON).r(2, 14, 16, 16, IRON)
    s.d.line([(5 * s.k, 6 * s.k), (12 * s.k, 13 * s.k)], fill=OUT)


@item(42, 10)
def broken_oar(s):
    s.l([(0, 6), (26, 6)], WOOD, 2).p([(26, 2), (42, 4), (42, 9), (26, 10)], OAK)


@item(26, 16)
def mud_boots(s):
    s.r(2, 0, 8, 12, DIRT).p([(2, 10), (12, 10), (13, 15), (2, 15)], DIRT).r(14, 4, 20, 12, DIRT).p([(14, 10), (24, 10), (25, 15), (14, 15)], DIRT)


@item(32, 12)
def shutters(s):
    s.p([(0, 11), (2, 2), (16, 0), (14, 11)], OAK).p([(16, 11), (18, 4), (32, 6), (30, 11)], WOOD)


@item(30, 8)
def roof_tiles(s):
    for x in (0, 8, 16, 22):
        s.p([(x, 7), (x + 2, 1), (x + 8, 2), (x + 7, 7)], RUST)


@item(18, 10)
def sodden_book(s):
    s.p([(0, 4), (8, 2), (18, 4), (18, 9), (8, 8), (0, 9)], CRIM).d.line([(8 * s.k, 2 * s.k), (8 * s.k, 8 * s.k)], fill=OUT)


@item(30, 14)
def silk_strands(s):
    for x in (0, 10, 20):
        s.l([(x, 13), (x + 6, 2), (x + 10, 13)], SILK, 1)


@item(26, 14)
def husk(s):
    s.p([(0, 13), (4, 4), (14, 0), (24, 6), (26, 13)], SILK).d.line([(6 * s.k, 7 * s.k), (20 * s.k, 9 * s.k)], fill=hexc("#8e8698"))


@item(22, 10)
def tiny_eggs(s):
    for x, y in ((0, 4), (6, 2), (12, 4), (16, 1)):
        s.e(x, y, x + 6, y + 7, PALE)


STANDS = {"prayer_ribbons": "post", "candle_shelf": "post", "bucket_chain": "post"}


def main():
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        if name in STANDS:
            stood = trim(on_stand(img, STANDS[name]))
            save(stood, f"Backgrounds/Scenes/Hollows/{name}_stand.png")
            out.append((name + "_stand", "", stood))
        save(img, f"Backgrounds/Scenes/Hollows/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#14202a").save(os.path.join(ROOT, "Art", "Previews", "hollows_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
