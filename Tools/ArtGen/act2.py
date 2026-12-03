"""
Act II - the Burned Border, between the Abyss and Etheraion. Same style as world.py / kingdom.py.

  2-1 The Ashen Wilds    the forests the crown set on fire so no exile could ever walk out of the Abyss.
                         Night, embers, falling ash. Boss: the Ashen Stag, the forest's spirit, still burning.
  2-2 Shattered March    the dead frontier forts of the old border. Dusk, crows, mud, faded azure banners.
                         Its ghost garrison still holds the line. Boss: the Iron Marshal.

Writes into Assets/Resources/Art/:
  Backgrounds/2-1_AshenWilds/, 2-1_BurningGrove/ (arena), 2-2_ShatteredMarch/, 2-2_FortCourtyard/ (arena)
  Backgrounds/Props/   charred_stump, ember_pile, burnt_tree, burning_tree, stake_fence, march_banner,
                       ruined_tower, broken_gate
  Mobs/                cinder_wolf, ash_wraith, scorched_deserter, ember_treant, ashen_stag,
                       hollow_legionnaire, carrion_crow, trench_rat, rampart_brute, iron_marshal
and previews into Art/Previews/act2_*.png.

Run:  python Tools/ArtGen/act2.py, then python Tools/ArtGen/sync_art.py
"""
import math
import random
from PIL import Image, ImageDraw
from pixel import hexc, Canvas
from world import (W, H, SCALE, OUT, BLACK, ramp, sprite, part, pad, trim, save, blank, hero, put, put_hero,
                   bands, heights, fill_below, fill_above, glow, ground, particles, flatten,
                   text, text_w, bar, hud, export_layers, export_sprite, flat_shaded, shade_layers,
                   IRON, WOOD, BONE, RED, CRIM, RUST, CLOTH)
from kingdom import frame_fg, eye

_BONE = BONE

# ---------------------------------------------------------------- palette of the border

CHAR = ramp("#5a5260", "#3a343f", "#221e27")      # charcoal: burnt fur, burnt wood
ASHW = ramp("#ece6de", "#b9b0a8", "#857c78")      # ash white
EMBER = ramp("#ffe08a", "#ff8a3a", "#c8461c")     # glowing
BARK = ramp("#6e5444", "#4a3428", "#2c1e18")      # burnt bark
MOSS = ramp("#8a9a5a", "#5e6e3a", "#3c4626")
STONE = ramp("#a29eaa", "#6e6a76", "#4a4752")
FADED = ramp("#a4b8cc", "#6a809c", "#46586e")     # the kingdom's azure, sun-bleached
FEATHER = ramp("#585070", "#2e2a38", "#1a1822")
RAT = ramp("#9a8a78", "#5e5048", "#3a302c")
OLDRED = ramp("#a04a4a", "#6e2e34", "#431a20")    # faded crimson cloak
FLESH = ramp("#d8a890", "#a87060", "#6e4438")

EMB = hexc("#ff8a3a")
EMB_HI = hexc("#ffe08a")
GHOST = hexc("#9fe0e8")
GHOST_HI = hexc("#e8ffff")


def embers(d, pts, hi=False):
    for x, y in pts:
        d.point((x, y), fill=EMB_HI if hi else EMB)


# ---------------------------------------------------------------- 2-1 bestiary (facing left)

def cinder_wolf():
    """LIGHT. A wolf burned to charcoal that never stopped running. Ember cracks, a tail of fire."""
    def legs(t):
        for x in (7, 11, 21, 25):
            t.rect(x, 12, x + 1, 19, CHAR)

    def tail(t):
        t.poly([(25, 7), (31, 2), (30, 7), (32, 9), (26, 11)], EMBER)

    def body(t):
        t.ell(6, 5, 28, 15, CHAR)

    def head(t):
        t.ell(1, 3, 12, 12, CHAR)

    def snout(t):
        t.rect(0, 7, 4, 10, CHAR)

    def ear(t):
        t.poly([(7, 4), (9, -1), (11, 4)], CHAR)

    c = sprite(33, 21, [legs, tail, body, head, snout, ear])
    d = ImageDraw.Draw(c)
    d.line([(13, 8), (15, 11), (17, 10)], fill=EMB)
    d.line([(20, 7), (22, 10)], fill=EMB)
    d.point([(9, 13), (24, 13)], fill=EMB)
    d.point([(4, 5), (5, 5)], fill=EMB_HI)
    d.point([(1, 10), (3, 10)], fill=_BONE)
    return c


def ash_wraith():
    """LIGHT, flies. Smoke that remembers a face. Swoops through you and leaves sparks behind."""
    c = Canvas(19, 27)

    def body(t):
        t.poly([(9, 1), (13, 5), (15, 11), (14, 17), (17, 23), (12, 20), (10, 26), (8, 21), (5, 25), (3, 19), (2, 12), (4, 5)], ASHW)

    def arm(t):
        t.line([(4, 13), (1, 16), (0, 19)], ASHW, 2)

    for p in (body, arm):
        part(c, p)
    d = ImageDraw.Draw(c.img)
    d.ellipse([5, 7, 12, 14], fill=hexc("#221e27"))
    d.point([(7, 10), (10, 10)], fill=EMB_HI)
    d.point([(8, 12)], fill=EMB)
    embers(d, [(14, 4), (16, 9), (3, 23), (12, 24)])
    return c.img


def scorched_deserter():
    """MEDIUM. A border soldier who ran from the fire and didn't make it. Charred mail, a snapped sword."""
    def legs(t):
        t.rect(10, 30, 12, 39, IRON)
        t.rect(15, 30, 17, 39, IRON)

    def torso(t):
        t.ell(8, 12, 19, 27, IRON)

    def tabard(t):
        t.poly([(9, 16), (18, 16), (19, 30), (16, 33), (13, 30), (10, 33), (8, 30)], FADED)

    def head(t):
        t.ell(9, 2, 18, 13, CHAR)

    def helm(t):
        t.poly([(8, 6), (19, 6), (18, 1), (13, -1), (9, 1)], IRON)

    def arm(t):
        t.line([(10, 16), (6, 20), (5, 23)], IRON, 2)

    def sword(t):
        t.rect(3, 12, 4, 22, IRON)
        t.rect(1, 22, 6, 23, RUST)

    c = sprite(23, 41, [legs, torso, tabard, head, helm, arm, sword])
    d = ImageDraw.Draw(c)
    d.point([(11, 9), (14, 9)], fill=EMB_HI)
    d.line([(11, 11), (14, 11)], fill=OUT)
    for x, y in ((10, 20), (16, 24), (12, 28), (17, 18)):
        d.point((x, y), fill=hexc("#221e27"))        # burn holes
    embers(d, [(13, 33), (9, 25), (18, 14)])
    d.line([(3, 12), (4, 13)], fill=EMB)              # still-hot break of the blade
    return c


def ember_treant():
    """HEAVY. A forest oak that burns from the inside and won't fall. Slow, sweeping branch-arms."""
    def back_arm(t):
        t.line([(30, 14), (36, 22), (38, 30)], BARK, 5)

    def roots(t):
        t.poly([(8, 44), (14, 38), (18, 44)], BARK)
        t.poly([(26, 44), (30, 38), (36, 44)], BARK)

    def trunk(t):
        t.poly([(13, 6), (30, 6), (33, 44), (10, 44)], BARK)

    def crown(t):
        t.line([(15, 7), (11, 0), (8, -2)], BARK, 2)
        t.line([(24, 6), (27, 0), (32, -1)], BARK, 2)
        t.line([(19, 6), (20, 1)], BARK, 2)

    def arm(t):
        t.line([(14, 16), (6, 24), (3, 34)], BARK, 5)
        t.line([(3, 34), (0, 38)], BARK, 2)
        t.line([(4, 33), (6, 39)], BARK, 2)

    img = blank(41, 47)
    glow(img, 21, 26, 18, EMB, 0.18, 3)
    c = sprite(41, 47, [back_arm, roots, trunk, crown, arm])
    img.alpha_composite(c)
    d = ImageDraw.Draw(img)
    d.line([(20, 12), (18, 18), (21, 24), (19, 32), (22, 40)], fill=EMB)
    d.line([(26, 16), (28, 22)], fill=EMB)
    d.line([(14, 28), (16, 34)], fill=EMB)
    d.ellipse([15, 12, 18, 15], fill=EMB_HI)
    d.ellipse([22, 12, 25, 15], fill=EMB_HI)
    d.line([(17, 19), (23, 20)], fill=EMB)
    embers(d, [(8, -1 + 2), (32, 1), (20, 2), (11, 1), (2, 37)], True)
    return img


def ashen_stag():
    """BOSS 2-1. The spirit of the burned forest: a stag of white ash with antlers that never stop burning."""
    Y = 10   # headroom for the antlers and their flames
    beams = [((15, 14), (11, 6), (13, -4)), ((11, 4), (4, 0)), ((12, 0), (17, -6)),
             ((19, 13), (21, 4), (27, -3)), ((21, 6), (29, 4)), ((22, 1), (21, -6))]
    tips = [(13, -4), (4, 0), (17, -6), (27, -3), (29, 4), (21, -6)]

    def far_legs(t):
        t.line([(27, 46), (26, 58), (28, 70)], ASHW, 2)
        t.line([(53, 46), (55, 58), (54, 70)], ASHW, 2)

    def antlers(t):
        for pts in beams:
            t.line(list(pts), BARK, 2)

    def tail(t):
        t.poly([(56, 32), (62, 28), (60, 36)], ASHW)

    def body(t):
        t.ell(20, 30, 59, 50, ASHW)

    def neck(t):
        t.poly([(14, 22), (23, 18), (31, 34), (22, 40)], ASHW)

    def legs(t):
        t.line([(23, 46), (21, 58), (22, 70)], ASHW, 3)
        t.line([(49, 46), (51, 58), (50, 70)], ASHW, 3)

    def head(t):
        t.ell(8, 14, 22, 26, ASHW)

    def snout(t):
        t.poly([(9, 19), (3, 22), (3, 27), (11, 27)], ASHW)

    def ear(t):
        t.poly([(18, 15), (26, 11), (22, 18)], ASHW)

    img = blank(64, 74 + Y)
    for x, y in tips:
        glow(img, x, y + Y, 7, EMB, 0.3, 2)
    c = Canvas(64, 74 + Y)
    for p in (far_legs, antlers, tail, body, neck, legs, head, snout, ear):
        part(c, lambda t, p=p: _shift(t, p, 0, Y))
    img.alpha_composite(c.img)
    d = ImageDraw.Draw(img)
    for x, y in tips:
        y += Y
        d.polygon([(x - 2, y + 1), (x + 2, y + 1), (x, y - 5)], fill=EMB)
        d.polygon([(x - 1, y + 1), (x + 1, y + 1), (x, y - 2)], fill=EMB_HI)
    d.point([(11, 19 + Y), (12, 19 + Y)], fill=EMB_HI)     # ember eye
    d.point([(4, 23 + Y)], fill=OUT)                       # nostril
    for pts in (((32, 40), (36, 46), (40, 44)), ((46, 38), (50, 44)), ((26, 42), (28, 48))):
        d.line([(x, y + Y) for x, y in pts], fill=EMB)     # cracks where the fire still lives
    for x in (21, 26, 49, 53):
        d.rectangle([x, 69 + Y, x + 2, 71 + Y], fill=hexc("#221e27"))   # burnt hooves
    return img


def _shift(t, fn, dx, dy):
    """Draws part `fn` moved by (dx, dy) on canvas `t` (for sprites that need headroom)."""
    class Moved:
        def __init__(self, c):
            self.c = c

        def rect(self, x0, y0, x1, y1, col):
            self.c.rect(x0 + dx, y0 + dy, x1 + dx, y1 + dy, col)

        def ell(self, x0, y0, x1, y1, col):
            self.c.ell(x0 + dx, y0 + dy, x1 + dx, y1 + dy, col)

        def poly(self, pts, col):
            self.c.poly([(x + dx, y + dy) for x, y in pts], col)

        def line(self, pts, col, w=1):
            self.c.line([(x + dx, y + dy) for x, y in pts], col, w)
    fn(Moved(t))


# ---------------------------------------------------------------- 2-2 bestiary (facing left)

def hollow_legionnaire():
    """MEDIUM. Ghost of a border legionary in rusted mail. Round shield up, spear low: still on watch."""
    def spear(t):
        t.rect(20, 0, 20, 38, WOOD)
        t.poly([(19, 0), (21, 0), (20, -4)], IRON)

    def cape(t):
        t.poly([(13, 12), (21, 12), (24, 34), (20, 31), (17, 35), (13, 32)], OLDRED)

    def legs(t):
        t.rect(9, 29, 11, 38, RUST)
        t.rect(14, 29, 16, 38, RUST)

    def torso(t):
        t.ell(7, 12, 19, 30, IRON)

    def helm(t):
        t.ell(8, 2, 18, 13, IRON)

    def crest(t):
        t.poly([(11, 2), (18, 0), (21, 4), (16, 3)], OLDRED)

    def shield(t):
        t.ell(0, 14, 11, 28, WOOD)

    c = sprite(23, 40, [spear, cape, legs, torso, helm, crest, shield])
    d = ImageDraw.Draw(c)
    d.line([(9, 8), (15, 8)], fill=OUT)
    d.point([(10, 8), (13, 8)], fill=GHOST)
    d.ellipse([0, 14, 11, 28], outline=hexc("#8a4524"))
    d.ellipse([4, 19, 7, 22], fill=hexc("#7a7e8c"), outline=OUT)
    d.point([(3, 30), (5, 34), (16, 36)], fill=GHOST)   # ghost-light leaking from the joints
    return c


def carrion_crow():
    """LIGHT, flies. Fat crows of the battlefield. They come in flocks and peck at the eyes."""
    def wing_back(t):
        t.poly([(10, 6), (18, 0), (21, 3), (15, 8)], FEATHER)

    def body(t):
        t.ell(4, 5, 17, 13, FEATHER)

    def tail(t):
        t.poly([(15, 9), (21, 12), (16, 13)], FEATHER)

    def head(t):
        t.ell(1, 3, 8, 9, FEATHER)

    def wing(t):
        t.poly([(8, 7), (14, 2), (16, 6), (12, 11)], FEATHER)

    c = sprite(23, 15, [wing_back, tail, body, head, wing])
    d = ImageDraw.Draw(c)
    d.polygon([(1, 5), (-2, 7), (1, 8)], fill=hexc("#c8b070"))
    d.point((3, 5), fill=hexc("#ff4a3a"))
    d.point([(9, 13), (11, 13)], fill=hexc("#c8b070"))
    return c


def trench_rat():
    """LIGHT. Rats the size of dogs, fat on the dead of the march. Bite and run."""
    def tail(t):
        t.line([(18, 9), (22, 6), (25, 7)], FLESH)

    def legs(t):
        for x in (5, 9, 14, 17):
            t.rect(x, 10, x + 1, 13, RAT)

    def body(t):
        t.ell(4, 3, 20, 12, RAT)

    def head(t):
        t.poly([(6, 4), (0, 8), (2, 10), (8, 10)], RAT)

    def ear(t):
        t.ell(5, 1, 8, 5, FLESH)

    c = sprite(26, 15, [tail, legs, body, head, ear])
    d = ImageDraw.Draw(c)
    d.point((3, 7), fill=hexc("#ff4a3a"))
    d.point((0, 8), fill=OUT)
    d.point([(1, 10)], fill=_BONE)
    return c


def rampart_brute():
    """HEAVY. A giant of the garrison who tore the fort's gate off its hinges and carries it as a shield."""
    def back_arm(t):
        t.ell(30, 14, 39, 26, FLESH)

    def legs(t):
        t.rect(16, 32, 22, 43, RUST)
        t.rect(27, 32, 33, 43, RUST)

    def body(t):
        t.ell(13, 8, 38, 36, IRON)

    def head(t):
        t.ell(20, 0, 30, 11, FLESH)
        t.rect(20, 0, 30, 3, IRON)

    def gate(t):
        t.rect(0, 6, 15, 42, WOOD)

    c = sprite(41, 45, [back_arm, legs, (body, True, True, 2), head, gate])
    d = ImageDraw.Draw(c)
    d.line([(22, 6), (28, 6)], fill=OUT)
    d.point([(23, 6), (26, 6)], fill=GHOST)
    for y in (11, 24, 37):
        d.rectangle([0, y, 15, y + 2], fill=hexc("#4c4f5e"), outline=OUT)
    for x in (4, 8, 12):
        d.line([(x, 7), (x, 41)], fill=hexc("#432818"))
    d.ellipse([10, 21, 13, 24], fill=hexc("#7a7e8c"), outline=OUT)
    return c


def iron_marshal():
    """BOSS 2-2. Marshal of the old border. Dead for twenty years and still holding the line against the Abyss.
    Fights with the march's last banner: a spear-pole flying the kingdom's faded One Eye."""
    def flag(t):
        t.poly([(7, 4), (24, 6), (22, 14), (25, 22), (8, 20)], FADED)

    def cloak(t):
        t.poly([(24, 24), (42, 24), (52, 82), (47, 77), (42, 82), (36, 77), (31, 82), (26, 77)], OLDRED)

    def legs(t):
        t.rect(23, 60, 28, 82, IRON)
        t.rect(33, 60, 38, 82, IRON)

    def skirt(t):
        t.poly([(19, 54), (42, 54), (45, 66), (16, 66)], RUST)

    def torso(t):
        t.poly([(18, 28), (42, 28), (40, 56), (21, 56)], IRON)

    def helm(t):
        t.ell(21, 6, 37, 27, IRON)

    def plume(t):
        t.poly([(29, 6), (40, 1), (49, 9), (42, 8), (35, 9)], OLDRED)

    def pauldron(t):
        t.ell(35, 25, 46, 33, IRON)

    def pole(t):
        t.rect(5, 0, 7, 82, WOOD)
        t.poly([(4, 0), (8, 0), (6, -6)], IRON)

    def front_pauldron(t):
        t.ell(14, 25, 25, 33, IRON)

    def arm(t):
        t.line([(17, 31), (12, 36), (9, 39)], IRON, 3)

    def fist(t):
        t.ell(3, 36, 10, 43, IRON)

    c = Canvas(56, 92)
    for p in (flag, cloak, legs, skirt, torso, helm, plume, pauldron, pole, front_pauldron, arm, fist):
        part(c, lambda t, p=p: _shift(t, p, 0, 8))
    img = c.img
    d = ImageDraw.Draw(img)
    eye(d, 15, 21, FADED[:3] + (255,))              # the One Eye on the flag, sun-bleached
    d.line([(23, 22), (35, 22)], fill=OUT)           # visor slit
    d.point([(25, 22), (31, 22)], fill=GHOST)
    d.point([(25, 21), (31, 21)], fill=GHOST_HI)
    for x in (16, 47):
        d.line([(x - 2, 39), (x + 2, 39)], fill=RUST)  # rusted pauldron rims
    d.line([(29, 40), (32, 52)], fill=hexc("#4c4f5e"))   # an old sword-cut in the breastplate
    d.line([(20, 62), (41, 62)], fill=OUT)
    for x, y in ((9, 26), (12, 27), (20, 28)):
        d.point((x, y), fill=hexc("#46586e"))         # torn holes in the flag
    d.point([(26, 84), (40, 80), (18, 70)], fill=GHOST)   # ghost-light leaking at the joints
    return img


# ---------------------------------------------------------------- props (sprite, feet)

@flat_shaded
def charred_stump():
    img = blank(20, 16)
    d = ImageDraw.Draw(img)
    d.polygon([(2, 15), (4, 4), (8, 1), (11, 5), (14, 2), (16, 6), (18, 15)], fill=hexc("#3a2a24"), outline=OUT)
    d.line([(5, 6), (6, 14)], fill=hexc("#221e27"))
    d.point([(9, 8), (13, 11)], fill=EMB)
    return img, (10, 15)


def ember_pile():
    img = blank(24, 14)
    glow(img, 12, 10, 11, EMB, 0.3, 3)
    d = ImageDraw.Draw(img)
    d.ellipse([3, 8, 21, 13], fill=hexc("#2c1e18"), outline=OUT)
    for x, y in ((7, 9), (11, 10), (15, 9), (9, 11), (17, 11)):
        d.point((x, y), fill=EMB)
    d.point([(12, 9), (8, 10)], fill=EMB_HI)
    return img, (12, 13)


@flat_shaded
def burnt_tree():
    """Wall prop: a dead black tree in the background, broken branches, a few embers still in it."""
    img = blank(44, 110)
    d = ImageDraw.Draw(img)
    d.polygon([(16, 109), (19, 30), (22, 10), (25, 30), (28, 109)], fill=hexc("#231a1c"))
    for (x0, y0, x1, y1) in ((20, 40, 6, 26), (21, 32, 36, 16), (22, 22, 14, 8), (24, 52, 40, 40), (19, 60, 4, 50)):
        d.line([(x0, y0), (x1, y1)], fill=hexc("#231a1c"), width=2)
    d.point([(22, 46), (25, 70), (19, 84)], fill=EMB)
    return img, (22, 109)


def burning_tree():
    """Arena 2-1: the great oak at the heart of the grove, burning like a torch. Stands where a throne would."""
    img = blank(76, 130)
    glow(img, 38, 34, 38, EMB, 0.3, 4)
    c = Canvas(76, 130)

    def trunk(t):
        t.poly([(28, 129), (31, 60), (34, 36), (42, 36), (45, 60), (48, 129)], BARK)
        t.poly([(22, 129), (30, 118), (34, 129)], BARK)
        t.poly([(42, 129), (46, 118), (54, 129)], BARK)

    def branches(t):
        for (x0, y0, x1, y1) in ((35, 44, 14, 24), (41, 42, 62, 20), (38, 38, 36, 12), (36, 56, 18, 48), (42, 58, 60, 50)):
            t.line([(x0, y0), (x1, y1)], BARK, 3)

    for p in (branches, trunk):
        part(c, p)
    img.alpha_composite(c.img)
    d = ImageDraw.Draw(img)
    for x, y, h in ((14, 24, 12), (62, 20, 14), (36, 12, 16), (18, 48, 9), (60, 50, 9), (38, 36, 10)):
        d.polygon([(x - 4, y + 2), (x + 4, y + 2), (x, y - h)], fill=EMB)
        d.polygon([(x - 2, y + 2), (x + 2, y + 2), (x, y - h + 5)], fill=EMB_HI)
    d.line([(38, 70), (36, 90), (39, 110)], fill=EMB)
    d.ellipse([34, 76, 41, 84], fill=hexc("#1a0e0c"))
    return img, (38, 129)


@flat_shaded
def stake_fence():
    img = blank(30, 22)
    d = ImageDraw.Draw(img)
    for i, x in enumerate((3, 10, 17, 24)):
        top = 2 + (i % 2) * 3
        d.polygon([(x - 2, 21), (x - 2, top + 3), (x, top), (x + 2, top + 3), (x + 2, 21)], fill=hexc("#5a3e2a"), outline=OUT)
    d.line([(0, 12), (29, 10)], fill=hexc("#7a7e8c"))
    return img, (15, 21)


@flat_shaded
def march_banner():
    """A broken pole with the kingdom's faded azure banner and the One Eye, stuck in the mud."""
    img = blank(22, 56)
    d = ImageDraw.Draw(img)
    d.line([(10, 4), (12, 55)], fill=hexc("#4a3428"), width=2)
    d.polygon([(12, 6), (21, 8), (19, 16), (21, 26), (13, 24)], fill=hexc("#6a809c"), outline=OUT)
    eye(d, 16, 14, hexc("#46586e"))
    d.point([(18, 20), (14, 9)], fill=hexc("#46586e"))
    return img, (12, 55)


@flat_shaded
def ruined_tower():
    """Wall prop: half of a watchtower, its top bitten off."""
    img = blank(40, 104)
    d = ImageDraw.Draw(img)
    d.polygon([(4, 103), (6, 30), (12, 24), (16, 30), (22, 18), (28, 26), (34, 22), (36, 103)], fill=hexc("#3a3646"))
    for y in range(36, 100, 8):
        d.line([(6, y), (35, y)], fill=hexc("#2c2836"))
    d.rectangle([16, 50, 22, 62], fill=hexc("#14101c"))
    d.pieslice([16, 46, 22, 54], 180, 360, fill=hexc("#14101c"))
    return img, (20, 103)


@flat_shaded
def broken_gate():
    """Arena 2-2: the fort's broken gatehouse, an arch with one door hanging. Stands where a throne would."""
    img = blank(84, 120)
    d = ImageDraw.Draw(img)
    d.rectangle([4, 30, 22, 119], fill=hexc("#6e6a76"), outline=OUT)
    d.rectangle([62, 44, 80, 119], fill=hexc("#6e6a76"), outline=OUT)
    d.polygon([(4, 30), (22, 30), (40, 14), (52, 18), (58, 30), (62, 44), (80, 44), (76, 24), (60, 8), (40, 4), (18, 12)],
              fill=hexc("#6e6a76"), outline=OUT)
    d.rectangle([22, 40, 62, 119], fill=hexc("#14101c"))
    d.pieslice([22, 22, 62, 58], 180, 360, fill=hexc("#14101c"))
    d.polygon([(24, 119), (24, 60), (40, 62), (38, 119)], fill=hexc("#5a3e2a"), outline=OUT)
    for y in (70, 90, 108):
        d.line([(25, y), (38, y + 1)], fill=hexc("#4c4f5e"))
    for y in range(40, 119, 9):
        d.line([(5, y), (21, y)], fill=hexc("#4a4752"))
        d.line([(63, y + 4), (79, y + 4)], fill=hexc("#4a4752"))
    d.polygon([(66, 50), (78, 52), (76, 70), (68, 66)], fill=hexc("#6a809c"), outline=OUT)
    eye(d, 72, 58, hexc("#46586e"))
    return img, (42, 119)


# ---------------------------------------------------------------- stages

def dead_trees(img, seed, base, color, n, hmin, hmax, ember=None):
    """Bare burnt trunks with broken branches; wraps at x = W so the layer tiles."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for _ in range(n):
        x0 = rnd.randint(0, W - 1)
        h = rnd.randint(hmin, hmax)
        w = rnd.randint(2, 4)
        for x in (x0 - W, x0, x0 + W):
            d.polygon([(x - w, base), (x - 1, base - h), (x + 1, base - h), (x + w, base)], fill=color)
            for k in range(rnd.randint(2, 4)):
                y = base - h + 6 + k * h // 5
                s = rnd.choice((-1, 1))
                ln = rnd.randint(5, 12)
                d.line([(x, y), (x + s * ln, y - ln // 2)], fill=color, width=1 + (h > 60))
            if ember and rnd.random() < 0.6:
                d.point((x + rnd.randint(-1, 1), base - rnd.randint(5, h - 5)), fill=ember)


def ashen_layers():
    """2-1: the burned forest at night. The sky glows red low down; ash falls like snow."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#0e0a0e"), hexc("#5a2418"), 0, H, 8)
    glow(sky, 160, 150, 120, hexc("#ff6a2a"), 0.18, 4, sky=True)
    particles(sky, 51, 50, [hexc("#b9b0a8"), hexc("#857c78")], 0, 150)
    particles(sky, 52, 14, [EMB, EMB_HI], 40, 150)

    far = blank()
    fill_below(far, heights(53, 120, 10), hexc("#2a1a1c"), hexc("#3e2a26"))
    dead_trees(far, 54, 124, hexc("#2a1a1c"), 30, 30, 70, EMB)

    mid = blank()
    dead_trees(mid, 55, 152, hexc("#160e10"), 9, 70, 140, EMB)
    smoke = blank()
    sd = ImageDraw.Draw(smoke)
    for y, x0 in ((70, 0), (96, 60), (58, 180)):
        for x in (x0, x0 + W, x0 - W):
            sd.ellipse([x, y, x + 120, y + 10], fill=hexc("#857c78", 40))
    mid.alpha_composite(smoke)

    gr = blank()
    ground(gr, 150, hexc("#7a6e68"), hexc("#3e3438"), hexc("#120c0e"), hexc("#2a2226"))
    particles(gr, 56, 12, [EMB], 151, 158)
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": frame_fg(hexc("#0a0608"))}


def grove_arena_layers():
    """Arena 2-1: a clearing in a ring of burning trees, the great oak at x = 230."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#140a0c"), hexc("#6a2a1c"), 0, H, 7)
    back = blank()
    dead_trees(back, 61, 150, hexc("#1e1214"), 12, 80, 140, EMB)
    gr = blank()
    ground(gr, 150, hexc("#8a6a5a"), hexc("#3e2e2e"), hexc("#120a0a"), hexc("#2a1c1c"))
    lights = blank()
    glow(lights, 230, 100, 80, hexc("#ff7a2a"), 0.26, 4)
    glow(lights, 230, 70, 40, hexc("#ffe08a"), 0.16, 3)
    return {"0_sky": sky, "1_back": back, "3_ground": gr, "5_lights": lights}


def forts(img, seed, base, color, rim):
    """Ruined forts on the hills: towers with broken tops and gap-toothed walls. Wraps at x = W."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    for x0 in range(20, W, 80):
        x0 += rnd.randint(-10, 10)
        h = rnd.randint(24, 44)
        w = rnd.randint(10, 16)
        for x in (x0, x0 - W, x0 + W):
            d.polygon([(x, base), (x, base - h), (x + 3, base - h - 3), (x + 6, base - h + 2), (x + w - 3, base - h - 5),
                       (x + w, base - h), (x + w, base)], fill=color)
            d.line([(x, base), (x, base - h)], fill=rim)
            d.rectangle([x + w // 2 - 1, base - h + 8, x + w // 2 + 1, base - h + 12], fill=hexc("#14101c"))
            wl = rnd.randint(20, 40)
            d.rectangle([x + w, base - 12, x + w + wl, base], fill=color)
            for k in range(x + w, x + w + wl, 6):
                if rnd.random() < 0.7:
                    d.rectangle([k, base - 15, k + 3, base - 12], fill=color)


def march_layers():
    """2-2: the dead border at dusk. Forts on every hill, a palisade gone to stakes, crows overhead."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#1a1628"), hexc("#9a5a52"), 0, H, 8)
    glow(sky, 90, 128, 60, hexc("#ffb080"), 0.2, 4, sky=True)
    d = ImageDraw.Draw(sky)
    for cx, cy, w in ((50, 36, 60), (200, 22, 80), (290, 50, 40)):
        d.rectangle([cx - w // 2, cy, cx + w // 2, cy + 3], fill=hexc("#3a3048"))
        d.rectangle([cx - w // 3, cy - 2, cx + w // 4, cy], fill=hexc("#4a3a54"))
    for x, y in ((130, 44), (138, 40), (146, 46), (240, 70), (250, 66)):
        d.point([(x - 1, y - 1), (x, y), (x + 1, y - 1)], fill=hexc("#14101c"))

    far = blank()
    fill_below(far, heights(71, 112, 14), hexc("#3a3046"), hexc("#4e4058"))
    forts(far, 72, 108, hexc("#2e2838"), hexc("#4e4058"))
    # The forts' footings go down to the hill, or they float over its dips.
    px = far.load()
    for x in range(W):
        if px[x, 108][3] or px[x, 107][3]:
            for y in range(108, H):
                if px[x, y][3]:
                    if y > 108:
                        break
                px[x, y] = hexc("#2e2838")

    mid = blank()
    fill_below(mid, heights(73, 140, 6, 4, 1), hexc("#221c28"), hexc("#3a3040"))
    md = ImageDraw.Draw(mid)
    rnd = random.Random(74)
    for x in range(0, W, 7):
        if rnd.random() < 0.75:
            h = rnd.randint(14, 30)
            md.polygon([(x, 150), (x, 140 - h + 3), (x + 2, 140 - h), (x + 4, 140 - h + 3), (x + 4, 150)], fill=hexc("#2e2228"))
    for x in (40, 200):
        md.rectangle([x, 100, x + 26, 150], fill=hexc("#2a2432"))
        md.polygon([(x, 100), (x + 6, 94), (x + 12, 100), (x + 20, 92), (x + 26, 100)], fill=hexc("#2a2432"))

    gr = blank()
    ground(gr, 150, hexc("#8a7a66"), hexc("#4a3e36"), hexc("#141010"), hexc("#2e2620"))
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": frame_fg(hexc("#0c0a10"))}


def courtyard_arena_layers():
    """Arena 2-2: the inner yard of the last fort. Cracked walls, faded banners, the broken gate at x = 230."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#141224"), hexc("#6a4252"), 0, H, 7)
    back = blank()
    d = ImageDraw.Draw(back)
    d.rectangle([0, 60, W, 150], fill=hexc("#3a3646"))
    for x in range(0, W, 10):
        d.rectangle([x, 54, x + 5, 60], fill=hexc("#3a3646"))
    for y in range(66, 150, 8):
        off = 0 if (y // 8) % 2 else 8
        for x in range(-off, W, 16):
            d.line([(x, y), (x, y + 7)], fill=hexc("#2c2836"))
        d.line([(0, y + 7), (W, y + 7)], fill=hexc("#2c2836"))
    for x in (60, 140, 300):
        d.line([(x, 60), (x + 4, 70), (x + 1, 82), (x + 6, 96)], fill=hexc("#1c1824"))   # cracks in the wall
        d.line([(x + 4, 70), (x + 9, 74)], fill=hexc("#1c1824"))
    for x in (20, 100, 170, 270):
        d.polygon([(x, 64), (x + 16, 64), (x + 16, 110), (x + 8, 102), (x, 110)], fill=hexc("#6a809c"))
        eye(d, x + 8, 80, hexc("#46586e"))
    gr = blank()
    ground(gr, 150, hexc("#9a8a76"), hexc("#4e443c"), hexc("#141010"), hexc("#2e2620"))
    lights = blank()
    glow(lights, 230, 110, 70, hexc("#9fe0e8"), 0.14, 4)
    glow(lights, 230, 120, 36, hexc("#ffb080"), 0.12, 3)
    return {"0_sky": sky, "1_back": back, "3_ground": gr, "5_lights": lights}


# ---------------------------------------------------------------- export + previews

MOBS = {}


def main():
    for name, fn in [("cinder_wolf", cinder_wolf), ("ash_wraith", ash_wraith), ("scorched_deserter", scorched_deserter),
                     ("ember_treant", ember_treant), ("ashen_stag", ashen_stag),
                     ("hollow_legionnaire", hollow_legionnaire), ("carrion_crow", carrion_crow),
                     ("trench_rat", trench_rat), ("rampart_brute", rampart_brute), ("iron_marshal", iron_marshal)]:
        MOBS[name] = pad(trim(fn()))
        export_sprite(MOBS[name], f"Mobs/{name}.png")

    props = {"charred_stump": charred_stump(), "ember_pile": ember_pile(), "burnt_tree": burnt_tree(),
             "burning_tree": burning_tree(), "stake_fence": stake_fence(), "march_banner": march_banner(),
             "ruined_tower": ruined_tower(), "broken_gate": broken_gate()}
    for name, spr in props.items():
        export_sprite(spr, f"Backgrounds/Props/{name}.png")

    stages = {"2-1_AshenWilds": ashen_layers(), "2-1_BurningGrove": grove_arena_layers(),
              "2-2_ShatteredMarch": march_layers(), "2-2_FortCourtyard": courtyard_arena_layers()}
    for folder, L in stages.items():
        shade_layers(L)
        export_layers(L, f"Backgrounds/{folder}")
        save(L["3_ground"].crop((0, 150, 36, H)), f"Backgrounds/{folder}/ground_tile.png")

    def wilds(img):
        put(img, props["charred_stump"], 30, 150)
        put(img, props["ember_pile"], 270, 151)
        put(img, props["burnt_tree"], 200, 150)
        put_hero(img, 80, 150)
        put(img, MOBS["cinder_wolf"], 150, 150)
        put(img, MOBS["scorched_deserter"], 190, 150)
        put(img, MOBS["ash_wraith"], 128, 104)
        put(img, MOBS["ember_treant"], 262, 150)
    p = flatten(stages["2-1_AshenWilds"], wilds)
    hud(p, 0.75, 0.5)
    save(p, "Previews/act2_2-1.png", SCALE)

    def grove(img):
        put(img, props["burning_tree"], 230, 150)
        put(img, MOBS["ashen_stag"], 218, 150)
        put_hero(img, 90, 150, "atkA2")
    p = flatten(stages["2-1_BurningGrove"], grove)
    name = "THE ASHEN STAG"
    text(p, (W - text_w(name)) // 2, H - 22, name, hexc("#e3d6b8"), shadow=OUT)
    bar(p, 60, H - 14, 200, 4, 0.8, hexc("#c8213c"))
    hud(p, 0.6, 0.7)
    save(p, "Previews/act2_2-1_arena.png", SCALE)

    def march(img):
        put(img, props["stake_fence"], 26, 150)
        put(img, props["march_banner"], 120, 150)
        put(img, props["ruined_tower"], 300, 150)
        put_hero(img, 70, 150, "walk2")
        put(img, MOBS["trench_rat"], 150, 150)
        put(img, MOBS["hollow_legionnaire"], 190, 150)
        put(img, MOBS["carrion_crow"], 160, 96)
        put(img, MOBS["rampart_brute"], 250, 150)
    p = flatten(stages["2-2_ShatteredMarch"], march)
    hud(p, 0.5, 0.4)
    save(p, "Previews/act2_2-2.png", SCALE)

    def yard(img):
        put(img, props["broken_gate"], 230, 150)
        put(img, MOBS["iron_marshal"], 214, 150)
        put_hero(img, 96, 150)
    p = flatten(stages["2-2_FortCourtyard"], yard)
    name = "THE IRON MARSHAL"
    text(p, (W - text_w(name)) // 2, H - 22, name, hexc("#e3d6b8"), shadow=OUT)
    bar(p, 60, H - 14, 200, 4, 0.95, hexc("#c8213c"))
    hud(p, 0.7, 0.9)
    save(p, "Previews/act2_2-2_arena.png", SCALE)

    from pixel import sheet
    items = [("Cinder Wolf", "2-1 LIGHT - fast biter", MOBS["cinder_wolf"]),
             ("Ash Wraith", "2-1 LIGHT - flying swoop", MOBS["ash_wraith"]),
             ("Scorched Deserter", "2-1 MEDIUM - broken sword", MOBS["scorched_deserter"]),
             ("Ember Treant", "2-1 HEAVY - branch sweep", MOBS["ember_treant"]),
             ("The Ashen Stag", "BOSS 2-1", MOBS["ashen_stag"]),
             ("Trench Rat", "2-2 LIGHT - bite and run", MOBS["trench_rat"]),
             ("Carrion Crow", "2-2 LIGHT - flying flock", MOBS["carrion_crow"]),
             ("Hollow Legionnaire", "2-2 MEDIUM - shield + spear", MOBS["hollow_legionnaire"]),
             ("Rampart Brute", "2-2 HEAVY - gate shield", MOBS["rampart_brute"]),
             ("The Iron Marshal", "BOSS 2-2", MOBS["iron_marshal"]),
             ("Knight (scale ref)", "our hero", pad(trim(hero("idle0"))))]
    save(sheet(items, 5, 5), "Previews/act2_mobs.png")
    print("act II art written")


if __name__ == "__main__":
    main()
