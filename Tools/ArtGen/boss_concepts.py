"""
Zone boss redesign: three looks per boss to pick from, medium size (64-84 px tall), next to the current sprite and the
knight for scale. The Eyeless Sovereign keeps the look the user already chose (Art/Concepts/EyelessSovereign/sovereign_A.png).
All facing left, feet on the bottom row, drawn with the shared part shading (world.sprite).

Writes Art/Concepts/Bosses/<boss>_A.png, _B.png, _C.png (native size), <boss>_variants.png (sheet x4)
and all_bosses.png (every option, x3).

Run:  python Tools/ArtGen/boss_concepts.py
"""
import math
import os
from PIL import Image, ImageDraw
from pixel import hexc, sheet
from world import (ROOT, sprite, pad, trim, hero, ramp, BONE, CRIM, RED, GOLD, RUST, IRON, WOOD, CLOTH, VIO, ASH,
                   GLOW, TEAL, EYE_RED, GLOW_HI, FIRE)
from act1 import PALE, VOIDC, STONE, LEATHER, TEAL_HI, TEAL_MID, VIOLET
from act2 import CHAR, ASHW, EMBER, BARK, FADED, OLDRED, FLESH, EMB, EMB_HI, GHOST, GHOST_HI
from kingdom import PLATE, AZURE, NAVY, VEST, SKIN, BEARD, eye

DIR = os.path.join(ROOT, "Art", "Concepts", "Bosses")
MOBS = os.path.join(ROOT, "Assets", "Resources", "Art", "Mobs")
DARK = hexc("#140e1c")
SMOKE = ramp("#8a8290", "#5e5866", "#3e3a46")
GLASS = [hexc("#4472bc"), hexc("#a8324a"), hexc("#eed878"), hexc("#4fa6b8"), hexc("#7a35c8")]


def fig(w, h, parts, marks=None):
    c = sprite(w, h, parts)
    if marks:
        marks(ImageDraw.Draw(c))
    return c


def tube(t, pts, r0, r1, col, n=48):
    """A round body along a polyline: overlapping discs, radius r0 at the first point to r1 at the last."""
    lens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot = sum(lens)
    for k in range(n + 1):
        s, i = tot * k / n, 0
        while i < len(lens) - 1 and s > lens[i]:
            s -= lens[i]
            i += 1
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        f = min(1.0, s / lens[i]) if lens[i] else 0
        x, y, r = ax + (bx - ax) * f, ay + (by - ay) * f, r0 + (r1 - r0) * k / n
        t.ell(x - r, y - r, x + r, y + r, col)


def along(pts, n):
    """n points spread evenly along a polyline (for spines, fins, scales)."""
    lens = [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]
    tot, out = sum(lens), []
    for k in range(n):
        s, i = tot * (k + 0.5) / n, 0
        while i < len(lens) - 1 and s > lens[i]:
            s -= lens[i]
            i += 1
        (ax, ay), (bx, by) = pts[i], pts[i + 1]
        f = s / lens[i] if lens[i] else 0
        out.append((ax + (bx - ax) * f, ay + (by - ay) * f))
    return out


def maw(d, cx, cy, r, glow=VIOLET):
    """A round lamprey mouth seen from the front: dark hole, a ring of teeth, a glow in the throat."""
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=DARK)
    for k in range(12):
        a = k * math.tau / 12
        x, y = cx + math.cos(a) * (r - 1), cy + math.sin(a) * (r - 1)
        ix, iy = cx + math.cos(a) * (r - 4), cy + math.sin(a) * (r - 4)
        d.line([(x, y), (ix, iy)], fill=BONE)
    d.ellipse([cx - 3, cy - 3, cx + 3, cy + 3], fill=glow)
    d.point((cx - 1, cy - 1), fill=GLOW_HI)


def flames(d, pts, big=False):
    for x, y in pts:
        d.polygon([(x - 1, y), (x + 1, y), (x, y - (4 if big else 3))], fill=FIRE[1])
        d.point((x, y - 1), fill=FIRE[0])
        d.point((x, y + 1), fill=FIRE[2])


# ================================================================ 1-1 Grave Gnawer: blind pale larva the size of a cart

def gnawer_a():
    """A - Bloated larva: long soft segments, the junk it ate sticking out of its back, a round maw of teeth."""
    segs = [(74, 30, 92, 47), (60, 22, 82, 47), (46, 15, 70, 48), (30, 11, 56, 48), (8, 9, 40, 48)]
    parts = [lambda t: [t.ell(x, 43, x + 6, 50, VIO) for x in (18, 34, 50, 66)]]
    parts += [(lambda s: lambda t: t.ell(*s, PALE))(s) for s in segs]
    parts += [lambda t: t.ell(3, 15, 25, 43, PALE),
              lambda t: (t.line([(52, 18), (57, 4)], BONE, 2), t.line([(66, 24), (73, 12)], BONE, 2), t.ell(55, 1, 60, 6, BONE)),
              lambda t: (t.rect(36, 3, 37, 14, IRON), t.rect(42, 2, 43, 13, IRON), t.rect(35, 2, 44, 3, IRON))]

    def marks(d):
        maw(d, 14, 29, 9)
        for x, y in ((34, 24), (50, 22), (63, 28), (77, 34), (44, 36), (58, 38)):
            d.point((x, y), fill=VIOLET)
        for x in (30, 46, 60, 74):
            d.line([(x, 20), (x - 1, 44)], fill=PALE_SH)
    return fig(94, 51, parts, marks)


def gnawer_b():
    """B - Armoured grub: plates of fused bone and cage iron on every segment, three hooked mandibles."""
    segs = [(74, 28, 92, 47), (60, 20, 82, 47), (45, 14, 70, 48), (29, 10, 55, 48), (10, 10, 40, 48)]
    parts = [lambda t: [t.ell(x, 43, x + 6, 50, VIO) for x in (18, 34, 50, 66)]]
    for s in segs:
        parts.append((lambda s: lambda t: t.ell(*s, ASH))(s))
        x0, y0, x1, y1 = s
        parts.append((lambda x0, y0, x1, y1, i: lambda t: t.ell(x0 + 3, y0 - 2, x1 - 3, y0 + (y1 - y0) * 0.38, IRON if i % 2 else BONE))(x0, y0, x1, y1, segs.index(s)))
    parts += [lambda t: t.poly([(12, 18), (1, 10), (0, 15), (3, 22), (10, 26)], BONE),
              lambda t: t.poly([(12, 40), (1, 48), (0, 43), (3, 36), (10, 33)], BONE),
              lambda t: t.poly([(9, 27), (0, 29), (2, 32), (9, 32)], BONE)]

    def marks(d):
        d.ellipse([7, 24, 14, 34], fill=DARK)
        d.ellipse([9, 27, 12, 31], fill=VIOLET)
        for x in (20, 36, 52, 66, 80):
            d.point([(x, 12 if x < 60 else 20), (x + 4, 13 if x < 60 else 21)], fill=GOLD)
    return fig(94, 51, parts, marks)


def gnawer_c():
    """C - Rearing gnawer: the front half lifted like a caterpillar, the maw at the hero's head height, many small legs."""
    body = [(84, 64), (68, 62), (52, 56), (40, 44), (32, 30), (24, 18)]
    parts = [lambda t: tube(t, body, 9, 13, PALE),
             lambda t: [t.line([(x - 9, y + 6), (x - 14, y + 10)], VIO, 2) for x, y in along(body[1:], 6)],
             lambda t: t.ell(4, 4, 30, 32, PALE)]

    def marks(d):
        maw(d, 14, 18, 10)
        for x, y in along(body, 8):
            d.line([(x - 8, y + 6), (x + 5, y - 8)], fill=PALE_SH)
            d.line([(x - 7, y + 7), (x + 6, y - 7)], fill=hexc("#f0e4ea"))
        for x, y in ((46, 50), (60, 56), (34, 34), (72, 60)):
            d.point((x, y), fill=VIOLET)
    return fig(98, 72, parts, marks)


PALE_SH = hexc("#8a7086")


# ================================================================ 1-2 Mother of Murmurs: weeping woman on a spider's body

def leg(t, hip, knee, tip, col):
    """A jointed spider leg: thick upper part, a knuckle, a thin lower part ending in a point."""
    t.line([hip, knee], col, 3)
    t.ell(knee[0] - 2, knee[1] - 2, knee[0] + 2, knee[1] + 2, col)
    t.line([knee, (tip[0], tip[1] - 3)], col, 2)
    t.line([(tip[0], tip[1] - 3), tip], col, 1)


def spider(abdomen=VOIDC, legs=VOIDC):
    """The spider half: abdomen at the back (right), body, eight jointed legs arched above the body."""
    back = [((52, 50), (66, 30), (80, 71)), ((48, 52), (58, 34), (64, 71))]
    front = [((40, 50), (22, 26), (8, 71)), ((44, 52), (30, 32), (24, 71))]
    return [lambda t: [leg(t, *l, legs) for l in back],
            lambda t: t.ell(46, 22, 86, 58, abdomen),
            lambda t: t.ell(30, 40, 56, 60, abdomen),
            lambda t: [leg(t, *l, legs) for l in front]]


def mother_a():
    """A - The widow: long black hair, hands over her face, faces of the lost pressing out of the abdomen."""
    parts = spider() + [
        lambda t: t.poly([(30, 6), (48, 6), (51, 40), (27, 40)], VOIDC),
        lambda t: t.poly([(34, 44), (46, 44), (45, 26), (35, 26)], PALE),
        lambda t: t.ell(31, 18, 49, 32, PALE),
        lambda t: t.ell(33, 5, 46, 20, PALE),
        lambda t: (t.line([(34, 22), (30, 28), (35, 15)], PALE, 2), t.line([(46, 22), (47, 29), (42, 15)], PALE, 2), t.ell(34, 10, 43, 16, PALE))]

    def marks(d):
        d.line([(36, 17), (35, 26)], fill=TEAL_HI)
        d.line([(42, 17), (43, 28)], fill=TEAL_HI)
        for fx, fy in ((62, 30), (73, 38), (60, 45)):
            d.ellipse([fx - 3, fy - 4, fx + 3, fy + 4], fill=hexc("#5e4a72"))
            d.point([(fx - 1, fy - 1), (fx + 1, fy - 1)], fill=TEAL_HI)
            d.line([(fx - 1, fy + 2), (fx + 1, fy + 2)], fill=DARK)
        d.point([(36, 46), (44, 47), (40, 49)], fill=TEAL_MID)
    return fig(88, 72, parts, marks)


def mother_b():
    """B - The veiled bride: a torn grey veil over head and shoulders, two teal eyes under it, a hand reaching out."""
    parts = spider(VOIDC, VOIDC) + [
        lambda t: t.poly([(33, 44), (47, 44), (46, 26), (34, 26)], PALE),
        lambda t: t.ell(31, 18, 49, 32, PALE),
        lambda t: t.ell(33, 6, 46, 20, PALE),
        lambda t: t.line([(33, 24), (22, 30), (14, 25)], PALE, 2),
        lambda t: t.poly([(39, 2), (34, 4), (31, 12), (30, 22), (24, 41), (29, 37), (33, 43), (38, 38), (43, 43), (47, 37),
                          (53, 41), (47, 22), (46, 12), (43, 4)], ASH)]

    def marks(d):
        d.ellipse([34, 8, 44, 19], fill=hexc("#4e4860"))
        d.point([(36, 13), (42, 13)], fill=TEAL_HI)
        d.line([(36, 14), (36, 20)], fill=TEAL_MID)
        d.line([(42, 14), (42, 21)], fill=TEAL_MID)
        for x in (11, 13, 15):
            d.point((x, 24 + (x - 13) // 2), fill=PALE)
        for k in range(6):   # web over the abdomen
            a = k * math.pi / 6
            d.line([(66, 40), (66 + math.cos(a) * 18, 40 - math.sin(a) * 16)], fill=hexc("#8a8aa0"))
        d.arc([56, 31, 76, 49], 180, 360, fill=hexc("#8a8aa0"))
    return fig(88, 72, parts, marks)


def mother_c():
    """C - The lament: arms thrown up, head back, mouth open; the abdomen is a mass of open mouths."""
    parts = spider(VIO, VOIDC) + [
        lambda t: t.poly([(28, 10), (50, 10), (54, 34), (24, 34)], BONE),
        lambda t: t.poly([(33, 44), (47, 44), (46, 26), (34, 26)], PALE),
        lambda t: t.ell(31, 18, 49, 32, PALE),
        lambda t: (t.line([(34, 21), (26, 11), (24, 1)], PALE, 2), t.line([(46, 21), (54, 11), (58, 2)], PALE, 2)),
        lambda t: t.ell(34, 6, 47, 20, PALE)]

    def marks(d):
        d.ellipse([38, 13, 43, 18], fill=DARK)
        d.point([(37, 10), (44, 10)], fill=TEAL_HI)
        d.line([(37, 11), (34, 18)], fill=TEAL_MID)
        for fx, fy in ((60, 30), (72, 34), (64, 44), (78, 44)):
            d.ellipse([fx - 3, fy - 2, fx + 3, fy + 2], fill=DARK)
            d.line([(fx - 2, fy), (fx + 2, fy)], fill=TEAL_MID)
            d.point([(fx - 2, fy - 1), (fx, fy - 2), (fx + 2, fy - 1)], fill=BONE)
    return fig(88, 72, parts, marks)


# ================================================================ 1-3 Echo Wyrm: blind serpent of the chasm, ears for eyes

def ear_fin(t, base, tip_up, tip_back, col=TEAL):
    """A fan of membrane from base, its edge scalloped between the spines that run to tip_up .. tip_back."""
    a0 = math.atan2(tip_up[1] - base[1], tip_up[0] - base[0])
    a1 = math.atan2(tip_back[1] - base[1], tip_back[0] - base[0])
    r = (math.dist(base, tip_up) + math.dist(base, tip_back)) / 2
    pts = [base]
    for k in range(9):
        a = a0 + (a1 - a0) * k / 8
        rr = r if k % 2 == 0 else r * 0.8
        pts.append((base[0] + math.cos(a) * rr, base[1] + math.sin(a) * rr))
    t.poly(pts, col)


def fin_ribs(d, base, tips, col=hexc("#2a6478")):
    for tip in tips:
        d.line([base, tip], fill=col)


def wyrm_a():
    """A - Coiled: coils on the ledge, an S-neck, a blind head with two great fan ears ribbed like a bat's wing."""
    neck = [(62, 62), (70, 48), (60, 36), (40, 34), (30, 26)]
    parts = [lambda t: t.ell(28, 60, 86, 84, STONE), lambda t: t.ell(34, 52, 80, 72, STONE),
             lambda t: tube(t, neck, 9, 7, STONE),
             lambda t: [t.poly([(x + 2, y - 6), (x + 8, y - 12), (x + 7, y - 3)], VIO) for x, y in along(neck[1:], 5)],
             lambda t: ear_fin(t, (32, 16), (40, 0), (56, 10)),
             lambda t: t.ell(8, 14, 38, 34, STONE),
             lambda t: t.poly([(10, 20), (0, 26), (2, 31), (14, 32)], STONE),
             lambda t: ear_fin(t, (30, 28), (44, 34), (50, 46))]

    def marks(d):
        fin_ribs(d, (33, 17), [(40, 2), (47, 6), (54, 10)])
        fin_ribs(d, (31, 29), [(44, 35), (48, 42)])
        d.line([(2, 28), (16, 30)], fill=DARK)
        d.point([(4, 29), (7, 30), (10, 30), (13, 31)], fill=BONE)
        for x, y in ((20, 20), (24, 22), (22, 25)):
            d.point((x, y), fill=hexc("#7e7890"))
        d.arc([44, 62, 76, 80], 200, 340, fill=hexc("#38344a"))
    return fig(88, 86, parts, marks)


def wyrm_b():
    """B - Bat-eared: rising out of the chasm, no coils, huge bat ears, a ridge of spikes down the back, pale belly."""
    body = [(78, 86), (74, 64), (60, 46), (42, 40), (30, 34)]
    parts = [lambda t: tube(t, body, 12, 8, VIO),
             lambda t: tube(t, [(x - 4, y + 5) for x, y in body[1:]], 5, 3, PALE),
             lambda t: [t.poly([(x + 4, y - 8), (x + 12, y - 14), (x + 9, y - 4)], BONE) for x, y in along(body[:4], 6)],
             lambda t: t.poly([(30, 18), (34, 0), (40, 4), (44, 16), (40, 24)], PALE),
             lambda t: t.ell(8, 22, 38, 42, VIO),
             lambda t: t.poly([(10, 30), (0, 34), (2, 40), (16, 40)], VIO),
             lambda t: t.poly([(22, 20), (16, 2), (24, 6), (30, 20)], PALE)]

    def marks(d):
        fin_ribs(d, (34, 18), [(35, 4), (40, 8)], hexc("#8a7086"))
        fin_ribs(d, (24, 18), [(18, 6), (24, 8)], hexc("#8a7086"))
        d.line([(2, 37), (16, 38)], fill=DARK)
        d.point([(4, 37), (8, 38), (12, 38)], fill=BONE)
        d.point([(5, 35), (9, 36)], fill=hexc("#ff9ad6"))
    return fig(90, 88, parts, marks)


def wyrm_c():
    """C - Cave eel: smooth pale body in loose coils, one long teal fin down the spine, rings of sound around the head."""
    body = [(84, 76), (60, 82), (40, 74), (52, 60), (72, 54), (66, 38), (46, 34), (30, 32)]
    parts = [lambda t: tube(t, body, 7, 8, PALE),
             lambda t: [t.ell(x - 2, y - 10, x + 2, y - 5, TEAL) for x, y in along(body[3:], 10)],
             lambda t: t.ell(8, 22, 36, 40, PALE),
             lambda t: t.poly([(10, 27), (0, 31), (2, 36), (14, 37)], PALE),
             lambda t: ear_fin(t, (28, 22), (34, 10), (44, 18))]

    def marks(d):
        d.line([(2, 34), (14, 35)], fill=DARK)
        for r in (14, 19):
            d.arc([22 - r, 30 - r, 22 + r, 30 + r], 110, 250, fill=TEAL_HI if r == 14 else TEAL_MID)
        for x, y in along(body, 12):
            d.point((x, y + 3), fill=PALE_SH)
    return fig(92, 88, parts, marks)


# ================================================================ 1-4 The Jailer: warden of the prison in the Abyss wall

def jailer_a():
    """A - The Warden: a broad man in a leather apron, an iron bucket helm, a hook on a chain, the key ring at his belt."""
    parts = [lambda t: t.ell(40, 22, 58, 40, FLESH),
             lambda t: (t.rect(20, 60, 28, 78, LEATHER), t.rect(34, 60, 42, 78, LEATHER)),
             lambda t: t.ell(12, 20, 52, 64, RUST),
             lambda t: t.poly([(18, 34), (44, 34), (47, 68), (15, 68)], LEATHER),
             lambda t: t.rect(14, 44, 50, 47, WOOD),
             lambda t: (t.rect(21, 4, 41, 26, IRON), t.ell(21, 0, 41, 9, IRON)),
             lambda t: t.line([(18, 26), (10, 38), (8, 46)], FLESH, 5),
             lambda t: t.ell(4, 42, 13, 51, FLESH)]

    def marks(d):
        d.rectangle([24, 12, 38, 14], fill=DARK)
        d.point([(28, 13), (29, 13), (34, 13), (35, 13)], fill=EYE_RED)
        for y in range(52, 70, 3):   # the chain down from the fist
            d.ellipse([6, y, 9, y + 3], outline=hexc("#b6bac6"))
        d.polygon([(7, 70), (10, 70), (11, 76), (5, 78), (3, 74), (6, 75)], fill=hexc("#7a7e8c"), outline=DARK)
        d.ellipse([42, 46, 52, 56], outline=GOLD)
        for x in (44, 47, 50):
            d.line([(x, 54), (x, 59)], fill=GOLD)
        for y in (34, 38):
            d.line([(9, y), (15, y - 3)], fill=hexc("#b6bac6"))
        d.line([(22, 22), (40, 22)], fill=hexc("#4c4f5e"))
    return fig(60, 80, parts, marks)


def jailer_b():
    """B - Chain-wrapped: chains crossed over the body, a padlock on the chest, a cage for a helmet, a key-ring flail."""
    parts = [lambda t: (t.rect(20, 60, 28, 78, IRON), t.rect(34, 60, 42, 78, IRON)),
             lambda t: t.ell(12, 22, 52, 64, CLOTH),
             lambda t: (t.line([(16, 28), (48, 60)], IRON, 3), t.line([(48, 28), (16, 60)], IRON, 3)),
             lambda t: t.ell(22, 2, 42, 24, PALE),
             lambda t: t.line([(18, 30), (10, 42)], CLOTH, 5),
             lambda t: t.ell(5, 39, 14, 48, PALE)]

    def marks(d):
        for x in (24, 28, 32, 36, 40):
            d.line([(x, 2), (x, 24)], fill=hexc("#7a7e8c"))
        d.line([(22, 10), (42, 10)], fill=hexc("#7a7e8c"))
        d.point([(29, 14), (34, 14)], fill=EYE_RED)
        d.rectangle([28, 40, 36, 47], fill=GOLD, outline=DARK)
        d.arc([29, 35, 35, 42], 180, 360, fill=hexc("#b6bac6"))
        d.point((32, 44), fill=DARK)
        d.line([(8, 48), (5, 58)], fill=hexc("#b6bac6"))
        d.ellipse([0, 57, 12, 69], outline=GOLD)
        for x, y in ((2, 68), (6, 70), (10, 68)):
            d.line([(x, y), (x, y + 5)], fill=GOLD)
            d.point((x + 1, y + 5), fill=GOLD)
    return fig(60, 80, parts, marks)


def jailer_c():
    """C - The hooded turnkey: black executioner's hood, scarred bare chest, a key as long as a club on his shoulder."""
    parts = [lambda t: (t.rect(20, 58, 28, 78, CLOTH), t.rect(34, 58, 42, 78, CLOTH)),
             lambda t: t.ell(13, 22, 51, 62, FLESH),
             lambda t: t.rect(14, 52, 50, 56, LEATHER),
             lambda t: t.poly([(22, 26), (24, 6), (32, 0), (40, 6), (42, 26)], CLOTH),
             lambda t: t.line([(16, 28), (14, 44), (20, 40)], FLESH, 5),
             lambda t: (t.line([(17, 40), (44, 2)], IRON, 3), t.ell(40, -2, 50, 8, IRON)),
             lambda t: (t.rect(12, 40, 20, 45, IRON))]

    def marks(d):
        d.point([(28, 12), (29, 12), (35, 12), (36, 12)], fill=EYE_RED)
        for (a, b) in (((22, 34), (30, 40)), ((34, 30), (40, 38)), ((26, 46), (34, 44))):
            d.line([a, b], fill=hexc("#6e4438"))
        d.ellipse([42, 0, 48, 6], fill=None, outline=DARK)
        d.rectangle([20, 28, 25, 31], fill=hexc("#7a7e8c"), outline=DARK)   # the key's bit at his fist
        for y in (46, 49):
            d.ellipse([13, y, 16, y + 3], outline=hexc("#b6bac6"))
    return fig(60, 80, parts, marks)


# ================================================================ 2-1 Ashen Stag: spirit of the burnt forest

def stag_body(body, legs, head, cracks=EMB):
    """The deer: four legs, barrel, neck and head facing left."""
    def far_legs(t):
        t.line([(70, 60), (74, 72), (72, 86)], legs, 3)
        t.line([(42, 60), (44, 86)], legs, 3)

    def whole(t):   # barrel, neck, head and muzzle as one shape: no seams at the joints
        t.ell(32, 40, 82, 64, body)
        t.poly([(32, 52), (50, 46), (32, 26), (18, 28)], body)
        t.ell(12, 22, 32, 36, head)
        t.poly([(16, 25), (2, 29), (2, 34), (18, 36)], head)
        t.poly([(28, 24), (36, 18), (33, 27)], head)
        t.line([(76, 60), (80, 72), (78, 86)], legs, 3)
        t.line([(36, 60), (34, 86)], legs, 3)
    return [far_legs, whole]


def antlers(t, col, w=2):
    t.line([(22, 24), (18, 12), (8, 4), (4, 0)], col, w)
    t.line([(18, 12), (10, 12)], col, w)
    t.line([(12, 6), (14, 0)], col, w)
    t.line([(26, 24), (32, 12), (42, 6), (48, 2)], col, w)
    t.line([(32, 12), (36, 2)], col, w)
    t.line([(40, 7), (46, 10)], col, w)


def stag_a():
    """A - Ash spirit: a stag of white ash with glowing cracks, black antlers that never stop burning, smoke for a tail."""
    parts = [lambda t: [t.ell(78 + k * 4, 40 - k * 5, 86 + k * 3, 47 - k * 5 - k, SMOKE) for k in range(3)]]
    parts += stag_body(ASHW, ASHW, ASHW) + [lambda t: antlers(t, CHAR)]

    def marks(d):
        for a, b in (((44, 46), (52, 54)), ((52, 54), (60, 50)), ((64, 46), (70, 54)), ((26, 32), (32, 40)), ((44, 64), (44, 74))):
            d.line([a, b], fill=EMB)
        d.point((16, 27), fill=EMB_HI)
        flames(d, [(4, 0), (14, 0), (10, 12), (36, 2), (48, 2), (46, 10)])
    return fig(94, 88, parts, marks)


def stag_b():
    """B - Charred king of the wood: a black burnt body glowing from inside, white ash antlers ablaze, a mane of smoke."""
    parts = stag_body(CHAR, CHAR, CHAR) + [lambda t: [t.ell(x - 3, y - 3, x + 3, y + 2, SMOKE) for x, y in ((30, 26), (36, 30), (41, 35), (46, 40))],
                                           lambda t: antlers(t, ASHW, 3)]

    def marks(d):
        for a, b in (((40, 48), (48, 56)), ((48, 56), (58, 52)), ((58, 52), (66, 58)), ((62, 44), (68, 50)),
                     ((24, 30), (30, 38)), ((72, 64), (74, 74)), ((44, 64), (44, 72))):
            d.line([a, b], fill=EMB)
        d.ellipse([46, 50, 54, 58], fill=EMB)
        d.point((50, 53), fill=EMB_HI)
        d.point([(16, 27), (17, 27)], fill=EMB_HI)
        flames(d, [(4, 0), (14, 0), (10, 12), (36, 2), (48, 2), (46, 10)], True)
    return fig(94, 88, parts, marks)


def stag_c():
    """C - The burning crown: antlers grown into a burning tree over a lean ash body with the ribs showing."""
    parts = stag_body(ASHW, ASHW, ASHW) + [
        lambda t: antlers(t, BARK, 3),
        lambda t: [t.ell(x - 4, y - 3, x + 4, y + 3, EMBER) for x, y in ((4, 2), (12, 4), (10, 12), (36, 2), (46, 6), (44, 12), (24, 6))]]

    def marks(d):
        for x in (46, 52, 58, 64):
            d.line([(x, 46), (x + 2, 58)], fill=hexc("#857c78"))
        flames(d, [(4, 0), (12, 2), (36, 0), (46, 4), (24, 4)], True)
        d.point((16, 27), fill=EMB)
    return fig(94, 88, parts, marks)


# ================================================================ 2-2 Iron Marshal: dead commander of the border, still holding the line

def banner(t, x, y0, y1, flag_w, flag_h):
    t.rect(x, y0, x + 1, y1, WOOD)
    t.poly([(x, y0), (x - 2, y0 + 5), (x + 1, y0 - 4), (x + 3, y0 + 5)], IRON)
    t.rect(x + 2, y0 + 7, x + 2 + flag_w, y0 + 8, WOOD)
    t.poly([(x + 2, y0 + 8), (x + 2 + flag_w, y0 + 8), (x + 2 + flag_w, y0 + 8 + flag_h), (x + 2 + flag_w * 0.7, y0 + 4 + flag_h),
            (x + 2 + flag_w * 0.4, y0 + 9 + flag_h), (x + 2, y0 + 6 + flag_h)], FADED)


def marshal_a():
    """A - Standard-bearer: rusted plate, a torn red cloak, ghost light in the visor, the last banner of the march on a spear."""
    parts = [lambda t: t.poly([(30, 22), (48, 22), (60, 78), (34, 82)], OLDRED),
             lambda t: (t.rect(24, 60, 31, 84, IRON), t.rect(36, 60, 43, 84, IRON)),
             lambda t: t.ell(18, 22, 50, 64, IRON),
             lambda t: t.poly([(20, 50), (48, 50), (50, 66), (18, 66)], OLDRED),
             lambda t: (t.rect(24, 4, 42, 24, IRON), t.ell(24, 0, 42, 10, IRON)),
             lambda t: banner(t, 8, 0, 86, 22, 24),
             lambda t: t.ell(38, 20, 54, 32, IRON),
             lambda t: t.ell(14, 20, 28, 32, IRON),
             lambda t: t.ell(5, 40, 14, 48, IRON)]

    def marks(d):
        d.rectangle([27, 12, 40, 14], fill=DARK)
        d.point([(30, 13), (31, 13), (36, 13), (37, 13)], fill=GHOST)
        d.point([(31, 12), (37, 12)], fill=GHOST_HI)
        eye(d, 21, 20, GHOST)
        for x, y in ((24, 40), (40, 30), (30, 56), (44, 44)):
            d.point([(x, y), (x + 1, y)], fill=hexc("#8a4524"))
        d.line([(33, 2), (33, 0)], fill=hexc("#a04a4a"))
    return fig(62, 87, parts, marks)


def marshal_b():
    """B - The faceless captain: an open helm with a skull and two ghost lights inside, the banner on his back, spear forward."""
    parts = [lambda t: banner(t, 44, 0, 50, 16, 18),
             lambda t: (t.rect(24, 60, 31, 84, IRON), t.rect(36, 60, 43, 84, IRON)),
             lambda t: t.ell(18, 24, 50, 64, IRON),
             lambda t: t.poly([(18, 52), (50, 52), (52, 70), (16, 70)], FADED),
             lambda t: t.ell(22, 6, 42, 28, IRON),
             lambda t: t.line([(2, 58), (30, 34)], WOOD, 2),
             lambda t: t.poly([(2, 58), (0, 64), (6, 60)], IRON),
             lambda t: (t.ell(12, 22, 28, 34, IRON), t.ell(40, 22, 54, 34, IRON)),
             lambda t: t.ell(20, 40, 29, 49, IRON)]

    def marks(d):
        d.ellipse([26, 12, 38, 25], fill=hexc("#e3d6b8"), outline=DARK)
        d.rectangle([28, 16, 30, 18], fill=DARK)
        d.rectangle([33, 16, 35, 18], fill=DARK)
        d.point([(29, 17), (34, 17)], fill=GHOST_HI)
        d.line([(29, 22), (35, 22)], fill=DARK)
        eye(d, 34, 60, GHOST)
        d.polygon([(30, 4), (34, 4), (32, -1)], fill=hexc("#6e2e34"))
    return fig(62, 87, parts, marks)


def marshal_c():
    """C - Long-coated marshal: a red greatcoat to the knees, a tall crested helm, ghost fire rising from the gorget."""
    parts = [lambda t: (t.rect(25, 64, 31, 84, IRON), t.rect(36, 64, 42, 84, IRON)),
             lambda t: t.poly([(22, 24), (46, 24), (52, 70), (16, 70)], OLDRED),
             lambda t: t.rect(26, 24, 42, 60, IRON),
             lambda t: t.ell(22, 18, 46, 28, IRON),
             lambda t: (t.rect(26, 2, 40, 20, IRON), t.poly([(24, 4), (42, 4), (33, -2)], IRON)),
             lambda t: t.poly([(33, -2), (46, 2), (40, 6)], OLDRED),
             lambda t: banner(t, 10, 0, 86, 18, 22),
             lambda t: t.ell(6, 38, 15, 46, IRON)]

    def marks(d):
        d.rectangle([28, 10, 38, 12], fill=DARK)
        d.point([(30, 11), (35, 11)], fill=GHOST)
        for x in (26, 30, 34, 38, 42):
            d.polygon([(x - 2, 19), (x + 2, 19), (x, 14)], fill=GHOST)
        d.line([(33, 28), (33, 58)], fill=hexc("#4c4f5e"))
        for y in (34, 42, 50):
            d.point([(31, y), (35, y)], fill=GOLD)
        eye(d, 21, 20, GHOST)
    return fig(62, 87, parts, marks)


# ================================================================ 3-1 Ser Halvard, Captain of the Kingsguard

def halvard_a():
    """A - The Kingsguard: white plate, an azure tabard with the One Eye, a red plume, the greatsword point-down before him."""
    parts = [lambda t: t.poly([(28, 22), (44, 22), (54, 74), (30, 76)], NAVY),
             lambda t: (t.rect(22, 58, 29, 80, PLATE), t.rect(34, 58, 41, 80, PLATE)),
             lambda t: t.ell(16, 20, 48, 62, PLATE),
             lambda t: t.poly([(22, 34), (42, 34), (44, 68), (20, 68)], AZURE),
             lambda t: (t.rect(22, 4, 40, 24, PLATE), t.ell(22, 0, 40, 10, PLATE)),
             lambda t: t.poly([(34, 2), (44, -2), (52, 4), (42, 6)], CRIM),
             lambda t: t.ell(36, 18, 52, 30, PLATE),
             lambda t: t.rect(10, 36, 12, 78, PLATE),
             lambda t: t.rect(4, 32, 18, 35, GOLD),
             lambda t: t.ell(6, 24, 16, 34, PLATE)]

    def marks(d):
        d.rectangle([24, 12, 37, 13], fill=DARK)
        d.line([(30, 14), (30, 20)], fill=DARK)
        eye(d, 32, 48, AZURE, big=True)
        d.line([(11, 37), (11, 76)], fill=hexc("#ffffff"))
        d.rectangle([9, 28, 13, 31], fill=hexc("#28345e"))
        d.point((11, 25), fill=GOLD)
        d.line([(20, 68), (44, 68)], fill=GOLD)
    return fig(58, 82, parts, marks)


def halvard_b():
    """B - The old captain: no helm, grey hair and beard, a scar across the face, the greatsword resting on his shoulder."""
    parts = [lambda t: t.poly([(28, 22), (44, 22), (54, 76), (30, 78)], NAVY),
             lambda t: t.poly([(30, 34), (58, 2), (60, 4), (34, 38)], PLATE),
             lambda t: (t.rect(22, 58, 29, 80, PLATE), t.rect(34, 58, 41, 80, PLATE)),
             lambda t: t.ell(16, 22, 48, 62, PLATE),
             lambda t: t.poly([(22, 36), (42, 36), (44, 68), (20, 68)], AZURE),
             lambda t: t.ell(22, 4, 40, 24, SKIN),
             lambda t: t.poly([(23, 18), (37, 18), (36, 27), (30, 30), (24, 27)], BEARD),
             lambda t: t.poly([(22, 12), (23, 5), (30, 2), (38, 4), (41, 10), (40, 15), (36, 9), (24, 11)], BEARD),
             lambda t: t.ell(36, 20, 52, 32, PLATE),
             lambda t: t.rect(26, 34, 36, 37, GOLD),
             lambda t: t.ell(24, 34, 33, 42, PLATE)]

    def marks(d):
        d.point([(26, 14), (32, 14)], fill=DARK)
        d.line([(25, 12), (27, 12)], fill=hexc("#8e8fa4"))
        d.line([(31, 12), (33, 12)], fill=hexc("#8e8fa4"))
        d.line([(30, 10), (34, 17)], fill=hexc("#b46d5a"))
        d.line([(27, 21), (33, 21)], fill=hexc("#8e8fa4"))
        eye(d, 32, 50, AZURE, big=True)
        d.line([(36, 32), (57, 4)], fill=hexc("#ffffff"))
    return fig(62, 82, parts, marks)


def halvard_c():
    """C - Oathbound: a white and gold surcoat hung with oath scrolls and red seals, a greatsword taller than he is."""
    parts = [lambda t: (t.rect(22, 58, 29, 80, PLATE), t.rect(34, 58, 41, 80, PLATE)),
             lambda t: t.ell(16, 20, 48, 62, PLATE),
             lambda t: t.poly([(22, 32), (42, 32), (46, 72), (18, 72)], VEST),
             lambda t: (t.rect(22, 4, 40, 24, PLATE), t.ell(22, 0, 40, 10, PLATE)),
             lambda t: t.ell(36, 18, 52, 30, PLATE),
             lambda t: [t.poly([(x, y), (x + 4, y), (x + 3, y + 12), (x + 1, y + 10)], VEST) for x, y in ((40, 28), (46, 30), (20, 56))],
             lambda t: t.poly([(4, 80), (2, 78), (24, 4), (27, 2), (27, 6)], PLATE),
             lambda t: t.line([(14, 44), (24, 48)], GOLD, 2),
             lambda t: t.ell(16, 42, 25, 50, PLATE)]

    def marks(d):
        d.rectangle([24, 12, 37, 13], fill=DARK)
        d.line([(30, 14), (30, 20)], fill=DARK)
        eye(d, 32, 46, GOLD, big=True)
        for x, y in ((42, 40), (48, 42), (22, 66)):
            d.ellipse([x - 1, y, x + 2, y + 3], fill=hexc("#a8324a"))
        d.line([(5, 77), (25, 5)], fill=hexc("#ffffff"))
        d.line([(18, 72), (46, 72)], fill=GOLD)
    return fig(58, 82, parts, marks)


# ================================================================ 3-2 The High Seer: keeper of the law, a painted eye on his blindfold

def seer_base(robe, trim_col):
    return [lambda t: t.poly([(22, 26), (40, 26), (52, 84), (12, 84)], robe),
            lambda t: t.poly([(26, 28), (34, 28), (36, 84), (24, 84)], trim_col),
            lambda t: t.ell(20, 22, 44, 36, robe)]


def blindfold(d, y):
    d.rectangle([22, y, 38, y + 3], fill=VEST_MID)
    eye(d, 30, y + 1, AZURE)


VEST_MID = hexc("#e6dcc8")


def seer_a():
    """A - The sun-staff: a tall mitre with the Eye, a painted blindfold, white and gold robes, a staff crowned with a sun."""
    parts = seer_base(VEST, GOLD) + [
        lambda t: t.ell(22, 10, 38, 26, SKIN),
        lambda t: t.poly([(22, 12), (38, 12), (36, 0), (30, -4), (24, 0)], VEST),
        lambda t: t.rect(9, 8, 10, 84, WOOD),
        lambda t: t.ell(3, 0, 16, 13, GOLD),
        lambda t: t.ell(6, 30, 15, 38, SKIN)]

    def marks(d):
        blindfold(d, 16)
        eye(d, 30, 5, GOLD)
        for k in range(8):
            a = k * math.tau / 8
            d.line([(9.5 + math.cos(a) * 7, 6.5 + math.sin(a) * 7), (9.5 + math.cos(a) * 9, 6.5 + math.sin(a) * 9)], fill=hexc("#ffd87a"))
        d.point((9, 6), fill=hexc("#ffffff"))
        d.line([(28, 24), (32, 24)], fill=hexc("#b46d5a"))
        for y in (44, 56, 68):
            eye(d, 30, y, AZURE)
    return fig(56, 86, parts, marks)


def seer_b():
    """B - Stained glass: the robe pieced like a cathedral window, a gold halo behind the blindfolded head, a glass rose on the staff."""
    parts = [lambda t: t.ell(18, 0, 42, 24, GOLD)] + seer_base(NAVY, GOLD) + [
        lambda t: t.ell(22, 8, 38, 24, SKIN),
        lambda t: t.rect(9, 10, 10, 84, GOLD),
        lambda t: t.ell(4, 2, 15, 13, AZURE),
        lambda t: t.ell(6, 30, 15, 38, SKIN)]

    def marks(d):
        d.ellipse([21, 3, 39, 21], fill=None, outline=DARK)
        d.ellipse([22, 8, 38, 24], fill=hexc("#e8a787"), outline=DARK)
        blindfold(d, 13)
        d.line([(28, 21), (32, 21)], fill=hexc("#b46d5a"))
        cells = [(18, 44), (24, 52), (40, 48), (44, 60), (16, 62), (22, 72), (40, 72), (46, 78), (14, 78)]
        for k, (x, y) in enumerate(cells):
            d.rectangle([x - 2, y - 3, x + 2, y + 3], fill=GLASS[k % len(GLASS)], outline=DARK)
        for k in range(4):
            a = k * math.tau / 4 + 0.4
            d.point((9.5 + math.cos(a) * 3, 7.5 + math.sin(a) * 3), fill=GLASS[k + 1])
    return fig(56, 86, parts, marks)


def seer_c():
    """C - The many-eyed: a deep hood, the blindfold's painted eye, a stole embroidered with eyes, a swinging censer."""
    parts = seer_base(VEST, AZURE) + [
        lambda t: t.poly([(18, 30), (22, 6), (30, 0), (38, 6), (42, 30)], NAVY),
        lambda t: t.ell(23, 10, 37, 26, SKIN),
        lambda t: t.line([(14, 34), (10, 50)], GOLD, 1),
        lambda t: t.ell(5, 49, 15, 59, GOLD),
        lambda t: t.ell(10, 28, 18, 36, SKIN)]

    def marks(d):
        blindfold(d, 15)
        d.line([(28, 23), (32, 23)], fill=hexc("#b46d5a"))
        for y in (34, 42, 50, 58, 66, 74):
            eye(d, 30, y, GOLD if y % 16 == 2 else AZURE)
        for k in range(4):
            d.ellipse([4 + k * 2, 40 - k * 5, 8 + k * 2, 44 - k * 5], fill=hexc("#8a8290"))
        d.point([(8, 54), (11, 54)], fill=EMB)
    return fig(56, 86, parts, marks)


# ================================================================ sheets

BOSSES = [
    ("grave_gnawer", "1-1 Grave Gnawer", [("A", "bloated larva", gnawer_a), ("B", "armoured grub", gnawer_b), ("C", "rearing gnawer", gnawer_c)]),
    ("mother_of_murmurs", "1-2 Mother of Murmurs", [("A", "the widow", mother_a), ("B", "veiled bride", mother_b), ("C", "the lament", mother_c)]),
    ("echo_wyrm", "1-3 Echo Wyrm", [("A", "coiled, fan ears", wyrm_a), ("B", "bat-eared riser", wyrm_b), ("C", "pale cave eel", wyrm_c)]),
    ("the_jailer", "1-4 The Jailer", [("A", "the warden", jailer_a), ("B", "chain-wrapped", jailer_b), ("C", "hooded turnkey", jailer_c)]),
    ("ashen_stag", "2-1 Ashen Stag", [("A", "ash spirit", stag_a), ("B", "charred king", stag_b), ("C", "burning crown", stag_c)]),
    ("iron_marshal", "2-2 Iron Marshal", [("A", "standard-bearer", marshal_a), ("B", "faceless captain", marshal_b), ("C", "long-coated", marshal_c)]),
    ("ser_halvard", "3-1 Ser Halvard", [("A", "the kingsguard", halvard_a), ("B", "the old captain", halvard_b), ("C", "oathbound", halvard_c)]),
    ("high_seer", "3-2 High Seer", [("A", "the sun-staff", seer_a), ("B", "stained glass", seer_b), ("C", "the many-eyed", seer_c)]),
]


def main():
    os.makedirs(DIR, exist_ok=True)
    knight = ("Knight", "scale", pad(trim(hero("idle0"))))
    rows = []
    for look, title, opts in BOSSES:
        now = ("Now", title, pad(Image.open(os.path.join(MOBS, look + ".png")).convert("RGBA")))
        figs = []
        for letter, sub, fn in opts:
            img = pad(fn())
            img.save(os.path.join(DIR, f"{look}_{letter}.png"))
            figs.append((f"{letter}", sub, img))
        sheet([now] + figs + [knight], 4, 5).save(os.path.join(DIR, f"{look}_variants.png"))
        rows += [now] + figs
    sov = Image.open(os.path.join(ROOT, "Art", "Concepts", "EyelessSovereign", "sovereign_A.png")).convert("RGBA")
    rows += [("Now", "1-5 Eyeless Sovereign", pad(Image.open(os.path.join(MOBS, "eyeless_sovereign.png")).convert("RGBA"))),
             ("A", "chosen earlier", pad(sov))]
    sheet(rows, 3, 8).save(os.path.join(DIR, "all_bosses.png"))
    print("wrote", DIR)


if __name__ == "__main__":
    main()
