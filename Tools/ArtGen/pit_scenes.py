"""
The Pit of Exiles (1-1), what lies in its ten locations. Every big object stands in ONE location and nowhere else;
the small things belong to one location and lie in it a few times (where: Assets/Scripts/Core/Levels/ZoneScenery.cs).
Same drawing kit as Etheraion (halls_scenes.py): roomy coordinates, laid down at a person's size (the hero is 29 px).

Writes Assets/Resources/Art/Backgrounds/Scenes/Pit/<name>.png and Art/Previews/pit_scenes.png (x3 sheet).
Run:  python Tools/ArtGen/pit_scenes.py
"""
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT, IRON, WOOD, BONE, CRIM, RUST, CLOTH, ASH, GLOW, GOLD
from halls_scenes import P, STONE, PITCH, OAK, LEAF, FLAME, HOT, skull, on_stand

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ROCK = ramp("#8a8298", "#5e576e", "#3c3648")
DIRT = ramp("#7a6a5c", "#54473c", "#352c26")
RAG = ramp("#a89a7c", "#7a6c54", "#4e4434")
MOSS = ramp("#8fa86a", "#5c7448", "#38482e")
SHROOM = ramp("#e8d0ff", "#a87ad8", "#6a4a98")
PALE = ramp("#f0e4ea", "#c4aebc", "#8a7086")
EMBER = hexc("#ff8a3a")

ITEMS = {}
SCALE = 0.58
SIZES = dict(pulley_crane=0.66, broken_lift_cage=0.62, exile_tent=0.6, stone_sentry=0.66, ossuary_shelf=0.6, timber_prop=0.66,
             warning_stakes=0.62, gnawed_carcass=0.66, minecart=0.56, scarecrow=0.6, signpost=0.62)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def rope(s, pts):
    s.l(pts, RAG, 1)


# ------------------------------------------------------------------ 1: the fall, where the kingdom drops its exiles
@item(70, 74)
def broken_lift_cage(s):
    """The cage they were lowered in, fallen with them: bent bars, the snapped rope still on its ring."""
    s.p([(4, 72), (8, 22), (58, 14), (66, 70)], PITCH)
    for x in (10, 20, 31, 42, 53):
        s.l([(x, 70), (x + 2, 20 - (x - 10) // 6)], IRON, 2)
    s.l([(4, 72), (66, 70)], RUST, 3).l([(8, 22), (58, 14)], RUST, 3).l([(6, 46), (62, 42)], RUST, 2)
    s.l([(42, 70), (46, 46), (40, 30)], IRON, 2)
    s.e(30, 6, 38, 14, IRON)
    rope(s, [(34, 6), (30, 2), (24, 4), (18, 0)])


@item(84, 46)
def dropped_cart(s):
    s.p([(6, 12), (60, 4), (66, 34), (12, 42)], WOOD).p([(10, 16), (58, 9), (62, 30), (14, 37)], OAK)
    for x in (22, 36, 50):
        s.d.line([(x, 10 - (x - 22) // 6), (x + 3, 37 - (x - 22) // 6)], fill=hexc("#432818"))
    s.e(52, 22, 80, 45, WOOD).e(58, 28, 74, 40, PITCH).e(63, 31, 69, 37, WOOD)
    for a in range(6):
        t = a * math.pi / 3
        s.d.line([(66, 34), (66 + 11 * math.cos(t), 34 + 9 * math.sin(t))], fill=hexc("#6a4428"))
    s.l([(4, 38), (0, 45)], WOOD, 3)


@item(78, 40)
def rubbish_heap(s):
    """What was thrown down after them: a chair, a crate, a boot, a broken mirror."""
    s.p([(0, 39), (14, 22), (40, 14), (64, 20), (78, 39)], DIRT)
    s.r(10, 16, 28, 32, WOOD).r(10, 16, 28, 19, OAK)
    s.l([(40, 8), (44, 26)], OAK, 2).l([(40, 8), (54, 6)], OAK, 2).l([(54, 6), (56, 22)], OAK, 2).r(38, 20, 58, 24, OAK)
    s.p([(60, 26), (66, 24), (68, 32), (74, 34), (74, 37), (60, 37)], CLOTH)
    s.e(28, 26, 40, 36, ASH)
    s.d.line([(30, 28), (37, 34)], fill=hexc("#d8e4f0"))


@item(40, 52)
def exile_edict(s):
    """A board nailed up where they land: the sentence, scratched in, a crown burnt above it."""
    s.r(2, 6, 37, 49, WOOD).r(4, 8, 35, 47, OAK)
    for y in range(18, 44, 5):
        s.d.line([(8, y), (8 + (y * 7) % 20 + 8, y)], fill=hexc("#432818"))
    s.d.polygon([(12, 10), (14, 15), (17, 11), (20, 15), (23, 11), (26, 15), (28, 10), (28, 16), (12, 16)], fill=hexc("#2a1a10"))
    s.r(4, 0, 7, 8, IRON).r(32, 0, 35, 8, IRON)


@item(46, 52)
def first_grave(s):
    s.p([(0, 51), (6, 36), (18, 30), (30, 32), (42, 40), (46, 51)], ROCK)
    for x, y in ((8, 40), (20, 34), (31, 38), (14, 44), (27, 44)):
        s.e(x, y, x + 9, y + 7, STONE)
    s.l([(23, 34), (23, 2)], WOOD, 2).l([(14, 12), (32, 12)], WOOD, 2)
    rope(s, [(20, 10), (26, 14), (21, 15)])


@item(52, 26)
def torn_rope_heap(s):
    for i, y in enumerate((18, 14, 10, 6)):
        s.e(4 + i * 2, y, 46 - i * 3, y + 9, RAG)
        s.e(10 + i * 2, y + 3, 40 - i * 3, y + 6, DIRT)
    rope(s, [(44, 12), (50, 8), (51, 2)])


# ------------------------------------------------------------------ 2: the broken stair of the jailers
@item(86, 46)
def stair_chunk(s):
    s.p([(2, 45), (2, 32), (22, 32), (22, 20), (42, 20), (42, 8), (62, 8), (70, 14), (84, 45)], ROCK)
    for y, x in ((32, 2), (20, 22), (8, 42)):
        s.r(x, y, x + 20, y + 3, STONE)
    s.d.line([(50, 10), (46, 24), (52, 34)], fill=OUT)


@item(64, 84)
def stone_sentry(s):
    """A jailer in stone at the stair's foot: headless, still holding his keys."""
    s.r(14, 72, 50, 83, ROCK).r(18, 66, 46, 72, STONE)
    s.p([(20, 66), (18, 30), (24, 16), (40, 16), (46, 30), (44, 66)], STONE)
    s.p([(24, 16), (22, 10), (28, 6), (36, 7), (40, 16)], ROCK)
    s.d.polygon([(26, 9), (30, 5), (35, 8), (31, 12)], fill=(0, 0, 0, 0))
    s.l([(46, 30), (54, 46)], STONE, 5).e(50, 44, 60, 54, IRON).e(53, 47, 57, 51, (0, 0, 0, 0))
    s.l([(18, 30), (12, 54), (14, 66)], STONE, 5)
    s.d.line([(30, 22), (34, 48)], fill=hexc("#3c3648"))


@item(26, 86)
def lantern_post(s):
    s.r(11, 14, 14, 84, IRON).r(6, 80, 19, 85, IRON).l([(12, 14), (22, 14)], IRON, 2)
    s.r(16, 15, 24, 30, PITCH).p([(15, 15), (20, 10), (25, 15)], IRON)
    s.d.rectangle([s.k * 18, s.k * 19, s.k * 22, s.k * 27], fill=FLAME)


@item(30, 40)
def chain_ring(s):
    s.e(6, 0, 24, 18, IRON).e(10, 4, 20, 14, (0, 0, 0, 0)).r(12, 0, 18, 4, IRON)
    for y in range(16, 38, 6):
        s.e(11 + (y // 6) % 2, y, 19 + (y // 6) % 2, y + 7, RUST)


@item(70, 36)
def broken_balustrade(s):
    s.r(0, 30, 70, 35, STONE).r(0, 4, 40, 9, STONE)
    for x in (4, 14, 24, 34, 50):
        s.p([(x, 30), (x + 1, 20), (x - 1, 14), (x + 3, 9), (x + 7, 14), (x + 5, 20), (x + 6, 30)], ROCK)
    s.p([(40, 4), (46, 0), (52, 6), (44, 10)], STONE).p([(56, 30), (60, 26), (68, 28), (70, 30)], STONE)


# ------------------------------------------------------------------ 3: cage bridges
@item(34, 56)
def hanging_cage(s):
    s.l([(17, 0), (17, 8)], IRON, 1).p([(6, 14), (17, 8), (28, 14)], IRON).r(5, 14, 29, 52, (0, 0, 0, 0))
    for x in (6, 12, 17, 22, 28):
        s.l([(x, 14), (x, 52)], IRON, 1)
    s.r(4, 50, 30, 54, RUST).r(4, 26, 30, 28, RUST)
    s.l([(28, 30), (34, 44)], IRON, 1)


@item(34, 56)
def cage_with_bones(s):
    s.l([(17, 0), (17, 8)], IRON, 1).p([(6, 14), (17, 8), (28, 14)], IRON)
    s.l([(9, 50), (14, 38), (20, 42), (26, 50)], BONE, 2)
    skull(s, 15, 30)
    for x in (6, 12, 17, 22, 28):
        s.l([(x, 14), (x, 52)], IRON, 1)
    s.r(4, 50, 30, 54, RUST)


@item(56, 60)
def winch(s):
    """The windlass that lowered the cages: a drum, its crank, rope still wound on it."""
    s.l([(4, 59), (12, 14)], WOOD, 4).l([(52, 59), (44, 14)], WOOD, 4).r(6, 12, 50, 17, OAK)
    s.e(14, 22, 42, 46, WOOD).r(16, 26, 40, 42, RAG)
    for y in (29, 33, 37):
        s.d.line([(17 * s.k, y * s.k), (39 * s.k, y * s.k)], fill=hexc("#4e4434"))
    s.l([(42, 34), (52, 34), (52, 26)], IRON, 2)
    rope(s, [(28, 46), (30, 56), (36, 59)])


@item(58, 34)
def fallen_cage(s):
    s.p([(2, 30), (6, 6), (48, 2), (56, 26)], (0, 0, 0, 0))
    for i in range(6):
        x = 4 + i * 9
        s.l([(x, 31), (x + 6, 4)], IRON, 1)
    s.l([(2, 31), (56, 28)], RUST, 3).l([(6, 6), (48, 2)], RUST, 2)
    s.p([(40, 31), (44, 22), (54, 24), (58, 33)], IRON)


@item(44, 34)
def rope_coil_crate(s):
    s.r(2, 14, 30, 33, WOOD).r(2, 14, 30, 17, OAK)
    s.d.line([(3, 16), (29, 32)], fill=hexc("#432818"))
    s.e(18, 2, 42, 16, RAG).e(23, 6, 37, 12, DIRT)


# ------------------------------------------------------------------ 4: bone hollows
@item(66, 78)
def ossuary_shelf(s):
    """Shelves cut in the rock, skulls in rows; one row fallen."""
    s.p([(0, 77), (2, 4), (32, 0), (64, 4), (66, 77)], ROCK)
    for y in (8, 30, 52):
        s.r(6, y, 60, y + 18, PITCH)
        for x in range(8, 56, 9):
            if (x * 3 + y) % 7 != 1 and not (y == 52 and x > 30):
                skull(s, x, y + 9)
    s.l([(36, 70), (52, 68)], BONE, 2)
    skull(s, 54, 70)


@item(62, 40)
def bone_cart(s):
    s.p([(6, 8), (50, 8), (46, 28), (10, 28)], WOOD)
    s.l([(12, 6), (24, 2)], BONE, 2).l([(28, 7), (40, 0)], BONE, 2)
    skull(s, 18, 0)
    skull(s, 34, 2)
    s.e(10, 24, 26, 39, WOOD).e(15, 29, 21, 34, PITCH).e(34, 24, 50, 39, WOOD).e(39, 29, 45, 34, PITCH)
    s.l([(50, 12), (62, 20)], WOOD, 2)


@item(44, 38)
def skull_rack(s):
    s.r(0, 4, 44, 8, WOOD).r(0, 22, 44, 26, WOOD)
    for x in (2, 12, 22, 32):
        skull(s, x + 1, 12)
        skull(s, x + 3, 28 if x != 22 else 40)
    s.r(2, 0, 5, 30, WOOD).r(39, 0, 42, 30, WOOD)


@item(32, 74)
def gravedigger_spade(s):
    s.p([(0, 73), (6, 58), (20, 54), (32, 62), (30, 73)], DIRT)
    s.l([(14, 58), (18, 4)], WOOD, 2).r(13, 2, 24, 5, WOOD)
    s.p([(10, 58), (12, 42), (20, 42), (21, 58)], IRON)
    s.l([(20, 44), (28, 20)], RAG, 1)


@item(54, 40)
def bone_pyramid(s):
    for row, n in enumerate((5, 4, 3, 2, 1)):
        for i in range(n):
            skull(s, 4 + row * 5 + i * 10, 32 - row * 7)
    s.l([(0, 39), (54, 39)], BONE, 2)


# ------------------------------------------------------------------ 5: twin roads, where the exiles keep camp
@item(54, 92)
def signpost(s):
    s.r(25, 10, 30, 91, WOOD).r(20, 86, 35, 91, DIRT)
    s.p([(30, 14), (52, 12), (54, 18), (52, 24), (30, 24)], OAK).p([(25, 32), (4, 36), (0, 42), (4, 47), (25, 44)], OAK)
    for (a, b), y in (((34, 48), 18), ((8, 22), 40)):
        s.d.line([(a * s.k, y * s.k), (b * s.k, y * s.k)], fill=hexc("#432818"))
    skull(s, 24, 2)


@item(46, 60)
def roadside_shrine(s):
    s.r(4, 30, 42, 59, ROCK).r(8, 34, 38, 56, PITCH)
    s.p([(0, 32), (23, 12), (46, 32)], WOOD)
    s.e(17, 38, 29, 50, ASH)
    s.d.point([(21, 43), (25, 43)], fill=OUT)
    for x, h in ((10, 6), (14, 9), (32, 7), (35, 5)):
        s.candle(x, 56, h)


@item(98, 66)
def exile_tent(s):
    s.p([(4, 65), (44, 6), (94, 65)], RAG).p([(44, 6), (60, 65), (94, 65)], CLOTH)
    s.p([(36, 65), (46, 34), (54, 65)], PITCH)
    s.l([(44, 0), (44, 10)], WOOD, 2).l([(4, 65), (0, 52)], RAG, 1)
    for x, y in ((20, 40), (64, 36), (76, 50)):
        s.r(x, y, x + 8, y + 6, DIRT)


@item(52, 34)
def cookfire(s):
    s.l([(4, 33), (26, 2), (48, 33)], WOOD, 2)
    s.l([(26, 2), (26, 10)], IRON, 1).e(16, 10, 36, 24, IRON).r(16, 10, 36, 14, PITCH)
    for x in (12, 20, 28, 36):
        s.e(x, 28, x + 9, 33, STONE)
    s.d.polygon([(s.k * 20, s.k * 30), (s.k * 24, s.k * 24), (s.k * 27, s.k * 30)], fill=FLAME)
    s.d.point([(round(s.k * 24), round(s.k * 27))], fill=HOT)


@item(70, 30)
def water_trough(s):
    s.p([(2, 8), (68, 8), (64, 29), (6, 29)], WOOD).r(6, 8, 64, 12, hexc("#3a5a78"))
    s.l([(10, 29), (8, 24)], WOOD, 2).l([(60, 29), (62, 24)], WOOD, 2)
    s.e(58, 0, 70, 8, IRON)


# ------------------------------------------------------------------ 6: rolling scree, the old diggings
@item(60, 44)
def minecart(s):
    s.p([(4, 10), (56, 10), (50, 34), (10, 34)], IRON).r(4, 10, 56, 14, RUST)
    for x, y in ((10, 2), (20, 0), (32, 3), (42, 1)):
        s.p([(x, y + 10), (x + 4, y + 2), (x + 11, y + 3), (x + 12, y + 10)], ROCK)
    s.d.point([(round(s.k * 26), round(s.k * 6)), (round(s.k * 38), round(s.k * 8))], fill=hexc("#b46bff"))
    s.e(10, 30, 22, 42, PITCH).e(38, 30, 50, 42, PITCH).r(0, 42, 60, 43, RUST)


@item(46, 62)
def pick_rack(s):
    s.r(2, 56, 44, 61, WOOD).r(4, 12, 7, 58, WOOD).r(39, 12, 42, 58, WOOD).r(2, 10, 44, 14, OAK)
    for x in (12, 21, 30):
        s.l([(x, 58), (x + 2, 14)], WOOD, 2).p([(x - 7, 18), (x + 2, 12), (x + 11, 18), (x + 2, 15)], IRON)


@item(64, 34)
def ore_pile(s):
    s.p([(0, 33), (10, 18), (24, 8), (40, 6), (54, 16), (64, 33)], ROCK)
    for x, y in ((14, 18), (28, 12), (40, 20), (22, 24), (48, 26)):
        s.p([(x, y + 5), (x + 3, y), (x + 7, y + 3), (x + 5, y + 8)], GLOW)


@item(80, 96)
def timber_prop(s):
    """A mine frame against the fall of the roof: two posts, a cap beam, one post split."""
    s.l([(10, 95), (14, 8)], WOOD, 6).l([(70, 95), (66, 30), (62, 22)], WOOD, 6).l([(66, 30), (72, 10)], OAK, 3)
    s.r(4, 4, 76, 12, WOOD).r(4, 4, 76, 6, OAK)
    s.l([(14, 14), (34, 6)], OAK, 3).l([(66, 14), (46, 6)], OAK, 3)
    s.e(36, 14, 44, 22, IRON)
    s.d.point([(round(s.k * 40), round(s.k * 18))], fill=FLAME)


@item(58, 34)
def broken_wheelbarrow(s):
    s.p([(10, 10), (40, 8), (44, 26), (14, 28)], RUST).l([(40, 12), (58, 4)], WOOD, 2).l([(40, 22), (56, 16)], WOOD, 2)
    s.e(0, 18, 14, 32, WOOD).e(4, 22, 10, 28, PITCH)
    s.l([(18, 28), (16, 33)], WOOD, 2)


# ------------------------------------------------------------------ 7: wall row, the cells cut in the rock
@item(46, 84)
def cell_door(s):
    s.p([(0, 83), (0, 16), (23, 0), (46, 16), (46, 83)], ROCK)
    s.p([(6, 83), (6, 20), (23, 8), (40, 20), (40, 83)], PITCH)
    for x in (11, 17, 23, 29, 35):
        s.l([(x, 14 if 14 < x < 32 else 20), (x, 83)], IRON, 1)
    s.r(6, 40, 40, 43, RUST).r(6, 66, 40, 69, RUST).r(34, 50, 39, 56, IRON)


@item(40, 34)
def tally_marks(s):
    s.p([(0, 4), (38, 0), (40, 32), (2, 34)], ROCK)
    for row in range(3):
        for g in range(3 - (row == 2)):
            x, y = 5 + g * 12, 6 + row * 9
            for i in range(4):
                s.d.line([((x + i * 2) * s.k, y * s.k), ((x + i * 2) * s.k, (y + 6) * s.k)], fill=OUT)
            s.d.line([((x - 1) * s.k, (y + 5) * s.k), ((x + 8) * s.k, (y + 1) * s.k)], fill=OUT)


@item(24, 26)
def slop_bucket(s):
    s.p([(2, 6), (22, 6), (19, 25), (5, 25)], WOOD).r(2, 10, 22, 12, IRON).r(2, 20, 22, 22, IRON).e(3, 3, 21, 9, hexc("#4a5a2e"))
    s.d.arc([3 * s.k, -6 * s.k, 21 * s.k, 12 * s.k], 180, 360, fill=hexc("#7a7e8c"))


@item(60, 16)
def straw_pallet(s):
    s.p([(0, 15), (4, 6), (56, 4), (60, 15)], ramp("#e0c878", "#b0944a", "#76602c"))
    for x in range(6, 56, 7):
        s.d.line([(x * s.k, 7 * s.k), ((x + 3) * s.k, 14 * s.k)], fill=hexc("#76602c"))
    s.p([(36, 8), (54, 6), (56, 12), (38, 13)], RAG)


@item(72, 50)
def stocks(s):
    s.r(8, 18, 64, 30, WOOD).r(8, 18, 64, 21, OAK)
    for x in (18, 36, 54):
        s.e(x - 4, 21, x + 4, 29, PITCH)
    s.l([(14, 49), (16, 30)], WOOD, 3).l([(58, 49), (56, 30)], WOOD, 3).r(4, 46, 68, 49, WOOD)
    s.r(34, 8, 38, 18, IRON)


@item(28, 74)
def shackle_post(s):
    s.r(10, 4, 18, 73, WOOD).r(6, 68, 22, 73, ROCK)
    for y in (14, 28):
        s.e(16, y, 24, y + 8, IRON)
        s.l([(20, y + 8), (24, y + 18), (21, y + 24)], IRON, 1)
    s.e(18, 52, 28, 60, RUST).e(21, 55, 25, 57, (0, 0, 0, 0))


# ------------------------------------------------------------------ 8: the climb
@item(82, 110)
def pulley_crane(s):
    """A wooden derrick at the foot of the climb: the rope goes up into the dark, a sack still on the hook."""
    s.l([(8, 109), (34, 6)], WOOD, 5).l([(60, 109), (34, 6)], WOOD, 5).l([(20, 64), (50, 64)], OAK, 3)
    s.l([(34, 8), (78, 2)], WOOD, 4).e(70, 0, 80, 10, IRON)
    rope(s, [(75, 9), (75, 62)])
    s.l([(73, 62), (75, 66), (78, 62)], IRON, 1)
    s.p([(68, 66), (82, 66), (80, 84), (70, 84)], RAG)
    s.e(28, 72, 44, 88, WOOD).e(33, 77, 39, 83, IRON).r(2, 104, 66, 109, ROCK)


@item(54, 34)
def climbing_packs(s):
    s.p([(2, 33), (4, 10), (14, 4), (22, 10), (24, 33)], RAG).r(6, 16, 20, 20, CLOTH)
    s.p([(26, 33), (28, 16), (38, 12), (48, 16), (50, 33)], CLOTH).e(30, 4, 46, 16, RAG)
    s.l([(12, 4), (18, 0)], WOOD, 1)


@item(28, 92)
def rope_ladder(s):
    rope(s, [(4, 0), (6, 91)])
    rope(s, [(22, 0), (20, 91)])
    for y in range(8, 90, 10):
        s.l([(5, y), (21, y + 1)], WOOD, 2)
    s.e(1, 0, 8, 5, IRON).e(18, 0, 25, 5, IRON)


@item(70, 30)
def fallen_climber(s):
    s.p([(0, 29), (12, 22), (60, 20), (70, 29)], DIRT)
    s.l([(18, 22), (30, 18), (44, 20)], BONE, 2).l([(30, 18), (34, 26)], BONE, 2).l([(44, 20), (56, 24)], BONE, 2)
    skull(s, 8, 14)
    rope(s, [(20, 18), (24, 8), (40, 6), (52, 12), (66, 10)])
    s.p([(46, 10), (54, 6), (58, 14)], RAG)


@item(36, 30)
def piton_crate(s):
    s.r(2, 10, 34, 29, WOOD).r(2, 10, 34, 13, OAK)
    for x in (6, 12, 18, 24, 29):
        s.l([(x, 10), (x + 2, 2)], IRON, 1)
    s.e(8, 18, 16, 26, IRON)


# ------------------------------------------------------------------ 9: terraces, the exiles' mushroom beds
@item(80, 30)
def mushroom_bed(s):
    s.r(2, 18, 78, 29, WOOD).r(2, 18, 78, 21, OAK).r(4, 14, 76, 20, DIRT)
    for x, h in ((8, 8), (18, 12), (27, 6), (36, 14), (47, 9), (56, 13), (66, 7), (72, 10)):
        s.r(x + 3, 16 - h + 4, x + 5, 16, PALE).e(x, 16 - h, x + 8, 16 - h + 5, SHROOM)


@item(30, 40)
def rain_barrel(s):
    s.r(3, 6, 27, 39, WOOD).r(2, 12, 28, 14, IRON).r(2, 30, 28, 32, IRON).e(4, 3, 26, 9, hexc("#3a5a78"))
    s.d.point([(round(s.k * 15), round(s.k * 5))], fill=hexc("#9fe0e8"))


@item(54, 92)
def scarecrow(s):
    s.r(25, 20, 29, 91, WOOD).l([(4, 32), (50, 30)], WOOD, 2)
    s.p([(14, 30), (40, 30), (44, 62), (10, 62)], RAG).p([(4, 30), (14, 30), (12, 40)], RAG).p([(40, 30), (50, 30), (44, 38)], RAG)
    s.e(18, 8, 36, 26, PALE).p([(14, 12), (27, 0), (40, 12)], CLOTH)
    s.d.point([(round(s.k * 23), round(s.k * 16)), (round(s.k * 31), round(s.k * 16))], fill=OUT)
    s.d.line([(22 * s.k, 21 * s.k), (32 * s.k, 21 * s.k)], fill=OUT)


@item(66, 66)
def drying_rack(s):
    s.l([(6, 65), (10, 4)], WOOD, 3).l([(60, 65), (56, 4)], WOOD, 3).l([(8, 8), (58, 8)], WOOD, 2).l([(9, 30), (57, 30)], WOOD, 2)
    for y in (8, 30):
        for x in range(14, 54, 8):
            s.l([(x, y), (x, y + 10)], RAG, 1)
            s.e(x - 3, y + 9, x + 3, y + 14, SHROOM)


@item(56, 34)
def seed_sacks(s):
    s.p([(2, 33), (4, 12), (10, 6), (20, 6), (24, 12), (26, 33)], RAG).p([(22, 33), (26, 16), (34, 10), (44, 12), (50, 33)], CLOTH)
    s.p([(40, 33), (44, 24), (54, 26), (56, 33)], RAG)
    s.d.point([(round(s.k * 48), round(s.k * 30)), (round(s.k * 51), round(s.k * 31))], fill=hexc("#c4aebc"))


# ------------------------------------------------------------------ 10: the lair approach
@item(110, 60)
def gnawed_carcass(s):
    """An ox, or what the Gnawer left of it: the ribs stand, the skull lies apart."""
    s.p([(10, 59), (16, 50), (90, 48), (98, 59)], DIRT)
    s.l([(18, 52), (86, 50)], BONE, 3)
    for x in range(26, 84, 9):
        s.l([(x, 51), (x - 4, 30), (x + 4, 14 + abs(x - 54) // 3)], BONE, 2)
    s.p([(92, 46), (100, 38), (108, 42), (110, 56), (96, 58)], BONE).l([(100, 40), (104, 30), (98, 24)], BONE, 2)
    s.d.point([(round(s.k * 101), round(s.k * 46))], fill=OUT)


@item(80, 96)
def warning_stakes(s):
    for x, h, k in ((8, 80, 0), (30, 92, 1), (54, 76, 2), (72, 86, 0)):
        s.l([(x, 95), (x + 1, 96 - h)], WOOD, 2)
        skull(s, x - 3, 96 - h - 4)
        if k == 1:
            rope(s, [(x, 96 - h + 10), (x + 8, 96 - h + 16)])
    s.p([(0, 95), (6, 90), (76, 90), (80, 95)], DIRT)


@item(60, 46)
def offering_altar(s):
    s.r(6, 24, 54, 45, ROCK).r(2, 20, 58, 26, STONE)
    s.e(18, 10, 32, 20, RUST).p([(36, 10), (48, 12), (46, 20), (34, 20)], CLOTH)
    s.candle(8, 20, 6).candle(52, 20, 9)
    s.d.line([(14 * s.k, 30 * s.k), (46 * s.k, 32 * s.k)], fill=hexc("#6e1d33"))


@item(58, 32)
def egg_clutch(s):
    s.p([(0, 31), (8, 22), (50, 20), (58, 31)], DIRT)
    for x, y, w in ((6, 12, 14), (18, 6, 16), (32, 10, 14), (42, 16, 12), (14, 18, 12)):
        s.e(x, y, x + w, y + w + 4, PALE)
    s.d.line([(36 * s.k, 13 * s.k), (40 * s.k, 19 * s.k)], fill=hexc("#8a7086"))


@item(58, 30)
def broken_shields(s):
    s.p([(2, 29), (6, 8), (22, 4), (26, 26)], WOOD).r(12, 6, 15, 27, IRON)
    s.e(20, 8, 44, 30, CRIM).e(29, 16, 35, 22, IRON)
    s.p([(40, 29), (46, 14), (58, 18), (54, 29)], IRON)
    s.l([(10, 2), (30, 26)], WOOD, 2)


# ------------------------------------------------------------------ small things, three kinds to a location
@item(18, 14)
def lost_boot(s):
    s.r(2, 0, 9, 10, CLOTH).p([(2, 8), (16, 8), (17, 13), (2, 13)], CLOTH)


@item(26, 20)
def cracked_crate(s):
    s.r(1, 3, 24, 19, WOOD).r(1, 3, 24, 6, OAK)
    s.d.line([(14 * s.k, 3 * s.k), (11 * s.k, 11 * s.k), (16 * s.k, 19 * s.k)], fill=OUT)


@item(30, 30)
def broken_chair(s):
    s.l([(4, 29), (8, 16)], WOOD, 2).l([(22, 29), (20, 16)], WOOD, 2).r(4, 14, 24, 17, OAK).l([(22, 14), (28, 2)], WOOD, 2)
    s.l([(10, 28), (16, 24)], WOOD, 2)


@item(34, 16)
def stair_rubble(s):
    s.p([(0, 15), (4, 6), (14, 4), (16, 15)], ROCK).p([(14, 15), (18, 9), (30, 8), (34, 15)], STONE)


@item(20, 24)
def toppled_urn(s):
    s.e(0, 6, 16, 22, RUST).r(14, 9, 20, 15, RUST)
    s.d.line([(6 * s.k, 8 * s.k), (9 * s.k, 16 * s.k)], fill=OUT)


@item(22, 16)
def dented_helm(s):
    s.e(1, 1, 21, 22, IRON).r(1, 12, 21, 15, ASH)
    s.d.line([(6 * s.k, 9 * s.k), (16 * s.k, 9 * s.k)], fill=OUT)


@item(30, 12)
def chain_coil(s):
    for x in range(0, 26, 5):
        s.e(x, 2 + (x // 5) % 2 * 3, x + 6, 8 + (x // 5) % 2 * 3, IRON)


@item(24, 26)
def cage_door(s):
    s.p([(0, 25), (6, 0), (24, 4), (18, 25)], (0, 0, 0, 0))
    for i in range(4):
        s.l([(2 + i * 5, 25), (7 + i * 5, 1)], RUST, 1)
    s.l([(0, 24), (18, 25)], IRON, 2).l([(6, 1), (24, 4)], IRON, 2)


@item(22, 18)
def iron_ball(s):
    s.e(0, 2, 16, 17, PITCH).e(14, 4, 20, 10, IRON).e(17, 0, 22, 5, IRON)


@item(32, 14)
def loose_skulls(s):
    skull(s, 0, 6)
    skull(s, 12, 4)
    skull(s, 24, 7)


@item(32, 14)
def rib_bundle(s):
    for i in range(4):
        s.l([(2 + i * 6, 13), (8 + i * 6, 2)], BONE, 1)
    s.l([(0, 8), (30, 9)], RAG, 1)


@item(22, 16)
def grave_candles(s):
    s.r(0, 13, 22, 15, STONE).candle(4, 13, 5).candle(10, 13, 9).candle(17, 13, 6)


@item(40, 12)
def bedroll(s):
    s.e(0, 2, 12, 11, RAG).r(6, 3, 38, 11, CLOTH).r(6, 3, 38, 5, RAG)


@item(22, 20)
def cooking_pot(s):
    s.e(0, 4, 22, 19, IRON).r(2, 4, 20, 8, PITCH).l([(2, 4), (11, 0), (20, 4)], IRON, 1)


@item(36, 14)
def firewood(s):
    for y, x in ((9, 0), (9, 12), (4, 6), (9, 24), (4, 18)):
        s.r(x, y, x + 12, y + 4, WOOD)
        s.d.point([(round((x + 1) * s.k), round((y + 2) * s.k))], fill=hexc("#c49a62"))


@item(30, 14)
def ore_chunks(s):
    s.p([(0, 13), (3, 5), (11, 4), (13, 13)], ROCK).p([(14, 13), (17, 7), (26, 6), (30, 13)], ROCK)
    s.d.point([(round(6 * s.k), round(8 * s.k)), (round(22 * s.k), round(9 * s.k))], fill=hexc("#b46bff"))


@item(30, 26)
def broken_pick(s):
    s.l([(4, 25), (20, 8)], WOOD, 2).p([(10, 6), (20, 4), (30, 8), (21, 7)], IRON)


@item(16, 22)
def lamp_oil(s):
    s.e(0, 6, 16, 21, ASH).r(5, 1, 11, 6, ASH).r(4, 0, 12, 2, IRON)


@item(32, 10)
def tin_plates(s):
    s.e(0, 4, 14, 9, IRON).e(10, 2, 24, 7, ASH).e(20, 5, 32, 9, IRON)


@item(26, 10)
def rat_bones(s):
    s.l([(4, 7), (20, 6)], BONE, 1).e(18, 3, 25, 8, BONE)
    for x in (7, 11, 15):
        s.l([(x, 6), (x - 1, 2)], BONE, 1)


@item(34, 10)
def straw_tufts(s):
    for x in (0, 10, 22):
        s.p([(x, 9), (x + 4, 1), (x + 7, 9)], GOLD)


@item(28, 16)
def rope_coil(s):
    s.e(0, 2, 26, 15, RAG).e(6, 6, 20, 11, DIRT)


@item(28, 12)
def pitons(s):
    for x in (0, 7, 14, 21):
        s.l([(x, 11), (x + 5, 2)], IRON, 1)
        s.e(x + 3, 0, x + 7, 4, IRON)


@item(18, 20)
def waterskin(s):
    s.e(0, 6, 17, 19, CLOTH).l([(8, 6), (10, 0)], RAG, 1)


@item(30, 16)
def mushroom_tufts(s):
    for x, h in ((0, 6), (8, 10), (18, 7), (24, 4)):
        s.r(x + 2, 15 - h, x + 3, 15, PALE).e(x, 15 - h - 3, x + 6, 15 - h + 1, SHROOM)


@item(30, 20)
def clay_pots(s):
    s.e(0, 4, 14, 19, RUST).r(4, 2, 10, 5, RUST).e(14, 8, 28, 19, DIRT)


@item(34, 28)
def hoe(s):
    s.l([(2, 27), (30, 4)], WOOD, 2).p([(26, 2), (34, 4), (32, 12)], IRON)


@item(32, 12)
def picked_bones(s):
    s.l([(0, 10), (18, 6)], BONE, 2).l([(12, 11), (30, 9)], BONE, 2).e(26, 4, 32, 10, BONE)


@item(36, 18)
def torn_banner(s):
    s.l([(0, 16), (34, 10)], WOOD, 2).p([(4, 16), (10, 4), (24, 2), (30, 10), (22, 12), (14, 17)], CRIM)


@item(40, 14)
def broken_spear(s):
    s.l([(0, 12), (24, 8)], WOOD, 2).l([(26, 10), (34, 6)], WOOD, 2).p([(34, 6), (40, 2), (38, 8)], IRON)


STANDS = {"exile_edict": "post", "chain_ring": "post", "skull_rack": "post"}


def main():
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        if name in STANDS:
            stood = trim(on_stand(img, STANDS[name]))
            save(stood, f"Backgrounds/Scenes/Pit/{name}_stand.png")
            out.append((name + "_stand", "", stood))
        save(img, f"Backgrounds/Scenes/Pit/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#1c1a28").save(os.path.join(ROOT, "Art", "Previews", "pit_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
