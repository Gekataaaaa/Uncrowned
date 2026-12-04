"""
Throne of the Eyeless (1-5), what lies in its ten locations. The last climb of the Abyss to the Eyeless Sovereign:
a hall grown out of the rock, walls of flesh set with the eyes he took from everyone thrown down, columns of
vertebrae, chandeliers of eyes, candles on skulls. His courtiers wear bone masks studded with other people's eyes and
carry more to him on trays; the lidless eyes fly loose. So: the taking, keeping and serving of eyes, the court's
furniture, the bones of those who gave them. Every big object stands in ONE location and nowhere else (no fallen
chandelier: Etheraion has it; no bone totem, no lectern, no gibbet: earlier zones have them).
Palette: flesh crimson, bone, bruised purple stone, dark wood; warm only in candle flames, red in the pupils.

Writes Assets/Resources/Art/Backgrounds/Scenes/Eyes/<name>.png and Art/Previews/eyes_scenes.png.
Run:  python Tools/ArtGen/eyes_scenes.py
"""
import glob
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P, on_stand

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
FLESH = ramp("#9a3450", "#6e1d33", "#4a1630")
DFLESH = ramp("#5e1c36", "#421428", "#2a0e1c")
BONE = ramp("#d8ccb0", "#a89878", "#6e6050")
WHITE = ramp("#fff6e0", "#e0d0b8", "#a89878")      # the white of an eye
STONE = ramp("#5e4e6a", "#3e3046", "#2a2030")      # bruised purple stone of the hall
PALE = ramp("#9a8ca4", "#6a5e78", "#443a50")       # the old kingdom's carved stone, thrown down here
WOOD = ramp("#6a4a4e", "#4a3238", "#30202a")
IRON = ramp("#7a7486", "#4e4a5a", "#302c3a")
BRASS = ramp("#c8a860", "#8e7440", "#5a4826")
CLOTH = ramp("#7e2c40", "#561c2e", "#36121e")      # court crimson
BRINE = ramp("#7a3e56", "#562a40", "#381a2c")      # the wine-dark brine eyes are kept in
WAX = ramp("#f0e4c8", "#c8b898", "#8e806a")
GLASS = ramp("#8a8aa0", "#5e5e78", "#3e3e54")
RED, DARK = hexc("#ff2b4e"), hexc("#2a1420")
FIRE, HOT = hexc("#ffb03a"), hexc("#fff0a0")

ITEMS = {}
SCALE = 0.58
SIZES = dict(beast_ribcage=0.62, chandelier_winch=0.62, skull_candelabra=0.6, eye_banner=0.6, vein_pillar=0.62)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def eye(s, x, y, r=4, red=None):
    """One stolen eye: the white, the pupil looking somewhere; red now and then."""
    s.e(x - r, y - r * 2 // 3, x + r, y + r * 2 // 3, WHITE)
    p = max(1, r // 2)
    col = RED if (red if red is not None else (x * 7 + y * 3) % 3 == 0) else DARK
    s.d.ellipse([(x - p, y - p + 1), (x + p - 1, y + p - 1)], fill=col)


def skull(s, x, y, w=10):
    """A skull facing out, its sockets empty: the eyes went to the Sovereign."""
    s.e(x, y, x + w, y + w * 4 // 5, BONE).r(x + w // 4, y + w * 3 // 5, x + w * 3 // 4, y + w, BONE)
    s.d.ellipse([(x + 2, y + w // 3), (x + w // 2 - 1, y + w // 3 + 2)], fill=OUT)
    s.d.ellipse([(x + w // 2 + 1, y + w // 3), (x + w - 2, y + w // 3 + 2)], fill=OUT)


def flame(s, x, y):
    s.d.point([(x, y - 1), (x + 1, y - 1)], fill=FIRE)
    s.d.point([(x, y - 2), (x, y)], fill=HOT)


# ------------------------------------------------------------------ 1: the threshold, where the flesh begins on the rock
@item(70, 52)
def flesh_boulder(s):
    """A boulder of the Abyss half swallowed: the flesh has crept up it from the floor and set its eyes in it."""
    s.p([(2, 51), (6, 20), (22, 6), (46, 4), (64, 18), (68, 51)], STONE)
    s.p([(0, 51), (4, 34), (14, 28), (20, 16), (32, 22), (40, 30), (52, 26), (62, 36), (70, 51)], FLESH)
    for x, y, r in ((14, 38, 4), (28, 30, 5), (44, 38, 4), (56, 44, 3), (22, 46, 3), (36, 46, 3)):
        eye(s, x, y, r)


@item(36, 92)
def blinded_statue(s):
    """A king of the old kingdom carved in stone, thrown down with the rest; the Sovereign had even its eyes chiselled out."""
    s.r(2, 82, 34, 91, PALE).r(6, 76, 30, 82, PALE)
    s.p([(10, 76), (8, 40), (12, 30), (24, 30), (28, 40), (26, 76)], PALE)
    s.l([(10, 38), (4, 56)], PALE, 3).l([(26, 38), (30, 50)], PALE, 3)
    s.e(12, 12, 24, 30, PALE)
    s.p([(11, 14), (12, 6), (15, 11), (18, 4), (21, 11), (24, 6), (25, 14)], PALE)
    s.d.rectangle([(14, 19), (16, 21)], fill=OUT)
    s.d.rectangle([(20, 19), (22, 21)], fill=OUT)
    s.p([(26, 76), (30, 66), (33, 76)], PALE)                       # a broken-off hand at its feet


@item(34, 30)
def eye_basket(s):
    """A courtier's basket left at the threshold, heaped with eyes still to be carried up."""
    s.p([(2, 12), (32, 12), (28, 29), (6, 29)], WOOD)
    for y in (17, 22):
        s.d.line([(5, y), (29, y)], fill=hexc("#30202a"))
    s.e(4, 6, 30, 16, FLESH)
    for x, y in ((9, 9), (16, 7), (23, 9), (13, 12), (20, 12)):
        eye(s, x, y, 3)


# ------------------------------------------------------------------ 2: the gallery of watchers
@item(52, 66)
def jar_shelf(s):
    """A shelf of glass jars, an eye in brine in every one, each jar labelled with nothing: names don't matter here."""
    s.r(2, 2, 6, 65, WOOD).r(46, 2, 50, 65, WOOD)
    for y in (22, 44, 62):
        s.r(2, y, 50, y + 3, WOOD)
    for row, y in enumerate((22, 44)):
        for i, x in enumerate((9, 21, 33)):
            s.r(x, y - 14, x + 9, y - 1, GLASS).r(x + 1, y - 10, x + 8, y - 2, BRINE).r(x + 2, y - 16, x + 7, y - 14, WOOD)
            eye(s, x + 4, y - 6, 3, red=(row + i) % 2 == 0)


@item(40, 52)
def gouging_chair(s):
    """A high-backed chair with straps at the arms and a rest for the head. Nobody sat in it twice."""
    s.r(4, 2, 9, 51, WOOD).r(30, 24, 34, 51, WOOD)
    s.r(4, 28, 34, 33, WOOD).r(2, 2, 11, 10, WOOD)
    s.r(6, 12, 9, 26, CLOTH)
    for x in (10, 24):
        s.r(x, 24, x + 6, 26, WOOD)
    s.r(14, 22, 20, 24, IRON).r(26, 22, 32, 24, IRON)
    s.e(28, 44, 40, 51, IRON)                                        # the bowl beside it


@item(54, 40)
def specimen_table(s):
    """A long table with tongs, a little knife, an eye on a dish, and a lamp of skull fat."""
    s.r(0, 12, 54, 16, WOOD).r(3, 16, 7, 39, WOOD).r(47, 16, 51, 39, WOOD)
    s.e(10, 8, 22, 13, BRASS)
    eye(s, 16, 8, 3, red=True)
    s.l([(26, 11), (36, 7)], IRON, 1).l([(26, 11), (36, 10)], IRON, 1)
    skull(s, 40, 2, 9)
    flame(s, 44, 1)


# ------------------------------------------------------------------ 3: the spine colonnade
@item(80, 26)
def fallen_vertebrae(s):
    """A column of the colonnade came down: its vertebrae lie along the floor where they rolled."""
    for x, y, w in ((0, 10, 16), (17, 12, 15), (32, 9, 17), (52, 13, 14), (68, 14, 12)):
        s.e(x, y, x + w, y + 12, BONE)
        s.r(x + w // 2 - 2, y - 4, x + w // 2 + 2, y + 1, BONE)
        s.d.line([(x + 2, y + 6), (x + w - 2, y + 6)], fill=hexc("#6e6050"))


@item(40, 100)
def skull_candelabra(s):
    """A candle stand as tall as a man, its branches ending in skulls, a candle burning on each crown."""
    s.r(18, 20, 22, 92, BONE).r(8, 92, 32, 99, BONE)
    s.l([(20, 40), (6, 30)], BONE, 2).l([(20, 40), (34, 30)], BONE, 2).l([(20, 64), (8, 54)], BONE, 2).l([(20, 64), (32, 54)], BONE, 2)
    for x, y in ((1, 20), (29, 20), (3, 44), (27, 44), (15, 10)):
        skull(s, x, y, 10)
        s.r(x + 4, y - 6, x + 6, y, WAX)
        flame(s, x + 5, y - 8)


@item(42, 62)
def mask_rack(s):
    """The courtiers' rack: bone masks hung on pegs, the eyes set in them looking every way."""
    s.r(2, 4, 6, 61, WOOD).r(36, 4, 40, 61, WOOD).r(2, 4, 40, 8, WOOD).r(0, 58, 42, 61, WOOD)
    for x, y in ((9, 12), (23, 12), (9, 34), (23, 34)):
        s.e(x, y, x + 11, y + 15, BONE)
        eye(s, x + 3, y + 6, 2, red=False)
        eye(s, x + 8, y + 5, 2, red=True)
        eye(s, x + 6, y + 11, 2, red=False)


# ------------------------------------------------------------------ 4: the hall of chandeliers
@item(56, 76)
def chandelier_winch(s):
    """The windlass that lowers the eye chandeliers to be filled: a frame over it, the rope over a pulley and down to
    an empty hook, the chandelier itself up in the dark."""
    s.r(4, 68, 52, 75, STONE)
    s.r(6, 4, 10, 68, WOOD).r(46, 4, 50, 68, WOOD).r(4, 2, 52, 7, WOOD)
    s.e(14, 36, 32, 54, WOOD).e(19, 41, 27, 49, IRON)
    s.e(36, 6, 44, 14, IRON)
    s.l([(28, 38), (38, 10)], BONE, 1).l([(43, 12), (43, 46)], BONE, 1)
    s.l([(43, 46), (43, 50), (40, 52)], IRON, 1)
    s.l([(30, 54), (40, 62)], WOOD, 2)


@item(22, 48)
def eye_lantern(s):
    """A cage lantern of bone, an eye inside it for a flame: the hall's lamps see as well as light."""
    s.l([(11, 0), (11, 10)], IRON, 1)
    s.p([(3, 18), (11, 10), (19, 18)], BONE)
    s.r(3, 18, 19, 42, hexc("#1a0e16")).r(2, 42, 20, 46, BONE)
    for x in (3, 9, 13, 19):
        s.r(x, 18, x + 1, 42, BONE)
    eye(s, 11, 30, 4, red=True)


@item(32, 70)
def eye_cage(s):
    """A birdcage on a stand. Inside, a lidless eye with skin wings, kept like a pet; the door is open now."""
    s.r(14, 30, 17, 66, IRON).r(6, 64, 26, 69, IRON)
    s.e(4, 0, 28, 14, IRON)
    s.r(4, 7, 28, 30, hexc("#1a0e16"))
    for x in (4, 10, 16, 22, 27):
        s.r(x, 7, x + 1, 30, IRON)
    s.r(2, 28, 30, 31, IRON)
    s.p([(8, 18), (12, 14), (14, 20)], DFLESH).p([(24, 18), (20, 14), (18, 20)], DFLESH)
    eye(s, 16, 20, 4, red=True)


# ------------------------------------------------------------------ 5: the courtiers' antechamber
@item(56, 46)
def tray_sideboard(s):
    """The sideboard the courtiers fill their trays at: silver trays stacked, one ready, heaped with eyes."""
    s.r(0, 16, 56, 22, WOOD).r(2, 22, 54, 45, WOOD)
    s.r(6, 26, 26, 41, hexc("#30202a")).r(30, 26, 50, 41, hexc("#30202a"))
    for y in (12, 9, 6):
        s.e(34, y, 54, y + 4, IRON)
    s.e(2, 10, 28, 16, BRASS)
    s.e(6, 4, 24, 13, FLESH)
    for x, y in ((10, 8), (16, 6), (21, 9)):
        eye(s, x, y, 3)


@item(34, 50)
def kneeling_husk(s):
    """A courtier's robe still kneeling on the floor, the mask fallen forward, nothing left inside them."""
    s.p([(2, 49), (6, 26), (14, 12), (24, 14), (30, 30), (32, 49)], CLOTH)
    s.p([(14, 12), (20, 6), (26, 14)], CLOTH)
    s.e(22, 38, 34, 50, BONE)
    eye(s, 26, 43, 2, red=False)
    eye(s, 31, 45, 2, red=True)


@item(26, 56)
def mask_pedestal(s):
    """The chief courtier's mask on its own pedestal: more eyes than face."""
    s.r(8, 32, 18, 55, STONE).r(4, 50, 22, 55, STONE).r(5, 30, 21, 34, STONE)
    s.e(3, 2, 23, 30, BONE)
    for x, y, r in ((8, 10, 3), (17, 9, 3), (13, 17, 3), (7, 22, 2), (19, 22, 2), (13, 26, 2)):
        eye(s, x, y, r)


# ------------------------------------------------------------------ 6: the vats, where the eyes are kept
@item(60, 50)
def eye_vat(s):
    """A great stone vat of brine, eyes floating in it, a ladder up its side for the ones who stir."""
    s.p([(4, 14), (56, 14), (52, 49), (8, 49)], STONE)
    s.r(2, 10, 58, 15, STONE)
    s.r(6, 11, 54, 14, BRINE)
    for x in (12, 22, 32, 44):
        eye(s, x, 11, 3, red=x == 32)
    s.l([(60, 49), (54, 16)], WOOD, 1)
    s.l([(52, 30), (58, 30)], WOOD, 1).l([(53, 40), (59, 40)], WOOD, 1)


@item(60, 30)
def sorting_trough(s):
    """A trough on trestles where the eyes are sorted: the good ones to the vats, the red ones to the throne."""
    s.r(2, 8, 58, 16, WOOD).r(4, 9, 56, 13, BRINE)
    s.l([(6, 16), (2, 29)], WOOD, 2).l([(10, 16), (14, 29)], WOOD, 2).l([(50, 16), (46, 29)], WOOD, 2).l([(54, 16), (58, 29)], WOOD, 2)
    for x in (12, 20, 30, 42, 50):
        eye(s, x, 10, 3, red=x in (20, 50))


@item(44, 40)
def brine_barrels(s):
    """Barrels of brine for the vats, one stove in and leaking dark."""
    s.e(0, 10, 22, 39, WOOD).r(0, 18, 22, 20, IRON).r(0, 30, 22, 32, IRON)
    s.e(20, 22, 44, 39, WOOD)
    s.e(26, 26, 38, 36, BRINE)
    s.p([(18, 39), (30, 36), (44, 39)], BRINE)


# ------------------------------------------------------------------ 7: the ossuary of candles
@item(56, 56)
def skull_altar(s):
    """A block altar walled with skulls, candles stuck on every crown, the wax run down over their empty eyes."""
    s.r(2, 22, 54, 55, STONE).r(0, 18, 56, 23, STONE)
    for x, y in ((6, 28), (18, 28), (30, 28), (42, 28), (12, 41), (24, 41), (36, 41)):
        skull(s, x, y, 9)
    for x in (8, 22, 36, 48):
        s.r(x, 10, x + 2, 18, WAX)
        flame(s, x + 1, 8)


@item(50, 40)
def wax_mound(s):
    """A hill of melted candle wax, years of it, the skulls it grew over showing through."""
    s.p([(0, 39), (6, 22), (16, 10), (28, 6), (40, 14), (48, 26), (50, 39)], WAX)
    skull(s, 10, 22, 10)
    skull(s, 30, 16, 9)
    for x, y in ((22, 8), (38, 14)):
        s.r(x, y - 6, x + 2, y, WAX)
        flame(s, x + 1, y - 8)


@item(40, 66)
def skull_niches(s):
    """A stele of niches cut for the ossuary, a skull in each, set up where the Sovereign could count them."""
    s.r(14, 40, 26, 62, STONE).r(6, 60, 34, 65, STONE)
    s.e(0, 0, 40, 12, STONE).r(0, 6, 40, 42, STONE)
    for x, y in ((3, 6), (21, 6), (3, 24), (21, 24)):
        s.r(x, y, x + 16, y + 16, hexc("#1a0e16"))
        skull(s, x + 3, y + 3, 10)


# ------------------------------------------------------------------ 8: the rib passage
@item(100, 70)
def beast_ribcage(s):
    """The ribcage of something huge that died down here, lying on its side over the road: the spine along the top,
    the ribs curving down to the floor."""
    s.r(0, 64, 100, 69, STONE)
    for k, x in enumerate((8, 22, 36, 50, 64, 78)):
        top = 10 + abs(k - 2.5) * 4
        s.l([(x + 4, int(top)), (x - 4, int(top) + 18), (x - 2, 44), (x + 6, 66)], BONE, 3)
    for k, x in enumerate(range(6, 92, 8)):
        y = int(6 + abs(x - 46) / 46 * 10)
        s.e(x, y, x + 9, y + 7, BONE)


@item(30, 56)
def heart_shrine(s):
    """A dried heart on a bone stand, offered by someone who had no eyes left to give."""
    s.r(13, 22, 17, 52, BONE).r(6, 50, 24, 55, BONE)
    s.l([(15, 26), (6, 18)], BONE, 1).l([(15, 26), (24, 18)], BONE, 1)
    s.p([(6, 8), (10, 2), (15, 6), (20, 2), (24, 8), (15, 22)], DFLESH)
    s.l([(15, 6), (12, 0)], DFLESH, 1)


@item(30, 96)
def vein_pillar(s):
    """A growth of flesh standing up out of the floor like a pillar, veins swelling over it, its tip curled shut like
    a lid; eyes open in it as you pass."""
    s.p([(0, 95), (4, 70), (3, 44), (7, 20), (12, 8), (20, 4), (26, 10), (22, 22), (25, 46), (24, 72), (28, 95)], FLESH)
    s.p([(12, 8), (20, 4), (26, 10), (18, 12)], DFLESH)
    s.l([(9, 94), (11, 62), (8, 34), (12, 14)], DFLESH, 1)
    s.l([(19, 94), (17, 66), (20, 38), (18, 16)], DFLESH, 1)
    for x, y in ((15, 28), (14, 54), (15, 80)):
        eye(s, x, y, 4)


# ------------------------------------------------------------------ 9: the processional
@item(30, 100)
def eye_banner(s):
    """The Sovereign's banner on its pole: crimson, one great eye sewn on it, the stitching of its lashes."""
    s.r(3, 0, 6, 99, WOOD).r(0, 94, 10, 99, STONE)
    s.r(6, 6, 28, 10, WOOD)
    s.p([(6, 10), (28, 10), (28, 60), (17, 52), (6, 60)], CLOTH)
    eye(s, 17, 30, 7, red=True)


@item(26, 60)
def eye_censer(s):
    """A censer on three legs that burnt something sweet to cover the smell of the vats."""
    s.l([(4, 59), (13, 32), (22, 59)], BRASS, 1).l([(13, 32), (13, 59)], BRASS, 1)
    s.e(3, 18, 23, 34, BRASS).e(6, 12, 20, 20, BRASS)
    s.d.point([(9, 26), (13, 26), (17, 26)], fill=OUT)
    s.d.point([(13, 8), (12, 4), (14, 1)], fill=hexc("#8a7078"))


@item(48, 20)
def offering_cloth(s):
    """A cloth laid on the floor by the processional, eyes set out on it in rows, waiting to be taken up."""
    s.p([(0, 19), (4, 10), (46, 10), (48, 19)], CLOTH)
    for x in (8, 16, 24, 32, 40):
        eye(s, x, 14, 3)


# ------------------------------------------------------------------ 10: before the throne
@item(60, 70)
def gouged_crowns(s):
    """The kings who came down before you: crowned skulls on spikes in a row, eyeless, set up to look at the door."""
    for i, x in enumerate((6, 26, 46)):
        h = 26 + (i % 2) * 8
        s.r(x + 4, h, x + 6, 69, IRON)
        skull(s, x, h - 12, 11)
        s.p([(x, h - 11), (x + 1, h - 17), (x + 3, h - 13), (x + 5, h - 18), (x + 8, h - 13), (x + 10, h - 17), (x + 11, h - 11)], BRASS)
    s.r(0, 66, 60, 69, STONE)


@item(46, 26)
def sovereign_footstool(s):
    """The footstool carried before the Sovereign: crimson velvet, eyes sewn in it where a cushion would have studs."""
    s.r(2, 8, 44, 18, CLOTH).e(0, 2, 46, 12, CLOTH)
    s.r(4, 18, 8, 25, BONE).r(38, 18, 42, 25, BONE)
    for x in (12, 23, 34):
        eye(s, x, 7, 3, red=x == 23)


@item(46, 22)
def blindfold_heap(s):
    """Blindfolds in a heap: the exiles were led up here blind, and none of them needed one again."""
    s.p([(0, 21), (6, 12), (16, 8), (28, 6), (40, 11), (46, 21)], CLOTH)
    s.p([(6, 15), (14, 10), (26, 12), (18, 16)], WAX)
    s.p([(22, 19), (30, 13), (42, 16), (36, 20)], WAX)
    s.p([(28, 9), (36, 7), (40, 11), (32, 12)], BONE)


# ------------------------------------------------------------------ small things
@item(10, 8)
def loose_eye(s):
    eye(s, 5, 4, 4)


@item(18, 8)
def eye_pair(s):
    eye(s, 4, 4, 4, red=False)
    eye(s, 13, 4, 4, red=True)


@item(16, 6)
def bone_shard(s):
    s.p([(0, 5), (4, 1), (16, 3), (12, 5)], BONE)


@item(8, 10)
def wax_stub(s):
    s.r(1, 3, 6, 9, WAX)
    flame(s, 3, 2)


@item(12, 12)
def skull_small(s):
    skull(s, 1, 1, 10)


@item(14, 6)
def teeth(s):
    for x in (0, 5, 9):
        s.r(x, 2, x + 3, 5, BONE)


@item(20, 6)
def dropped_tray(s):
    s.e(0, 1, 20, 5, IRON)


@item(14, 10)
def mask_shard(s):
    s.p([(0, 9), (2, 1), (10, 0), (14, 9)], BONE)
    eye(s, 7, 5, 2)


@item(16, 8)
def flesh_lump(s):
    s.e(0, 1, 16, 8, FLESH)
    eye(s, 9, 4, 2)


@item(14, 10)
def broken_jar(s):
    s.p([(1, 9), (2, 2), (6, 4), (8, 0), (12, 3), (13, 9)], GLASS)
    s.r(3, 6, 11, 9, BRINE)


@item(16, 6)
def finger_bones(s):
    for x, y in ((0, 3), (5, 1), (10, 3)):
        s.r(x, y, x + 4, y + 2, BONE)


@item(18, 6)
def blindfold(s):
    s.p([(0, 5), (6, 1), (18, 2), (12, 5)], CLOTH)


@item(14, 12)
def skull_candle(s):
    skull(s, 2, 3, 10)
    s.r(6, 0, 8, 3, WAX)


@item(18, 8)
def rib_bit(s):
    s.l([(0, 7), (6, 2), (18, 4)], BONE, 1)


@item(18, 6)
def brass_tongs(s):
    s.l([(0, 4), (18, 1)], BRASS, 1).l([(0, 4), (18, 5)], BRASS, 1)


@item(16, 6)
def wax_drips(s):
    s.e(0, 2, 8, 6, WAX).e(9, 3, 16, 6, WAX)


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Eyes", "*.png")):
        if os.path.basename(old)[:-4].removesuffix("_stand") not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        if name in STANDS:
            stood = trim(on_stand(img, STANDS[name]))
            save(stood, f"Backgrounds/Scenes/Eyes/{name}_stand.png")
            out.append((name + "_stand", "", stood))
        save(img, f"Backgrounds/Scenes/Eyes/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#1a0e16").save(os.path.join(ROOT, "Art", "Previews", "eyes_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
