"""
The Jailer's Descent (1-4), what lies in its ten locations. The Jailer's prison is cut into the wall of the Abyss: tier
on tier of cells, galleries over them, chains, braziers, grates in the floor, rings of keys. The turnkeys keep it;
the prisoners are those the kingdom threw down and the Jailer caught. Things of the guards, of the prisoners, and of
the breaks that failed. Every big object stands in ONE location and nowhere else (1-1's cell row already has a cell
door, stocks, a pallet, tally marks, a shackle post and a slop bucket: none of those again).
Palette: dark iron, soot-red stone, old brown wood, leather; warm only in fire.

Writes Assets/Resources/Art/Backgrounds/Scenes/Jail/<name>.png and Art/Previews/jail_scenes.png.
Run:  python Tools/ArtGen/jail_scenes.py
"""
import glob
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P, on_stand

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STONE = ramp("#7a6a6e", "#52444a", "#32282e")       # soot-red prison stone
IRON = ramp("#7e7a86", "#524e5a", "#332f3a")        # black iron
RUST = ramp("#8a5e48", "#5e3e30", "#3a2620")
WOOD = ramp("#7a5c44", "#523c2c", "#33251c")
LEATHER = ramp("#7a5a44", "#54402e", "#36281e")
CLOTH = ramp("#8a8070", "#5e564a", "#3c362e")       # prison grey
BONE = ramp("#cfc6b4", "#a0967e", "#6a6250")
BRASS = ramp("#c8a860", "#8e7440", "#5a4826")
COAL = ramp("#5a3a30", "#3a2622", "#221614")
FIRE, HOT, EMBER = hexc("#ff8a3a"), hexc("#ffd070"), hexc("#c0402a")
PAPER = ramp("#d8ccb0", "#a89c80", "#706650")

ITEMS = {}
SCALE = 0.58
SIZES = dict(gibbet=0.62, chain_winch=0.62, jailers_chair=0.62, great_brazier=0.62, chain_curtain=0.6)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def flames(s, x0, x1, y, h):
    """A bed of coals and the fire on it."""
    s.r(x0, y - 3, x1, y, COAL)
    w = x1 - x0
    s.p([(x0 + 1, y - 2), (x0 + w // 4, y - h + 3), (x0 + w // 2, y - h), (x0 + w * 3 // 4, y - h + 4), (x1 - 1, y - 2)], RUST)
    s.d.polygon([(x0 + 3, y - 2), (x0 + w // 2, y - h + 2), (x1 - 3, y - 2)], fill=FIRE)
    s.d.polygon([(x0 + w // 2 - 2, y - 2), (x0 + w // 2, y - h // 2), (x0 + w // 2 + 2, y - 2)], fill=HOT)


def keys(s, x, y, n=4):
    s.d.ellipse([(x - 4, y - 4), (x + 4, y + 4)], outline=hexc("#8e7440"))
    for k in range(n):
        kx = x - 4 + k * 3
        s.r(kx, y + 3, kx + 1, y + 10, BRASS).r(kx, y + 9, kx + 2, y + 10, BRASS)


# ------------------------------------------------------------------ 1: block A, a row of open cells
@item(24, 60)
def standing_brazier(s):
    """An iron basket of coals on three legs, the turnkeys' light."""
    s.l([(4, 59), (12, 30), (20, 59)], IRON, 2).l([(12, 30), (12, 59)], IRON, 2)
    s.p([(2, 22), (22, 22), (18, 32), (6, 32)], IRON)
    flames(s, 4, 20, 22, 18)


@item(56, 40)
def turnkey_desk(s):
    """The turnkey's desk at the end of the row: a ledger open on it, a stub of candle, a stool pushed back."""
    s.r(2, 12, 40, 16, WOOD).r(4, 16, 7, 39, WOOD).r(35, 16, 38, 39, WOOD)
    s.p([(10, 12), (12, 6), (30, 6), (32, 12)], PAPER)
    s.d.line([(21, 6), (21, 12)], fill=OUT)
    s.r(34, 6, 36, 12, BONE)
    s.d.point([(35, 4)], fill=FIRE)
    s.r(44, 24, 56, 28, WOOD).r(46, 28, 48, 39, WOOD).r(52, 28, 54, 39, WOOD)


@item(40, 30)
def key_board(s):
    """A board of hooks by the door, a ring of keys on each, one hook empty."""
    s.r(0, 0, 40, 12, WOOD)
    for x in (6, 20, 34):
        s.r(x, 10, x + 1, 13, IRON)
    keys(s, 7, 16, 3)
    keys(s, 35, 16, 4)


@item(50, 12)
def floor_grate(s):
    """A grate in the floor over the drain from the cells, dark under the bars."""
    s.r(0, 2, 50, 11, STONE).r(3, 4, 47, 9, hexc("#0c080a"))
    for x in range(6, 46, 5):
        s.r(x, 3, x + 1, 10, IRON)


# ------------------------------------------------------------------ 2: the gallery, cells below and walkways above
@item(40, 40)
def soup_cauldron(s):
    """The prisoners' pot on its hook-frame: grey stew, a ladle, a stack of bowls by it."""
    s.l([(2, 39), (6, 2), (34, 2), (38, 39)], IRON, 2)
    s.l([(20, 2), (20, 12)], IRON, 1)
    s.e(8, 12, 32, 34, IRON).r(8, 12, 32, 16, CLOTH)
    s.l([(26, 4), (22, 14)], IRON, 1)
    s.e(10, 34, 30, 39, COAL)


@item(70, 26)
def fallen_walkway(s):
    """A length of the gallery's walkway come down: planks on a broken iron beam, the rail still on it."""
    s.l([(0, 24), (66, 14)], IRON, 3)
    for x in range(2, 64, 7):
        s.l([(x, 22 - x // 7), (x + 6, 21 - x // 7)], WOOD, 2)
    s.l([(4, 12), (60, 4)], IRON, 1)
    for x in (6, 32, 58):
        s.l([(x, 20 - x // 7), (x, 12 - x // 8)], IRON, 1)


@item(48, 36)
def ration_cart(s):
    """A barrow of bread and water jugs on its way down the gallery."""
    s.p([(2, 14), (40, 14), (36, 28), (6, 28)], WOOD)
    s.e(4, 6, 16, 16, PAPER).e(16, 4, 28, 14, PAPER)
    s.r(30, 2, 36, 14, STONE)
    s.e(26, 24, 38, 35, IRON).l([(40, 14), (48, 10)], WOOD, 2)


# ------------------------------------------------------------------ 3: down the stair well
@item(30, 60)
def landing_post(s):
    """A post on the landing, a lamp on its arm and a ring of keys on a nail."""
    s.r(12, 4, 17, 59, WOOD).r(8, 56, 21, 59, STONE)
    s.l([(15, 6), (26, 6)], IRON, 1).r(22, 8, 28, 16, IRON).r(23, 9, 27, 15, hexc("#ffc060"))
    keys(s, 10, 26, 3)


@item(44, 24)
def broken_banister(s):
    """The stair's rail torn off and thrown down: iron uprights, the handrail bent."""
    s.l([(0, 18), (20, 14), (44, 20)], IRON, 2)
    for x in (4, 12, 20, 28, 36):
        s.l([(x, 22), (x + 1, 16 - (x == 20) * 2)], IRON, 1)
    s.r(0, 21, 44, 23, STONE)


@item(34, 56)
def spear_rack(s):
    """The guards' rack at the foot of the stair, three spears in it and a gap for the fourth."""
    s.r(2, 40, 32, 44, WOOD).r(4, 44, 7, 55, WOOD).r(27, 44, 30, 55, WOOD).r(2, 12, 32, 15, WOOD)
    for x in (8, 15, 26):
        s.l([(x, 55), (x, 2)], WOOD, 1)
        s.p([(x - 2, 4), (x, 0), (x + 2, 4)], IRON)


# ------------------------------------------------------------------ 4: gaol break
@item(46, 20)
def battered_door(s):
    """A cell door broken off its hinges and lying flat, the bars bent outwards."""
    s.p([(0, 19), (4, 4), (44, 2), (46, 17)], WOOD)
    for x in range(8, 42, 7):
        s.l([(x, 16), (x + 2, 4)], IRON, 1)
    s.r(4, 8, 8, 12, IRON)


@item(40, 30)
def escape_hole(s):
    """A hole dug through the floor of a cell with a spoon: the spoon still by it, the earth heaped."""
    s.p([(0, 29), (4, 16), (14, 10), (22, 16), (24, 29)], STONE)
    s.e(6, 18, 22, 29, hexc("#0c080a"))
    s.p([(24, 29), (30, 20), (38, 22), (40, 29)], COAL)
    s.l([(28, 28), (36, 24)], IRON, 1)


@item(26, 70)
def knotted_sheets(s):
    """Hung under a slab: blankets knotted end to end, a way down that did not reach."""
    for i, y in enumerate(range(0, 66, 13)):
        s.p([(10, y), (16, y), (17 - (i % 2) * 3, y + 10), (9 + (i % 2) * 3, y + 10)], CLOTH)
        s.e(9, y + 9, 17, y + 14, CLOTH)


@item(50, 24)
def overturned_table(s):
    """The guards' table thrown over for a barricade, legs in the air."""
    s.r(4, 4, 44, 20, WOOD).r(4, 4, 44, 7, hexc("#6a4c38"))
    s.r(8, 0, 11, 4, WOOD).r(37, 0, 40, 4, WOOD)
    s.e(44, 16, 52, 23, IRON)


# ------------------------------------------------------------------ 5: the pits, planks over hollows
@item(44, 70)
def lowering_hook(s):
    """A gallows-frame over the pit with a hook on a chain: how they let prisoners down, and drew them up."""
    s.r(2, 4, 6, 69, WOOD).l([(4, 6), (40, 6)], WOOD, 3).l([(4, 20), (18, 6)], WOOD, 2)
    for y in range(8, 44, 4):
        s.d.ellipse([(36, y), (40, y + 4)], outline=hexc("#524e5a"))
    s.l([(38, 44), (38, 50), (34, 52), (32, 48)], IRON, 2)


@item(30, 24)
def bone_bucket(s):
    """A bucket brought up from the pit, full of what was at the bottom."""
    s.p([(2, 8), (28, 8), (24, 23), (6, 23)], WOOD).r(2, 12, 28, 14, IRON)
    for x in (6, 12, 18):
        s.l([(x, 10), (x + 4, 2)], BONE, 2)
    s.e(18, 0, 26, 8, BONE)


@item(30, 34)
def whip_hook(s):
    """A hook in the wall with the overseer's whip coiled on it."""
    s.r(12, 0, 16, 4, IRON).l([(14, 4), (14, 8)], IRON, 1)
    s.d.ellipse([(4, 8), (24, 22)], outline=hexc("#54402e"))
    s.d.ellipse([(6, 10), (22, 20)], outline=hexc("#7a5a44"))
    s.l([(6, 18), (2, 32)], LEATHER, 1)
    s.r(12, 8, 16, 16, LEATHER)


# ------------------------------------------------------------------ 6: the tower of cells
@item(36, 96)
def gibbet(s):
    """A gibbet at the tower's foot: a post, an arm, a body-shaped iron cage hung from it, bones still in it."""
    s.r(4, 4, 9, 95, WOOD).r(0, 90, 14, 95, STONE)
    s.l([(6, 6), (30, 6)], WOOD, 3).l([(6, 20), (18, 6)], WOOD, 2)
    s.l([(28, 8), (28, 18)], IRON, 1)
    s.e(20, 18, 36, 30, IRON).e(22, 20, 34, 28, hexc("#0c080a"))
    s.p([(20, 28), (36, 28), (34, 60), (22, 60)], hexc("#0c080a"))
    for x in (21, 26, 30, 35):
        s.d.line([(x, 28), (x - (x > 28), 60)], fill=hexc("#524e5a"))
    s.d.line([(21, 44), (35, 44)], fill=hexc("#524e5a"))
    s.e(25, 21, 31, 27, BONE)


@item(56, 70)
def chain_winch(s):
    """The great wheel that raises the tower's cage-lift, a heap of chain on its drum."""
    s.r(4, 60, 52, 69, STONE)
    s.r(8, 20, 13, 62, WOOD).r(43, 20, 48, 62, WOOD)
    s.e(14, 26, 42, 54, IRON).e(20, 32, 36, 48, WOOD)
    for k in range(0, 360, 45):

        a = math.radians(k)
        s.d.line([(28, 40), (28 + 13 * math.cos(a), 40 + 13 * math.sin(a))], fill=hexc("#332f3a"))
    s.l([(48, 34), (56, 34), (56, 46)], IRON, 2)


@item(34, 44)
def branding_irons(s):
    """A brazier low on the floor, three irons heating in it."""
    s.p([(2, 30), (32, 30), (28, 43), (6, 43)], IRON)
    flames(s, 4, 30, 30, 10)
    for x, a in ((6, -4), (16, 0), (24, 6)):
        s.l([(x + 4, 28), (x + a, 2)], IRON, 1)
        s.r(x + a - 2, 0, x + a + 2, 3, IRON)


# ------------------------------------------------------------------ 7: the long hall
@item(80, 36)
def guards_table(s):
    """The long table in the guards' hall: tankards, dice, a loaf, a candle burnt down."""
    s.r(0, 14, 80, 18, WOOD).r(4, 18, 8, 35, WOOD).r(72, 18, 76, 35, WOOD).r(10, 26, 70, 29, WOOD)
    for x in (10, 30, 56):
        s.r(x, 6, x + 6, 14, IRON)
    s.e(40, 8, 52, 14, PAPER)
    s.r(64, 8, 66, 14, BONE)
    s.d.point([(65, 6)], fill=FIRE)
    s.r(22, 11, 24, 13, BONE).r(26, 12, 28, 14, BONE)


@item(40, 64)
def jailers_chair(s):
    """The Jailer's own chair at the head of the hall: iron, too big for a man."""
    s.r(4, 0, 36, 40, IRON).r(8, 4, 32, 36, hexc("#2a2630"))
    s.r(0, 36, 40, 44, IRON).r(2, 44, 7, 63, IRON).r(33, 44, 38, 63, IRON)
    for x in (12, 20, 28):
        s.d.line([(x, 4), (x, 36)], fill=hexc("#524e5a"))


@item(46, 50)
def weapon_rack(s):
    """Cudgels and axes on a rack, the turnkeys' tools."""
    s.r(0, 8, 46, 12, WOOD).r(2, 12, 6, 49, WOOD).r(40, 12, 44, 49, WOOD).r(0, 44, 46, 48, WOOD)
    s.l([(12, 44), (14, 10)], WOOD, 2).e(10, 4, 18, 14, WOOD)
    s.l([(24, 44), (24, 10)], WOOD, 1).p([(24, 10), (32, 6), (32, 18), (24, 16)], IRON)
    s.l([(34, 44), (36, 10)], WOOD, 2).e(32, 4, 40, 12, IRON)


# ------------------------------------------------------------------ 8: two rows of cells
@item(60, 40)
def plank_bunks(s):
    """Two bunks of bare planks, one over the other, a blanket hanging off the top one."""
    s.r(2, 0, 6, 39, WOOD).r(54, 0, 58, 39, WOOD)
    s.r(2, 14, 58, 18, WOOD).r(2, 32, 58, 36, WOOD)
    s.p([(30, 14), (44, 14), (42, 28), (32, 26)], CLOTH)


@item(36, 56)
def chained_skeleton(s):
    """A prisoner nobody came for: sat against a stone, wrists still in the chains."""
    s.p([(0, 55), (2, 6), (34, 4), (36, 55)], STONE)
    s.r(8, 8, 12, 12, IRON).r(24, 8, 28, 12, IRON)
    s.l([(10, 12), (14, 26)], IRON, 1).l([(26, 12), (22, 26)], IRON, 1)
    s.e(13, 14, 23, 24, BONE)
    s.d.point([(16, 18), (20, 18)], fill=OUT)
    s.l([(18, 24), (18, 42)], BONE, 2)
    for y in (28, 32, 36):
        s.l([(13, y), (23, y)], BONE, 1)
    s.l([(14, 26), (18, 30)], BONE, 1).l([(22, 26), (18, 30)], BONE, 1)
    s.l([(18, 42), (8, 54)], BONE, 2).l([(18, 42), (28, 54)], BONE, 2)


@item(40, 22)
def rat_nest(s):
    """Straw and rags dragged into a corner, gnawed crusts, the rats' own prison."""
    s.p([(0, 21), (6, 10), (20, 6), (34, 10), (40, 21)], CLOTH)
    for x in (8, 18, 28):
        s.l([(x, 12), (x + 6, 8)], hexc("#a08860"), 1)
    s.e(26, 14, 34, 20, hexc("#3a3036"))


# ------------------------------------------------------------------ 9: the whole prison
@item(40, 50)
def great_keyring(s):
    """The Jailer's own ring of keys, hung on a peg in the wall: a ring as wide as a shield, keys as long as an arm."""
    s.r(18, 0, 22, 6, IRON)
    s.d.ellipse([(4, 6), (36, 30)], outline=hexc("#8e7440"))
    s.d.ellipse([(5, 7), (35, 29)], outline=hexc("#5a4826"))
    for x, ln in ((8, 18), (14, 22), (22, 20), (30, 16)):
        s.r(x, 26, x + 2, 26 + ln, BRASS).r(x, 24 + ln, x + 5, 27 + ln, BRASS)


@item(30, 30)
def great_lock(s):
    """A padlock the size of a head, fallen off a gate that was forced."""
    s.d.arc([(6, 0), (24, 18)], 180, 360, fill=hexc("#7e7a86"))
    s.r(2, 10, 28, 29, IRON)
    s.r(13, 16, 17, 24, hexc("#0c080a"))


@item(36, 60)
def warden_lectern(s):
    """The ledger of the whole prison on its lectern: every name that came down, none crossed out as gone home."""
    s.r(16, 20, 20, 57, WOOD).r(8, 56, 28, 59, WOOD)
    s.p([(0, 20), (36, 12), (36, 18), (0, 26)], WOOD)
    s.p([(2, 18), (34, 10), (34, 14), (2, 22)], PAPER)
    s.d.line([(18, 14), (18, 18)], fill=OUT)


@item(60, 26)
def chain_pile(s):
    """Fetters heaped by the forge door: chains, cuffs, collars, a mound of iron."""
    s.p([(0, 25), (10, 10), (30, 4), (48, 10), (60, 25)], IRON)
    for x, y in ((10, 14), (22, 10), (34, 12), (44, 16), (16, 20), (30, 20)):
        s.d.ellipse([(x, y), (x + 6, y + 4)], outline=hexc("#7e7a86"))


# ------------------------------------------------------------------ 10: the last row before the Warden's hall
@item(50, 70)
def chain_curtain(s):
    """Hung under a slab: chains in a row like a curtain before the Warden's door, hooks at their ends."""
    for i, x in enumerate(range(5, 48, 10)):
        ln = 48 + (i * 13) % 18
        for y in range(0, ln, 6):
            if (y // 6) % 2:
                s.d.rectangle([(x - 2, y), (x + 2, y + 5)], outline=hexc("#7e7a86"))
            else:
                s.d.line([(x, y), (x, y + 5)], fill=hexc("#7e7a86"))
        s.l([(x, ln), (x, ln + 6), (x - 3, ln + 8)], IRON, 1)


@item(44, 70)
def great_brazier(s):
    """The brazier before the Warden's hall, on a stone drum, a fire the height of a man's arm."""
    s.r(6, 40, 38, 69, STONE).r(2, 36, 42, 42, STONE)
    s.p([(0, 24), (44, 24), (40, 36), (4, 36)], IRON)
    flames(s, 6, 38, 24, 14)


@item(40, 36)
def shackle_ring(s):
    """A ring of iron sunk in a block, a dozen shackles on it: where they waited to go in."""
    s.p([(0, 35), (4, 20), (36, 20), (40, 35)], STONE)
    s.d.ellipse([(14, 10), (26, 22)], outline=hexc("#7e7a86"))
    for x, y in ((4, 26), (12, 30), (26, 30), (34, 26)):
        s.l([(20, 20), (x + 2, y)], IRON, 1)
        s.d.ellipse([(x, y), (x + 5, y + 4)], outline=hexc("#7e7a86"))


@item(50, 30)
def keyed_bones(s):
    """A heap of bones by the last door, a key in a bony hand: the one who almost got out."""
    s.p([(0, 29), (8, 16), (24, 10), (42, 16), (50, 29)], BONE)
    s.e(12, 6, 22, 16, BONE)
    s.d.point([(15, 10), (19, 10)], fill=OUT)
    s.l([(30, 18), (40, 10)], BONE, 1)
    s.r(40, 6, 42, 14, BRASS).r(40, 13, 45, 15, BRASS)


# ------------------------------------------------------------------ small things
@item(16, 8)
def iron_bowl(s):
    s.e(0, 1, 16, 8, IRON).e(3, 1, 13, 4, hexc("#2a2630"))


@item(14, 6)
def bread_crust(s):
    s.e(0, 1, 14, 6, PAPER)


@item(12, 12)
def dropped_key(s):
    s.d.ellipse([(0, 0), (6, 6)], outline=hexc("#8e7440"))
    s.r(5, 3, 12, 4, BRASS).r(10, 4, 12, 7, BRASS)


@item(18, 8)
def coal_lumps(s):
    for x in (0, 6, 12):
        s.e(x, 2, x + 6, 7, COAL)


@item(16, 8)
def tin_spoon(s):
    s.e(0, 2, 6, 7, IRON).l([(5, 4), (16, 3)], IRON, 1)


@item(18, 8)
def straw_wisps(s):
    for x in (0, 6, 12):
        s.d.line([(x, 7), (x + 6, 2)], fill=hexc("#a08860"))


@item(14, 8)
def candle_end(s):
    s.r(4, 3, 7, 7, BONE).r(0, 6, 12, 7, BONE)
    s.d.point([(5, 1)], fill=FIRE)


@item(20, 8)
def chain_links(s):
    for x in range(0, 17, 5):
        s.d.ellipse([(x, 2), (x + 5, 6)], outline=hexc("#7e7a86"))


@item(14, 8)
def broken_cuff(s):
    s.d.arc([(0, 0), (12, 8)], 180, 380, fill=hexc("#7e7a86"))


@item(14, 10)
def tankard(s):
    s.r(1, 1, 10, 9, IRON).l([(10, 3), (13, 5), (10, 7)], IRON, 1)


@item(14, 6)
def dice(s):
    s.r(0, 1, 5, 6, BONE).r(7, 0, 12, 5, BONE)
    s.d.point([(2, 3), (9, 2)], fill=OUT)


@item(18, 8)
def rubble_bits(s):
    for x, w in ((0, 5), (6, 6), (13, 5)):
        s.r(x, 8 - w, x + w, 8, STONE)


@item(16, 8)
def rag_strip(s):
    s.p([(0, 7), (4, 3), (16, 4), (14, 7)], CLOTH)


@item(12, 10)
def chamber_pot(s):
    s.e(0, 2, 12, 10, IRON).r(1, 1, 11, 3, IRON)


@item(18, 8)
def rat_bones_small(s):
    s.l([(0, 6), (12, 4)], BONE, 1).e(12, 2, 18, 7, BONE)


@item(14, 8)
def ink_pot(s):
    s.e(0, 2, 10, 8, hexc("#2a2630")).l([(6, 4), (14, 0)], PAPER, 1)


@item(18, 6)
def ledger_pages(s):
    s.p([(0, 5), (2, 1), (10, 2), (8, 5)], PAPER).p([(8, 5), (12, 2), (18, 3), (16, 5)], PAPER)


@item(16, 8)
def leather_strap(s):
    s.l([(0, 6), (8, 2), (16, 5)], LEATHER, 1)


@item(16, 10)
def ash_heap(s):
    s.p([(0, 9), (6, 2), (12, 3), (16, 9)], hexc("#4a4044"))
    s.d.point([(7, 5)], fill=EMBER)


STANDS = {"key_board": "post", "whip_hook": "post", "great_keyring": "post"}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Jail", "*.png")):
        if os.path.basename(old)[:-4].removesuffix("_stand") not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        if name in STANDS:
            stood = trim(on_stand(img, STANDS[name]))
            save(stood, f"Backgrounds/Scenes/Jail/{name}_stand.png")
            out.append((name + "_stand", "", stood))
        save(img, f"Backgrounds/Scenes/Jail/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#1a1216").save(os.path.join(ROOT, "Art", "Previews", "jail_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
