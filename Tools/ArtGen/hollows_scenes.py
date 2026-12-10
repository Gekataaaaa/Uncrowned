"""
Weeping Hollows (1-2), what lies in its ten locations. The Hollows are caves under the Pit: nobody lives here. The
walls weep, turquoise crystal grows out of the wet stone, and the Mother of Murmurs calls exiles down with borrowed
voices; they come, and stay. So everything here is weeping rock, crystal, water, or what the lost brought with them.
Every big object stands in ONE location and nowhere else; the small things belong to one location (ZoneScenery.cs).
Palette: wet slate, teal crystal, wood gone black with damp, grey rags; warm only in a candle or a lamp.

Writes Assets/Resources/Art/Backgrounds/Scenes/Hollows/<name>.png and Art/Previews/hollows_scenes.png.
Run:  python Tools/ArtGen/hollows_scenes.py
"""
import glob
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P, on_stand

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SLATE = ramp("#6e8890", "#4a646e", "#2e424a")       # wet cave stone
DARK = ramp("#4a5e66", "#33464e", "#203038")        # stone in shadow
CRYS = ramp("#a8f4f0", "#4fc4c8", "#22707c")        # the Hollows' crystal
DWOOD = ramp("#5e5646", "#3e3a2e", "#26231c")       # wood black with damp
RAGS = ramp("#7a8684", "#55605e", "#363e3e")        # grey, wet cloth
BONE = ramp("#bcc0b4", "#8c9088", "#5c605a")        # old bone, cave-grey
IRON = ramp("#7e8a90", "#56626a", "#363e46")        # rusted dark
RUST = ramp("#8a6a50", "#5e4636", "#3a2c24")
SILK = ramp("#c4d2d4", "#8e9ea4", "#5c6c74")        # spider silk, grey-teal, never white
MOSS = ramp("#7a9a6a", "#4e6a4a", "#30442e")
SHROOM = ramp("#d0eae8", "#8cc0c0", "#4e7e84")      # the pale "tear" caps
COIN = ramp("#c8b878", "#968654", "#5e5434")
WATER = ramp("#5aa8b8", "#2e6e80", "#1a4050")
FOAM = hexc("#8fd8e0")
THREAD = hexc("#8e9ea4")
FLAME = hexc("#ffb050")
HOT = hexc("#ffe8a0")

ITEMS = {}
SCALE = 0.58
SIZES = dict(weeping_boulder=0.62, petrified_exile=0.6, sinkhole_rim=0.6, crystal_pillar=0.6, standing_cocoon=0.6,
             broken_mourner=0.62, mother_mirror=0.6, stone_weir=0.6, lost_belongings=0.6, menu_pedestal=0.62)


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
    s.d.line([(x, y0), (x, y1)], fill=FOAM)


def crystal(s, x, y, h, w=4, lean=0):
    """One prism standing at (x, y): flat foot, pointed top, a lit edge down one side."""
    s.p([(x - w, y), (x - w + lean, y - h + w), (x + lean, y - h), (x + w + lean, y - h + w), (x + w, y)], CRYS)
    s.d.line([(x + lean, y - h + 1), (x, y - 1)], fill=hexc("#d8fffc"))


def candle(s, x, y, h=6):
    s.r(x, y - h, x + 1, y, BONE)
    s.d.point([(x, y - h - 2), (x + 1, y - h - 2)], fill=FLAME)
    s.d.point([(x, y - h - 3), (x + 1, y - h - 1)], fill=HOT)


def puddle(s, x0, x1, y):
    s.e(x0, y - 3, x1, y + 3, WATER)
    s.d.line([(x0 + 4, y - 1), (x1 - 6, y - 1)], fill=FOAM)


# ------------------------------------------------------------------ 1: the shallow hollows
@item(64, 60)
def weeping_boulder(s):
    """A boulder that has a face: brow, shut eyes, a mouth half open; the wet runs from the eyes to the ground."""
    s.p([(2, 59), (4, 30), (14, 8), (32, 2), (50, 8), (60, 28), (62, 59)], SLATE)
    s.p([(14, 24), (22, 20), (31, 24), (40, 20), (48, 24), (46, 28), (16, 28)], SLATE)   # the brow, raised from the face
    s.p([(18, 30), (28, 29), (27, 33), (19, 33)], hexc("#0e1a20"))                # shut eyes, pressed shut
    s.p([(35, 29), (45, 30), (44, 33), (36, 33)], hexc("#0e1a20"))
    s.p([(30, 30), (34, 30), (36, 40), (28, 40)], SLATE)                          # the nose
    s.p([(25, 46), (39, 46), (36, 51), (28, 51)], hexc("#0e1a20"))                # the mouth, open on a sob
    tears(s, 23, 34, 58)
    tears(s, 41, 34, 58)
    puddle(s, 14, 50, 58)


@item(46, 40)
def crystal_druse(s):
    s.p([(0, 39), (6, 30), (40, 28), (46, 39)], SLATE)
    for x, h, w, lean in ((10, 20, 4, -3), (18, 34, 5, -1), (26, 26, 4, 2), (33, 16, 3, 4), (14, 12, 3, -4)):
        crystal(s, x, 33, h, w, lean)


@item(70, 14)
def tear_pool(s):
    """A pool the walls have wept: still water, rings where the drops land."""
    s.e(0, 2, 70, 13, SLATE).e(4, 4, 66, 11, WATER)
    for cx in (20, 44):
        s.d.ellipse([(cx - 6, 6), (cx + 6, 9)], outline=FOAM)
    s.d.line([(10, 5), (40, 5)], fill=FOAM)


@item(34, 26)
def exile_bundle(s):
    """What an exile carried down: a sack tied shut, a stick through the knot, left where they stopped."""
    s.l([(0, 6), (32, 18)], DWOOD, 2)
    s.p([(6, 25), (4, 14), (12, 6), (22, 8), (28, 16), (26, 25)], RAGS)
    s.p([(12, 6), (16, 0), (20, 6)], RAGS)
    s.d.line([(12, 7), (21, 7)], fill=OUT)


@item(20, 52)
def drip_bowl(s):
    """A stalagmite with a bowl set at its foot to catch the drip: someone drank from it."""
    s.p([(2, 46), (8, 14), (10, 0), (12, 14), (18, 46)], SLATE)
    s.e(0, 44, 20, 51, IRON).e(3, 45, 17, 48, WATER)
    s.d.point([(10, y) for y in range(18, 43, 6)], fill=FOAM)                    # drops falling from the tip


# ------------------------------------------------------------------ 2: trenches roofed with planks
@item(90, 26)
def wet_boardwalk(s):
    """Planks the exiles carried down from the Pit, laid on stones over the wet; one has sunk."""
    for x in (4, 40, 76):
        s.p([(x, 25), (x + 2, 16), (x + 10, 15), (x + 12, 25)], DARK)
    for x0, y, x1, y1 in ((0, 12, 34, 16), (30, 14, 62, 18), (58, 12, 90, 16)):
        s.r(x0, y, x1, y1, DWOOD)
    s.p([(34, 20), (60, 22), (60, 25), (34, 25)], WATER)


@item(80, 20)
def stone_channel(s):
    """A gutter cut along the rock, water running in it toward the dark."""
    s.r(0, 6, 80, 19, SLATE).r(2, 8, 78, 13, WATER)
    for x in (10, 34, 60):
        s.d.line([(x, 10), (x + 8, 10)], fill=FOAM)
    s.d.line([(0, 6), (80, 6)], fill=hexc("#8aa4ac"))


@item(44, 50)
def rope_windlass(s):
    """A crank and drum on two black posts, rope wound on it: how they pull each other over the trench."""
    s.r(4, 14, 9, 49, DWOOD).r(35, 14, 40, 49, DWOOD)
    s.e(9, 16, 35, 30, DWOOD).r(9, 18, 35, 28, RAGS)
    for x in range(12, 34, 4):
        s.d.line([(x, 18), (x, 28)], fill=hexc("#363e3e"))
    s.l([(40, 22), (44, 22), (44, 32)], IRON, 2)
    s.l([(22, 28), (24, 49)], RAGS, 1)
    s.r(0, 46, 44, 49, DARK)


@item(56, 18)
def silt_bones(s):
    """Someone who did not get across: ribs and a skull showing through the silt."""
    s.p([(0, 17), (8, 8), (48, 6), (56, 17)], DARK)
    for x in range(16, 40, 5):
        s.l([(x, 14), (x + 2, 6)], BONE, 1)
    s.e(40, 4, 50, 12, BONE)
    s.d.point([(43, 8), (47, 8)], fill=OUT)
    s.e(4, 13, 52, 17, WATER)


# ------------------------------------------------------------------ 3: the mourners' hill
@item(32, 46)
def name_cairn(s):
    """Stones piled one on another, a name scratched in each: the voices the Mother took, remembered."""
    for x0, y0, x1, y1 in ((2, 34, 30, 45), (5, 24, 27, 35), (8, 14, 24, 25), (11, 5, 21, 15), (13, 0, 19, 6)):
        s.e(x0, y0, x1, y1, SLATE)
    for x, y in ((8, 39), (17, 30), (12, 19), (15, 9)):
        s.d.line([(x, y), (x + 5, y)], fill=OUT)


@item(44, 40)
def candle_rock(s):
    """A rock with a hollow worn in it, candles left in the hollow."""
    s.p([(0, 39), (2, 14), (14, 2), (32, 2), (42, 14), (44, 39)], SLATE)
    s.e(8, 14, 36, 34, DARK).r(8, 24, 36, 34, DARK)
    for x, h in ((13, 6), (19, 9), (25, 5), (30, 7)):
        candle(s, x, 33, h)


@item(30, 40)
def stone_ear(s):
    """An ear in the wall, the size of a door: the Hollows listen. Wet in the whorl."""
    s.e(0, 0, 30, 40, SLATE).e(6, 6, 26, 34, DARK).e(10, 10, 22, 28, SLATE).e(13, 16, 20, 25, DARK)


@item(40, 54)
def petrified_exile(s):
    """An exile who sat down to wait and never stood up: knees hugged, head down, crystal grown through the back."""
    s.r(2, 48, 38, 53, DARK)
    s.p([(6, 48), (8, 28), (14, 18), (26, 18), (32, 28), (34, 48)], SLATE)
    s.e(12, 6, 28, 22, SLATE)                                                      # the head, bowed onto the knees
    s.p([(8, 32), (20, 26), (32, 32), (30, 40), (10, 40)], DARK)                     # arms round the knees
    crystal(s, 28, 26, 22, 3, 4)
    crystal(s, 32, 32, 14, 3, 6)


# ------------------------------------------------------------------ 4: the well
@item(76, 40)
def sinkhole_rim(s):
    """The well is a hole in the floor: its lip ringed with set stones, a rope tied to a stake going down into it."""
    s.p([(0, 39), (4, 24), (72, 24), (76, 39)], SLATE)
    s.e(10, 20, 66, 34, hexc("#0a1418"))
    for x in range(4, 72, 10):
        s.e(x, 18, x + 10, 26, SLATE)
    s.r(62, 2, 66, 24, DWOOD)
    s.l([(64, 6), (50, 28)], RAGS, 1)


@item(26, 50)
def rope_bucket(s):
    s.l([(13, 0), (13, 30)], RAGS, 1)
    s.l([(5, 32), (13, 26), (21, 32)], IRON, 1)
    s.p([(3, 32), (23, 32), (20, 49), (6, 49)], DWOOD).r(3, 36, 23, 38, IRON)
    tears(s, 13, 49, 50)


@item(44, 12)
def coin_puddle(s):
    """Coins thrown into a puddle for a wish: the light catches them under the water."""
    s.e(0, 2, 44, 11, WATER)
    for x, y in ((8, 5), (15, 4), (22, 7), (28, 5), (34, 6)):
        s.e(x, y, x + 4, y + 2, COIN)


@item(30, 86)
def crystal_pillar(s):
    """A pillar of crystal grown floor to head-height, split down the middle, the halves leaning apart."""
    s.p([(0, 85), (4, 76), (26, 76), (30, 85)], SLATE)
    s.p([(4, 78), (6, 20), (12, 4), (15, 78)], CRYS)
    s.p([(16, 78), (19, 14), (24, 22), (26, 78)], CRYS)
    s.d.line([(12, 6), (8, 76)], fill=hexc("#d8fffc"))
    s.d.line([(15, 10), (16, 78)], fill=OUT)


@item(52, 30)
def moss_stone(s):
    s.p([(0, 29), (6, 12), (24, 4), (42, 8), (52, 29)], SLATE).p([(6, 14), (24, 6), (40, 10), (36, 16), (14, 20)], MOSS)


# ------------------------------------------------------------------ 5: the camp of the lost, on wet planks
@item(60, 18)
def rag_bed(s):
    """A bed of rags on a pallet of planks, the shape of the sleeper still in it."""
    s.r(0, 12, 60, 17, DWOOD)
    s.p([(2, 12), (6, 4), (30, 2), (54, 4), (58, 12)], RAGS)
    s.e(4, 3, 16, 10, RAGS)
    s.d.line([(18, 6), (50, 7)], fill=hexc("#363e3e"))


@item(16, 70)
def lantern_pole(s):
    s.r(6, 6, 9, 69, DWOOD).r(2, 66, 14, 69, DWOOD)
    s.l([(9, 8), (14, 8)], IRON, 1)
    s.r(10, 10, 15, 18, IRON).r(11, 11, 14, 17, hexc("#ffc060"))


@item(40, 32)
def pot_on_stones(s):
    """A pot on three stones over a fire long out; the ash is wet."""
    s.e(0, 26, 40, 31, DARK)
    for x in (2, 16, 30):
        s.e(x, 18, x + 9, 28, SLATE)
    s.e(6, 4, 34, 22, IRON).r(4, 3, 36, 6, IRON)
    s.l([(8, 4), (20, 0), (32, 4)], IRON, 1)


@item(40, 38)
def tally_board(s):
    """A plank leant on a stone, the days scratched in it five by five: someone counted, then stopped."""
    s.e(18, 22, 40, 37, SLATE)
    s.p([(0, 37), (4, 0), (32, 2), (28, 37)], DWOOD)
    for i, x in enumerate(range(4, 28, 3)):
        s.d.line([(x, 4), (x, 12)], fill=hexc("#8a8a7a"))
        if i % 5 == 4:
            s.d.line([(x - 13, 10), (x + 1, 6)], fill=hexc("#8a8a7a"))
    for x in range(4, 14, 3):
        s.d.line([(x, 18), (x, 26)], fill=hexc("#8a8a7a"))


# ------------------------------------------------------------------ 6: the bank and the drop
@item(70, 30)
def fallen_stalactite(s):
    """A stalactite fallen from the vault, broken in three on the bank."""
    s.p([(0, 29), (2, 20), (24, 16), (26, 29)], SLATE)
    s.p([(26, 29), (28, 18), (48, 20), (50, 29)], SLATE)
    s.p([(50, 29), (52, 22), (70, 28), (70, 29)], SLATE)
    s.d.line([(2, 20), (24, 16)], fill=hexc("#8aa4ac"))
    for x in (8, 36, 58):
        s.d.line([(x, 22), (x + 6, 26)], fill=OUT)


@item(60, 24)
def reaching_skeleton(s):
    """Face-down at the edge of a pool, one arm reaching into the water: it heard someone it knew."""
    puddle(s, 36, 60, 20)
    s.r(0, 20, 34, 23, DARK)
    s.e(4, 12, 14, 20, BONE)
    for x in range(16, 34, 4):
        s.l([(x, 21), (x + 1, 14)], BONE, 1)
    s.l([(14, 16), (34, 16)], BONE, 1)
    s.l([(30, 16), (44, 18), (48, 20)], BONE, 1)


@item(40, 30)
def tear_mushrooms(s):
    """Pale caps that grow where the tears fall, each with a drop hanging from its rim."""
    for x, h, w in ((4, 14, 6), (14, 24, 8), (26, 18, 7), (34, 10, 5)):
        s.r(x - 1, 29 - h, x + 1, 29, SHROOM)
        s.e(x - w, 29 - h - w // 2 - 2, x + w, 29 - h + w // 3, SHROOM)
        s.d.point([(x + w - 1, 29 - h + w // 3 + 2)], fill=FOAM)


@item(16, 50)
def water_mark_stone(s):
    """A standing stone with the waterline cut in it, again and again, each higher than the last."""
    s.p([(0, 49), (2, 4), (8, 0), (14, 4), (16, 49)], SLATE)
    for y in (40, 32, 26, 18):
        s.d.line([(3, y), (13, y)], fill=OUT)


# ------------------------------------------------------------------ 7: walls and weirs
@item(80, 34)
def stone_weir(s):
    """Stones laid across the stream in steps; the water sheets over each one."""
    for x0, y0 in ((0, 22), (20, 14), (40, 8), (60, 14)):
        s.r(x0, y0, x0 + 20, 33, SLATE)
        s.d.line([(x0, y0), (x0 + 20, y0)], fill=FOAM)
        s.d.line([(x0 + 1, y0 + 1), (x0 + 1, 32)], fill=hexc("#5aa8b8"))


@item(60, 30)
def crystal_vein(s):
    """A seam of turquoise in the wall, crystals pushing out of the crack."""
    s.p([(0, 18), (14, 12), (30, 16), (46, 8), (60, 12), (58, 18), (44, 16), (30, 22), (14, 20), (0, 24)], DARK)
    for x, h, lean in ((8, 10, -2), (20, 14, 1), (32, 12, 2), (44, 16, -1), (54, 8, 2)):
        crystal(s, x, 18 + (x % 7) // 2, h, 3, lean)


@item(40, 14)
def drain_grate(s):
    """An iron grate over a drain in the floor, rusted, water going down between the bars."""
    s.r(0, 4, 40, 13, DARK).r(4, 6, 36, 11, hexc("#0a1418"))
    for x in range(6, 36, 5):
        s.r(x, 5, x + 1, 12, RUST)
    s.r(2, 4, 38, 5, RUST)


@item(50, 70)
def broken_mourner(s):
    """A statue of a weeping woman, broken at the waist: the top lies at her feet, still weeping."""
    s.r(4, 62, 30, 69, SLATE)
    s.p([(8, 62), (10, 30), (16, 26), (24, 28), (28, 62)], SLATE)
    s.d.line([(10, 30), (16, 34), (22, 28), (28, 32)], fill=OUT)
    s.p([(26, 69), (30, 56), (46, 54), (50, 69)], SLATE)                     # the fallen upper half
    s.e(32, 48, 46, 60, DARK).e(35, 51, 43, 59, SLATE)
    tears(s, 37, 56, 68)
    tears(s, 41, 56, 68)


# ------------------------------------------------------------------ 8: islands over the flooded road
@item(60, 44)
def crystal_islet(s):
    """A hump of rock out of the water, crowned with crystal."""
    s.e(0, 36, 60, 43, WATER)
    s.p([(6, 40), (12, 28), (30, 24), (48, 28), (54, 40)], SLATE)
    for x, h, lean in ((20, 18, -2), (28, 22, 0), (36, 14, 3)):
        crystal(s, x, 30, h, 3, lean)


@item(40, 28)
def sunken_chest(s):
    """An exile's chest, half in the water, the lid sprung."""
    s.r(4, 12, 36, 27, DWOOD).r(4, 16, 36, 18, IRON)
    s.p([(4, 12), (8, 2), (38, 4), (36, 12)], DWOOD)
    s.e(0, 20, 40, 27, WATER)


@item(80, 14)
def stepping_stones(s):
    s.e(0, 6, 80, 13, WATER)
    for x, w in ((4, 12), (22, 10), (38, 14), (58, 12)):
        s.e(x, 3, x + w, 10, SLATE)
        s.d.line([(x + 2, 4), (x + w - 3, 4)], fill=hexc("#8aa4ac"))


@item(30, 46)
def weeping_stalactite(s):
    """Hung under a slab: a stalactite that drips without stopping."""
    s.p([(0, 0), (30, 0), (18, 30), (15, 40), (12, 30)], SLATE)
    s.d.line([(15, 40), (15, 45)], fill=FOAM)


# ------------------------------------------------------------------ 9: everything the Mother has drowned
@item(64, 40)
def lost_belongings(s):
    """What the lost left when she called them: boots, a cloak, a flask, a hat, all tied in grey thread."""
    s.p([(0, 39), (6, 24), (24, 14), (44, 16), (60, 26), (64, 39)], RAGS)
    s.r(10, 26, 16, 38, RUST).p([(10, 34), (20, 34), (20, 38), (10, 38)], RUST)    # a boot
    s.e(36, 18, 50, 30, IRON)                                                     # a flask
    s.p([(22, 14), (28, 6), (38, 8), (40, 16)], DWOOD)                            # a hat
    for a in range(0, 50, 9):
        s.d.line([(a + 4, 38), (a + 18, 16)], fill=THREAD)


@item(30, 70)
def standing_cocoon(s):
    """A cocoon the height of a man, wound to the feet, a face pressed out under the silk."""
    s.p([(4, 69), (2, 30), (8, 6), (16, 0), (24, 6), (28, 30), (26, 69)], SILK)
    for y in range(24, 66, 6):
        s.d.line([(4, y + 2), (26, y)], fill=hexc("#5c6c74"))
    s.e(10, 8, 21, 20, SILK)
    s.d.point([(13, 13), (18, 13)], fill=OUT)
    s.d.line([(14, 17), (17, 17)], fill=OUT)


@item(60, 14)
def mirror_pool(s):
    """A pool so still it shows a face that is not yours."""
    s.e(0, 2, 60, 13, SLATE).e(4, 4, 56, 11, hexc("#6ab8c4"))
    s.e(24, 5, 34, 10, hexc("#a8dce0"))
    s.d.point([(27, 7), (31, 7)], fill=OUT)


@item(22, 24)
def broken_lantern(s):
    s.p([(2, 23), (4, 8), (18, 6), (20, 23)], IRON)
    s.r(6, 10, 16, 20, hexc("#1a3038"))
    s.d.line([(6, 10), (14, 18)], fill=FOAM)
    s.l([(6, 6), (11, 0), (16, 6)], IRON, 1)


# ------------------------------------------------------------------ 10: the drowned stair, the Mother's lair
@item(50, 60)
def cocoon_cluster(s):
    """Hung under a slab: three cocoons on threads."""
    for x, top, h in ((8, 12, 28), (24, 4, 40), (40, 16, 22)):
        s.l([(x, 0), (x, top)], SILK, 1)
        s.e(x - 6, top, x + 6, top + h, SILK)
        for y in range(top + 6, top + h - 2, 5):
            s.d.line([(x - 5, y), (x + 5, y + 1)], fill=hexc("#5c6c74"))


@item(56, 56)
def web_corner(s):
    for a in range(0, 91, 15):
        r = math.radians(a)
        s.d.line([(0, 0), (55 * math.cos(r), 55 * math.sin(r))], fill=THREAD)
    for rr in (14, 26, 38, 50):
        s.d.line([(rr * math.cos(math.radians(a)), rr * math.sin(math.radians(a))) for a in range(0, 91, 15)], fill=THREAD)


@item(72, 28)
def wrapped_victim(s):
    """A body bound in silk on the floor, lying on its back: the head, the swell of the chest, the feet,
    one hand out of the wrapping; bands of thread across it."""
    s.p([(14, 27), (14, 14), (24, 8), (40, 9), (52, 12), (66, 16), (70, 22), (70, 27)], SILK)   # body, head to the left
    s.e(0, 8, 18, 26, SILK)                                                       # the head
    s.d.line([(5, 14), (8, 15)], fill=OUT)                                        # eyes shut under the silk
    s.d.line([(10, 15), (13, 14)], fill=OUT)
    s.e(8, 18, 10, 22, DARK)                                                      # the mouth, open
    for x in (22, 30, 38, 46, 54, 62):
        s.d.line([(x, 10 + (x > 50) * 2), (x - 2, 26)], fill=hexc("#5c6c74"))
    s.e(28, 24, 36, 28, BONE)                                                     # the hand, fallen out at the side
    s.d.line([(36, 26), (40, 27)], fill=hexc("#bcc0b4"))


@item(40, 30)
def egg_clutch(s):
    s.p([(0, 29), (4, 18), (20, 12), (36, 18), (40, 29)], SILK)
    for x, y in ((8, 14), (16, 10), (24, 12), (12, 20), (22, 20), (30, 18)):
        s.e(x, y, x + 8, y + 9, SILK)
        s.d.point([(x + 3, y + 3)], fill=hexc("#4e7e84"))


@item(36, 70)
def mother_mirror(s):
    """The Mother's mirror: she was a woman once. Clouded, wept through, threads across the glass."""
    s.r(4, 52, 32, 56, DWOOD).r(6, 56, 9, 69, DWOOD).r(27, 56, 30, 69, DWOOD)
    s.e(6, 2, 30, 50, DWOOD).e(9, 5, 27, 47, hexc("#4a7480"))
    s.d.line([(12, 10), (22, 40)], fill=THREAD)
    s.d.line([(24, 8), (14, 38)], fill=THREAD)


# ------------------------------------------------------------------ small things
@item(20, 10)
def crystal_shards(s):
    for x, h, lean in ((3, 7, -1), (9, 9, 1), (15, 5, 2)):
        crystal(s, x, 9, h, 2, lean)


@item(18, 6)
def wet_pebbles(s):
    for x in (0, 6, 12):
        s.e(x, 1, x + 5, 5, SLATE)


@item(18, 8)
def snail_shells(s):
    for x in (0, 9):
        s.e(x, 1, x + 7, 7, BONE)
        s.d.point([(x + 3, 4)], fill=OUT)


@item(24, 8)
def rope_knot(s):
    s.e(0, 1, 10, 7, RAGS).l([(9, 5), (24, 6)], RAGS, 1)


@item(26, 8)
def plank_bits(s):
    s.r(0, 4, 14, 7, DWOOD).r(10, 1, 26, 4, DWOOD)


@item(22, 8)
def fish_bones(s):
    s.l([(0, 4), (18, 4)], BONE, 1).p([(18, 1), (22, 4), (18, 7)], BONE)
    for x in range(3, 16, 3):
        s.d.line([(x, 2), (x + 1, 6)], fill=hexc("#8c9088"))


@item(16, 10)
def tallow_stubs(s):
    for x, h in ((1, 4), (6, 6), (11, 3)):
        candle(s, x, 9, h)


@item(18, 8)
def scratched_pebbles(s):
    for x in (0, 9):
        s.e(x, 0, x + 8, 7, SLATE)
        s.d.line([(x + 2, 3), (x + 6, 3)], fill=OUT)


@item(22, 6)
def prayer_beads(s):
    for x in range(0, 20, 3):
        s.e(x, 1 + (x // 3) % 2, x + 3, 4 + (x // 3) % 2, BONE)


@item(18, 6)
def coin_scatter(s):
    for x in (0, 6, 12):
        s.e(x, 1, x + 4, 4, COIN)


@item(16, 8)
def moss_tuft(s):
    s.p([(0, 7), (4, 1), (12, 0), (16, 7)], MOSS)


@item(22, 6)
def chain_bit(s):
    for x in range(0, 17, 5):
        s.d.ellipse([(x, 1), (x + 5, 5)], outline=hexc("#56626a"))


@item(24, 8)
def rag_scraps(s):
    s.p([(0, 7), (4, 2), (12, 3), (10, 7)], RAGS).p([(12, 7), (16, 3), (24, 5), (22, 7)], RAGS)


@item(10, 8)
def tin_cup(s):
    s.r(1, 1, 8, 7, IRON).l([(8, 2), (10, 4), (8, 6)], IRON, 1)


@item(24, 8)
def wet_firewood(s):
    s.r(0, 4, 22, 7, DWOOD).r(4, 1, 24, 4, DWOOD)


@item(16, 8)
def tear_caps(s):
    for x in (3, 10):
        s.r(x, 3, x + 1, 7, SHROOM).e(x - 3, 1, x + 4, 4, SHROOM)


@item(14, 8)
def rat_skull(s):
    s.p([(0, 4), (8, 1), (13, 4), (8, 7)], BONE)
    s.d.point([(8, 3)], fill=OUT)


@item(20, 4)
def drip_puddle(s):
    s.e(0, 0, 20, 4, WATER)


@item(14, 8)
def stone_hand(s):
    s.r(0, 4, 8, 7, SLATE)
    for x in (8, 10, 12):
        s.r(x, 4 + (x % 4) // 2, x + 1, 7, SLATE)


@item(14, 6)
def rusty_bolts(s):
    for x in (0, 6, 10):
        s.r(x, 2, x + 3, 5, RUST)


@item(18, 6)
def blue_pebbles(s):
    for x in (0, 7, 12):
        s.e(x, 1, x + 5, 5, CRYS)


@item(16, 10)
def waterskin(s):
    s.e(0, 2, 14, 10, RUST).r(12, 0, 15, 3, DWOOD)


@item(20, 8)
def worn_shoe(s):
    s.p([(0, 7), (2, 1), (8, 1), (10, 4), (20, 5), (20, 7)], RUST)


@item(18, 10)
def threaded_hat(s):
    s.e(0, 6, 18, 9, DWOOD).e(4, 1, 14, 7, DWOOD)
    s.d.line([(0, 8), (16, 2)], fill=THREAD)


@item(12, 10)
def flask(s):
    s.e(0, 3, 12, 10, IRON).r(4, 0, 8, 3, IRON)


@item(30, 14)
def silk_strands(s):
    for x in (0, 10, 20):
        s.d.line([(x, 13), (x + 6, 2), (x + 10, 13)], fill=THREAD)


@item(26, 14)
def husk(s):
    s.p([(0, 13), (4, 4), (14, 0), (24, 6), (26, 13)], SILK)
    s.d.line([(6, 7), (20, 9)], fill=hexc("#5c6c74"))


@item(22, 10)
def tiny_eggs(s):
    for x, y in ((0, 4), (6, 2), (12, 4), (16, 1)):
        s.e(x, y, x + 6, y + 7, SILK)


# ------------------------------------------------------------------ the main menu (not placed in a location)
@item(100, 76)
def menu_pedestal(s):
    """The stand the hero waits on in the main menu (MainMenuBootstrap): a rough slab of wet slate, a column of two
    stones cut square by the exiles, a capstone weeping at both ends, a crystal grown into a niche, a druse at the foot."""
    s.p([(0, 75), (3, 66), (12, 60), (40, 58), (70, 59), (88, 61), (97, 67), (100, 75)], DARK)          # the rough foot
    s.p([(22, 61), (23, 44), (77, 44), (78, 61)], SLATE)                                                 # lower stone
    s.p([(26, 45), (25, 24), (75, 24), (74, 45)], SLATE)                                                 # upper stone
    s.p([(10, 18), (14, 11), (86, 11), (90, 17), (88, 25), (12, 25)], SLATE)                             # capstone
    s.d.line([(16, 13), (84, 13)], fill=hexc("#8aa6ae"))                                              # its wet lit lip
    s.d.line([(24, 44), (76, 44)], fill=OUT)
    # the niche and the crystal grown in it
    s.p([(42, 28), (58, 28), (58, 41), (42, 41)], hexc("#0e1a20"))
    crystal(s, 47, 41, 11, 3, 1)
    crystal(s, 53, 41, 8, 2, 2)
    # the stone weeps off both ends of the capstone and down the column
    tears(s, 14, 25, 62)
    tears(s, 86, 25, 63)
    tears(s, 31, 26, 58)
    tears(s, 69, 26, 56)
    puddle(s, 6, 34, 70)
    puddle(s, 72, 96, 71)
    # a druse growing at the foot, moss in the joints
    for x, h, w, lean in ((6, 14, 3, -2), (11, 20, 3, -1), (16, 11, 2, 2)):
        crystal(s, x, 66, h, w, lean)
    s.d.line([(26, 61), (36, 61)], fill=hexc("#4e6a4a"))
    s.d.line([(64, 61), (72, 61)], fill=hexc("#4e6a4a"))


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Hollows", "*.png")):
        name = os.path.basename(old)[:-4]
        if name.removesuffix("_stand") not in ITEMS:                # an object that left the set: drop its sprite
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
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
