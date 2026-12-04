"""
The Ashen Wilds (2-1), what lies in its ten locations. The prince climbs out of the Abyss into a burnt forest at
night: the king had the border woods burnt so that no exile could ever walk back out. What's left is the work of
the fire and of the men who set it: woodcutters' and hunters' things caught in it, the arsonists' pitch and torches,
the border wardens' posts, deserters who ran from the flames, and the first faded azure Eye of the kingdom. Every big
object stands in ONE location and nowhere else.
Palette: charcoal, ash grey, burnt wood; warm only in embers and fire; the Eye's faded azure once or twice.

Writes Assets/Resources/Art/Backgrounds/Scenes/Ashen/<name>.png and Art/Previews/ashen_scenes.png.
Run:  python Tools/ArtGen/ashen_scenes.py
"""
import glob
import os
from pixel import hexc, sheet
from world import ramp, save, trim, OUT
from halls_scenes import P

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
CHAR = ramp("#6a6070", "#4a4250", "#2e2834")       # charred wood
ASH = ramp("#d4ccc4", "#b9b0a8", "#7e766e")
ROCK = ramp("#6e6870", "#4e4852", "#322e36")
WOOD = ramp("#7a5e48", "#54402f", "#36281e")       # wood the fire missed
IRON = ramp("#7e7a86", "#524e5a", "#332f3a")
RUST = ramp("#8a5e48", "#5e3e30", "#3a2620")
AZURE = ramp("#8a9cb4", "#6a809c", "#4a5a70")      # the kingdom's faded azure
CLOTH = ramp("#7a7064", "#564e46", "#38322e")
BONE = ramp("#cfc6b4", "#a0967e", "#6a6250")
HIDE = ramp("#8a6e58", "#6a5242", "#46362c")
PITCH = ramp("#3a3036", "#221c22", "#120e12")
EMBER, FIRE, HOT = hexc("#c0402a"), hexc("#ff8a3a"), hexc("#ffd070")

ITEMS = {}
SCALE = 0.58
SIZES = dict(collapsed_tree=0.62, burnt_watchtower=0.62, felled_trunk=0.62)


def item(w, h):
    def deco(fn):
        def run():
            s = P(w, h, SIZES.get(fn.__name__, SCALE))
            fn(s)
            return s.c.img
        ITEMS[fn.__name__] = run
        return fn
    return deco


def embers(s, pts):
    """Embers still alive in charred wood: a red point with a hot one beside it."""
    for x, y in pts:
        s.d.point([(x, y)], fill=FIRE)
        s.d.point([(x + 1, y)], fill=EMBER)


def flames(s, x0, x1, y, h):
    w = x1 - x0
    s.d.polygon([(x0, y), (x0 + w // 4, y - h * 2 // 3), (x0 + w // 2, y - h), (x0 + w * 3 // 4, y - h // 2), (x1, y)], fill=FIRE)
    s.d.polygon([(x0 + w // 3, y), (x0 + w // 2, y - h // 2), (x1 - w // 3, y)], fill=HOT)


# ------------------------------------------------------------------ 1: the lip of the Abyss, where the burning began
@item(30, 70)
def charred_signpost(s):
    """The border signpost, burnt black: one arm points back down to the Abyss, the other, scorched blank, to the kingdom."""
    s.r(12, 6, 17, 69, CHAR).r(6, 64, 24, 69, ROCK)
    s.p([(0, 12), (24, 10), (28, 15), (24, 20), (0, 20)], CHAR)
    s.p([(30, 28), (6, 26), (2, 31), (6, 36), (30, 36)], CHAR)
    s.d.rectangle([(5, 14), (19, 16)], fill=hexc("#7e766e"))
    embers(s, [(14, 44), (13, 52)])


@item(36, 40)
def torch_barrel(s):
    """The arsonists' barrel of pitch, torches still stuck in it: they lit the forest from here and walked away."""
    s.e(4, 12, 32, 39, PITCH).r(4, 18, 32, 20, IRON).r(4, 32, 32, 34, IRON)
    for x, lean in ((10, -4), (18, 0), (25, 5)):
        s.l([(x, 14), (x + lean, 0)], WOOD, 2)
        s.r(x + lean - 1, 0, x + lean + 2, 4, CHAR)


@item(70, 40)
def burnt_cart(s):
    """A cart that tried to get out ahead of the fire: its wheels burnt through, its load of sacks gone to ash."""
    s.p([(4, 20), (60, 16), (62, 26), (6, 30)], CHAR)
    s.e(8, 22, 28, 40, CHAR).e(13, 27, 23, 35, hexc("#120e12"))
    s.p([(44, 26), (56, 22), (60, 40), (46, 40)], CHAR)
    s.l([(60, 20), (70, 34)], CHAR, 2)
    s.e(18, 8, 44, 20, ASH)
    embers(s, [(30, 22), (50, 30)])


# ------------------------------------------------------------------ 2: the woodcutters' clearing
@item(60, 34)
def burnt_woodpile(s):
    """The woodcutters' stacked logs, burnt where they stood, still in their rows."""
    for row, y in enumerate((22, 12, 2)):
        for i in range(5 - row):
            x = 4 + row * 6 + i * 11
            s.e(x, y, x + 11, y + 11, CHAR)
            s.d.ellipse([(x + 3, y + 3), (x + 7, y + 7)], fill=hexc("#241f28"))
    embers(s, [(20, 26), (38, 16)])


@item(40, 40)
def axe_in_stump(s):
    """A felling axe left in a stump when they ran; the handle burnt off short, the head red with rust."""
    s.p([(2, 39), (4, 18), (36, 16), (38, 39)], CHAR)
    s.e(4, 12, 36, 22, WOOD)
    s.d.ellipse([(12, 15), (28, 19)], fill=hexc("#7a5e48"))
    s.p([(18, 6), (28, 4), (28, 16), (18, 14)], RUST)
    s.l([(22, 10), (10, 6)], CHAR, 2)


@item(40, 34)
def sawhorse(s):
    """A sawhorse with a log on it half sawn, the saw still in the cut."""
    s.l([(4, 33), (12, 12)], WOOD, 2).l([(20, 33), (12, 12)], WOOD, 2).l([(22, 33), (30, 12)], WOOD, 2).l([(38, 33), (30, 12)], WOOD, 2)
    s.e(0, 4, 40, 14, CHAR)
    s.p([(18, 0), (24, 0), (26, 12), (20, 12)], IRON)


# ------------------------------------------------------------------ 3: the hunters' wood
@item(46, 54)
def hide_rack(s):
    """A hunters' drying frame, a hide still stretched on it, scorched brown at the edges."""
    s.l([(4, 53), (8, 2)], WOOD, 2).l([(42, 53), (38, 2)], WOOD, 2).l([(4, 4), (42, 4)], WOOD, 2).l([(6, 40), (40, 40)], WOOD, 2)
    s.p([(12, 8), (34, 8), (36, 22), (30, 36), (16, 36), (10, 22)], HIDE)
    s.p([(12, 8), (18, 8), (14, 18)], CHAR)


@item(36, 50)
def hunter_blind(s):
    """A hunters' blind of woven branches, burnt half through, a bow left inside."""
    s.p([(2, 49), (6, 14), (18, 4), (30, 14), (34, 49)], CHAR)
    s.p([(10, 49), (12, 26), (24, 26), (26, 49)], hexc("#120e12"))
    s.l([(16, 30), (22, 46)], WOOD, 1)


@item(34, 20)
def iron_trap(s):
    """A big iron trap staked to the ground, sprung on nothing, its chain rusted to the stake."""
    s.e(2, 8, 30, 19, IRON).e(7, 11, 25, 16, hexc("#120e12"))
    for x in range(6, 28, 4):
        s.r(x, 6, x + 1, 10, IRON)
    s.r(30, 4, 33, 19, WOOD)


# ------------------------------------------------------------------ 4: the firebreak, where they cut to stop it
@item(110, 34)
def felled_trunk(s):
    """A huge trunk felled across the firebreak, sawn through and left; the fire jumped it anyway."""
    s.e(0, 6, 30, 33, CHAR)
    s.d.ellipse([(6, 12), (22, 27)], fill=hexc("#54402f"))
    s.d.ellipse([(10, 16), (18, 23)], fill=hexc("#36281e"))
    s.r(14, 8, 108, 31, CHAR)
    s.l([(70, 8), (80, 0)], CHAR, 2).l([(92, 8), (98, 2)], CHAR, 2)
    embers(s, [(50, 14), (84, 22)])


@item(40, 40)
def pitch_cauldron(s):
    """The iron cauldron they boiled pitch in to paint the trees, on its stand over the ashes of its own fire."""
    s.l([(4, 39), (10, 14)], IRON, 2).l([(36, 39), (30, 14)], IRON, 2)
    s.e(4, 8, 36, 30, IRON).r(5, 8, 35, 12, PITCH)
    s.p([(8, 39), (14, 34), (26, 34), (32, 39)], ASH)
    embers(s, [(18, 36), (24, 37)])


@item(46, 40)
def firebreak_stakes(s):
    """A line of sharpened stakes marking where the firebreak should have held."""
    for i, x in enumerate((2, 12, 22, 32, 42)):
        h = 28 + (i % 2) * 8
        s.p([(x, 39), (x, 40 - h), (x + 2, 36 - h), (x + 4, 40 - h), (x + 4, 39)], CHAR if i != 3 else WOOD)
    s.p([(33, 10), (40, 12), (39, 22), (35, 18)], AZURE)                # a warden's rag tied on one stake


# ------------------------------------------------------------------ 5: the deserters' camp
@item(56, 44)
def lean_to(s):
    """A lean-to of branches and a cloak, where border men who ran from the fire hid; it caught too."""
    s.l([(4, 43), (34, 4)], WOOD, 2).l([(48, 43), (34, 4)], WOOD, 2)
    s.p([(10, 43), (34, 8), (46, 43)], CLOTH)
    s.p([(26, 20), (34, 8), (38, 22), (32, 26)], CHAR)
    s.p([(20, 43), (28, 30), (36, 43)], hexc("#120e12"))


@item(30, 16)
def cold_campfire(s):
    """A ring of stones round a fire nobody dared keep burning: only cold ash in it."""
    for x in (0, 6, 20, 26):
        s.e(x, 8, x + 6, 15, ROCK)
    s.p([(6, 15), (10, 8), (20, 8), (24, 15)], ASH)
    s.l([(8, 12), (22, 10)], CHAR, 1)


@item(28, 34)
def dropped_shield(s):
    """A border warden's shield thrown down in the run: the azure of the kingdom, the single Eye on it, faded nearly away."""
    s.p([(2, 0), (26, 0), (26, 16), (14, 33), (2, 16)], AZURE)
    s.e(8, 9, 20, 17, ASH)
    s.e(12, 11, 16, 15, hexc("#4a5a70"))
    s.p([(18, 0), (26, 0), (26, 14), (20, 8)], CHAR)


# ------------------------------------------------------------------ 6: the wayside shrine
@item(36, 66)
def forest_shrine(s):
    """A wayside shrine on a post, its little roof burnt off, the carved saint inside blackened faceless."""
    s.r(15, 30, 21, 65, CHAR).r(8, 60, 28, 65, ROCK)
    s.r(4, 10, 32, 32, CHAR).r(8, 14, 28, 30, hexc("#120e12"))
    s.e(13, 14, 23, 22, ROCK).r(14, 22, 22, 30, ROCK)
    s.l([(2, 10), (18, 2)], CHAR, 2)


@item(40, 20)
def offering_stones(s):
    """Stones piled by travellers who passed the shrine, one on each for a safe road. The road burnt anyway."""
    for x, y, w in ((0, 10, 12), (11, 8, 12), (22, 11, 10), (31, 12, 9), (6, 2, 10), (18, 1, 9)):
        s.e(x, y, x + w, y + 9, ROCK)


@item(30, 30)
def scorched_bucket_well(s):
    """A stone well-head by the shrine: the bucket's rope burnt, the bucket down in the water for good."""
    s.e(0, 12, 30, 29, ROCK).e(4, 12, 26, 18, hexc("#120e12"))
    s.r(2, 0, 5, 16, CHAR).r(25, 0, 28, 16, CHAR).r(2, 0, 28, 3, CHAR)


# ------------------------------------------------------------------ 7: the animals' wood
@item(60, 30)
def stag_bones(s):
    """The bones of a stag that didn't outrun it, antlers and all, grey with ash."""
    s.e(36, 14, 50, 24, BONE)
    s.l([(40, 14), (34, 2), (28, 4)], BONE, 1).l([(46, 14), (52, 2), (58, 4)], BONE, 1).l([(36, 6), (32, 0)], BONE, 1)
    s.l([(6, 26), (36, 22)], BONE, 2)
    for x in (10, 16, 22, 28):
        s.l([(x, 25), (x - 2, 16)], BONE, 1)


@item(46, 30)
def fox_den(s):
    """A fox's earth under burnt roots: they went to ground, and the fire went over."""
    s.p([(0, 29), (8, 10), (24, 4), (40, 10), (46, 29)], ROCK)
    s.e(14, 14, 32, 29, hexc("#120e12"))
    s.l([(4, 14), (20, 4), (30, 2)], CHAR, 2).l([(36, 8), (46, 0)], CHAR, 2)


@item(30, 44)
def hollow_hive(s):
    """A hollow log hive on its trestle: the bees gone, the comb melted and run down the bark."""
    s.l([(4, 43), (8, 26)], WOOD, 2).l([(26, 43), (22, 26)], WOOD, 2)
    s.r(2, 6, 28, 28, CHAR)
    s.e(10, 12, 18, 18, hexc("#120e12"))
    s.p([(12, 18), (16, 18), (15, 26), (13, 26)], RUST)


# ------------------------------------------------------------------ 8: the wardens' post
@item(60, 110)
def burnt_watchtower(s):
    """A border wardens' watchtower on four legs, its platform burnt through on one side, the ladder still up."""
    s.l([(6, 109), (16, 30)], CHAR, 3).l([(54, 109), (44, 30)], CHAR, 3)
    s.l([(18, 109), (20, 30)], CHAR, 2).l([(42, 109), (40, 30)], CHAR, 2)
    s.l([(10, 70), (50, 70)], CHAR, 1).l([(12, 50), (48, 50)], CHAR, 1)
    s.p([(10, 26), (50, 26), (50, 32), (30, 32), (24, 36), (10, 32)], CHAR)
    s.l([(12, 26), (12, 10)], CHAR, 2).l([(48, 26), (48, 14)], CHAR, 2).l([(12, 12), (40, 12)], CHAR, 2)
    s.l([(30, 109), (36, 32)], WOOD, 1)
    embers(s, [(28, 30), (46, 16)])


@item(40, 20)
def arrow_bundle(s):
    """A bundle of arrows dropped from the tower, the fletching burnt off, the heads still good."""
    for y in (4, 8, 12):
        s.l([(2, y + 2), (36, y)], WOOD, 1)
        s.r(36, y - 1, 39, y + 1, IRON)
    s.r(14, 2, 18, 16, CLOTH)


@item(22, 18)
def ash_buried_helm(s):
    """A warden's helm half buried in the ash, the azure plume burnt to a stub."""
    s.p([(0, 17), (4, 4), (11, 0), (18, 4), (22, 17)], IRON)
    s.r(4, 9, 18, 11, hexc("#120e12"))
    s.r(9, 0, 13, 3, AZURE)
    s.p([(0, 17), (6, 13), (16, 14), (22, 17)], ASH)


# ------------------------------------------------------------------ 9: where it still burns
@item(40, 46)
def burning_stump(s):
    """A stump still burning down into its own roots, as it has since the night it was lit."""
    s.p([(0, 45), (4, 22), (12, 14), (28, 14), (36, 22), (40, 45)], CHAR)
    flames(s, 8, 32, 18, 18)
    embers(s, [(10, 30), (28, 36), (18, 40)])


@item(60, 26)
def ember_log(s):
    """A log split open by the heat, its heart a seam of embers."""
    s.e(0, 6, 60, 25, CHAR)
    s.p([(8, 14), (30, 10), (52, 14), (30, 18)], RUST)
    s.d.point([(x, 14 + (x // 5) % 2) for x in range(12, 48, 3)], fill=FIRE)
    s.d.point([(24, 14), (36, 14)], fill=HOT)


@item(130, 56)
def collapsed_tree(s):
    """A great oak fallen across the way: its root plate torn up on one end, the trunk lying low and still smoking,
    the crown smashed flat into a heap of black branches on the other."""
    s.p([(0, 55), (2, 20), (10, 8), (22, 6), (30, 18), (28, 55)], ROCK)
    s.p([(4, 52), (6, 22), (14, 14), (24, 16), (26, 52)], CHAR)
    for (x0, y0), (x1, y1) in (((8, 22), (2, 30)), ((20, 18), (28, 8)), ((14, 44), (2, 50))):
        s.l([(x0, y0), (x1, y1)], CHAR, 1)
    s.p([(22, 30), (96, 38), (96, 50), (22, 46)], CHAR)
    s.p([(84, 55), (88, 36), (100, 26), (116, 24), (128, 34), (130, 55)], CHAR)
    for pts in (((92, 36), (104, 14), (112, 10)), ((106, 30), (122, 12)), ((118, 30), (128, 22)), ((96, 44), (86, 30))):
        s.l(list(pts), CHAR, 2)
    embers(s, [(40, 38), (62, 42), (80, 40), (108, 44)])


# ------------------------------------------------------------------ 10: the edge of the Burning Grove
@item(56, 40)
def shed_antler(s):
    """An antler the Ashen Stag shed, as long as a man, its tines still glowing at the tips."""
    s.l([(2, 38), (20, 30), (40, 20), (54, 4)], ASH, 3)
    s.l([(18, 31), (14, 14)], ASH, 2).l([(32, 24), (30, 6)], ASH, 2).l([(44, 16), (52, 20)], ASH, 2)
    s.d.point([(14, 13), (30, 5), (54, 3)], fill=FIRE)


@item(50, 24)
def ring_of_cinders(s):
    """A ring scorched into the ground where the Stag lay down: the grass round it grey, the middle black glass."""
    s.e(0, 8, 50, 23, ASH).e(6, 11, 44, 20, PITCH)
    embers(s, [(12, 15), (36, 17), (24, 12)])


@item(40, 26)
def cinder_heap(s):
    """A heap of cinders swept up by the wind against a stone, glowing at the bottom."""
    s.p([(0, 25), (8, 10), (20, 4), (32, 12), (40, 25)], ASH)
    s.p([(26, 25), (30, 8), (40, 12), (40, 25)], ROCK)
    embers(s, [(8, 22), (16, 23), (22, 21)])


# ------------------------------------------------------------------ small things
@item(14, 6)
def ember_coals(s):
    for x in (0, 5, 9):
        s.e(x, 1, x + 5, 6, CHAR)
    embers(s, [(2, 3), (10, 3)])


@item(18, 6)
def charred_twig(s):
    s.l([(0, 5), (10, 3), (18, 4)], CHAR, 1)


@item(16, 6)
def ash_pile(s):
    s.p([(0, 5), (6, 1), (12, 2), (16, 5)], ASH)


@item(8, 10)
def pinecone_burnt(s):
    s.e(0, 0, 8, 10, CHAR)


@item(12, 6)
def scorched_leaves(s):
    s.p([(0, 5), (4, 1), (8, 5)], RUST).p([(6, 5), (9, 2), (12, 5)], CHAR)


@item(16, 8)
def broken_arrow(s):
    s.l([(0, 7), (12, 3)], WOOD, 1)
    s.r(12, 2, 15, 4, IRON)


@item(10, 10)
def horseshoe(s):
    s.d.arc([(0, 0), (9, 12)], 180, 360, fill=hexc("#524e5a"))
    s.r(0, 5, 1, 9, IRON).r(8, 5, 9, 9, IRON)


@item(10, 12)
def cracked_flask(s):
    s.e(0, 4, 10, 12, ROCK).r(3, 0, 6, 4, ROCK)


@item(16, 6)
def burnt_rag(s):
    s.p([(0, 5), (4, 2), (16, 3), (12, 5)], CLOTH)


@item(12, 8)
def soot_rock(s):
    s.e(0, 1, 12, 8, ROCK)


@item(14, 8)
def singed_feather(s):
    s.p([(0, 7), (8, 2), (14, 0), (6, 6)], ASH)


@item(14, 6)
def small_bones(s):
    s.l([(0, 4), (10, 2)], BONE, 1).e(9, 0, 14, 5, BONE)


@item(12, 8)
def rusted_buckle(s):
    s.r(0, 1, 10, 8, RUST).r(3, 3, 7, 6, hexc("#120e12"))


STANDS = {}


def main():
    for old in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "Scenes", "Ashen", "*.png")):
        if os.path.basename(old)[:-4] not in ITEMS:
            os.remove(old)
            if os.path.exists(old + ".meta"):
                os.remove(old + ".meta")
    out = []
    for name, fn in ITEMS.items():
        img = trim(fn())
        save(img, f"Backgrounds/Scenes/Ashen/{name}.png")
        out.append((name, "", img))
    sheet(out, 3, 8, bg="#1a1418").save(os.path.join(ROOT, "Art", "Previews", "ashen_scenes.png"))
    print(len(out), "objects")


if __name__ == "__main__":
    main()
