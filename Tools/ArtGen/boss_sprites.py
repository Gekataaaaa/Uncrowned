"""
Final sprites of the nine zone bosses: the looks the user picked (all "A" in Art/Concepts/Bosses, the Sovereign's A
in Art/Concepts/EyelessSovereign), cleaned up for the game. Medium size, 50-88 px tall, facing left, feet on the bottom row.

Writes Assets/Resources/Art/Mobs/<boss>.png (what Enemy.Create loads) and Art/Previews/bosses_final.png
(old and new side by side, x3, on the arena floor colour).

Run:  python Tools/ArtGen/boss_sprites.py
"""
import math
import os
from PIL import Image, ImageDraw
from pixel import hexc, sheet
from world import ROOT, pad, trim, hero, ramp, BONE, CRIM, GOLD, RUST, IRON, WOOD, VIO, ASH, EYE_RED, GLOW_HI, FIRE
from act1 import PALE, VOIDC, STONE, LEATHER, TEAL_HI, TEAL_MID, VIOLET
from act2 import CHAR, ASHW, FADED, OLDRED, FLESH, EMB, EMB_HI, GHOST, GHOST_HI
from kingdom import PLATE, AZURE, NAVY, eye
from boss_concepts import fig, tube, along, ear_fin, fin_ribs, flames, gnawer_a, seer_a, DARK, SMOKE, banner
import sovereign

MOBS = os.path.join(ROOT, "Assets", "Resources", "Art", "Mobs")
PREVIEW = os.path.join(ROOT, "Art", "Previews", "bosses_final.png")
HAIR = ramp("#c9c2d6", "#948ca8", "#5e5874")       # the Mother's long grey hair
SPIDER = ramp("#5a4a78", "#3a2e52", "#211a32")      # lighter than VOIDC so she reads on the dark lake
PALE_SH = hexc("#8a7086")


# ---------------------------------------------------------------- 1-2 Mother of Murmurs

def mother():
    """Layers: far legs (in shadow) - abdomen - hair down her back - cephalothorax - her body - head - hands - near legs.
    All eight legs grow from the cephalothorax under her waist: two forward and two back on each side."""
    def leg(t, hip, knee, tip, col):
        t.line([hip, knee], col, 4)
        t.ell(knee[0] - 3, knee[1] - 3, knee[0] + 3, knee[1] + 3, col)
        t.line([knee, (tip[0], tip[1] - 4)], col, 3)
        t.line([(tip[0], tip[1] - 4), tip], col, 1)

    far = [((44, 56), (30, 34), (16, 76)), ((48, 57), (40, 38), (32, 76)), ((56, 57), (66, 38), (74, 76)), ((60, 56), (78, 32), (90, 76))]
    near = [((42, 60), (22, 38), (6, 78)), ((46, 62), (34, 44), (22, 78)), ((56, 62), (62, 46), (62, 78)), ((60, 60), (74, 40), (82, 78))]

    def torso(t):   # hips sink into the spider's body; narrow waist, shoulders, neck
        t.poly([(40, 50), (52, 50), (51, 40), (54, 30), (51, 21), (41, 21), (38, 30), (41, 40)], PALE)
        t.rect(44, 14, 48, 22, PALE)

    def head(t):
        t.ell(39, 4, 53, 19, PALE)

    def hair_back(t):   # long grey hair falls over the spider's back
        t.poly([(38, 6), (46, 1), (54, 6), (57, 18), (62, 34), (58, 31), (60, 42), (54, 35), (53, 44), (50, 36), (46, 24)], HAIR)

    def fringe(t):
        t.poly([(38, 12), (40, 4), (47, 2), (53, 5), (54, 11), (49, 6), (44, 6), (40, 10), (39, 22), (37, 26)], HAIR)

    def arms(t):   # elbows out, palms pressed to her cheeks
        t.line([(42, 23), (37, 33), (40, 18)], PALE, 3)
        t.line([(50, 23), (55, 33), (52, 18)], PALE, 3)
        t.ell(38, 13, 42, 19, PALE)
        t.ell(50, 13, 54, 19, PALE)

    parts = [lambda t: [leg(t, *l, SPIDER_FAR) for l in far],
             lambda t: t.ell(54, 24, 92, 62, SPIDER),
             hair_back,
             lambda t: t.ell(34, 46, 64, 66, SPIDER),
             torso, head, fringe, arms,
             lambda t: [leg(t, *l, SPIDER) for l in near]]

    def marks(d):
        d.line([(43, 11), (45, 11)], fill=PALE_SH)          # eyes shut tight
        d.line([(48, 11), (50, 11)], fill=PALE_SH)
        d.ellipse([45, 14, 47, 17], fill=DARK)              # mouth open in a sob
        d.line([(44, 12), (43, 22)], fill=TEAL_HI)
        d.line([(49, 12), (50, 23)], fill=TEAL_HI)
        d.point([(43, 25), (50, 26), (46, 29)], fill=TEAL_MID)
        for x in (39, 51):
            d.line([(x, 14), (x, 18)], fill=PALE_SH)         # fingers
        for fx, fy in ((70, 34), (82, 42), (68, 50)):
            d.ellipse([fx - 4, fy - 5, fx + 4, fy + 5], fill=hexc("#6e5a86"), outline=DARK)
            d.point([(fx - 2, fy - 1), (fx + 2, fy - 1)], fill=TEAL_HI)
            d.line([(fx - 2, fy), (fx - 2, fy + 2)], fill=TEAL_MID)
            d.ellipse([fx - 1, fy + 2, fx + 1, fy + 3], fill=DARK)
        for x, y in ((38, 56), (48, 59), (58, 55)):
            d.point((x, y), fill=TEAL_MID)
    return fig(94, 79, parts, marks)


SPIDER_FAR = ramp("#3a2e52", "#251d36", "#140f20")


# ---------------------------------------------------------------- 1-3 Echo Wyrm

def wyrm():
    neck = [(64, 62), (71, 48), (62, 34), (44, 30), (34, 24)]

    def coils(t):
        t.ell(26, 64, 88, 86, STONE)

    def coil2(t):
        t.ell(34, 54, 82, 74, STONE)

    def head(t):   # skull, upper snout and jaw as one shape
        t.ell(12, 10, 40, 32, STONE)
        t.poly([(18, 13), (3, 19), (0, 24), (16, 24)], STONE)
        t.poly([(18, 26), (2, 27), (3, 31), (20, 33), (32, 31)], STONE)

    parts = [coils, coil2, lambda t: tube(t, neck, 9, 7, STONE),
             lambda t: [t.poly([(x + 2, y - 6), (x + 7, y - 13), (x + 8, y - 4)], VIO) for x, y in along(neck[1:], 5)],
             lambda t: ear_fin(t, (34, 14), (40, 0), (58, 8)),
             head,
             lambda t: ear_fin(t, (34, 26), (50, 30), (52, 42))]

    def marks(d):
        fin_ribs(d, (35, 15), [(40, 2), (46, 3), (52, 5), (57, 8)])
        fin_ribs(d, (35, 27), [(49, 31), (51, 37), (51, 41)])
        d.line([(3, 25), (20, 25)], fill=DARK)
        d.point([(5, 24), (9, 24), (13, 24), (17, 24)], fill=BONE)
        d.point([(7, 26), (11, 26), (15, 26)], fill=BONE)
        d.line([(14, 16), (24, 14)], fill=hexc("#7e7890"))   # brow ridge where the eyes should be
        d.arc([46, 66, 80, 84], 200, 340, fill=hexc("#38344a"))
        d.arc([40, 56, 76, 72], 200, 330, fill=hexc("#38344a"))
        for x, y in along(neck, 6):
            d.line([(x - 6, y + 2), (x - 3, y + 6)], fill=hexc("#7e7890"))
    return fig(90, 87, parts, marks)


# ---------------------------------------------------------------- 1-4 The Jailer

def jailer():
    def back_arm(t):
        t.line([(46, 26), (52, 40), (50, 50)], FLESH, 6)
        t.ell(45, 47, 54, 56, FLESH)

    def legs(t):
        t.rect(20, 60, 28, 76, LEATHER)
        t.rect(34, 60, 42, 76, LEATHER)
        t.poly([(16, 74), (28, 72), (28, 79), (15, 79)], WOOD)
        t.poly([(30, 74), (42, 72), (42, 79), (29, 79)], WOOD)

    def front_arm(t):
        t.line([(18, 26), (12, 37), (9, 45)], FLESH, 6)
        t.ell(4, 42, 14, 52, FLESH)

    parts = [back_arm, legs,
             lambda t: t.ell(12, 20, 52, 64, RUST),
             lambda t: t.poly([(18, 34), (44, 34), (47, 68), (15, 68)], LEATHER),
             lambda t: t.rect(14, 44, 50, 47, WOOD),
             lambda t: (t.rect(21, 4, 41, 26, IRON), t.ell(21, 0, 41, 9, IRON)),
             front_arm]

    def marks(d):
        d.rectangle([24, 12, 38, 14], fill=DARK)
        d.point([(28, 13), (29, 13), (34, 13), (35, 13)], fill=EYE_RED)
        d.point([(23, 6), (39, 6), (23, 22), (39, 22)], fill=hexc("#b6bac6"))
        d.line([(22, 22), (40, 22)], fill=hexc("#4c4f5e"))
        for y in range(52, 70, 3):
            d.ellipse([7, y, 10, y + 3], outline=hexc("#b6bac6"))
        d.polygon([(8, 70), (11, 70), (12, 76), (6, 78), (4, 74), (7, 75)], fill=hexc("#7a7e8c"), outline=DARK)
        d.ellipse([40, 46, 50, 56], outline=GOLD)
        for x in (42, 45, 48):
            d.line([(x, 54), (x, 59)], fill=GOLD)
            d.point((x + 1, 59), fill=GOLD)
        for y in (35, 39):
            d.line([(9, y), (16, y - 2)], fill=hexc("#b6bac6"))
        d.point([(16, 45), (20, 45), (44, 45), (48, 45)], fill=hexc("#b38f2e"))
    return fig(58, 80, parts, marks)


# ---------------------------------------------------------------- 2-1 Ashen Stag

def stag():
    def leg(t, top, knee, foot, w=5):
        t.line([top, knee], ASHW, w)
        t.line([knee, foot], ASHW, 3)

    def far_legs(t):
        leg(t, (70, 58), (74, 72), (72, 85), 4)
        leg(t, (42, 58), (43, 72), (44, 85), 4)

    def tail(t):
        t.poly([(80, 44), (88, 38), (86, 46)], ASHW)

    def whole(t):
        t.ell(32, 40, 84, 64, ASHW)
        t.poly([(32, 54), (54, 46), (36, 24), (20, 24)], ASHW)          # thick neck, short like a stag's
        t.ell(10, 20, 33, 36, ASHW)
        t.poly([(14, 24), (2, 28), (2, 34), (17, 36)], ASHW)
        t.poly([(29, 22), (38, 15), (34, 26)], ASHW)
        t.poly([(24, 34), (34, 32), (36, 46), (28, 44)], ASHW)          # ruff of ash under the throat
        leg(t, (76, 58), (80, 72), (78, 85))
        leg(t, (36, 58), (34, 72), (35, 85))

    def antlers(t):
        for pts, w in (([(21, 22), (17, 11), (9, 5), (4, 2)], 3), ([(17, 11), (7, 11)], 2), ([(12, 7), (13, 2)], 2),
                       ([(26, 21), (32, 10), (41, 5), (48, 2)], 3), ([(32, 10), (35, 2)], 2), ([(39, 5), (47, 9)], 2)):
            t.line(pts, ANTLER, w)

    def hooves(t):
        for x in (72, 44, 78, 35):
            t.rect(x - 2, 85, x + 1, 87, CHAR)

    parts = [far_legs, tail, whole, hooves, antlers]

    def marks(d):
        for a, b in (((44, 46), (52, 54)), ((52, 54), (60, 50)), ((64, 46), (70, 54)), ((26, 32), (32, 40)),
                     ((36, 64), (35, 72)), ((78, 62), (80, 70))):
            d.line([a, b], fill=EMB)
        d.point((17, 27), fill=EMB_HI)
        d.point((16, 27), fill=EMB)
        d.point([(4, 31)], fill=DARK)
        flames(d, [(4, 4), (13, 4), (7, 12), (35, 4), (48, 4), (47, 10)], True)
    return fig(94, 88, parts, marks)


ANTLER = ramp("#8a7a70", "#4e4450", "#2c2630")


# ---------------------------------------------------------------- 2-2 Iron Marshal

def marshal():
    def pauldron(t, x0, y0, x1, y1):
        t.ell(x0, y0, x1, y1, IRON)
        t.rect(x0 + 1, (y0 + y1) // 2, x1 - 1, y1 - 2, IRON)

    # Layers: cloak - far arm - legs - body - skirt - helm - far pauldron - banner - near arm - near pauldron - fist on the pole
    parts = [lambda t: t.poly([(30, 22), (48, 22), (60, 78), (46, 74), (34, 82)], OLDRED),
             lambda t: (t.line([(46, 28), (51, 42), (49, 53)], IRON, 5), t.ell(45, 51, 53, 58, IRON)),
             lambda t: (t.rect(24, 60, 31, 84, IRON), t.rect(36, 60, 43, 84, IRON)),
             lambda t: (t.ell(18, 22, 50, 50, IRON), t.rect(22, 44, 45, 62, IRON)),
             lambda t: t.poly([(20, 50), (48, 50), (50, 66), (44, 63), (36, 67), (27, 63), (18, 66)], OLDRED),
             lambda t: (t.rect(24, 4, 42, 24, IRON), t.ell(24, 0, 42, 10, IRON)),
             lambda t: pauldron(t, 38, 20, 54, 32),
             lambda t: banner(t, 8, 0, 86, 22, 24),
             lambda t: t.line([(20, 28), (14, 38), (10, 44)], IRON, 5),
             lambda t: pauldron(t, 14, 20, 28, 31),
             lambda t: t.ell(5, 40, 14, 48, IRON)]

    def marks(d):
        d.rectangle([27, 12, 40, 14], fill=DARK)
        d.point([(30, 13), (31, 13), (36, 13), (37, 13)], fill=GHOST)
        d.point([(31, 12), (37, 12)], fill=GHOST_HI)
        d.line([(33, 2), (33, 22)], fill=hexc("#4c4f5e"))
        eye(d, 21, 20, GHOST)
        for x0, x1, y in ((15, 27, 27), (39, 53, 28)):
            d.line([(x0, y), (x1, y)], fill=hexc("#4c4f5e"))
        for x, y in ((24, 40), (40, 34), (30, 56), (44, 44), (21, 46)):
            d.point([(x, y), (x + 1, y)], fill=hexc("#8a4524"))
        d.line([(34, 2), (36, -1)], fill=hexc("#a04a4a"))
    return fig(62, 87, parts, marks)


# ---------------------------------------------------------------- 3-1 Ser Halvard

def halvard():
    def sword(t):
        t.rect(10, 40, 13, 80, PLATE)
        t.poly([(10, 80), (13, 80), (11, 83)], PLATE)

    # Layers: cape - far arm hanging at his side - legs - body - tabard - helm, plume - far pauldron - sword - near arm
    # - gauntlet round the grip - near pauldron. Point down, hands on the hilt at chest height.
    parts = [lambda t: t.poly([(28, 22), (44, 22), (54, 74), (42, 70), (30, 76)], NAVY),
             lambda t: (t.line([(44, 26), (49, 40), (47, 51)], PLATE, 5), t.ell(43, 49, 51, 56, PLATE)),
             lambda t: (t.rect(22, 58, 29, 80, PLATE), t.rect(34, 58, 41, 80, PLATE)),
             lambda t: (t.ell(16, 20, 48, 48, PLATE), t.rect(20, 42, 44, 60, PLATE)),
             lambda t: t.poly([(22, 34), (42, 34), (44, 68), (20, 68)], AZURE),
             lambda t: (t.rect(22, 4, 40, 24, PLATE), t.ell(22, 0, 40, 10, PLATE)),
             lambda t: t.poly([(34, 2), (42, -1), (52, 3), (46, 5), (40, 7)], CRIM),
             lambda t: t.ell(36, 18, 52, 30, PLATE),
             sword,
             lambda t: t.rect(4, 37, 19, 39, GOLD),
             lambda t: t.rect(10, 28, 13, 36, NAVY),
             lambda t: t.ell(9, 23, 14, 28, GOLD),
             lambda t: t.line([(20, 26), (16, 32), (13, 34)], PLATE, 5),
             lambda t: t.ell(7, 29, 16, 37, PLATE),
             lambda t: t.ell(14, 18, 28, 29, PLATE)]

    def marks(d):
        d.rectangle([24, 12, 37, 13], fill=DARK)
        d.line([(30, 14), (30, 20)], fill=DARK)
        d.point([(24, 17), (26, 17), (24, 19), (26, 19)], fill=DARK)
        eye(d, 32, 48, AZURE, big=True)
        d.line([(11, 41), (11, 79)], fill=hexc("#ffffff"))
        d.point((11, 25), fill=hexc("#ffffff"))
        d.line([(20, 68), (44, 68)], fill=GOLD)
        d.line([(22, 34), (42, 34)], fill=GOLD)
    return fig(58, 84, parts, marks)


# ---------------------------------------------------------------- 3-2 High Seer: the concept, with a sleeve to the hand on the staff

def seer():
    from boss_concepts import seer_base, blindfold
    from kingdom import VEST, SKIN
    parts = seer_base(VEST, GOLD) + [
        lambda t: t.ell(22, 10, 38, 26, SKIN),
        lambda t: t.poly([(22, 12), (38, 12), (36, 0), (30, -4), (24, 0)], VEST),
        lambda t: t.rect(9, 8, 10, 84, WOOD),
        lambda t: t.ell(3, 0, 16, 13, GOLD),
        lambda t: t.poly([(25, 27), (27, 38), (18, 41), (12, 37), (15, 30)], VEST),     # bell sleeve, shoulder to wrist
        lambda t: t.ell(6, 30, 15, 38, SKIN)]

    def marks(d):
        blindfold(d, 16)
        eye(d, 30, 5, GOLD)
        for k in range(8):
            a = k * math.tau / 8
            d.line([(9.5 + math.cos(a) * 7, 6.5 + math.sin(a) * 7), (9.5 + math.cos(a) * 9, 6.5 + math.sin(a) * 9)], fill=hexc("#ffd87a"))
        d.point((9, 6), fill=hexc("#ffffff"))
        d.line([(28, 24), (32, 24)], fill=hexc("#b46d5a"))
        d.line([(13, 38), (18, 40)], fill=hexc("#b38f2e"))                               # gold cuff
        for y in (44, 56, 68):
            eye(d, 30, y, AZURE)
        for x in (8, 10):
            d.point((x, 34), fill=hexc("#b46d5a"))                                        # fingers round the staff
    return fig(56, 86, parts, marks)


# ---------------------------------------------------------------- 1-5 Eyeless Sovereign: the chosen A, with an arm under the mantle

def sovereign_a():
    from sovereign import CORPSE, BEARD_GREY, FUR, ROBE_DARK, GLOW_GEM, SOCKET, BEARDS, crown, face_details
    W, H = 78, 88
    parts = [lambda t: t.poly([(12, 32), (64, 32), (72, H - 1), (4, H - 1)], CRIM),
             lambda t: t.poly([(22, 44), (54, 44), (58, H - 1), (18, H - 1)], ROBE_DARK),
             lambda t: t.rect(66, 30, 67, H - 2, GOLD),
             lambda t: (t.poly([(62, 27), (70, 27), (66, 31)], GOLD), t.ell(63, 20, 69, 27, GLOW_GEM)),
             lambda t: t.poly([(54, 38), (64, 40), (70, 48), (62, 50), (56, 46)], ROBE_DARK),   # sleeve out from under the fur
             lambda t: t.ell(10, 27, 66, 45, FUR),
             lambda t: t.ell(26, 9, 50, 33, CORPSE),
             lambda t: [t.poly(sh, BEARD_GREY) for sh in BEARDS["long"]],
             lambda t: t.ell(62, 44, 70, 51, CORPSE),
             lambda t: crown(t, 26, 50, 9, tall=(1, 2, 3))]
    c = fig(W, H, parts)
    face_details(c, 30, 41, 15)
    d = ImageDraw.Draw(c)
    d.point((65, 22), fill=GLOW_HI)
    d.line([(37, 25), (39, 25)], fill=SOCKET)
    d.point([(37, 11), (38, 11)], fill=hexc("#b46bff"))
    d.line([(38, 48), (38, H - 3)], fill=GOLD)
    d.line([(38, 40), (38, 50)], fill=hexc("#837a72"))
    d.line([(64, 47), (68, 47)], fill=hexc("#6c6276"))                                    # bony knuckles over the sceptre
    return c


BOSSES = [("grave_gnawer", gnawer_a), ("mother_of_murmurs", mother), ("echo_wyrm", wyrm), ("the_jailer", jailer),
          ("eyeless_sovereign", sovereign_a), ("ashen_stag", stag), ("iron_marshal", marshal),
          ("ser_halvard", halvard), ("high_seer", seer)]


def old_sprite(look):
    """The sprite as committed before this redesign (so reruns still compare against the old look)."""
    import io, subprocess
    raw = subprocess.run(["git", "show", f"5e7ba59:Assets/Resources/Art/Mobs/{look}.png"], cwd=ROOT, capture_output=True, check=True).stdout
    return Image.open(io.BytesIO(raw)).convert("RGBA")


def main():
    items = []
    for look, fn in BOSSES:
        old = old_sprite(look)
        new = pad(trim(fn()))
        new.save(os.path.join(MOBS, look + ".png"))
        items += [("old", look, pad(old)), ("new", f"{new.width}x{new.height}", new)]
    items.append(("Knight", "scale", pad(trim(hero("idle0")))))
    sheet(items, 3, 6, bg="#2e2a3a").save(PREVIEW)
    print("wrote", MOBS, "and", PREVIEW)


if __name__ == "__main__":
    main()
