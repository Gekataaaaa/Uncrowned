"""
The Gilded Gate (3-1), what lies in its ten locations. Dawn at the walls of Etheraion: the first clean, bright place
the prince has seen, and every inch of it made to show the law. At the gate, eyes are inspected; whoever is born with
the wrong ones is turned back down to the Abyss, as the prince was by Sir Halvard, captain of the guard, through
these same walls. The road and its tolls, the inspection of eyes, the market before it opens, the gilding of the
king's image, the guard and its gilded hounds, the proclamations of the law, the wall-works, the old postern, the
barracks yard, the captain's own ground. Every big object stands in ONE location and nowhere else (Etheraion already
has the king's statues, lamps, armour stands, a fountain of wine: none of those again).
Palette: white marble #d8d1c2, royal azure #4472bc, gold #eed878; dawn-warm, very clean.

Writes Assets/Resources/Art/Backgrounds/Scenes/Gate/<name>.png and Art/Previews/gate_scenes.png.
Run:  python Tools/ArtGen/gate_scenes.py
"""
import glob
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
MARBLE = ramp("#f0ebe0", "#d8d1c2", "#a49c8c")
AZURE = ramp("#6a94d8", "#4472bc", "#2e4e88")
GOLD = ramp("#fff0a8", "#eed878", "#b89a44")
WOOD = ramp("#a07a58", "#7a5a40", "#52392a")
IRON = ramp("#9a9aa8", "#6a6a7a", "#44445a")
PAPER = ramp("#fff8e8", "#e8dcc0", "#b0a488")
RED = ramp("#d0605a", "#a83a38", "#6e2424")
GREEN = ramp("#8ab070", "#5e8a4e", "#3e5e34")
LEATHER = ramp("#9a7454", "#6e5038", "#4a3424")
CLOTH = ramp("#e8e4dc", "#c8c0b4", "#948c80")

ITEMS = {}
SCALE = 0.58
SIZES = dict(gilding_scaffold=0.62, wall_crane=0.62, proclamation_pillar=0.6)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def eye_mark(s, x, y, r=4, gold=True):
    """The single Eye of the law: a gold almond, an azure iris."""
    s.e(x - r, y - r // 2 - 1, x + r, y + r // 2 + 1, GOLD if gold else MARBLE)
    s.d.ellipse([(x - 1, y - 1), (x + 1, y + 1)], fill=hexc("#2e4e88"))


def lines_of_text(s, x0, x1, y0, y1, step=3):
    for y in range(y0, y1, step):
        s.d.line([(x0, y), (x1 - (y * 7) % 5, y)], fill=hexc("#948c80"))


# ------------------------------------------------------------------ 1: the road to the gate
@item(40, 60)
def toll_booth(s):
    """The toll-keeper's booth on the road, azure-striped, the Eye over its window, the bar down across the way."""
    s.r(2, 14, 30, 59, MARBLE).r(0, 8, 32, 16, AZURE).p([(0, 8), (16, 0), (32, 8)], AZURE)
    s.r(8, 22, 24, 36, AZURE)
    s.r(9, 23, 23, 35, IRON)
    eye_mark(s, 16, 11, 4)
    s.r(30, 36, 40, 39, RED).r(30, 36, 33, 39, MARBLE)


@item(60, 40)
def pilgrim_handcart(s):
    """A pilgrims' handcart left at the gate to wait for dawn: bundles roped on, a little azure pennant on a stick."""
    s.r(4, 16, 50, 26, WOOD).e(12, 20, 30, 39, WOOD).e(17, 25, 25, 33, WOOD)
    s.l([(50, 22), (60, 34)], WOOD, 2)
    s.e(8, 4, 26, 18, CLOTH).e(22, 2, 44, 18, LEATHER)
    s.l([(44, 16), (46, 0)], WOOD, 1).p([(46, 0), (54, 3), (46, 6)], AZURE)


@item(24, 70)
def eye_waystone(s):
    """A marble post at the roadside with the Eye on its head: from here on, the law sees you."""
    s.r(4, 62, 20, 69, MARBLE).r(7, 16, 17, 62, MARBLE)
    s.e(2, 2, 22, 20, MARBLE)
    eye_mark(s, 12, 11, 6)


# ------------------------------------------------------------------ 2: the inspection of eyes
@item(56, 46)
def inspection_desk(s):
    """The inspector's desk at the gate: a lens on a brass arm, a lamp, the register of every pair of eyes let in."""
    s.r(0, 18, 56, 23, WOOD).r(2, 23, 6, 45, WOOD).r(50, 23, 54, 45, WOOD).r(8, 26, 48, 40, WOOD)
    s.p([(8, 18), (10, 12), (30, 12), (32, 18)], PAPER)
    s.d.line([(20, 12), (20, 18)], fill=hexc("#948c80"))
    s.l([(40, 18), (44, 4), (36, 2)], GOLD, 1).e(30, 0, 38, 8, CLOTH)
    s.r(48, 10, 52, 18, GOLD).d.point([(50, 8)], fill=hexc("#ffd070"))


@item(36, 60)
def eye_chart(s):
    """The inspectors' chart on its easel: the colours eyes may be, and, struck through in red, the ones they may not."""
    s.l([(6, 59), (14, 10)], WOOD, 2).l([(30, 59), (22, 10)], WOOD, 2).l([(18, 59), (18, 12)], WOOD, 1)
    s.r(2, 4, 34, 40, PAPER)
    for i, (x, y) in enumerate(((10, 12), (26, 12), (10, 24), (26, 24), (18, 34))):
        s.e(x - 4, y - 3, x + 4, y + 3, MARBLE)
        col = ("#4472bc", "#6a8a5a", "#7a5a40", "#a83a38", "#a83a38")[i]
        s.d.ellipse([(x - 1, y - 1), (x + 1, y + 1)], fill=hexc(col))
        if i >= 3:
            s.d.line([(x - 5, y + 4), (x + 5, y - 4)], fill=hexc("#a83a38"))


@item(40, 30)
def confiscation_chest(s):
    """A chest with the Eye on its lid where they put what was taken off those turned back at the gate."""
    s.r(2, 10, 38, 29, WOOD).e(2, 4, 38, 16, WOOD)
    s.r(2, 14, 38, 16, GOLD).r(18, 14, 22, 22, GOLD)
    eye_mark(s, 20, 9, 4)


# ------------------------------------------------------------------ 3: the market before it opens
@item(60, 56)
def shuttered_stall(s):
    """A market stall still shuttered at dawn, its awning striped azure and white, crates stacked under it."""
    s.r(4, 12, 8, 55, WOOD).r(52, 12, 56, 55, WOOD)
    for i, x in enumerate(range(0, 60, 10)):
        s.p([(x, 6), (x + 10, 6), (x + 10, 16), (x + 5, 20), (x, 16)], AZURE if i % 2 == 0 else CLOTH)
    s.r(8, 24, 52, 46, WOOD)
    for x in range(12, 50, 8):
        s.d.line([(x, 25), (x, 45)], fill=hexc("#52392a"))
    s.r(10, 46, 26, 55, WOOD).r(30, 48, 44, 55, WOOD)


@item(50, 40)
def lily_cart(s):
    """A flower seller's cart of white lilies, for the cathedral; the first thing for sale every morning."""
    s.r(2, 16, 42, 26, WOOD).e(8, 22, 24, 39, WOOD).e(13, 27, 19, 33, WOOD).l([(42, 20), (50, 30)], WOOD, 2)
    s.e(4, 6, 40, 20, GREEN)
    for x, y in ((8, 6), (14, 3), (20, 6), (26, 2), (32, 5), (36, 8)):
        s.p([(x - 2, y + 2), (x, y - 2), (x + 2, y + 2)], MARBLE)


@item(50, 56)
def eye_fountain(s):
    """The market fountain: a marble basin, an Eye on its column that the water runs from, like tears."""
    s.e(0, 36, 50, 55, MARBLE).e(4, 38, 46, 46, AZURE)
    s.r(21, 10, 29, 40, MARBLE)
    s.e(17, 2, 33, 16, MARBLE)
    eye_mark(s, 25, 9, 5)
    s.d.point([(23, 14), (27, 14), (22, 20), (28, 24), (23, 30)], fill=hexc("#6a94d8"))


# ------------------------------------------------------------------ 4: the gilding of the king's image
@item(70, 110)
def gilding_scaffold(s):
    """Scaffolding round a new statue of the king, still sheeted, a pot of gold leaf on the boards for its crown."""
    s.r(14, 98, 56, 109, MARBLE)
    s.p([(20, 98), (22, 30), (28, 14), (42, 14), (48, 30), (50, 98)], CLOTH)
    s.e(28, 2, 42, 16, CLOTH)
    s.p([(28, 4), (30, 0), (33, 3), (35, 0), (37, 3), (40, 0), (42, 4)], GOLD)
    for x in (4, 64):
        s.r(x, 20, x + 3, 109, WOOD)
    for y in (20, 60):
        s.r(2, y, 70, y + 3, WOOD)
    s.l([(6, 60), (66, 22)], WOOD, 1)
    s.r(54, 54, 62, 60, GOLD)


@item(56, 30)
def marble_blocks(s):
    """Blocks of white marble for the next statue, one squared, one still rough from the quarry."""
    s.r(0, 8, 26, 29, MARBLE).r(28, 14, 50, 29, MARBLE)
    s.p([(30, 14), (36, 4), (48, 6), (54, 18), (50, 29)], MARBLE)
    s.d.line([(2, 16), (24, 16)], fill=hexc("#a49c8c"))


@item(46, 30)
def sculptors_bench(s):
    """The sculptor's bench, chisels laid out, a marble hand roughed out on it, the king's again."""
    s.r(0, 12, 46, 16, WOOD).r(4, 16, 8, 29, WOOD).r(38, 16, 42, 29, WOOD)
    s.p([(18, 12), (20, 4), (26, 2), (30, 6), (30, 12)], MARBLE)
    for x in (6, 10, 36):
        s.l([(x, 11), (x + 4, 8)], IRON, 1)


# ------------------------------------------------------------------ 5: the guard and its hounds
@item(30, 70)
def sentry_box(s):
    """A sentry box by the wall, azure and white, empty: its guard has gone to the gate to see who's coming."""
    s.p([(0, 14), (15, 0), (30, 14)], AZURE)
    s.r(2, 14, 28, 69, MARBLE)
    s.r(6, 22, 24, 69, IRON)
    for y in (16, 66):
        s.r(2, y, 28, y + 3, AZURE)
    eye_mark(s, 15, 9, 3)


@item(50, 40)
def hound_kennel(s):
    """The kennel of the gilded hounds: gold-tipped bars, a bone polished white, a collar with an Eye tag."""
    s.p([(0, 14), (25, 0), (50, 14)], AZURE)
    s.r(2, 14, 48, 39, MARBLE).r(14, 20, 36, 39, IRON)
    for x in range(16, 36, 4):
        s.r(x, 20, x + 1, 39, GOLD)
    eye_mark(s, 25, 9, 3)


@item(30, 24)
def feeding_trough(s):
    """The hounds' trough, gilded at the rim, licked clean."""
    s.p([(0, 8), (30, 8), (26, 23), (4, 23)], MARBLE).r(0, 6, 30, 9, GOLD)


# ------------------------------------------------------------------ 6: the proclamations of the law
@item(40, 100)
def proclamation_pillar(s):
    """A round pillar papered with the law: the decree of cursed eyes on top, newer notices of the turned-back below."""
    s.r(2, 92, 38, 99, MARBLE).r(6, 14, 34, 92, MARBLE)
    s.p([(2, 14), (20, 2), (38, 14)], AZURE).r(18, 0, 22, 4, GOLD)
    s.r(8, 18, 32, 42, PAPER)
    eye_mark(s, 20, 24, 5)
    lines_of_text(s, 11, 29, 30, 41)
    for x, y in ((8, 48), (21, 50), (10, 66), (22, 70)):
        s.r(x, y, x + 10, y + 14, PAPER)
        s.e(x + 3, y + 3, x + 7, y + 6, RED)


@item(40, 56)
def herald_stand(s):
    """The herald's stand, the law read from it every dawn; its azure drape hangs with the Eye."""
    s.r(4, 22, 36, 55, WOOD).r(0, 18, 40, 23, WOOD)
    s.p([(8, 23), (32, 23), (32, 44), (20, 50), (8, 44)], AZURE)
    eye_mark(s, 20, 33, 5)
    s.r(4, 4, 6, 18, WOOD).l([(6, 6), (14, 10)], GOLD, 1)


@item(32, 26)
def torn_notices(s):
    """Notices torn down by the night wind, lying in the square: the names of those turned back."""
    s.p([(0, 25), (2, 12), (14, 10), (16, 25)], PAPER).p([(12, 25), (18, 6), (30, 10), (26, 25)], PAPER)
    s.e(4, 15, 9, 19, RED).e(20, 12, 25, 16, RED)


# ------------------------------------------------------------------ 7: the wall-works
@item(70, 100)
def wall_crane(s):
    """A treadwheel crane on the wall-works, a block of marble hung on its rope, its wheel at rest."""
    s.r(0, 92, 70, 99, MARBLE)
    s.e(4, 56, 40, 92, WOOD).e(10, 62, 34, 86, WOOD)
    s.l([(22, 74), (22, 92)], WOOD, 2)
    s.l([(40, 92), (40, 10)], WOOD, 3).l([(40, 10), (66, 4)], WOOD, 2)
    s.l([(64, 6), (64, 52)], CLOTH, 1)
    s.r(56, 52, 70, 64, MARBLE)


@item(36, 22)
def mortar_tub(s):
    """A tub of white mortar, the trowel left standing in it."""
    s.p([(0, 6), (36, 6), (32, 21), (4, 21)], WOOD).r(2, 4, 34, 8, MARBLE)
    s.l([(20, 6), (26, 0)], WOOD, 1)


@item(50, 30)
def stone_pallet(s):
    """Dressed wall stones on a pallet, ready to be swung up into the new battlements."""
    s.r(0, 24, 50, 29, WOOD)
    for x, y in ((2, 14), (18, 14), (34, 14), (10, 4), (26, 4)):
        s.r(x, y, x + 14, y + 10, MARBLE)


# ------------------------------------------------------------------ 8: the old postern
@item(40, 70)
def postern_door(s):
    """The old postern in the wall, bricked up years ago, its door left in the arch: the way they took the baby out."""
    s.r(0, 10, 40, 69, MARBLE)
    s.e(6, 6, 34, 30, MARBLE).r(8, 18, 32, 69, WOOD).e(8, 8, 32, 28, WOOD)
    for y in (24, 40, 56):
        s.r(8, y, 32, y + 2, IRON)
    s.r(26, 42, 29, 46, IRON)
    s.l([(4, 36), (36, 50)], IRON, 1).l([(4, 50), (36, 36)], IRON, 1)


@item(30, 26)
def mounting_block(s):
    """A marble mounting block for riders, three worn steps."""
    for k in range(3):
        s.r(k * 8, 25 - (k + 1) * 8, 30, 25, MARBLE)


@item(56, 34)
def hitching_rail(s):
    """A rail to tie horses to, gilded rings on it, a halter left hanging."""
    s.r(4, 8, 8, 33, WOOD).r(48, 8, 52, 33, WOOD).r(2, 8, 54, 12, WOOD)
    for x in (16, 28, 40):
        s.d.ellipse([(x - 2, 12), (x + 2, 16)], outline=hexc("#b89a44"))
    s.l([(28, 16), (30, 26), (34, 22)], LEATHER, 1)


# ------------------------------------------------------------------ 9: the barracks yard
@item(50, 36)
def polishing_bench(s):
    """A bench where breastplates are polished till they shine like the law; one lies on it half done."""
    s.r(0, 18, 50, 22, WOOD).r(4, 22, 8, 35, WOOD).r(42, 22, 46, 35, WOOD)
    s.p([(10, 18), (12, 6), (24, 4), (30, 18)], IRON)
    s.p([(18, 8), (24, 6), (28, 16), (20, 16)], MARBLE)
    s.e(34, 12, 44, 18, CLOTH)


@item(50, 20)
def boots_row(s):
    """A row of guards' boots set out to dry, toes in line, as if on parade without their men."""
    for x in (0, 10, 20, 30, 40):
        s.p([(x + 2, 0), (x + 7, 0), (x + 7, 14), (x + 10, 15), (x + 10, 19), (x + 2, 19)], LEATHER)


@item(56, 26)
def wash_trough(s):
    """A long marble trough at the pump, the water still, a cloth over the edge."""
    s.r(0, 8, 56, 25, MARBLE).r(3, 9, 53, 13, AZURE)
    s.r(50, 0, 54, 9, IRON).l([(54, 2), (60, 2)], IRON, 1)
    s.p([(8, 8), (16, 8), (14, 20), (10, 18)], CLOTH)


# ------------------------------------------------------------------ 10: the captain's ground
@item(40, 50)
def oath_stone(s):
    """The guard's oath stone: every new man swears on it to see as the law sees. Sir Halvard swore first."""
    s.r(0, 44, 40, 49, MARBLE)
    s.p([(4, 44), (6, 6), (20, 0), (34, 6), (36, 44)], MARBLE)
    eye_mark(s, 20, 16, 7)
    lines_of_text(s, 10, 30, 26, 40, 4)


@item(60, 60)
def shield_rack(s):
    """The honour guard's shields racked in a row, each with the gold Eye, one place left empty."""
    s.r(0, 54, 60, 59, WOOD).r(2, 10, 6, 54, WOOD).r(54, 10, 58, 54, WOOD).r(0, 8, 60, 12, WOOD)
    for x in (8, 24, 40):
        if x == 24:
            continue
        s.p([(x, 14), (x + 12, 14), (x + 12, 34), (x + 6, 44), (x, 34)], AZURE)
        eye_mark(s, x + 6, 26, 4)


@item(46, 46)
def gate_lion(s):
    """A marble lion that guarded the gate, couchant on its plinth, an Eye carved on its brow."""
    s.r(0, 38, 46, 45, MARBLE)
    s.p([(4, 38), (6, 24), (18, 20), (34, 22), (40, 38)], MARBLE)
    s.e(26, 6, 44, 26, MARBLE)
    s.e(30, 16, 42, 26, MARBLE)
    eye_mark(s, 35, 12, 3)
    s.l([(4, 30), (0, 20)], MARBLE, 2)


# ------------------------------------------------------------------ small things
@item(12, 6)
def lily_petals(s):
    s.p([(0, 5), (3, 2), (6, 5)], MARBLE).p([(6, 5), (9, 1), (12, 5)], MARBLE)


@item(8, 8)
def eye_coin(s):
    s.e(0, 0, 8, 8, GOLD)
    s.d.point([(4, 4)], fill=hexc("#2e4e88"))


@item(14, 8)
def dropped_seal(s):
    s.e(0, 0, 8, 8, RED).l([(8, 4), (14, 6)], AZURE, 1)


@item(16, 6)
def quill(s):
    s.p([(0, 5), (10, 1), (16, 0), (8, 4)], MARBLE)


@item(16, 8)
def notice_scrap(s):
    s.p([(0, 7), (2, 1), (14, 0), (16, 7)], PAPER)


@item(8, 8)
def glass_eye(s):
    s.e(0, 0, 8, 8, MARBLE)
    s.d.ellipse([(2, 2), (5, 5)], fill=hexc("#4472bc"))


@item(12, 6)
def gold_leaf(s):
    s.p([(0, 5), (4, 1), (8, 3)], GOLD).p([(7, 5), (12, 2), (11, 5)], GOLD)


@item(10, 8)
def apple(s):
    s.e(0, 1, 10, 8, RED).d.point([(5, 0)], fill=hexc("#5e8a4e"))


@item(18, 6)
def azure_ribbon(s):
    s.p([(0, 5), (6, 1), (18, 2), (12, 5)], AZURE)


@item(14, 8)
def bread_loaf(s):
    s.e(0, 1, 14, 8, LEATHER)


@item(10, 8)
def toll_token(s):
    s.r(0, 1, 10, 8, IRON).d.point([(5, 4)], fill=hexc("#eed878"))


@item(14, 6)
def chisel_chips(s):
    for x in (0, 5, 10):
        s.p([(x, 5), (x + 2, 1), (x + 4, 5)], MARBLE)


@item(12, 8)
def hound_bone(s):
    s.l([(2, 6), (10, 2)], MARBLE, 1).e(0, 4, 4, 8, MARBLE).e(8, 0, 12, 4, MARBLE)


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Gate", "*.png")):
        if os.path.basename(old)[:-4] not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        save(img, f"Backgrounds/Scenes/Gate/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#5a5a6a").save(os.path.join(ROOT, "Art", "Previews", "gate_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
