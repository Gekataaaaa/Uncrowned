"""
King Aurelian redesign: three looks to pick from, next to the current sprite and the knight for scale.
Writes Art/Concepts/KingAurelian/king_A.png, king_B.png, king_C.png (native size, facing left)
and king_variants.png (sheet, x5).

Run:  python Tools/ArtGen/king_concepts.py
"""
import math
import os
from PIL import ImageDraw
from pixel import hexc, sheet, Canvas
from world import ROOT, OUT, sprite, part, pad, trim, hero, glow, GOLD, BONE, ICE, CRIM, IRON, EYE_RED, RED, VIO, ASH, GLOW_HI
from kingdom import PLATE, AZURE, NAVY, VEST, SKIN, BEARD, ROYAL, ERMINE, eye, king_aurelian

DIR = os.path.join(ROOT, "Art", "Concepts", "KingAurelian")
SPECK = hexc("#272833")


def king_a():
    """A - the Warrior King. Still a fighter at sixty: white plate, gold pauldrons, red cape,
    a greatsword raised. Short beard, plain circlet. The right eye hides behind a gold monocle-visor."""
    def cape(t):
        t.poly([(26, 24), (44, 24), (60, 84), (32, 84)], CRIM)

    def legs(t):
        t.rect(22, 64, 28, 84, PLATE)
        t.rect(34, 64, 40, 84, PLATE)

    def body(t):
        t.ell(16, 24, 46, 68, PLATE)

    def tabard(t):
        t.poly([(22, 42), (40, 42), (42, 74), (20, 74)], AZURE)

    def pauldrons(t):
        t.ell(36, 22, 50, 35, GOLD)

    def head(t):
        t.ell(22, 7, 38, 27, SKIN)

    def beard(t):
        t.poly([(22, 19), (38, 19), (36, 30), (30, 33), (24, 30)], BEARD)

    def circlet(t):
        t.rect(21, 5, 39, 8, GOLD)
        for x in (23, 29, 35):
            t.poly([(x, 6), (x + 3, 6), (x + 1, 0 if x == 29 else 2)], GOLD)

    def blade(t):
        t.poly([(13, 41), (18, 39), (8, 3), (5, 0), (4, 4)], PLATE)

    def guard(t):
        t.line([(8, 41), (21, 37)], GOLD, 2)
        t.line([(15, 42), (17, 49)], NAVY, 2)

    def front_pauldron(t):
        t.ell(10, 22, 25, 35, GOLD)

    def fist(t):
        t.ell(11, 37, 19, 45, PLATE)

    c = sprite(62, 86, [cape, legs, (body, True, True, 2), tabard, pauldrons, head, beard, circlet,
                        blade, guard, front_pauldron, fist])
    d = ImageDraw.Draw(c)
    d.line([(24, 14), (28, 15)], fill=hexc("#8e8fa4"))
    d.rectangle([25, 16, 27, 18], fill=hexc("#ffffff"))
    d.point([(26, 17)], fill=ICE)
    d.ellipse([31, 13, 37, 19], fill=GOLD, outline=OUT)
    d.point((34, 16), fill=ICE)
    d.line([(37, 16), (39, 22)], fill=GOLD)          # the visor's chain
    d.line([(27, 25), (33, 25)], fill=OUT)
    d.line([(6, 4), (14, 37)], fill=hexc("#ffffff"))   # edge of the blade
    eye(d, 31, 56, ICE, big=True)
    d.line([(20, 74), (42, 74)], fill=GOLD)
    d.point([(30, 2), (24, 4), (36, 4)], fill=ICE)
    return c


TOP = 8   # room above king B for tall crowns


def band(t, col=GOLD, h=4):
    """Crown band sliding down over the brow (king B's head is tilted forward)."""
    t.poly([(8, 18 + TOP), (29, 13 + TOP), (29, 13 + TOP - h), (8, 18 + TOP - h)], col)


def crown_spiked(t):
    """The first one: spiky gold, a size too big."""
    t.poly([(8, 18 + TOP), (29, 13 + TOP), (31, 6 + TOP), (26, 9 + TOP), (21, 1 + TOP), (16, 9 + TOP), (10, 5 + TOP)], GOLD)


def crown_imperial(t):
    """Closed imperial crown: crimson velvet cap, two gold arches, an orb and cross on top. Heavy, it tips him forward."""
    band(t)
    t.line([(10, 14 + TOP), (12, 4 + TOP), (18, -1 + TOP)], GOLD, 2)
    t.line([(28, 9 + TOP), (25, 2 + TOP), (18, -1 + TOP)], GOLD, 2)
    t.ell(16, -6 + TOP, 20, -2 + TOP, GOLD)
    t.rect(18, -8 + TOP, 18, -6 + TOP, GOLD)


def crown_thorns(t):
    """Penitent's crown of black iron thorns. He wears his guilt; drops of blood on the brow."""
    band(t, IRON, 2)
    for x, tip in ((9, (6, 6)), (13, (12, 3)), (17, (19, 0)), (21, (21, 2)), (25, (28, 1)), (28, (32, 6))):
        y = 18 - (x - 8) * 5 / 21 + TOP - 2
        t.poly([(x - 1, y), (x + 1, y), (tip[0], tip[1] + TOP)], IRON)


def crown_eyes(t):
    """Crown of watchers: every point ends in a little eye. The law of the eyes, worn on the head."""
    band(t)
    for x, top in ((10, 5), (16, 1), (22, 0), (28, 3)):
        y = 18 - (x - 8) * 5 / 21 + TOP - 4
        t.poly([(x - 1, y), (x + 2, y), (x + 1, top + TOP + 3)], GOLD)
        t.ell(x - 1, top + TOP, x + 3, top + TOP + 4, BONE)


def crown_tiara(t):
    """Triple tiara: king and high priest in one. A tall white cone with three gold rings and the One Eye on top."""
    t.poly([(9, 16 + TOP), (28, 11 + TOP), (25, -1 + TOP), (20, -6 + TOP), (14, -2 + TOP)], VEST)


def crown_broken(t):
    """Heavy old crown, dented, one point snapped off, a gem lost. Bound to his head with a strip of gold cloth."""
    band(t, GOLD, 6)
    t.poly([(8, 12 + TOP), (12, 12 + TOP), (10, 4 + TOP)], GOLD)
    t.poly([(15, 11 + TOP), (19, 10 + TOP), (17, 6 + TOP)], GOLD)      # snapped point
    t.poly([(22, 10 + TOP), (26, 9 + TOP), (25, 1 + TOP)], GOLD)


def crown_marks(d, kind):
    """Details drawn over a crown after shading."""
    if kind == "imperial":
        d.point([(13, 16 + TOP), (20, 14 + TOP), (26, 12 + TOP)], fill=ICE)
        d.point((18, 3 + TOP), fill=EYE_RED)
    elif kind == "thorns":
        d.point([(12, 17 + TOP), (12, 18 + TOP), (20, 16 + TOP)], fill=hexc("#de5050"))
    elif kind == "eyes":
        for x, top in ((10, 5), (16, 1), (22, 0), (28, 3)):
            d.point((x + 1, top + TOP + 2), fill=ICE if x != 22 else EYE_RED)
    elif kind == "tiara":
        for k, y in enumerate((14, 8, 2)):
            x0, x1 = 10 + k * 2, 27 - k * 2
            d.line([(x0, y + TOP + (x0 - 8) * -5 // 21 + 2), (x1, y + TOP + (x1 - 8) * -5 // 21 + 2)], fill=GOLD, width=2)
        eye(d, 19, -2 + TOP, ICE)
    elif kind == "broken":
        d.point((16, 10 + TOP), fill=OUT)      # empty gem socket
        d.point((22, 13 + TOP), fill=ICE)
        d.line([(19, 14 + TOP), (20, 11 + TOP)], fill=hexc("#b38f2e"))   # dent
    elif kind == "spiked":
        pass


def velvet_cap(t):
    t.poly([(10, 14 + TOP), (28, 9 + TOP), (25, 1 + TOP), (18, -2 + TOP), (12, 3 + TOP)], CRIM)


CROWNS = {"spiked": crown_spiked, "imperial": (velvet_cap, crown_imperial), "thorns": crown_thorns,
          "eyes": crown_eyes, "tiara": crown_tiara, "broken": crown_broken}


def mouth_grim(d):
    """Hard, downturned line under a drooping moustache: a man who has not smiled in years."""
    d.line([(8, 25), (14, 24)], fill=hexc("#ffffff"))          # moustache
    d.point([(7, 26), (15, 25)], fill=hexc("#ffffff"))
    d.line([(9, 27), (15, 27)], fill=OUT)
    d.point([(8, 28), (16, 28)], fill=OUT)                     # corners pulled down
    d.line([(10, 28), (14, 28)], fill=hexc("#b46d5a"))         # lower lip


def mouth_snarl(d):
    """Open, crooked mouth with a few yellowed teeth: the old king bares them at his son."""
    d.rectangle([9, 26, 15, 29], fill=OUT)
    d.point([(10, 26), (12, 26), (14, 26), (11, 29), (14, 29)], fill=hexc("#e3d6b8"))
    d.line([(10, 28), (13, 28)], fill=hexc("#6e1d33"))
    d.line([(8, 25), (15, 24)], fill=hexc("#ffffff"))


def mouth_mutter(d):
    """Small, sunken, slightly open: he whispers the law to himself."""
    d.line([(8, 25), (14, 24)], fill=hexc("#ffffff"))
    d.ellipse([10, 26, 13, 29], fill=OUT)
    d.point((11, 28), fill=hexc("#6e1d33"))
    d.point([(9, 27), (14, 28)], fill=hexc("#b46d5a"))
    d.point([(16, 27), (17, 29)], fill=hexc("#8e8fa4"))   # wrinkles at the corner


LIP = hexc("#b46d5a")
LIP_HI = hexc("#d98a7a")
GREY = hexc("#8e8fa4")
WHITE = hexc("#ffffff")


def mouth_walrus(d):
    """No mouth at all: a heavy white walrus moustache hangs over it, the ends drooping past the chin."""
    d.line([(7, 24), (16, 24)], fill=WHITE)
    d.line([(6, 25), (17, 25)], fill=WHITE)
    d.line([(5, 26), (9, 26)], fill=WHITE)
    d.line([(14, 26), (18, 26)], fill=WHITE)
    d.point([(5, 27), (6, 28), (17, 27), (18, 28)], fill=WHITE)
    d.line([(9, 26), (14, 26)], fill=GREY)                      # shadow under the moustache
    d.point([(6, 26), (7, 26)], fill=GREY)


def mouth_smirk(d):
    """Cold half-smile, one corner pulled up: he knows something his son doesn't."""
    d.line([(8, 25), (14, 24)], fill=WHITE)
    d.line([(9, 27), (13, 27)], fill=OUT)
    d.point([(14, 26), (15, 25)], fill=OUT)                     # the raised corner
    d.line([(10, 28), (13, 28)], fill=LIP)
    d.point((16, 26), fill=GREY)                                # dimple / wrinkle


def mouth_lips(d):
    """Plain closed mouth with real lips, thin and pressed together: calm, proud, unreadable."""
    d.line([(8, 25), (14, 24)], fill=WHITE)
    d.line([(9, 26), (14, 26)], fill=LIP)
    d.line([(9, 27), (14, 27)], fill=OUT)
    d.line([(10, 28), (13, 28)], fill=LIP_HI)
    d.point([(11, 28)], fill=hexc("#f0b0a0"))


def mouth_jowls(d):
    """Bitter old man's frown: deep lines from the nose down, a short mouth sunk between them."""
    d.line([(14, 24), (15, 26), (15, 28)], fill=LIP)            # nasolabial fold
    d.line([(8, 25), (14, 24)], fill=WHITE)
    d.line([(10, 27), (13, 27)], fill=OUT)
    d.point([(9, 28), (14, 28)], fill=OUT)
    d.point([(11, 29), (12, 29)], fill=GREY)                    # chin crease in the beard


MOUTHS = {"grim": mouth_grim, "snarl": mouth_snarl, "mutter": mouth_mutter,
          "walrus": mouth_walrus, "smirk": mouth_smirk, "lips": mouth_lips, "jowls": mouth_jowls}


PHASES = {
    "p1": "phase 1: two ice-blue eyes, one of them glass",
    "gem": "phase 2: the gem opens - it is his eye",
    "soldier": "phase 2: mantle off, old armour",
    "abyss": "phase 2: the Abyss in him, eyes ablaze",
}


def king_b(crown="spiked", mouth="jowls", phase="p1", layer="all"):
    """
    B - the Old King. Bent and gaunt, drowned in an ermine mantle; the crown is too big now and slides over
    his brow. Long white hair and beard, a bitter frown, a sceptre with a crimson gem.
    Lore: the gem IS his crimson eye. He tore it out as a young prince and wears a glass ice-blue one,
    so his eyes look matched. Phase 2 options: 'gem', 'soldier', 'abyss' (see PHASES).
    """
    soldier = phase == "soldier"
    abyss = phase == "abyss"
    MANTLE, INNER = (VIO, CRIM) if abyss else (ROYAL, VEST)
    FUR = ASH if abyss else ERMINE

    def mantle(t):
        t.poly([(16, 22), (44, 20), (58, 80), (8, 80)], MANTLE)

    def robe(t):
        t.poly([(22, 34), (34, 34), (37, 80), (19, 80)], INNER)

    # phase 2 'soldier': the mantle is thrown off, old plate underneath
    def legs(t):
        t.rect(20, 62, 25, 80, PLATE)
        t.rect(30, 62, 35, 80, PLATE)

    def skirt(t):
        t.poly([(18, 50), (38, 50), (43, 68), (40, 65), (36, 69), (31, 65), (26, 69), (21, 65), (15, 68)], VEST)

    def torso(t):
        t.ell(15, 26, 41, 56, PLATE)

    def hair(t):
        t.poly([(16, 14), (32, 12), (36, 44), (24, 40), (18, 30)], BEARD)

    def ermine(t):
        t.poly([(14, 26), (40, 22), (42, 32), (18, 36)], FUR)
        t.poly([(8, 74), (58, 74), (59, 80), (7, 80)], FUR)
        t.poly([(19, 36), (23, 36), (22, 74), (17, 74)], FUR)

    def head(t):
        t.ell(10, 13, 27, 31, SKIN)

    def nose(t):
        t.poly([(10, 21), (7, 26), (11, 27)], SKIN)

    def beard(t):
        t.poly([(11, 25), (25, 25), (22, 48), (17, 58), (13, 48)], BEARD)

    def sceptre(t):
        t.rect(3, 22, 4, 80, GOLD)

    def setting(t):
        t.poly([(0, 17), (8, 17), (6, 22), (2, 22)], GOLD)

    def orb(t):
        # crimson gem, the colour of the eye he hides
        t.poly([(4, 9), (8, 13), (7, 18), (4, 20), (1, 18), (0, 13)], RED)

    def hand(t):
        t.ell(2, 44, 8, 49, SKIN)

    rod = [sceptre, setting, hand] if abyss else [sceptre, setting, orb, hand]
    if layer == "sceptre":
        # only the sceptre and the hand that holds it, for animation (pivot: SCEPTRE_HAND)
        img = sprite(60, 82, rod)
        gem_marks(ImageDraw.Draw(img), phase)
        out = Canvas(60, 82 + TOP).img
        out.alpha_composite(img, (0, TOP))
        return out
    if soldier:
        parts = [legs, skirt, torso, hair, head, nose, beard]
    else:
        parts = [mantle, robe, hair, ermine, head, nose, beard]
    if layer == "all":
        parts += rod
    body = sprite(60, 82, parts)
    d = ImageDraw.Draw(body)
    if not soldier:
        for x in range(10, 58, 6):
            d.point((x, 77), fill=SPECK if not abyss else hexc("#231b36"))
        for x, y in ((22, 28), (30, 26), (36, 25)):
            d.point((x, y), fill=SPECK if not abyss else hexc("#231b36"))

    # eyes: left is his own (ice), right is glass (ice, a little too shiny)
    brow = hexc("#8e8fa4")
    if phase in ("soldier", "abyss"):
        d.line([(10, 19), (14, 21)], fill=OUT)                  # brows knitted in anger
        d.line([(16, 21), (20, 19)], fill=OUT)
    else:
        d.line([(10, 20), (14, 21)], fill=brow)
        d.line([(16, 21), (20, 20)], fill=brow)
    left, right = (EYE_RED, EYE_RED) if abyss else (ICE, ICE)
    d.rectangle([11, 22, 13, 23], fill=WHITE)
    d.point((11, 23), fill=left)
    if phase == "gem":
        # the glass eye has fallen out: an empty socket that glows from within, crimson veins around it
        d.rectangle([17, 22, 19, 23], fill=OUT)
        d.point((18, 23), fill=EYE_RED)
        for pts in (((20, 21), (22, 19), (23, 17)), ((20, 24), (22, 25)), ((16, 24), (15, 26))):
            d.line([(18, 23)] + list(pts), fill=hexc("#a8324a"))
        d.ellipse([25, 33, 28, 36], fill=WHITE, outline=OUT)   # the glass eye, rolling down the beard
        d.point((26, 34), fill=ICE)
    else:
        d.rectangle([17, 22, 19, 23], fill=WHITE)
        d.point((17, 23), fill=right)
        if not abyss:
            d.point((19, 22), fill=hexc("#e8f8ff"))             # the glass glints
    if abyss:
        for x, y in ((10, 22), (14, 22), (16, 21), (20, 22)):
            d.point((x, y), fill=hexc("#ff6a6a"))               # glow spilling out of the eyes
    MOUTHS[mouth](d)

    if soldier:
        d.line([(22, 36), (34, 36)], fill=OUT)
        d.line([(20, 44), (36, 44)], fill=OUT)
        d.line([(27, 30), (25, 40), (28, 48)], fill=hexc("#6b7290"))   # dents and a long scratch
    if abyss:
        x = 8
        k = 0
        while x < 56:
            w = 3 + (k * 5) % 3
            h = 5 + (k * 7) % 6
            lean = (-1, 1, 0)[k % 3]
            d.polygon([(x, 81), (x + w, 81), (x + w // 2 + lean, 81 - h)], fill=hexc("#7a35c8"))
            d.polygon([(x + 1, 81), (x + w - 1, 81), (x + w // 2 + lean, 83 - h)], fill=hexc("#b46bff"))
            d.point((x + w // 2 + lean, 82 - h), fill=GLOW_HI)
            x += w + 1
            k += 1
    if layer == "all":
        gem_marks(d, phase)
    c = Canvas(60, 82 + TOP)
    c.img.alpha_composite(body, (0, TOP))
    fns = CROWNS[crown]
    for fn in fns if isinstance(fns, tuple) else (fns,):
        part(c, fn)
    crown_marks(ImageDraw.Draw(c.img), crown)
    return c.img


SCEPTRE_HAND = (5, 46 + TOP)   # where the king's hand grips the sceptre, in king B's canvas


def gem_marks(d, phase):
    """Details on the sceptre's gem (or what is left of it)."""
    if phase == "gem":
        # the gem opens like an eye: crimson iris, black slit, cracks of light
        d.point([(3, 11), (2, 12)], fill=hexc("#ffd0d0"))
        d.ellipse([1, 12, 7, 18], fill=EYE_RED)
        d.line([(4, 13), (4, 17)], fill=OUT)
        d.point([(0, 10), (8, 10), (0, 20), (8, 19)], fill=hexc("#ff6a6a"))
        d.point([(4, 7), (9, 15), (-1, 15)], fill=hexc("#ff2b4e"))
        d.point([(1, 16), (7, 16)], fill=GOLD)
    elif phase == "abyss":
        # the gem has burst; violet abyss fire rises from the empty setting
        for x, y, h in ((2, 16, 7), (4, 16, 11), (6, 16, 6)):
            d.line([(x, y), (x, y - h)], fill=hexc("#b46bff"))
        d.point([(4, 4), (3, 8)], fill=GLOW_HI)
    else:
        # gem facets: a bright top-left facet, a dark core line, prongs of the setting
        d.point([(3, 11), (2, 12), (3, 12)], fill=hexc("#ffd0d0"))
        d.line([(4, 13), (4, 18)], fill=hexc("#a8324a"))
        d.point([(1, 16), (7, 16)], fill=GOLD)


def king_c():
    """C - the Sun-Masked King. No one has seen his face in thirty years: a gold sun mask with a single
    eye hole (the One Eye of the law), a crown of rays, white and gold robes, a royal glaive.
    Phase 2: the mask splits, and behind it are two eyes - ice and crimson, like his son's."""
    def rays(t):
        cx, cy = 34, 18
        for a in range(-5, 6):
            ang = -math.pi / 2 + a * 0.28
            tip = (cx + math.cos(ang) * 21, cy + math.sin(ang) * 21)
            side = (math.cos(ang + math.pi / 2) * 2.2, math.sin(ang + math.pi / 2) * 2.2)
            t.poly([(cx + side[0], cy + side[1]), tip, (cx - side[0], cy - side[1])], GOLD)

    def robe(t):
        t.poly([(22, 32), (46, 32), (60, 88), (8, 88)], VEST)

    def stole(t):
        t.poly([(29, 34), (39, 34), (42, 88), (26, 88)], AZURE)

    def collar(t):
        t.poly([(20, 28), (48, 28), (44, 38), (24, 38)], GOLD)

    def sleeves(t):
        t.line([(25, 36), (14, 42), (9, 47)], VEST, 5)
        t.line([(27, 40), (18, 54), (10, 63)], VEST, 5)

    def mask(t):
        t.ell(23, 7, 45, 31, GOLD)

    def shaft(t):
        t.rect(7, 12, 8, 88, NAVY)

    def blade(t):
        t.poly([(8, 13), (2, 9), (0, 0), (6, 4), (11, 10)], PLATE)

    def hands(t):
        t.ell(4, 44, 11, 50, VEST)
        t.ell(5, 60, 12, 66, VEST)

    c = sprite(64, 90, [rays, robe, stole, collar, mask, shaft, blade, sleeves, hands])
    d = ImageDraw.Draw(c)
    # mask: brows, one eye hole in the middle, a thin mouth slit
    d.arc([26, 12, 32, 18], 200, 340, fill=hexc("#b38f2e"))
    d.arc([36, 12, 42, 18], 200, 340, fill=hexc("#b38f2e"))
    d.ellipse([30, 16, 38, 22], fill=OUT)
    d.rectangle([33, 18, 35, 20], fill=ICE)
    d.point((33, 18), fill=hexc("#ffffff"))
    d.line([(30, 26), (38, 26)], fill=OUT)
    d.line([(34, 31), (34, 33)], fill=OUT)
    eye(d, 34, 33, ICE)
    d.line([(26, 88), (42, 88)], fill=GOLD)
    for y in (50, 64, 78):
        d.line([(28, y), (40, y)], fill=GOLD)
    return c


def main():
    os.makedirs(DIR, exist_ok=True)
    looks = [("A - Warrior King", "plate, sword, monocle-visor", king_a()),
             ("B - Old King", "gaunt, bound eye, eye sceptre", king_b()),
             ("C - Sun-Masked King", "one-eyed mask, glaive", king_c())]
    for name, img in zip("ABC", (l[2] for l in looks)):
        pad(img).save(os.path.join(DIR, f"king_{name}.png"))
    items = [("Current", "robe and beard", king_aurelian())] + looks + [("Knight", "scale", trim(hero("idle0")))]
    sheet([(a, b, pad(c)) for a, b, c in items], 5, 5).save(os.path.join(DIR, "king_variants.png"))

    # King B: crown options, full figure and a close-up of the head
    names = [("spiked", "now: spiky, too big"), ("imperial", "closed, arches, orb + cross"),
             ("thorns", "black iron thorns, blood"), ("eyes", "crown of watching eyes"),
             ("tiara", "triple tiara, king-priest"), ("broken", "dented, snapped point, lost gem")]
    figs = [(n, sub, pad(king_b(n))) for n, sub in names]
    for n, _, img in figs:
        img.save(os.path.join(DIR, f"king_B_crown_{n}.png"))
    sheet(figs, 5, 6).save(os.path.join(DIR, "king_B_crowns.png"))
    heads = [(n, sub, img.crop((0, 0, 42, 44))) for n, sub, img in figs]
    sheet(heads, 10, 3).save(os.path.join(DIR, "king_B_crowns_closeup.png"))

    # King B with the first crown and the red gem: mouth options
    mouths = [("walrus", "hidden under a walrus moustache"), ("smirk", "cold half-smile"),
              ("lips", "thin pressed lips"), ("jowls", "bitter frown, deep folds")]
    figs = [(n, sub, pad(king_b("spiked", n))) for n, sub in mouths]
    for n, _, img in figs:
        img.save(os.path.join(DIR, f"king_B_mouth_{n}.png"))
    sheet([(n, sub, img.crop((0, 0, 42, 46))) for n, sub, img in figs], 10, 4).save(os.path.join(DIR, "king_B_mouths_closeup.png"))
    sheet(figs, 5, 4).save(os.path.join(DIR, "king_B_mouths.png"))

    # King B final look (first crown, red gem, jowls, no bandage): phase 1 and three phase-2 options
    figs = [(p, sub, pad(king_b("spiked", "jowls", p))) for p, sub in PHASES.items()]
    for p, _, img in figs:
        img.save(os.path.join(DIR, f"king_B_{p}.png"))
    sheet(figs, 5, 4).save(os.path.join(DIR, "king_B_phases.png"))
    sheet([(p, sub, img.crop((0, 0, 42, 46))) for p, sub, img in figs], 10, 4).save(os.path.join(DIR, "king_B_phases_closeup.png"))
    print("wrote", DIR)


if __name__ == "__main__":
    main()
