"""
The Shattered March (2-2), what lies in its ten locations. Dusk on the old border of the prince's father's kingdom:
forts on every hill, fallen twenty years ago, and their dead garrison still "holding the line" against the Abyss.
The border wardens' things, the siege that broke them, their graves, their crows and rats, and the faded azure Eye
on everything they carried. Every big object stands in ONE location and nowhere else (no ballista, no weapon rack,
no gibbet, no horn, no bell: other zones have them; the broken gate is the arena's throne).
Palette: stone, rust, weathered wood, faded azure #6a809c, old crimson #6e2e34; ghost light #9fe0e8 in the dead's fires.

Writes Assets/Resources/Art/Backgrounds/Scenes/March/<name>.png and Art/Previews/march_scenes.png.
Run:  python Tools/ArtGen/march_scenes.py
"""
import glob
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STONE = ramp("#8a8092", "#5e566a", "#3e3848")
WOOD = ramp("#7a6a5a", "#54483e", "#363028")       # weathered grey-brown
IRON = ramp("#7e7a86", "#524e5a", "#332f3a")
RUST = ramp("#8a5e48", "#5e3e30", "#3a2620")
AZURE = ramp("#8a9cb4", "#6a809c", "#4a5a70")
CRIMSON = ramp("#8e4048", "#6e2e34", "#4a1e24")
BONE = ramp("#cfc6b4", "#a0967e", "#6a6250")
EARTH = ramp("#6a5a4a", "#4a3e36", "#2e2620")
WICKER = ramp("#8a7656", "#5e503a", "#3e3426")
CROW = ramp("#3a3444", "#24202c", "#141018")
GHOST, GHOST_HOT = hexc("#9fe0e8"), hexc("#e8fcff")

ITEMS = {}
SCALE = 0.58
SIZES = dict(trebuchet_wreck=0.62, fallen_portcullis=0.62, rampart_chunk=0.62, march_banner=0.6)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def eye_mark(s, x, y, r=4):
    """The kingdom's single Eye, painted or carved: a pale almond, a dark pupil."""
    s.e(x - r, y - r // 2 - 1, x + r, y + r // 2 + 1, BONE)
    s.d.ellipse([(x - 1, y - 1), (x + 1, y + 1)], fill=hexc("#4a5a70"))


def ghost_flame(s, x0, x1, y, h):
    w = x1 - x0
    s.d.polygon([(x0, y), (x0 + w // 4, y - h * 2 // 3), (x0 + w // 2, y - h), (x0 + w * 3 // 4, y - h // 2), (x1, y)], fill=GHOST)
    s.d.polygon([(x0 + w // 3, y), (x0 + w // 2, y - h // 2), (x1 - w // 3, y)], fill=GHOST_HOT)


def skull(s, x, y, w=9):
    s.e(x, y, x + w, y + w * 4 // 5, BONE).r(x + w // 4, y + w * 3 // 5, x + w * 3 // 4, y + w, BONE)
    s.d.point([(x + 2, y + w // 3), (x + w - 3, y + w // 3)], fill=OUT)


# ------------------------------------------------------------------ 1: the border marker
@item(30, 56)
def border_marker(s):
    """The marker stone of the March, the Eye cut in it over the old king's line; the top split off by frost."""
    s.r(4, 50, 26, 55, STONE)
    s.p([(6, 50), (6, 12), (12, 4), (20, 8), (24, 4), (24, 50)], STONE)
    eye_mark(s, 15, 22, 5)
    for y in (32, 37, 42):
        s.d.line([(10, y), (20, y)], fill=hexc("#3e3848"))


@item(30, 82)
def propped_sentry(s):
    """A dead warden's armour propped on a stake at the old line, still facing the Abyss, the azure tabard in rags."""
    s.r(14, 30, 16, 81, WOOD).r(8, 78, 22, 81, EARTH)
    s.p([(6, 30), (24, 30), (22, 56), (8, 56)], IRON)
    s.p([(8, 34), (22, 34), (20, 60), (16, 54), (12, 62), (10, 54)], AZURE)
    s.l([(6, 32), (2, 50)], IRON, 2).l([(24, 32), (28, 48)], IRON, 2)
    s.e(9, 14, 21, 30, IRON).r(11, 22, 19, 24, hexc("#141018"))
    s.l([(28, 4), (28, 76)], WOOD, 1)
    s.p([(26, 4), (28, 0), (30, 4), (28, 8)], IRON)


@item(66, 30)
def horse_skeleton(s):
    """A warden's horse where it fell, the ribs picked clean, a rusted bit still in its jaw."""
    s.l([(10, 24), (48, 20)], BONE, 2)
    for x in range(16, 46, 5):
        s.l([(x, 21), (x - 2, 29)], BONE, 1)
    s.p([(48, 18), (58, 14), (66, 20), (60, 24), (50, 24)], BONE)
    s.r(60, 20, 64, 22, RUST)
    s.l([(12, 24), (2, 29)], BONE, 1).l([(20, 26), (24, 29)], BONE, 1)


# ------------------------------------------------------------------ 2: the trenches
@item(70, 34)
def gabion_row(s):
    """Wicker baskets packed with earth, the wardens' breastwork, sagging and split."""
    for i, x in enumerate((0, 18, 36, 52)):
        h = 26 + (i % 2) * 6
        s.r(x, 33 - h, x + 16, 33, WICKER)
        s.e(x, 31 - h, x + 16, 37 - h, EARTH)
        for y in range(36 - h, 33, 4):
            s.d.line([(x + 1, y), (x + 15, y)], fill=hexc("#3e3426"))
    s.p([(52, 33), (56, 20), (66, 18), (70, 33)], EARTH)


@item(40, 70)
def trench_ladder(s):
    """A ladder left leaning on a gabion where the last of them climbed out to meet the dark."""
    s.r(24, 40, 40, 69, WICKER).e(24, 38, 40, 44, EARTH)
    s.l([(2, 69), (22, 6)], WOOD, 2).l([(10, 69), (30, 8)], WOOD, 2)
    for k in range(1, 9):
        y = 69 - k * 7
        x = 2 + (69 - y) * 20 // 63
        s.l([(x, y), (x + 8, y)], WOOD, 1)


@item(36, 30)
def spade_heap(s):
    """Spades and picks thrown down in a heap by the diggers, the hafts grey, the blades rust."""
    s.l([(2, 26), (30, 6)], WOOD, 1).p([(28, 2), (36, 4), (32, 12)], RUST)
    s.l([(4, 10), (34, 26)], WOOD, 1).p([(0, 6), (6, 4), (8, 12)], RUST)
    s.l([(8, 29), (24, 14)], WOOD, 1).p([(22, 10), (30, 12), (24, 18)], IRON)
    s.p([(0, 29), (10, 24), (30, 24), (36, 29)], EARTH)


# ------------------------------------------------------------------ 3: the palisade
@item(40, 26)
def stake_bundle(s):
    """A bundle of sharpened stakes for the palisade, never set: bound with rope, rotted grey."""
    for y in (6, 11, 16, 21):
        s.p([(0, y), (32, y - 1), (40, y + 2), (32, y + 4), (0, y + 4)], WOOD)
    s.r(10, 4, 13, 25, CRIMSON).r(24, 3, 27, 25, CRIMSON)


@item(56, 34)
def spiked_barricade(s):
    """A barricade of crossed spikes on a log, set across the road against the things that came up the hill."""
    s.e(0, 18, 56, 26, WOOD)
    for x in (6, 18, 30, 42):
        s.l([(x, 33), (x + 12, 0)], WOOD, 2).l([(x + 12, 33), (x, 0)], WOOD, 2)


@item(50, 70)
def broken_palisade_gate(s):
    """A gate of the palisade torn half off its post, hanging by one rusted hinge, its stakes snapped."""
    s.r(2, 0, 8, 69, WOOD).r(0, 64, 10, 69, EARTH)
    for i, x in enumerate((10, 17, 24, 31, 38)):
        top = 14 + (i * 7) % 15
        s.p([(x, 69 - i * 3), (x, top), (x + 3, top - 4), (x + 6, top), (x + 6, 69 - i * 3)], WOOD)
    s.l([(10, 30), (44, 40)], WOOD, 2).r(6, 26, 12, 30, RUST)


# ------------------------------------------------------------------ 4: the siege line
@item(110, 90)
def trebuchet_wreck(s):
    """The besiegers' trebuchet, burnt and broken: the frame still stands, the arm snapped across it, the sling rotted."""
    s.r(0, 82, 110, 89, WOOD)
    s.l([(14, 82), (40, 22)], WOOD, 3).l([(66, 82), (40, 22)], WOOD, 3)
    s.l([(44, 82), (70, 30)], WOOD, 3).l([(96, 82), (70, 30)], WOOD, 3)
    s.l([(40, 24), (70, 30)], WOOD, 2)
    s.l([(52, 28), (100, 4)], WOOD, 3).l([(52, 28), (30, 62)], WOOD, 3)
    s.r(22, 58, 40, 76, STONE)
    s.l([(100, 4), (106, 22)], RUST, 1)


@item(40, 24)
def stone_shot_pile(s):
    """Round stones the trebuchet threw, gathered into a heap by the dead garrison to throw back."""
    for x, y, w in ((0, 12, 12), (10, 12, 12), (20, 12, 12), (29, 13, 11), (5, 3, 11), (15, 2, 12), (25, 4, 10)):
        s.e(x, y, x + w, y + w - 1, STONE)


@item(70, 20)
def siege_ladder(s):
    """A besiegers' scaling ladder lying where it was thrown down off the wall, three rungs broken."""
    s.l([(0, 8), (70, 4)], WOOD, 2).l([(0, 18), (70, 14)], WOOD, 2)
    for x in range(6, 66, 8):
        if x not in (30, 38, 46):
            s.l([(x, 8), (x, 17)], WOOD, 1)
    s.r(66, 0, 70, 6, IRON)


# ------------------------------------------------------------------ 5: the dead garrison's camp
@item(34, 34)
def ghost_campfire(s):
    """A campfire of the dead garrison: logs that never burn down, the flame cold and pale blue."""
    for x in (0, 7, 21, 28):
        s.e(x, 26, x + 6, 33, STONE)
    s.l([(4, 32), (26, 22)], WOOD, 2).l([(30, 32), (8, 22)], WOOD, 2)
    ghost_flame(s, 8, 26, 26, 24)


@item(60, 50)
def torn_tent(s):
    """A wardens' tent on its poles, the azure canvas torn down one side, the Eye on its flap faded grey."""
    s.l([(30, 2), (30, 49)], WOOD, 2)
    s.p([(30, 4), (4, 49), (56, 49)], AZURE)
    s.p([(30, 4), (44, 22), (40, 38), (48, 49), (56, 49)], CROW)
    s.p([(24, 49), (30, 26), (36, 49)], CROW)
    eye_mark(s, 18, 34, 4)
    s.l([(4, 49), (0, 49)], WOOD, 1)


@item(36, 40)
def shield_stack(s):
    """Round shields stacked against each other by the fire, each with the Eye on it, ready for a muster that won't come."""
    for x, y in ((0, 8), (12, 4), (22, 10)):
        s.e(x, y, x + 16, y + 30, AZURE)
        s.e(x + 5, y + 11, x + 11, y + 19, IRON)
    eye_mark(s, 20, 19, 4)


# ------------------------------------------------------------------ 6: the wardens' graves
@item(70, 40)
def sword_graves(s):
    """A row of graves on the slope, each marked by its warden's sword driven in point-down, a helm on one."""
    for i, x in enumerate((6, 22, 38, 54)):
        s.e(x - 6, 32, x + 8, 39, EARTH)
        h = 26 - (i % 2) * 4
        s.r(x, 36 - h, x + 2, 36, IRON).r(x - 4, 40 - h, x + 6, 42 - h, IRON)
        s.r(x, 33 - h, x + 2, 40 - h, WOOD).e(x - 1, 30 - h, x + 3, 34 - h, IRON)
    s.e(36, 14, 46, 22, IRON)


@item(30, 34)
def helm_cairn(s):
    """A cairn of stones with a warden's helm set on top, for one they never found to bury."""
    for x, y, w in ((0, 22, 12), (10, 22, 12), (20, 23, 10), (4, 13, 11), (15, 13, 11)):
        s.e(x, y, x + w, y + w - 1, STONE)
    s.p([(8, 14), (10, 4), (15, 1), (20, 4), (22, 14)], IRON)
    s.r(10, 8, 20, 10, hexc("#141018"))


@item(56, 30)
def fallen_bearer(s):
    """The standard bearer who went down at the graves, bones still round the pole, the azure standard under them."""
    s.l([(2, 26), (56, 20)], WOOD, 2)
    s.p([(30, 22), (48, 20), (50, 29), (34, 29)], AZURE)
    skull(s, 6, 14, 10)
    s.l([(14, 22), (28, 24)], BONE, 2)
    for x in (16, 20, 24):
        s.l([(x, 20), (x + 1, 27)], BONE, 1)


# ------------------------------------------------------------------ 7: the crow fields
@item(40, 56)
def crow_stump(s):
    """A dead oak's stump the crows have taken, three of them on it, watching the road."""
    s.p([(2, 55), (6, 30), (10, 18), (16, 12), (26, 14), (32, 26), (36, 55)], WOOD)
    s.l([(28, 20), (40, 10)], WOOD, 2)
    for x, y in ((12, 4), (24, 6), (34, 0)):
        s.e(x, y + 3, x + 8, y + 10, CROW).e(x + 5, y, x + 10, y + 5, CROW)
        s.d.point([(x + 9, y + 2)], fill=hexc("#cfc6b4"))


@item(80, 36)
def barded_horse(s):
    """A destrier fallen in its crimson barding, the cloth rotted to rags over the ribs, crows at it."""
    s.e(10, 10, 60, 32, CRIMSON)
    s.p([(56, 14), (72, 8), (80, 16), (72, 22), (60, 24)], BONE)
    s.l([(18, 30), (8, 35)], BONE, 2).l([(48, 30), (56, 35)], BONE, 2)
    s.p([(24, 14), (40, 12), (44, 24), (30, 28), (22, 22)], CROW)              # the barding rotted through here
    for x in (27, 32, 37):
        s.l([(x, 15), (x - 1, 24)], BONE, 1)
    s.e(30, 2, 38, 9, CROW).e(35, 0, 40, 5, CROW)


@item(40, 22)
def picked_armour(s):
    """A breastplate and greaves lying open on the ground, emptied by the crows long ago."""
    s.p([(2, 21), (4, 6), (18, 4), (22, 21)], IRON)
    s.d.line([(12, 6), (12, 20)], fill=hexc("#332f3a"))
    s.p([(26, 21), (28, 12), (34, 12), (36, 21)], IRON)
    s.r(30, 14, 34, 21, hexc("#141018"))


# ------------------------------------------------------------------ 8: the fort's approach
@item(80, 50)
def fallen_portcullis(s):
    """The fort's outer portcullis fallen flat on the approach, its spikes up, grass through its grid."""
    s.p([(0, 49), (8, 30), (80, 30), (74, 49)], CROW)
    for x in range(4, 80, 9):
        s.l([(x, 49), (x + 6, 30)], IRON, 2)
        s.p([(x + 5, 30), (x + 6, 24), (x + 8, 30)], IRON)
    for y in (36, 43):
        s.l([(2, y), (78, y)], IRON, 1)


@item(70, 40)
def drawbridge_wreck(s):
    """The drawbridge, its chains cut, fallen into the dry ditch and broken across the middle."""
    s.p([(0, 39), (2, 20), (30, 14), (34, 39)], WOOD)
    s.p([(36, 39), (40, 18), (70, 26), (68, 39)], WOOD)
    for x in (8, 16, 24, 46, 56):
        s.d.line([(x, 18), (x, 38)], fill=hexc("#363028"))
    s.r(2, 22, 6, 26, IRON).l([(4, 22), (0, 8)], IRON, 1)


@item(46, 26)
def murder_stones(s):
    """Stones dropped from the gatehouse on whoever came through, lying where they fell, one still on a helm."""
    for x, y, w in ((0, 12, 14), (14, 8, 16), (30, 12, 14), (8, 2, 10)):
        s.p([(x, y + w), (x + 2, y + 2), (x + w // 2, y), (x + w, y + 3), (x + w, y + w)], STONE)
    s.p([(30, 25), (33, 20), (38, 18), (43, 20), (46, 25)], IRON)


# ------------------------------------------------------------------ 9: the walls
@item(80, 60)
def rampart_chunk(s):
    """A piece of the fort's wall come down whole, its battlements still on it, lying tilted in the field."""
    s.p([(0, 59), (6, 20), (70, 12), (80, 59)], STONE)
    for x in range(8, 70, 12):
        s.p([(x, 19 - x // 12), (x, 10 - x // 12), (x + 7, 9 - x // 12), (x + 7, 18 - x // 12)], STONE)
    for y in (30, 42):
        for x in range(8, 72, 14):
            s.d.line([(x, y - x // 12), (x + 9, y - (x + 9) // 12)], fill=hexc("#3e3848"))
            s.d.line([(x + 11, y - x // 12 + 2), (x + 11, y - x // 12 + 9)], fill=hexc("#3e3848"))


@item(56, 40)
def wall_stair(s):
    """A flight of the wall's stair left standing by itself, going up to nothing."""
    for k in range(6):
        s.r(k * 8, 39 - (k + 1) * 6, 56, 39, STONE)
    s.r(0, 34, 56, 39, STONE)


@item(26, 56)
def ghost_brazier(s):
    """A signal brazier from the wall, set back up by the dead; it burns their cold blue fire for a muster no one answers."""
    s.l([(4, 55), (13, 26), (22, 55)], IRON, 2).l([(13, 26), (13, 55)], IRON, 2)
    s.p([(2, 18), (24, 18), (20, 28), (6, 28)], IRON)
    ghost_flame(s, 5, 21, 18, 16)


# ------------------------------------------------------------------ 10: before the last fort
@item(34, 100)
def march_banner(s):
    """The banner of the March on its pole before the last fort: azure gone grey, crimson border, the Eye barely there."""
    s.r(3, 0, 6, 99, WOOD).r(0, 94, 10, 99, STONE)
    s.r(6, 6, 32, 9, WOOD)
    s.p([(6, 9), (32, 9), (32, 50), (26, 44), (22, 56), (16, 46), (6, 58)], CRIMSON)
    s.p([(9, 9), (29, 9), (29, 44), (24, 40), (20, 50), (15, 42), (9, 50)], AZURE)
    eye_mark(s, 19, 24, 6)


@item(40, 40)
def war_drum(s):
    """The garrison's war drum on its stand, the skin split, the sticks laid across it."""
    s.l([(6, 39), (12, 22)], WOOD, 2).l([(34, 39), (28, 22)], WOOD, 2)
    s.r(4, 8, 36, 28, CRIMSON).e(4, 4, 36, 12, BONE)
    s.d.line([(14, 6), (24, 10)], fill=hexc("#6a6250"))
    for x in range(6, 34, 8):                                                   # the lacing, in short Vs
        s.d.line([(x, 13), (x + 4, 19), (x + 8, 13)], fill=hexc("#a0967e"))
        s.d.line([(x, 27), (x + 4, 21), (x + 8, 27)], fill=hexc("#a0967e"))
    s.l([(8, 4), (30, 0)], WOOD, 1)


@item(60, 60)
def spear_line(s):
    """A line of spears planted butt-down, points to the Abyss: the last order the Marshal gave, still being kept."""
    s.r(0, 56, 60, 59, EARTH)
    for i, x in enumerate(range(4, 58, 9)):
        lean = 4 + (i % 3)
        s.l([(x, 58), (x + lean, 6 + (i % 2) * 6)], WOOD, 1)
        s.p([(x + lean - 2, 8 + (i % 2) * 6), (x + lean, (i % 2) * 6), (x + lean + 2, 8 + (i % 2) * 6)], IRON)


# ------------------------------------------------------------------ small things
@item(14, 6)
def arrowheads(s):
    for x in (0, 5, 10):
        s.p([(x, 5), (x + 2, 0), (x + 4, 5)], RUST)


@item(22, 6)
def broken_spear(s):
    s.l([(0, 4), (16, 2)], WOOD, 1).p([(16, 0), (22, 2), (16, 4)], IRON)


@item(12, 6)
def crow_feathers(s):
    s.p([(0, 5), (6, 1), (8, 3)], CROW).p([(5, 5), (12, 2), (11, 5)], CROW)


@item(14, 10)
def dented_helm(s):
    s.p([(0, 9), (2, 3), (7, 0), (12, 3), (14, 9)], IRON)
    s.r(3, 5, 11, 6, hexc("#141018"))


@item(16, 6)
def rat_bones(s):
    s.l([(0, 4), (10, 2)], BONE, 1).e(10, 0, 16, 5, BONE)


@item(16, 8)
def torn_pennant(s):
    s.p([(0, 7), (2, 1), (16, 3), (10, 5), (14, 7)], AZURE)


@item(12, 10)
def old_boot(s):
    s.p([(2, 0), (7, 0), (7, 6), (12, 7), (12, 10), (2, 10)], RUST)


@item(10, 8)
def mail_scrap(s):
    s.p([(0, 7), (2, 1), (8, 0), (10, 7)], IRON)
    s.d.point([(3, 3), (6, 3), (4, 5), (7, 5)], fill=hexc("#332f3a"))


@item(10, 10)
def shield_boss(s):
    s.e(0, 2, 10, 10, IRON).e(3, 4, 7, 8, RUST)


@item(16, 6)
def sling_stones(s):
    for x in (0, 6, 11):
        s.e(x, 1, x + 5, 6, STONE)


@item(14, 8)
def lost_gauntlet(s):
    s.p([(0, 7), (2, 2), (8, 0), (14, 3), (12, 7)], IRON)


@item(12, 8)
def ration_tin(s):
    s.r(0, 2, 12, 8, RUST).r(1, 1, 11, 3, IRON)


@item(14, 6)
def grave_flowers(s):
    s.l([(2, 5), (4, 1)], EARTH, 1)
    s.d.point([(4, 0), (9, 1)], fill=hexc("#8a9cb4"))
    s.l([(8, 5), (9, 2)], EARTH, 1)


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "March", "*.png")):
        if os.path.basename(old)[:-4] not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        save(img, f"Backgrounds/Scenes/March/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#1e1a24").save(os.path.join(ROOT, "Art", "Previews", "march_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
