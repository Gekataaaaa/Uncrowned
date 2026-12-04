"""
Chasm of Echoes (1-3), what lies in its ten locations. A ledge road along a bottomless chasm: old rope bridges
nobody remembers building, stalagmites, stones that ring and keep the echo; blind bats roost overhead, shriekers
nest on the islands, and the Echo Wyrm, blind, hunts by sound. Those who came this way were climbers and bridge
crews of the Abyss: their anchors, planks, ropes and signals, and what fell off the bridges.
Every big object stands in ONE location and nowhere else; the small things belong to one location (ZoneScenery.cs).
Palette: blue-grey stone, grey rope, wood gone grey, teal only where a stone keeps an echo; warm only in a lamp.

Writes Assets/Resources/Art/Backgrounds/Scenes/Chasm/<name>.png and Art/Previews/chasm_scenes.png.
Run:  python Tools/ArtGen/chasm_scenes.py
"""
import glob
import math
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
STONE = ramp("#727a94", "#4c536c", "#2e3346")       # chasm stone, blue-grey
DARK = ramp("#4a5068", "#32384c", "#1e2232")
ROPE = ramp("#8e8670", "#625c4c", "#3e3a30")        # old grey rope
GWOOD = ramp("#6e6656", "#4a4438", "#2c2822")       # wood gone grey
IRON = ramp("#7e8494", "#555a6a", "#353946")
RUST = ramp("#866a56", "#5c483c", "#3a2e28")
BONE = ramp("#c4c0b4", "#949084", "#605c56")
HIDE = ramp("#9a92aa", "#6c6680", "#46425a")        # the wyrm's skin and scales
RAGS = ramp("#7c7c8a", "#565866", "#383a46")
ECHO = ramp("#9fe0e8", "#4fa6b8", "#2a6478")        # a stone that keeps the echo
GUANO = ramp("#8a8678", "#5e5c52", "#3c3a34")
TEAL = hexc("#9fe0e8")
TEAL_D = hexc("#4fa6b8")
LAMP = hexc("#ffc060")

ITEMS = {}
SCALE = 0.58
SIZES = dict(bridge_anchor=0.6, shed_skin=0.62, tower_chunk=0.62, roost_stalactite=0.6, bridge_wreck=0.6, ring_of_stones=0.6)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def rings(s, cx, cy, rs, a0=200, a1=340):
    """Rings of sound: arcs round a point, the inner one brighter."""
    for k, r in enumerate(rs):
        s.d.arc([(cx - r, cy - r * 0.6), (cx + r, cy + r * 0.6)], a0, a1, fill=TEAL if k == 0 else TEAL_D)


def planks(s, x0, y0, x1, y1, n):
    for i in range(n):
        y = y0 + i * (y1 - y0) // max(1, n)
        s.r(x0 + (i % 2) * 3, y, x1 - (i % 3), y + 3, GWOOD)


# ------------------------------------------------------------------ 1: the first bridge
@item(50, 60)
def bridge_anchor(s):
    """Two posts sunk in a block of stone, the bridge ropes knotted round them and running off over the edge."""
    s.p([(0, 59), (4, 44), (46, 44), (50, 59)], STONE)
    s.r(8, 8, 15, 46, GWOOD).r(34, 12, 41, 46, GWOOD)
    s.r(6, 4, 17, 9, GWOOD).r(32, 8, 43, 13, GWOOD)
    for y in (20, 30):
        s.l([(12, y), (38, y + 3), (50, y + 8)], ROPE, 2)
    s.e(8, 18, 16, 24, ROPE).e(34, 21, 42, 27, ROPE)


@item(54, 20)
def plank_pile(s):
    """Spare planks for the bridge, stacked and never laid."""
    planks(s, 0, 4, 54, 18, 4)
    s.l([(4, 19), (8, 3)], ROPE, 1)
    s.l([(46, 19), (42, 3)], ROPE, 1)


@item(26, 26)
def echo_stone(s):
    """A stone that keeps the echo: knock on it and it answers a breath later, rings of light in its face."""
    s.p([(2, 25), (4, 8), (12, 2), (22, 7), (24, 25)], DARK)
    s.d.ellipse([(9, 10), (17, 16)], outline=TEAL)
    s.d.ellipse([(6, 7), (20, 19)], outline=TEAL_D)


@item(16, 50)
def marker_post(s):
    """A post with a rag tied to it: the safe way across, as somebody once knew it."""
    s.p([(2, 49), (5, 40), (11, 40), (14, 49)], STONE)
    s.r(6, 2, 10, 42, GWOOD)
    s.p([(10, 6), (16, 8), (14, 14), (16, 20), (10, 16)], RAGS)


# ------------------------------------------------------------------ 2: the high bridge
@item(50, 42)
def snapped_anchor(s):
    """An anchor post torn half out of the rock, the stone cracked round it, the rope's end frayed."""
    s.p([(0, 41), (6, 26), (40, 24), (50, 41)], STONE)
    s.d.line([(10, 30), (18, 34), (16, 40)], fill=OUT)
    s.p([(20, 28), (26, 2), (33, 4), (28, 30)], GWOOD)
    s.e(22, 10, 31, 16, ROPE)
    s.l([(30, 13), (40, 20), (44, 30)], ROPE, 2)
    for k in (-2, 0, 2):
        s.d.line([(44, 30), (46 + k, 36)], fill=hexc("#8e8670"))


@item(28, 64)
def bone_chimes(s):
    """Bones hung from a crossbar on a post: in the draught they knock, and the chasm knocks back."""
    s.p([(4, 63), (8, 56), (20, 56), (24, 63)], STONE)
    s.r(12, 4, 16, 58, GWOOD).l([(2, 8), (26, 8)], GWOOD, 2)
    for x, ln in ((4, 16), (9, 22), (19, 18), (24, 12)):
        s.d.line([(x, 9), (x, 9 + ln - 6)], fill=hexc("#605c56"))
        s.r(x - 1, 9 + ln - 6, x + 1, 9 + ln, BONE)


@item(70, 24)
def rolled_bridge(s):
    """A length of rope bridge cut loose and rolled up on the ledge: planks and rope in one heavy coil."""
    s.e(0, 2, 26, 23, ROPE).e(5, 6, 21, 19, GWOOD).e(9, 9, 17, 16, ROPE)
    for x in range(26, 70, 7):
        s.r(x, 16, x + 5, 22, GWOOD)
    s.l([(24, 16), (70, 16)], ROPE, 1).l([(24, 22), (70, 22)], ROPE, 1)


@item(54, 44)
def stalagmite_ring(s):
    """Stalagmites grown in a ring, as if round something that is no longer there."""
    for x, h in ((4, 22), (14, 34), (26, 42), (38, 30), (48, 20)):
        s.p([(x - 5, 43), (x - 1, 43 - h + 4), (x, 43 - h), (x + 2, 43 - h + 6), (x + 5, 43)], STONE)


# ------------------------------------------------------------------ 3: broken spans
@item(60, 46)
def bridge_stub(s):
    """The end of a span still tied to its posts, the last planks hanging straight down where the rest gave way."""
    s.r(2, 10, 7, 45, GWOOD).r(20, 14, 25, 45, GWOOD)
    s.l([(4, 14), (40, 18), (58, 20)], ROPE, 1).l([(22, 20), (44, 24), (58, 26)], ROPE, 1)
    planks(s, 6, 24, 40, 28, 1)
    for x in (40, 46, 52):
        s.l([(x, 24), (x, 30)], ROPE, 1)
        s.r(x - 2, 30, x + 2, 42 - (x - 40) // 2, GWOOD)


@item(40, 30)
def climbers_pack(s):
    """A pack put down and not picked up again: a blanket roll, a pick through the straps."""
    s.p([(4, 29), (2, 12), (10, 6), (26, 6), (32, 12), (32, 29)], RAGS)
    s.e(4, 0, 30, 9, RUST)
    s.l([(30, 2), (40, 28)], GWOOD, 2).p([(32, 2), (40, 0), (38, 6)], IRON)


@item(26, 54)
def echo_horn(s):
    """A great curled horn on a stand, turned to the dark: they blew it to call to the other side."""
    s.l([(6, 53), (13, 30), (20, 53)], GWOOD, 2)
    s.p([(13, 32), (4, 26), (2, 12), (8, 2), (20, 4), (24, 14), (16, 12), (10, 16), (14, 26)], BONE)
    s.e(14, 0, 26, 12, BONE).e(17, 3, 23, 9, DARK)


@item(36, 24)
def split_echo_stone(s):
    """An echo stone split in two: the halves still answer, but out of time."""
    s.p([(0, 23), (2, 8), (10, 2), (16, 6), (14, 23)], DARK)
    s.p([(20, 23), (22, 6), (30, 4), (36, 10), (34, 23)], DARK)
    s.d.arc([(6, 8), (16, 18)], 90, 270, fill=TEAL_D)
    s.d.arc([(20, 8), (30, 18)], 270, 450, fill=TEAL_D)


# ------------------------------------------------------------------ 4: the echo ladders
@item(40, 44)
def chalk_slab(s):
    """A slab leant at the foot of the climb, arrows and a cross in chalk on it: a climber's notes, up, not that way."""
    s.p([(0, 43), (2, 2), (36, 0), (40, 43)], STONE)
    for x0, y0 in ((6, 28), (18, 16), (8, 6)):
        s.d.line([(x0, y0 + 6), (x0 + 6, y0), (x0 + 12, y0 + 6)], fill=hexc("#c8c8d0"))
        s.d.line([(x0 + 6, y0), (x0 + 6, y0 + 10)], fill=hexc("#c8c8d0"))
    s.d.line([(26, 28), (32, 34)], fill=hexc("#c8c8d0"))
    s.d.line([(32, 28), (26, 34)], fill=hexc("#c8c8d0"))


@item(30, 70)
def signal_bell(s):
    """A bell on a post at the foot of the climb: ring once to go up, twice to come down."""
    s.p([(4, 69), (8, 62), (22, 62), (26, 69)], STONE)
    s.r(13, 6, 17, 64, GWOOD).l([(15, 8), (28, 8)], GWOOD, 2)
    s.p([(22, 10), (24, 9), (28, 9), (30, 10), (31, 22), (21, 22)], RUST)
    s.l([(26, 22), (26, 40)], ROPE, 1)


@item(70, 22)
def fallen_ladder(s):
    """A ladder that came down with whoever was on it: lying in two pieces, rungs sprung."""
    s.l([(0, 20), (36, 14)], GWOOD, 2).l([(0, 14), (36, 8)], GWOOD, 2)
    for x in range(4, 36, 6):
        s.l([(x, 20 - x // 6), (x, 14 - x // 6)], GWOOD, 1)
    s.l([(40, 21), (70, 18)], GWOOD, 2).l([(42, 15), (68, 13)], GWOOD, 2)
    s.l([(52, 20), (54, 14)], GWOOD, 1)


@item(40, 24)
def rope_coils(s):
    """Climbing rope coiled on a flat stone, ready, wet."""
    s.r(0, 18, 40, 23, STONE)
    s.e(2, 6, 22, 19, ROPE).e(6, 9, 18, 16, DARK)
    s.e(18, 10, 36, 19, ROPE).e(22, 12, 32, 17, DARK)


# ------------------------------------------------------------------ 5: shelves in the dark, the bat roost
@item(40, 70)
def roost_stalactite(s):
    """Hung under a slab: a stalactite with the blind bats asleep on it, wings shut, ears up."""
    s.p([(0, 0), (40, 0), (24, 50), (20, 70), (16, 50)], STONE)
    for x, y in ((10, 12), (26, 10), (18, 28), (22, 42)):
        s.p([(x - 3, y), (x + 3, y), (x + 2, y + 9), (x - 2, y + 9)], hexc("#2a2238"))
        s.p([(x - 3, y + 9), (x - 4, y + 13), (x - 1, y + 10)], hexc("#2a2238"))
        s.p([(x + 3, y + 9), (x + 4, y + 13), (x + 1, y + 10)], hexc("#2a2238"))


@item(56, 22)
def guano_heap(s):
    """What falls from the roost, years of it."""
    s.p([(0, 21), (10, 10), (24, 4), (40, 8), (56, 21)], GUANO)
    for x in (12, 26, 40):
        s.d.point([(x, 12), (x + 4, 16)], fill=hexc("#c4c0b4"))


@item(44, 34)
def hollow_rock(s):
    """A rock worn hollow by the dripping: speak into it and the whole shelf hums."""
    s.p([(0, 33), (2, 14), (14, 2), (32, 2), (42, 14), (44, 33)], STONE)
    s.e(12, 10, 32, 30, hexc("#10121c")).r(12, 20, 32, 33, hexc("#10121c"))
    rings(s, 22, 20, (6, 10), 160, 380)


@item(30, 20)
def dropped_torch(s):
    """A torch dropped on the shelf, long out, the head charred."""
    s.l([(0, 18), (22, 10)], GWOOD, 2)
    s.e(20, 4, 30, 14, hexc("#2a2422"))
    s.d.point([(24, 8)], fill=hexc("#8a4a2a"))


# ------------------------------------------------------------------ 6: the chasm floor, under the spans
@item(80, 30)
def bridge_wreck(s):
    """A span that fell: planks splintered on the floor, ropes still tied in, a post on top of it all."""
    for x, y, a in ((0, 22, 6), (14, 18, -4), (30, 24, 8), (46, 16, -6), (60, 22, 4)):
        s.p([(x, y + 6), (x + 2, y), (x + 18, y + a // 2), (x + 16, y + 6 + a // 2)], GWOOD)
    s.l([(4, 26), (30, 20), (56, 28), (80, 22)], ROPE, 1)
    s.l([(20, 6), (52, 22)], GWOOD, 3)


@item(30, 30)
def split_barrel(s):
    """A barrel that came down from a bridge and burst."""
    s.p([(2, 29), (0, 12), (8, 4), (14, 16), (12, 29)], GWOOD)
    s.p([(16, 29), (18, 14), (26, 6), (30, 12), (28, 29)], GWOOD)
    s.l([(0, 18), (14, 20)], IRON, 1).l([(18, 18), (30, 16)], IRON, 1)
    s.e(4, 26, 28, 30, DARK)


@item(60, 70)
def stalagmite_cluster(s):
    """A stand of stalagmites from the floor of the chasm, the tallest over a man's head."""
    for x, h, w in ((8, 30, 7), (22, 68, 9), (34, 46, 8), (46, 22, 6), (54, 36, 6)):
        s.p([(x - w, 69), (x - 2, 69 - h + 8), (x, 69 - h), (x + 3, 69 - h + 10), (x + w, 69)], STONE)


@item(56, 16)
def fallen_bones(s):
    """Those who fell: bones scattered wide, where they landed."""
    for x, y, x1, y1 in ((0, 12, 12, 10), (16, 14, 26, 15), (30, 11, 42, 13), (44, 14, 54, 12)):
        s.l([(x, y), (x1, y1)], BONE, 2)
    s.e(20, 4, 30, 12, BONE)
    s.d.point([(23, 8), (27, 8)], fill=OUT)


# ------------------------------------------------------------------ 7: the fallen tower
@item(70, 50)
def tower_chunk(s):
    """A drum of the fallen watchtower, lying on its side: courses of stone, a slit window, rubble round it."""
    s.e(0, 4, 26, 49, DARK)
    s.r(13, 4, 62, 49, STONE).e(50, 4, 70, 49, STONE)
    for y in (14, 24, 34, 44):
        s.d.line([(14, y), (60, y)], fill=OUT)
    s.r(34, 20, 38, 32, hexc("#10121c"))


@item(40, 40)
def watch_bell(s):
    """The tower's bell, come down with it and cracked through: it will not ring again."""
    s.p([(6, 34), (8, 14), (20, 4), (32, 14), (34, 34), (40, 39), (0, 39)], RUST)
    s.e(16, 0, 24, 6, RUST)
    s.d.line([(22, 10), (18, 22), (24, 34)], fill=OUT)


@item(48, 30)
def rubble_arch(s):
    """The tower's doorway, still standing on its own in the rubble."""
    s.r(0, 8, 8, 29, STONE).r(40, 8, 48, 29, STONE)
    s.d.arc([(0, 0), (48, 20)], 180, 360, fill=hexc("#4c536c"))
    s.p([(0, 8), (6, 2), (24, 0), (42, 2), (48, 8), (40, 10), (24, 6), (8, 10)], STONE)
    s.p([(10, 29), (16, 22), (26, 24), (34, 29)], DARK)


@item(40, 22)
def stair_stones(s):
    """Steps of the tower stair, tumbled together."""
    s.r(0, 14, 18, 21, STONE).r(4, 8, 20, 14, STONE)
    s.p([(20, 21), (24, 10), (40, 12), (38, 21)], STONE)


# ------------------------------------------------------------------ 8: islands and the horde
@item(56, 26)
def shrieker_nest(s):
    """A nest the shriekers made: rags, bones, rope, trodden flat in a ring."""
    s.e(0, 8, 56, 25, RAGS).e(8, 11, 48, 21, hexc("#1e2030"))
    for x in (6, 16, 30, 44):
        s.l([(x, 12), (x + 6, 6)], BONE, 1)
    s.l([(10, 22), (46, 20)], ROPE, 1)


@item(44, 56)
def clawed_boulder(s):
    """A tall boulder by the nest, scratched four by four, higher than a man can reach."""
    s.p([(0, 55), (2, 16), (12, 2), (32, 0), (42, 14), (44, 55)], STONE)
    for x0 in (10, 24):
        for k in range(4):
            s.d.line([(x0 + k * 3, 8 + k), (x0 + k * 3 + 2, 30 + k)], fill=hexc("#1e2232"))


@item(50, 16)
def gnawed_rope(s):
    """A bridge rope chewed through: the ends ragged, teeth marks in the strands."""
    s.l([(0, 10), (20, 8)], ROPE, 2).l([(28, 10), (50, 12)], ROPE, 2)
    for k in range(3):
        s.d.line([(20, 8), (22 + k, 4 + k * 3)], fill=hexc("#8e8670"))
        s.d.line([(28, 10), (26 - k, 6 + k * 3)], fill=hexc("#8e8670"))


@item(20, 52)
def bone_totem(s):
    """Bones stacked on a stake by the horde: a skull on top, facing the way they came."""
    s.r(9, 10, 11, 51, GWOOD)
    for y in (24, 32, 40):
        s.l([(3, y), (17, y - 2)], BONE, 2)
    s.e(4, 2, 16, 14, BONE)
    s.d.point([(7, 7), (12, 7)], fill=OUT)


# ------------------------------------------------------------------ 9: the wyrm's road
@item(90, 30)
def shed_skin(s):
    """The wyrm's shed skin, a pale empty coil the length of three men, scales still in it."""
    s.e(0, 4, 40, 29, HIDE).e(8, 10, 32, 23, hexc("#1e2030"))
    s.p([(36, 22), (60, 16), (90, 22), (88, 28), (60, 24), (38, 28)], HIDE)
    for x in range(42, 86, 6):
        s.d.arc([(x, 18), (x + 6, 24)], 0, 180, fill=hexc("#46425a"))


@item(54, 40)
def scored_rock(s):
    """A boulder the wyrm went over: its side planed smooth and scored by scales."""
    s.p([(0, 39), (4, 16), (20, 4), (42, 6), (54, 22), (52, 39)], STONE)
    for y in (12, 18, 24, 30):
        s.d.line([(14, y), (50, y + 4)], fill=hexc("#9aa0b8"))


@item(30, 14)
def scale_pile(s):
    for x, y in ((0, 6), (8, 2), (14, 7), (22, 3)):
        s.p([(x, y + 6), (x + 3, y), (x + 8, y + 2), (x + 7, y + 7)], HIDE)


@item(34, 50)
def crushed_post(s):
    """A bridge post the wyrm went through: snapped low, the top splintered, the rope gone slack into the dark."""
    s.p([(4, 49), (8, 42), (26, 42), (30, 49)], STONE)
    s.r(12, 20, 20, 44, GWOOD)
    s.p([(12, 20), (14, 10), (16, 18), (18, 6), (20, 20)], GWOOD)
    s.l([(18, 26), (34, 34)], ROPE, 1)


# ------------------------------------------------------------------ 10: the lair, one long span to the ledge
@item(80, 40)
def ring_of_stones(s):
    """Echo stones set in a ring at the ledge's end: whatever stands inside it is heard to the bottom."""
    for x, h in ((0, 20), (16, 28), (34, 34), (52, 26), (68, 18)):
        s.p([(x, 39), (x + 1, 39 - h + 4), (x + 6, 39 - h), (x + 11, 39 - h + 4), (x + 12, 39)], DARK)
        s.d.ellipse([(x + 3, 39 - h + 8), (x + 9, 39 - h + 14)], outline=TEAL_D)
    rings(s, 40, 36, (10, 20, 30), 190, 350)


@item(60, 26)
def prey_bones(s):
    """What the wyrm brought up from the chasm and left: big bones, gnawed and smooth."""
    s.l([(0, 22), (30, 16)], BONE, 4).e(26, 10, 38, 22, BONE)
    for x in range(36, 58, 5):
        s.l([(x, 24), (x + 4, 8)], BONE, 2)


@item(24, 40)
def last_lamp(s):
    """A lamp somebody hung on a stake at the edge, still burning: for whom, nobody knows."""
    s.r(10, 8, 13, 39, GWOOD).r(6, 36, 18, 39, STONE)
    s.l([(12, 10), (18, 10)], IRON, 1)
    s.r(15, 12, 21, 21, IRON).r(16, 13, 20, 20, LAMP)


@item(36, 22)
def broken_horn(s):
    """A calling horn, stamped flat: the wyrm does not like to be called."""
    s.p([(0, 18), (6, 8), (18, 6), (30, 10), (36, 18), (26, 21), (10, 21)], BONE)
    s.d.line([(12, 8), (20, 20)], fill=OUT)


# ------------------------------------------------------------------ small things
@item(20, 8)
def plank_ends(s):
    s.r(0, 4, 12, 7, GWOOD).r(8, 1, 20, 4, GWOOD)


@item(22, 8)
def rope_scrap(s):
    s.l([(0, 6), (8, 3), (16, 6), (22, 4)], ROPE, 1)


@item(14, 10)
def pebble_cairn(s):
    for y, w in ((6, 7), (3, 5), (0, 3)):
        s.e(7 - w, y, 7 + w, y + 4, STONE)


@item(18, 8)
def iron_spikes(s):
    for x in (0, 6, 12):
        s.l([(x, 7), (x + 4, 1)], IRON, 1)


@item(16, 8)
def bone_bits(s):
    s.l([(0, 6), (8, 4)], BONE, 1).l([(10, 7), (16, 3)], BONE, 1)


@item(18, 8)
def ringing_pebbles(s):
    for x in (0, 8):
        s.e(x, 1, x + 7, 7, DARK)
        s.d.point([(x + 3, 4)], fill=TEAL)


@item(14, 8)
def frayed_knot(s):
    s.e(0, 1, 8, 7, ROPE).l([(7, 4), (14, 2)], ROPE, 1).l([(7, 5), (13, 7)], ROPE, 1)


@item(14, 10)
def tin_lamp(s):
    s.r(2, 2, 11, 9, IRON).r(4, 4, 9, 7, hexc("#2a2c38"))


@item(16, 8)
def chalk_stub(s):
    s.r(0, 4, 8, 7, hexc("#c8c8d0")).r(10, 5, 15, 7, hexc("#c8c8d0"))


@item(20, 8)
def rung_bits(s):
    s.l([(0, 6), (10, 4)], GWOOD, 1).l([(8, 7), (20, 7)], GWOOD, 1)


@item(16, 8)
def bat_bones(s):
    s.l([(0, 6), (8, 2), (16, 6)], BONE, 1).e(6, 4, 10, 7, BONE)


@item(18, 6)
def guano_spots(s):
    for x in (0, 7, 13):
        s.e(x, 1, x + 4, 4, GUANO)


@item(10, 10)
def soot_mark(s):
    s.e(0, 2, 10, 9, hexc("#1a1c26"))


@item(20, 8)
def splinters(s):
    for x in (0, 6, 12):
        s.l([(x, 7), (x + 6, 3)], GWOOD, 1)


@item(14, 8)
def barrel_hoop(s):
    s.d.ellipse([(0, 1), (13, 7)], outline=hexc("#555a6a"))


@item(16, 8)
def lost_glove(s):
    s.p([(0, 7), (2, 2), (10, 1), (14, 4), (12, 7)], RUST)


@item(18, 8)
def tower_rubble(s):
    for x, w in ((0, 6), (7, 5), (12, 6)):
        s.r(x, 7 - w, x + w, 7, STONE)


@item(12, 8)
def arrow_head(s):
    s.p([(0, 7), (6, 0), (12, 7), (6, 5)], IRON)


@item(18, 8)
def slate_shards(s):
    s.p([(0, 7), (4, 2), (8, 7)], STONE).p([(9, 7), (14, 3), (18, 7)], STONE)


@item(16, 8)
def rag_tatters(s):
    s.p([(0, 7), (4, 2), (10, 3), (8, 7)], RAGS).p([(10, 7), (16, 5), (14, 7)], RAGS)


@item(14, 8)
def gnawed_bone(s):
    s.l([(0, 6), (12, 3)], BONE, 2)
    s.d.point([(5, 4), (8, 4)], fill=OUT)


@item(16, 8)
def teeth(s):
    for x in (0, 5, 10):
        s.p([(x, 7), (x + 2, 1), (x + 4, 7)], BONE)


@item(20, 8)
def loose_scales(s):
    for x in (0, 7, 13):
        s.p([(x, 7), (x + 3, 2), (x + 6, 7)], HIDE)


@item(16, 8)
def wyrm_tooth(s):
    s.p([(0, 7), (8, 0), (16, 7)], BONE)


@item(16, 6)
def echo_shards(s):
    for x in (0, 6, 11):
        s.p([(x, 5), (x + 2, 1), (x + 4, 5)], ECHO)


@item(16, 8)
def lamp_oil(s):
    s.e(0, 2, 10, 8, IRON).r(8, 0, 11, 3, IRON)


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Chasm", "*.png")):
        if os.path.basename(old)[:-4] not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        save(img, f"Backgrounds/Scenes/Chasm/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#141824").save(os.path.join(ROOT, "Art", "Previews", "chasm_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
