"""
Act III - the Kingdom of Etheraion. Same style as world.py (dark #272833 outline, 3-tone ramps lit
from the top-left), but out of the Abyss: white marble, royal azure and gold, daylight.

Writes into Assets/Resources/Art/ (what the game loads):
  Backgrounds/3-1_GildedGate/        the city walls at dawn
  Backgrounds/3-2_CathedralOfTheEye/ the church that wrote the law of the eyes
  Backgrounds/3-3_RoyalHalls/        the palace galleries
  Backgrounds/3-3_ThroneRoom/        boss arena of the kingdom (1_back, ground, lights)
  Backgrounds/Props/                 lamp post, eye banner, statue, candelabra, censer, portrait, armor, golden throne
  Mobs/                              royal_halberdier, eye_zealot, gilded_hound, watcher_sigil, bastion_knight,
                                     ser_halvard, high_seer (the king: king_concepts.py + king_anims.py)
and previews into Art/Previews/kingdom_*.png.

Run:  python Tools/ArtGen/kingdom.py, then python Tools/ArtGen/sync_art.py
"""
import math
import random
from PIL import Image, ImageDraw
from pixel import hexc, Canvas
from world import (W, H, SCALE, OUT, BLACK, ramp, sprite, part, pad, trim, save, blank, hero, put, put_hero,
                   bands, heights, fill_below, fill_above, glow, chain_line, ground, particles, flatten,
                   text, text_w, bar, hud, export_layers, export_sprite, stage_gate, flat_shaded, shade_layers,
                   IRON, WOOD, GOLD, BONE, RED, CRIM, ASH, CLOTH, ICE, EYE_RED, GLOW_HI)

# ---------------------------------------------------------------- palette of the kingdom

MARBLE = ramp("#fbf7ee", "#d8d1c2", "#9c9484")
PLATE = ramp("#eef1f7", "#aab2c4", "#6b7290")
AZURE = ramp("#86b6ee", "#4472bc", "#27457e")
NAVY = ramp("#3e4f8a", "#28345e", "#18203e")
VEST = ramp("#fffaf0", "#e6dcc8", "#a99e86")
HOUND = ramp("#b9a58c", "#857058", "#56463a")
SKIN = ramp("#ffdcc2", "#e8a787", "#b46d5a")
BEARD = ramp("#ffffff", "#cfd0dc", "#8e8fa4")
ROYAL = ramp("#5a68b4", "#36408a", "#222858")
ERMINE = ramp("#ffffff", "#ece8f0", "#b4adc4")
SUN = hexc("#ffd87a")
SPECK = hexc("#272833")


def eye(d, x, y, iris=AZURE, big=False):
    """The One Eye: the kingdom's sigil, painted on everything that serves the law."""
    if big:
        d.ellipse([x - 4, y - 2, x + 4, y + 2], fill=BONE, outline=OUT)
        d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=iris)
        d.point((x, y), fill=OUT)
    else:
        d.ellipse([x - 2, y - 1, x + 2, y + 1], fill=BONE, outline=OUT)
        d.point((x, y), fill=iris)


# ---------------------------------------------------------------- bestiary (facing left)

def royal_halberdier():
    """MEDIUM. The city guard: kettle helm, azure tabard with the eye, a halberd longer than he is."""
    def legs(t):
        t.rect(10, 31, 12, 40, IRON)
        t.rect(15, 31, 17, 40, IRON)

    def torso(t):
        t.ell(8, 13, 19, 27, PLATE)

    def tabard(t):
        t.poly([(9, 17), (18, 17), (19, 33), (8, 33)], AZURE)

    def helm(t):
        t.ell(9, 4, 18, 14, PLATE)

    def brim(t):
        t.rect(7, 9, 20, 10, PLATE)

    def shaft(t):
        t.rect(5, 2, 5, 41, WOOD)

    def blade(t):
        t.poly([(5, 5), (1, 6), (1, 13), (5, 14)], IRON)
        t.poly([(4, 3), (6, 3), (5, 0)], IRON)
        t.poly([(6, 8), (9, 9), (6, 10)], IRON)

    def hand(t):
        t.ell(3, 19, 7, 22, PLATE)

    c = sprite(23, 42, [legs, torso, tabard, helm, brim, shaft, blade, hand])
    d = ImageDraw.Draw(c)
    d.line([(10, 12), (16, 12)], fill=OUT)
    d.point([(11, 12)], fill=hexc("#ffdcc2"))
    eye(d, 13, 24)
    d.line([(9, 33), (18, 33)], fill=GOLD)
    return c


def eye_zealot():
    """MEDIUM. Lay priest of the One Eye: gold mask with a single painted eye, swings a burning censer."""
    def robe(t):
        t.poly([(8, 11), (16, 11), (21, 37), (4, 37)], VEST)

    def sash(t):
        t.poly([(12, 12), (15, 12), (16, 37), (12, 37)], AZURE)

    def hood(t):
        t.ell(6, 3, 18, 16, VEST)

    def mask(t):
        t.ell(6, 6, 14, 15, GOLD)

    def arm(t):
        t.line([(9, 17), (6, 21), (5, 24)], VEST, 3)

    def censer(t):
        t.ell(1, 30, 7, 35, GOLD)

    c = sprite(23, 39, [robe, sash, hood, mask, arm, censer])
    d = ImageDraw.Draw(c)
    for y in range(25, 30, 2):
        d.point((4, y), fill=IRON)
    eye(d, 10, 10, AZURE)
    d.point([(3, 32), (5, 32)], fill=hexc("#ff7a2a"))
    for x, y in ((2, 27), (1, 25), (3, 23)):
        d.point((x, y), fill=hexc("#b4adc4"))
    return c


def gilded_hound():
    """LIGHT. War dog of the royal kennels in a gilded back plate. Fast, low, bites at the ankles."""
    def legs(t):
        for x in (7, 11, 19, 23):
            t.rect(x, 10, x + 1, 16, HOUND)

    def tail(t):
        t.line([(24, 6), (28, 3)], HOUND, 2)

    def body(t):
        t.ell(6, 4, 26, 13, HOUND)

    def plate(t):
        t.poly([(10, 4), (23, 4), (24, 8), (9, 8)], GOLD)

    def head(t):
        t.ell(3, 1, 11, 9, HOUND)

    def snout(t):
        t.rect(0, 5, 4, 8, HOUND)

    def ear(t):
        t.poly([(7, 2), (10, 1), (10, 5)], HOUND)

    c = sprite(30, 18, [legs, tail, body, plate, head, snout, ear])
    d = ImageDraw.Draw(c)
    d.point([(5, 4)], fill=hexc("#ffc44a"))
    d.point([(0, 5)], fill=OUT)
    d.line([(1, 8), (4, 8)], fill=BONE)
    for x in (12, 16, 20):
        d.point((x, 5), fill=AZURE)
    return c


def watcher_sigil():
    """LIGHT, flies. The law made flesh: a winged eye in a gold ring that dives at the accused."""
    img = blank(29, 25)
    glow(img, 14, 12, 12, hexc("#ffd87a"), 0.25, 3)
    c = Canvas(29, 25)

    def wings(t):
        t.poly([(9, 10), (1, 4), (3, 9), (0, 13), (5, 14), (9, 14)], MARBLE)
        t.poly([(19, 10), (27, 4), (25, 9), (28, 13), (23, 14), (19, 14)], MARBLE)

    def ring(t):
        t.ell(7, 5, 21, 19, GOLD)

    def white(t):
        t.ell(10, 8, 18, 16, BONE)

    for p in (wings, ring, white):
        part(c, p)
    d = ImageDraw.Draw(c.img)
    d.rectangle([12, 10, 15, 14], fill=AZURE)
    d.rectangle([13, 11, 14, 13], fill=OUT)
    d.point((12, 10), fill=hexc("#ffffff"))
    d.point([(14, 3), (14, 21)], fill=GOLD)
    img.alpha_composite(c.img)
    return img


def bastion_knight():
    """HEAVY. Plate wall with a tower shield and a flanged mace. Pushes you back, slams the shield."""
    def mace(t):
        t.rect(31, 6, 32, 26, WOOD)
        t.ell(28, 1, 35, 9, IRON)

    def back_arm(t):
        t.ell(26, 16, 34, 26, PLATE)

    def legs(t):
        t.rect(14, 30, 19, 40, PLATE)
        t.rect(23, 30, 28, 40, PLATE)

    def body(t):
        t.ell(10, 10, 32, 34, PLATE)

    def helm(t):
        t.rect(14, 1, 25, 14, PLATE)

    def crest(t):
        t.poly([(17, 1), (22, 1), (24, -3), (15, -3)], AZURE)

    def shield(t):
        t.poly([(1, 10), (14, 10), (14, 34), (8, 39), (1, 34)], AZURE)

    c = sprite(37, 42, [mace, back_arm, legs, (body, True, True, 2), helm, crest, shield])
    d = ImageDraw.Draw(c)
    d.line([(15, 7), (24, 7)], fill=OUT)
    d.point([(16, 7), (19, 7)], fill=hexc("#ffdcc2"))
    d.rectangle([2, 11, 13, 12], fill=GOLD)
    d.line([(7, 13), (7, 37)], fill=GOLD)
    eye(d, 7, 22, AZURE, big=True)
    d.line([(28, 16), (34, 16)], fill=OUT)
    return c


def ser_halvard():
    """MINI-BOSS 3-1. Captain of the Kingsguard. It was he who carried the infant prince to the Abyss."""
    def cloak(t):
        t.poly([(16, 14), (30, 14), (38, 50), (20, 50)], MARBLE)

    def legs(t):
        t.rect(15, 38, 19, 50, PLATE)
        t.rect(23, 38, 27, 50, PLATE)

    def body(t):
        t.ell(11, 14, 30, 40, PLATE)

    def tabard(t):
        t.poly([(15, 26), (26, 26), (27, 44), (14, 44)], NAVY)

    def helm(t):
        t.ell(12, 1, 26, 17, PLATE)

    def plume(t):
        t.poly([(20, 1), (32, -1), (38, 6), (30, 4), (22, 4)], RED)

    def blade(t):
        t.rect(6, 6, 8, 44, PLATE)
        t.poly([(6, 44), (8, 44), (7, 48)], PLATE)

    def guard(t):
        t.rect(2, 17, 12, 18, GOLD)
        t.rect(6, 12, 8, 16, WOOD)
        t.ell(5, 9, 9, 12, GOLD)

    def fists(t):
        t.ell(4, 13, 10, 18, PLATE)

    c = sprite(40, 51, [cloak, legs, body, tabard, helm, plume, blade, guard, fists])
    d = ImageDraw.Draw(c)
    d.line([(13, 9), (22, 9)], fill=OUT)
    d.line([(17, 6), (17, 14)], fill=OUT)
    d.point([(15, 9), (19, 9)], fill=hexc("#82d7f0"))
    eye(d, 20, 33, GOLD)
    d.line([(14, 44), (27, 44)], fill=GOLD)
    return c


def high_seer():
    """MINI-BOSS 3-2. Keeper of the law of the eyes. Blindfolded in gold: 'the law sees, so I need not.'"""
    def robe(t):
        t.poly([(16, 22), (32, 22), (42, 66), (6, 66)], VEST)

    def under(t):
        t.poly([(19, 30), (29, 30), (33, 66), (15, 66)], AZURE)

    def stole(t):
        t.poly([(17, 22), (21, 22), (19, 62), (15, 62)], GOLD)
        t.poly([(27, 22), (31, 22), (33, 62), (29, 62)], GOLD)

    def head(t):
        t.ell(16, 12, 30, 27, SKIN)

    def beard(t):
        t.poly([(17, 22), (29, 22), (25, 34), (21, 34)], BEARD)

    def mitre(t):
        t.poly([(15, 14), (31, 14), (29, 0), (23, -6), (17, 0)], VEST)

    def staff(t):
        t.rect(6, 10, 7, 66, GOLD)

    def sun(t):
        t.ell(1, 1, 12, 12, GOLD)

    def hand(t):
        t.ell(5, 30, 10, 35, SKIN)

    c = sprite(44, 68, [robe, under, stole, head, beard, mitre, staff, sun, hand])
    d = ImageDraw.Draw(c)
    d.rectangle([16, 17, 30, 19], fill=GOLD)
    d.line([(16, 20), (30, 20)], fill=OUT)
    eye(d, 23, 18, AZURE)
    eye(d, 23, 7, AZURE)
    for a in range(8):
        x = 6 + round(math.cos(a * math.pi / 4) * 7)
        y = 6 + round(math.sin(a * math.pi / 4) * 7)
        d.point((x, y), fill=SUN)
    eye(d, 6, 6, RED[:3] + (255,))
    return c


def king_aurelian(unmasked=False):
    """
    FINAL BOSS. King Aurelian, the father. Ermine and azure, a long grey beard, a great sword.
    A gold plate hides his right eye. Phase 2 (unmasked): the plate breaks and shows a crimson eye -
    he was born with mismatched eyes too, and threw his son away so no one would ever look closer.
    """
    def cape(t):
        t.poly([(22, 30), (52, 30), (72, 86), (6, 86)], ROYAL)

    def ermine(t):
        t.poly([(6, 79), (72, 79), (73, 86), (5, 86)], ERMINE)
        t.poly([(18, 26), (56, 26), (54, 36), (20, 36)], ERMINE)

    def body(t):
        t.ell(22, 30, 52, 66, GOLD)

    def belt(t):
        t.rect(23, 56, 51, 59, NAVY)

    def head(t):
        t.ell(25, 8, 47, 32, SKIN)

    def beard(t):
        t.poly([(25, 22), (47, 22), (44, 40), (38, 52), (34, 52), (28, 40)], BEARD)

    def crown(t):
        t.rect(25, 6, 47, 11, GOLD)
        for i, x in enumerate(range(26, 46, 5)):
            t.poly([(x, 7), (x + 3, 7), (x + 1, 0 if i in (1, 2) else 2)], GOLD)

    def blade(t):
        t.poly([(10, 4), (14, 4), (14, 64), (12, 70), (10, 64)], PLATE)

    def hilt(t):
        t.rect(4, 64, 20, 66, GOLD)
        t.rect(11, 67, 13, 76, NAVY)
        t.ell(10, 76, 14, 80, GOLD)

    def fist(t):
        t.ell(7, 66, 17, 74, SKIN)

    c = sprite(79, 88, [cape, (body, True, True, 2), ermine, belt, head, beard, crown, blade, hilt, fist])
    d = ImageDraw.Draw(c)
    # ermine specks
    for x in range(8, 72, 6):
        d.point((x, 82), fill=SPECK)
    for x in range(22, 54, 6):
        d.point((x, 30), fill=SPECK)
    # brows, eyes: the left one ice-blue like the hero's, the right one under a gold plate
    d.line([(28, 15), (33, 16)], fill=hexc("#8e8fa4"))
    d.line([(39, 16), (44, 15)], fill=hexc("#8e8fa4"))
    d.rectangle([29, 18, 32, 20], fill=hexc("#ffffff"))
    d.rectangle([30, 18, 31, 20], fill=ICE)
    d.point((30, 20), fill=OUT)
    if unmasked:
        glow(c, 41, 19, 7, hexc("#ff2b4e"), 0.4, 3)
        d.rectangle([39, 18, 42, 20], fill=hexc("#ffffff"))
        d.rectangle([40, 18, 41, 20], fill=EYE_RED)
        d.point((40, 18), fill=hexc("#ffb0b0"))
        d.line([(43, 14), (46, 11)], fill=hexc("#a64545"))
        d.point([(48, 24), (50, 27)], fill=GOLD)   # shards of the broken plate
    else:
        d.ellipse([37, 15, 45, 23], fill=GOLD, outline=OUT)
        d.point((39, 17), fill=hexc("#fff3b0"))
        eye(d, 41, 19, ICE)
    d.line([(32, 28), (40, 28)], fill=hexc("#8e8fa4"))
    # gems on the crown and the breastplate's eye
    for x, col in ((28, ICE), (36, EYE_RED), (44, ICE)):
        d.point((x, 8), fill=col)
    eye(d, 37, 47, ICE, big=True)
    d.line([(12, 6), (12, 62)], fill=hexc("#ffffff"))
    return c


# ---------------------------------------------------------------- props (sprite, feet)

@flat_shaded
def lamp_post():
    img = blank(15, 46)
    glow(img, 7, 6, 7, hexc("#ffb84a"), 0.35, 2)
    d = ImageDraw.Draw(img)
    d.rectangle([6, 10, 8, 45], fill=OUT)
    d.line([(7, 10), (7, 45)], fill=hexc("#4c4f5e"))
    d.rectangle([4, 42, 10, 45], fill=hexc("#4c4f5e"), outline=OUT)
    d.rectangle([4, 2, 10, 9], fill=hexc("#ffc46b"), outline=OUT)
    d.line([(7, 2), (7, 9)], fill=hexc("#7a3a1a"))
    d.polygon([(3, 2), (11, 2), (7, -1)], fill=hexc("#4c4f5e"))
    return img, (7, 45)


@flat_shaded
def eye_banner():
    """Hangs from the top of the screen: an azure banner with the One Eye."""
    img = blank(18, 64)
    d = ImageDraw.Draw(img)
    d.line([(9, 0), (9, 12)], fill=hexc("#6a4428"))
    d.rectangle([1, 12, 17, 13], fill=GOLD, outline=OUT)
    d.polygon([(2, 14), (16, 14), (16, 58), (9, 52), (2, 58)], fill=hexc("#4472bc"), outline=OUT)
    d.line([(3, 15), (3, 55)], fill=hexc("#86b6ee"))
    d.line([(15, 15), (15, 55)], fill=hexc("#27457e"))
    eye(d, 9, 30, AZURE, big=True)
    d.line([(4, 44), (14, 44)], fill=GOLD)
    return img, (9, 0)


def banner_post():
    """The azure banner on a post of its own: for open sky, where there is no ceiling to hang it from."""
    img = blank(26, 84)
    d = ImageDraw.Draw(img)
    d.rectangle([2, 4, 4, 83], fill=hexc("#4a3a30"))
    d.line([(2, 4), (2, 83)], fill=hexc("#6e5844"))
    d.rectangle([0, 80, 6, 83], fill=hexc("#4e4868"))
    d.rectangle([1, 1, 5, 4], fill=GOLD, outline=OUT)
    d.rectangle([2, 8, 25, 9], fill=hexc("#4a3a30"))
    d.line([(4, 17), (11, 10)], fill=hexc("#4a3a30"), width=2)
    img.alpha_composite(eye_banner()[0].crop((0, 12, 18, 64)), (7, 8))
    return img, (3, 83)


def king_statue():
    """Wall prop: the king in marble on a plinth, sword raised. Weathered, behind the road."""
    c = Canvas(34, 92)

    def plinth(t):
        t.rect(3, 78, 30, 91, MARBLE)

    def robe(t):
        t.poly([(11, 30), (23, 30), (27, 78), (7, 78)], MARBLE)

    def head(t):
        t.ell(11, 18, 23, 32, MARBLE)

    def crown(t):
        t.poly([(11, 19), (23, 19), (24, 12), (21, 16), (17, 11), (13, 16), (10, 12)], MARBLE)

    def sword(t):
        t.rect(5, 2, 6, 36, MARBLE)
        t.rect(2, 34, 9, 35, MARBLE)

    def arm(t):
        t.line([(12, 36), (7, 34)], MARBLE, 3)

    for p in (plinth, robe, head, crown, sword, arm):
        part(c, p)
    d = ImageDraw.Draw(c.img)
    d.line([(4, 82), (29, 82)], fill=hexc("#9c9484"))
    d.line([(14, 27), (20, 27)], fill=hexc("#9c9484"))
    d.line([(20, 40), (18, 48), (21, 55)], fill=hexc("#9c9484"))   # crack
    img = c.img
    # muted: it stands in the background
    px = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b, a = px[x, y]
            if a:
                px[x, y] = (int(r * 0.62), int(g * 0.62), int(b * 0.7), a)
    return img, (17, 91)


@flat_shaded
def candelabra():
    img = blank(19, 32)
    for x in (3, 9, 15):
        glow(img, x, 3, 5, hexc("#ffb84a"), 0.35, 2)
    d = ImageDraw.Draw(img)
    d.rectangle([8, 12, 10, 31], fill=hexc("#b38f2e"), outline=OUT)
    d.rectangle([5, 29, 13, 31], fill=hexc("#eed878"), outline=OUT)
    d.line([(3, 12), (15, 12)], fill=OUT, width=3)
    d.line([(3, 12), (15, 12)], fill=hexc("#eed878"))
    for x in (3, 9, 15):
        d.rectangle([x - 1, 6, x + 1, 11], fill=hexc("#fff6e0"), outline=OUT)
        d.point((x, 4), fill=hexc("#ffc44a"))
        d.point((x, 3), fill=hexc("#fff3b0"))
    return img, (9, 31)


@flat_shaded
def hanging_censer():
    img = blank(16, 64)
    chain_line(img, 8, 0, 44, hexc("#b38f2e"), hexc("#eed878"))
    d = ImageDraw.Draw(img)
    d.ellipse([3, 43, 13, 52], fill=hexc("#b38f2e"), outline=OUT)
    d.line([(4, 46), (12, 46)], fill=hexc("#eed878"))
    d.point([(6, 49), (10, 49)], fill=hexc("#ff7a2a"))
    for i, (x, y) in enumerate(((7, 55), (9, 58), (6, 61), (8, 63))):
        d.point((x, y), fill=hexc("#b4adc4", 200 - i * 40))
    return img, (8, 0)


@flat_shaded
def portrait():
    """Wall prop: the royal family. The child's face is scratched out. Hangs above a little table."""
    img = blank(44, 100)
    d = ImageDraw.Draw(img)
    # frame + canvas
    d.rectangle([2, 10, 41, 56], fill=hexc("#b38f2e"), outline=OUT)
    d.rectangle([4, 12, 39, 54], fill=hexc("#eed878"))
    d.rectangle([6, 14, 37, 52], fill=hexc("#28345e"))
    # king (left), queen (right), child (middle, scratched)
    d.ellipse([9, 20, 17, 28], fill=hexc("#e8a787"))
    d.rectangle([9, 18, 17, 20], fill=hexc("#eed878"))
    d.polygon([(8, 52), (18, 52), (17, 30), (9, 30)], fill=hexc("#36408a"))
    d.polygon([(10, 27), (16, 27), (13, 36)], fill=hexc("#cfd0dc"))
    d.ellipse([27, 20, 35, 28], fill=hexc("#e8a787"))
    d.rectangle([27, 18, 35, 20], fill=hexc("#cfd0dc"))
    d.polygon([(26, 52), (36, 52), (35, 30), (27, 30)], fill=hexc("#6e1d33"))
    d.ellipse([18, 32, 25, 39], fill=hexc("#e8a787"))
    d.polygon([(18, 52), (25, 52), (24, 40), (19, 40)], fill=hexc("#acbbd0"))
    for k in range(4):
        d.line([(17 + k * 2, 31), (20 + k * 2, 41)], fill=hexc("#140e1c"))
    d.point([(14, 24), (30, 24)], fill=OUT)
    d.point([(12, 24)], fill=ICE)
    # table under it
    d.rectangle([10, 84, 33, 86], fill=hexc("#6a4428"), outline=OUT)
    d.line([(13, 87), (13, 99)], fill=hexc("#432818"), width=2)
    d.line([(30, 87), (30, 99)], fill=hexc("#432818"), width=2)
    glow(img, 21, 78, 6, hexc("#ffb84a"), 0.3, 2)
    d.rectangle([20, 77, 22, 83], fill=hexc("#fff6e0"), outline=OUT)
    d.point((21, 75), fill=hexc("#ffc44a"))
    return img, (22, 99)


def suit_of_armor():
    c = Canvas(20, 44)

    def stand(t):
        t.rect(3, 40, 16, 43, WOOD)

    def legs(t):
        t.rect(6, 28, 8, 40, PLATE)
        t.rect(11, 28, 13, 40, PLATE)

    def body(t):
        t.ell(4, 12, 15, 30, PLATE)

    def helm(t):
        t.ell(5, 2, 14, 13, PLATE)

    def spear(t):
        t.rect(1, 0, 1, 40, WOOD)

    for p in (stand, legs, body, helm, spear):
        part(c, p)
    d = ImageDraw.Draw(c.img)
    d.line([(6, 8), (13, 8)], fill=OUT)
    d.point([(1, 0)], fill=IRON)
    eye(d, 10, 21, AZURE)
    return c.img, (10, 43)


def golden_throne():
    img = blank(70, 128)
    fy = 127
    c = Canvas(70, 128)

    def back(t):
        t.poly([(8, fy - 40), (12, fy - 104), (35, fy - 124), (58, fy - 104), (62, fy - 40)], MARBLE)

    def seat(t):
        t.rect(4, fy - 44, 66, fy, GOLD)

    def cushion(t):
        t.poly([(16, fy - 98), (35, fy - 112), (54, fy - 98), (54, fy - 44), (16, fy - 44)], AZURE)

    def arms(t):
        t.rect(2, fy - 60, 12, fy - 30, GOLD)
        t.rect(58, fy - 60, 68, fy - 30, GOLD)

    for p in (back, seat, cushion, arms):
        part(c, p)
    d = ImageDraw.Draw(c.img)
    for k in range(-2, 3):
        d.polygon([(35 + k * 10 - 2, fy - 104 + abs(k) * 6), (35 + k * 10 + 2, fy - 104 + abs(k) * 6),
                   (35 + k * 10, fy - 118 + abs(k) * 6)], fill=hexc("#eed878"), outline=OUT)
    eye(d, 35, fy - 80, ICE, big=True)
    for y in (fy - 30, fy - 18):
        d.line([(6, y), (64, y)], fill=hexc("#b38f2e"))
    img.alpha_composite(c.img)
    return img, (35, fy)


# ---------------------------------------------------------------- stages

def towers(img, seed, base, color, rim, win):
    """City skyline that wraps at x = W: towers with cone roofs and spires, lit windows."""
    rnd = random.Random(seed)
    d = ImageDraw.Draw(img)
    x = 0
    while x < W:
        w = rnd.randint(10, 22)
        h = rnd.randint(18, 52)
        for ox in (0, W):
            x0 = x + ox - W if ox else x
            for xx in (x0, x0 + W):
                d.rectangle([xx, base - h, xx + w, H], fill=color)
                d.line([(xx, base - h), (xx, H)], fill=rim)
                if True:
                    d.polygon([(xx - 2, base - h), (xx + w // 2, base - h - w), (xx + w + 2, base - h)], fill=color)
                    d.line([(xx - 2, base - h), (xx + w // 2, base - h - w)], fill=rim)
                for k in range(2):
                    wy = base - h + 8 + k * 9
                    if wy < base - 4:
                        d.point((xx + w // 2, wy), fill=win)
        x += w + rnd.randint(2, 10)


def crenellations(img, top, color, rim):
    d = ImageDraw.Draw(img)
    d.rectangle([0, top, W, H], fill=color)
    d.line([(0, top), (W, top)], fill=rim)
    for x in range(0, W, 10):
        d.rectangle([x, top - 6, x + 5, top], fill=color)
        d.line([(x, top - 6), (x + 5, top - 6)], fill=rim)
    for row, y in enumerate(range(top + 6, H, 8)):
        off = 0 if row % 2 else 8
        for x in range(-off, W, 16):
            d.line([(x, y), (x, y + 7)], fill=rim)
        d.line([(0, y + 7), (W, y + 7)], fill=rim)


def frame_fg(color):
    fg = blank()
    fill_below(fg, [H if 30 < x < 290 else 160 + abs(x - (15 if x <= 30 else 305)) for x in range(W)], color)
    return fg


def gate_layers():
    """3-1: the first sky in years. Dawn over the walls of Etheraion."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#1c2550"), hexc("#f0a060"), 0, H, 8)
    glow(sky, 236, 112, 60, hexc("#ffe8a0"), 0.35, 5, sky=True)
    d = ImageDraw.Draw(sky)
    d.ellipse([224, 100, 248, 124], fill=hexc("#fff3c8"))
    for cx, cy, w in ((60, 40, 50), (150, 26, 70), (280, 56, 40)):
        d.rectangle([cx - w // 2, cy, cx + w // 2, cy + 2], fill=hexc("#5a5a90"))
        d.rectangle([cx - w // 3, cy - 2, cx + w // 4, cy], fill=hexc("#7a6a9a"))
    for x, y in ((110, 60), (118, 57), (126, 61)):
        d.point([(x - 1, y - 1), (x, y), (x + 1, y - 1)], fill=hexc("#2a2440"))
    particles(sky, 31, 12, [hexc("#ffe8a0")], 0, 90)

    far = blank()
    towers(far, 33, 112, hexc("#5a4a7a"), hexc("#7a6a9a"), hexc("#ffd87a"))
    # the palace on its hill, a little taller than the rest
    d = ImageDraw.Draw(far)
    for x in (150, 150 + W, 150 - W):
        d.rectangle([x, 50, x + 20, 112], fill=hexc("#5a4a7a"))
        d.polygon([(x - 4, 50), (x + 10, 22), (x + 24, 50)], fill=hexc("#5a4a7a"))
        d.line([(x + 10, 22), (x + 10, 14)], fill=hexc("#7a6a9a"))
        d.point((x + 10, 13), fill=hexc("#ffd87a"))
    fill_below(far, [112] * W, hexc("#4a3c68"))

    mid = blank()
    crenellations(mid, 96, hexc("#3a3456"), hexc("#524a72"))
    d = ImageDraw.Draw(mid)
    for x in (40, 200):
        d.rectangle([x - 14, 104, x + 14, 150], fill=hexc("#1c1830"))
        d.pieslice([x - 14, 92, x + 14, 118], 180, 360, fill=hexc("#1c1830"))
    for x in (110, 270):
        d.polygon([(x, 92), (x + 12, 92), (x + 12, 128), (x + 6, 122), (x, 128)], fill=hexc("#4472bc"))
        d.line([(x, 92), (x, 127)], fill=hexc("#86b6ee"))
        d.rectangle([x + 4, 104, x + 8, 107], fill=hexc("#eed878"))

    gr = blank()
    ground(gr, 150, hexc("#e6dcc8"), hexc("#a99e86"), hexc("#3a3448"), hexc("#7a7062"))
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": frame_fg(hexc("#120e1c"))}


def stained_window(img, x, top, bottom):
    """Tall arched window with coloured panes and the One Eye in a rose at the top."""
    d = ImageDraw.Draw(img)
    w = 18
    d.rectangle([x - w - 2, top + w, x + w + 2, bottom + 2], fill=hexc("#120e1c"))
    d.pieslice([x - w - 2, top - 2, x + w + 2, top + 2 * w + 2], 180, 360, fill=hexc("#120e1c"))
    cols = [hexc("#4472bc"), hexc("#eed878"), hexc("#a8324a"), hexc("#86b6ee")]
    for yy in range(top + w, bottom, 6):
        for xx in range(x - w, x + w, 6):
            c = cols[((xx - x) // 6 + yy // 6) % 4]
            d.rectangle([xx, yy, xx + 4, yy + 4], fill=c[:3] + (210,))
    d.pieslice([x - w, top, x + w, top + 2 * w], 180, 360, fill=hexc("#28345e"))
    d.ellipse([x - 9, top + 6, x + 9, top + 18], fill=hexc("#fff6e0"))
    d.ellipse([x - 4, top + 8, x + 4, top + 16], fill=hexc("#4472bc"))
    d.ellipse([x - 2, top + 10, x + 2, top + 14], fill=hexc("#140e1c"))


def cathedral_layers():
    """3-2: nave of the Cathedral of the One Eye. Light falls through windows that all watch you."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#0e0c18"), hexc("#2c2840"), 0, H, 7)
    particles(sky, 41, 30, [hexc("#ffe8a0", 160)], 0, 140)

    far = blank()
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, W, H], fill=hexc("#1e1a2e"))
    for x in range(0, W, 16):
        d.line([(x, 0), (x, H)], fill=hexc("#241f36"))
    for x in (40, 120, 200, 280):
        stained_window(far, x, 22, 120)
    for x in (40, 120, 200, 280):
        shaft = blank()
        ImageDraw.Draw(shaft).polygon([(x - 16, 120), (x + 16, 120), (x + 40, 150), (x - 4, 150)], fill=hexc("#ffe8a0", 26))
        far.alpha_composite(shaft)

    mid = blank()
    d = ImageDraw.Draw(mid)
    for x in range(0, W, 80):
        for xx in (x, x + W):
            d.rectangle([xx - 7, 0, xx + 7, 150], fill=hexc("#3c3652"))
            d.line([(xx - 7, 0), (xx - 7, 150)], fill=hexc("#5e5878"))
            d.rectangle([xx - 10, 136, xx + 10, 150], fill=hexc("#2c2840"))
            d.rectangle([xx - 9, 12, xx + 9, 16], fill=hexc("#b38f2e"))
    for x in range(0, W, 80):
        d.arc([x + 6, -22, x + 74, 34], 0, 180, fill=hexc("#3c3652"), width=5)
    # pews
    for x in range(14, W, 40):
        d.rectangle([x, 134, x + 22, 150], fill=hexc("#432818"))
        d.line([(x, 134), (x + 22, 134)], fill=hexc("#6a4428"))

    gr = blank()
    d = ImageDraw.Draw(gr)
    for row, y in enumerate(range(150, H, 6)):
        for k, x in enumerate(range(0, W, 9)):
            c = hexc("#d8d1c2") if (k + row) % 2 == 0 else hexc("#3a3448")
            d.rectangle([x, y, x + 8, y + 5], fill=c)
    d.line([(0, 150), (W, 150)], fill=hexc("#eed878"))
    px = gr.load()
    for yy in range(156, H):
        for x in range(W):
            if (x + yy) % 2 == 0 or yy > 168:
                px[x, yy] = tuple(int(v * (0.55 if yy <= 168 else 0.35)) for v in px[x, yy][:3]) + (255,)
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": frame_fg(hexc("#0c0a14"))}


def halls_layers():
    """3-3: the royal galleries at dusk. Windows burn red; the walls are hung with the king's face."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#3a1424"), hexc("#ff9a5a"), 0, H, 7)

    far = blank()
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, W, H], fill=hexc("#1c2244"))
    for x in (40, 120, 200, 280):
        d.rectangle([x - 14, 30, x + 14, 118], fill=(0, 0, 0, 0))
        d.pieslice([x - 14, 16, x + 14, 44], 180, 360, fill=(0, 0, 0, 0))
        d.line([(x, 16), (x, 118)], fill=hexc("#1c2244"), width=2)
        d.line([(x - 14, 70), (x + 14, 70)], fill=hexc("#1c2244"), width=2)
        d.rectangle([x - 16, 118, x + 16, 122], fill=hexc("#b38f2e"))
    d.rectangle([0, 0, W, 10], fill=hexc("#141a34"))
    for x in range(0, W, 8):
        d.point((x + 4, 10), fill=hexc("#b38f2e"))
    d.rectangle([0, 126, W, H], fill=hexc("#28345e"))
    d.line([(0, 126), (W, 126)], fill=hexc("#eed878"))

    mid = blank()
    d = ImageDraw.Draw(mid)
    for x in range(0, W, 160):
        for xx in (x + 80, x + 80 - W, x + 80 + W):
            d.rectangle([xx - 9, 0, xx + 9, 150], fill=hexc("#d8d1c2"))
            d.line([(xx - 9, 0), (xx - 9, 150)], fill=hexc("#fbf7ee"))
            d.line([(xx + 9, 0), (xx + 9, 150)], fill=hexc("#9c9484"))
            d.rectangle([xx - 12, 20, xx + 12, 25], fill=hexc("#eed878"))
            d.rectangle([xx - 12, 140, xx + 12, 150], fill=hexc("#b38f2e"))
    # chandeliers
    for x in (0, 160, 320):
        d.line([(x, 0), (x, 26)], fill=hexc("#b38f2e"))
        d.line([(x - 14, 30), (x + 14, 30)], fill=hexc("#eed878"), width=2)
        for k in (-14, -7, 0, 7, 14):
            glow(mid, x + k, 25, 5, hexc("#ffb84a"), 0.35, 2)
            d.point((x + k, 27), fill=hexc("#fff3b0"))

    gr = blank()
    ground(gr, 150, hexc("#eed878"), hexc("#d8d1c2"), hexc("#3a3448"), hexc("#9c9484"))
    d = ImageDraw.Draw(gr)
    d.rectangle([0, 153, W, 165], fill=hexc("#8a1e34"))
    d.line([(0, 153), (W, 153)], fill=hexc("#eed878"))
    d.line([(0, 165), (W, 165)], fill=hexc("#eed878"))
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": frame_fg(hexc("#100c18"))}


def throne_room_layers():
    """Boss arena of Act III: white colonnade, azure banners, a rose window over the throne at x = 230."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#101428"), hexc("#3a3456"), 0, H, 7)
    back = blank()
    d = ImageDraw.Draw(back)
    d.ellipse([196, 4, 264, 72], fill=hexc("#120e1c"))
    d.ellipse([198, 6, 262, 70], fill=hexc("#28345e"))
    for a in range(12):
        ang = a * math.pi / 6
        d.line([(230, 38), (230 + math.cos(ang) * 31, 38 + math.sin(ang) * 31)], fill=hexc("#b38f2e"))
    d.ellipse([214, 28, 246, 48], fill=hexc("#fff6e0"))
    d.ellipse([224, 30, 236, 46], fill=hexc("#82d7f0"))
    d.ellipse([228, 34, 232, 42], fill=hexc("#140e1c"))
    for i, x in enumerate(range(10, W, 64)):
        d.rectangle([x, 20, x + 14, 150], fill=hexc("#cfc8b8"))
        d.line([(x, 20), (x, 150)], fill=hexc("#f4f0e6"))
        d.line([(x + 14, 20), (x + 14, 150)], fill=hexc("#8f8878"))
        d.rectangle([x - 3, 16, x + 17, 22], fill=hexc("#eed878"))
        d.rectangle([x - 3, 144, x + 17, 150], fill=hexc("#b38f2e"))
        if i % 2 == 0 and i != 4:
            d.polygon([(x + 18, 30), (x + 34, 30), (x + 34, 90), (x + 26, 82), (x + 18, 90)], fill=hexc("#4472bc"))
            d.line([(x + 18, 30), (x + 18, 90)], fill=hexc("#86b6ee"))
            eye(d, x + 26, 48, AZURE)
    gr = blank()
    ground(gr, 150, hexc("#eed878"), hexc("#cfc8b8"), hexc("#2a2638"), hexc("#8f8878"))
    lights = blank()
    shaft = blank()
    ImageDraw.Draw(shaft).polygon([(214, 40), (246, 40), (270, 150), (190, 150)], fill=hexc("#fff3c8", 34))
    lights.alpha_composite(shaft)
    glow(lights, 230, 100, 70, hexc("#ffd87a"), 0.22, 4)
    glow(lights, 230, 112, 40, hexc("#82d7f0"), 0.16, 3)
    return {"0_sky": sky, "1_back": back, "3_ground": gr, "5_lights": lights}


# ---------------------------------------------------------------- previews

MOBS = {}


def preview_stage(L, stuff_fn):
    return flatten(L, stuff_fn)


def main():
    for name, fn in [("royal_halberdier", royal_halberdier), ("eye_zealot", eye_zealot),
                     ("gilded_hound", gilded_hound), ("watcher_sigil", watcher_sigil),
                     ("bastion_knight", bastion_knight), ("ser_halvard", ser_halvard),
                     ("high_seer", high_seer)]:
        MOBS[name] = pad(fn())
        export_sprite(MOBS[name], f"Mobs/{name}.png")
    # The king is drawn by king_concepts.py (look B) and cut into game frames by king_anims.py,
    # which also writes Mobs/king_aurelian.png. Here he is only placed in the previews.
    from king_concepts import king_b
    MOBS["king_aurelian"] = pad(king_b(phase="p1"))
    MOBS["king_aurelian_unmasked"] = pad(king_b(phase="soldier"))

    props = {"lamp_post": lamp_post(), "eye_banner": eye_banner(), "banner_post": banner_post(), "king_statue": king_statue(),
             "candelabra": candelabra(), "hanging_censer": hanging_censer(), "royal_portrait": portrait(),
             "suit_of_armor": suit_of_armor(), "golden_throne": golden_throne()}
    for name, spr in props.items():
        export_sprite(spr, f"Backgrounds/Props/{name}.png")

    stages = {"3-1_GildedGate": gate_layers(), "3-2_CathedralOfTheEye": cathedral_layers(),
              "3-3_RoyalHalls": halls_layers(), "3-3_ThroneRoom": throne_room_layers()}
    for L in stages.values():
        shade_layers(L)
    for folder, L in stages.items():
        export_layers(L, f"Backgrounds/{folder}")
        save(L["3_ground"].crop((0, 150, 36, H)), f"Backgrounds/{folder}/ground_tile.png")

    # ---- previews (x4)
    def gate_stuff(img):
        put(img, props["lamp_post"], 30, 150)
        put(img, props["lamp_post"], 250, 150)
        put(img, props["eye_banner"], 180, 0)
        put_hero(img, 84, 150)
        put(img, MOBS["royal_halberdier"], 168, 150)
        put(img, MOBS["gilded_hound"], 210, 150)
        put(img, MOBS["watcher_sigil"], 140, 98)
        put(img, MOBS["bastion_knight"], 282, 150)
    p = flatten(stages["3-1_GildedGate"], gate_stuff)
    hud(p, 0.7, 0.5)
    save(p, "Previews/kingdom_3-1.png", SCALE)

    def cathedral_stuff(img):
        put(img, props["candelabra"], 24, 150)
        put(img, props["candelabra"], 296, 150)
        put(img, props["hanging_censer"], 160, 0)
        put_hero(img, 90, 150, "atkA2")
        put(img, MOBS["eye_zealot"], 176, 150)
        put(img, MOBS["eye_zealot"], 214, 150)
        put(img, MOBS["royal_halberdier"], 250, 150)
    p = flatten(stages["3-2_CathedralOfTheEye"], cathedral_stuff)
    hud(p, 0.55, 0.8)
    save(p, "Previews/kingdom_3-2.png", SCALE)

    def halls_stuff(img):
        put(img, props["royal_portrait"], 60, 150)
        put(img, props["suit_of_armor"], 200, 150)
        put(img, props["suit_of_armor"], 296, 150)
        put_hero(img, 120, 150, "walk2")
        put(img, MOBS["gilded_hound"], 176, 150)
        put(img, MOBS["bastion_knight"], 250, 150)
    p = flatten(stages["3-3_RoyalHalls"], halls_stuff)
    hud(p, 0.4, 0.3)
    save(p, "Previews/kingdom_3-3.png", SCALE)

    def throne_stuff(img):
        put(img, props["golden_throne"], 230, 150)
        put(img, MOBS["king_aurelian"], 226, 150)
        put_hero(img, 96, 150, "idle0")
    p = flatten(stages["3-3_ThroneRoom"], throne_stuff)
    name = "KING AURELIAN, YOUR FATHER"
    text(p, (W - text_w(name)) // 2, H - 22, name, hexc("#e3d6b8"), shadow=OUT)
    bar(p, 60, H - 14, 200, 4, 0.9, hexc("#c8213c"))
    hud(p, 0.8, 1.0)
    save(p, "Previews/kingdom_throne_room.png", SCALE)

    from pixel import sheet
    items = [("Royal Halberdier", "MEDIUM - long reach poke", MOBS["royal_halberdier"]),
             ("Eye Zealot", "MEDIUM - censer swing", MOBS["eye_zealot"]),
             ("Gilded Hound", "LIGHT - fast biter", MOBS["gilded_hound"]),
             ("Watcher Sigil", "LIGHT - flying diver", MOBS["watcher_sigil"]),
             ("Bastion Knight", "HEAVY - shield wall", MOBS["bastion_knight"]),
             ("Knight (scale ref)", "our hero", trim(hero("idle0"))),
             ("Ser Halvard", "MINI-BOSS 3-1", MOBS["ser_halvard"]),
             ("The High Seer", "MINI-BOSS 3-2", MOBS["high_seer"]),
             ("King Aurelian", "FINAL BOSS - phase 1", MOBS["king_aurelian"]),
             ("King Aurelian", "phase 2 - mantle off", MOBS["king_aurelian_unmasked"])]
    save(sheet([(a, b, pad(c) if a.startswith("Knight") else c) for a, b, c in items], 5, 5), "Previews/kingdom_mobs.png")
    print("kingdom art written")


if __name__ == "__main__":
    main()
