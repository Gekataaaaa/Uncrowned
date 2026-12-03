"""
Act I, the rest of the Abyss: stages 1-3 .. 1-5 and the bosses every Act I stage should have.

  1-1 The Pit of Exiles      boss: Grave Gnawer (new) - the grub that eats what the kingdom throws down
  1-2 Weeping Hollows        boss: Mother of Murmurs (from the old concept) - weeping woman on a spider's body
  1-3 Chasm of Echoes        new backdrop + arena; boss: Echo Wyrm (new) - a blind serpent that hunts by sound
  1-4 The Jailer's Descent   new backdrop + arena; boss: The Jailer (already drawn)
  1-5 Throne of the Eyeless  new backdrop (hall of eyes); arena: 1-5_BossArena + bone throne; boss: the Eyeless Sovereign

New mobs: echo_bat, shrieker (1-3), turnkey (1-4), eye_courtier, lidless_eye (1-5).

Writes into Assets/Resources/Art/ (Backgrounds/1-3_ChasmOfEchoes, 1-3_EchoLedge, 1-4_JailersDescent, 1-4_WardensHall,
1-5_HallOfEyes, Backgrounds/Props/..., Mobs/...) and previews into Art/Previews/act1_*.png.

Run:  python Tools/ArtGen/act1.py, then python Tools/ArtGen/sync_art.py
"""
import math
import random
from PIL import Image, ImageDraw
from pixel import hexc, Canvas
from world import (W, H, SCALE, OUT, BLACK, ramp, sprite, part, pad, trim, save, blank, hero, put, put_hero,
                   bands, heights, fill_below, fill_above, glow, ground, particles, flatten, stalactites, chain_line,
                   text, text_w, bar, hud, export_layers, export_sprite, flat_shaded, shade_layers, cave_layers,
                   MOBS as WORLD_MOBS, build_mobs, throne,
                   VIO, ASH, BONE, CRIM, RED, GOLD, RUST, IRON, WOOD, CLOTH, GLOW, TEAL, HULK, GLOW_HI, EYE_RED)
from act2 import _shift

PALE = ramp("#f0e4ea", "#c4aebc", "#8a7086")      # bloodless skin of the deep things
VOIDC = ramp("#3e3054", "#241c34", "#140e20")     # spider-black
STONE = ramp("#7e7890", "#56506a", "#38344a")
LEATHER = ramp("#8a5a3a", "#5e3a24", "#3a2216")

TEAL_HI = hexc("#9fe0e8")
TEAL_MID = hexc("#4fa6b8")
VIOLET = hexc("#b46bff")


# ---------------------------------------------------------------- bosses

def grave_gnawer():
    """BOSS 1-1. A pale grub as long as a cart, fat on everything the kingdom throws into the pit.
    Blind; a round mouth of teeth that glows violet inside. Lunges, burrows, rises under you."""
    def segments(t):
        for i, (x, r) in enumerate(((54, 9), (45, 11), (35, 13))):
            t.ell(x - r, 30 - r, x + r, 30 + r * 0.8, PALE)

    def head(t):
        t.ell(4, 10, 32, 40, PALE)

    def legs(t):
        for x in (18, 28, 38, 48):
            t.line([(x, 36), (x - 3, 41)], PALE, 2)

    c = sprite(66, 43, [legs, segments, head])
    d = ImageDraw.Draw(c)
    d.ellipse([3, 17, 17, 33], fill=OUT)
    d.ellipse([5, 19, 15, 31], fill=hexc("#3a1a4a"))
    d.ellipse([7, 21, 13, 29], fill=VIOLET)
    d.ellipse([9, 23, 11, 27], fill=GLOW_HI)
    for a in range(10):
        ang = a * math.pi / 5
        x, y = 10 + math.cos(ang) * 6, 25 + math.sin(ang) * 7
        d.point((round(x), round(y)), fill=BONE)
    for x in (24, 36, 46, 56):
        d.line([(x, 20), (x + 1, 38)], fill=hexc("#8a7086"))      # folds between the segments
    d.point([(40, 22), (52, 24), (28, 16)], fill=VIOLET)        # veins glowing through
    return c


def mother_of_murmurs():
    """BOSS 1-2. A pale weeping woman fused to a spider's body. Her tears are borrowed voices;
    she webs the floor and sends the wisps after you."""
    def legs(t):
        for x0, x1 in ((30, 4), (34, 12), (40, 52), (44, 62), (36, 22), (42, 46)):
            t.line([(x0, 34), ((x0 + x1) // 2, 22), (x1, 49)], VOIDC, 2)

    def abdomen(t):
        t.ell(26, 24, 60, 45, VOIDC)

    def torso(t):
        t.poly([(22, 14), (32, 14), (34, 32), (20, 32)], PALE)

    def arms(t):
        t.line([(21, 16), (12, 26), (8, 24)], PALE, 2)
        t.line([(31, 17), (22, 28), (18, 28)], PALE, 2)

    def hair(t):
        t.poly([(19, 3), (33, 2), (37, 24), (15, 24)], VOIDC)

    def face(t):
        t.ell(21, 4, 31, 15, PALE)

    c = sprite(66, 51, [legs, abdomen, hair, torso, arms, face])
    d = ImageDraw.Draw(c)
    d.ellipse([40, 30, 45, 35], fill=TEAL_MID)
    d.point((42, 31), fill=TEAL_HI)
    for x in (34, 50):
        d.point((x, 28), fill=TEAL_MID)
    d.point([(23, 9), (28, 9)], fill=OUT)
    d.line([(23, 10), (23, 15)], fill=TEAL_HI)
    d.line([(28, 10), (28, 14)], fill=TEAL_HI)
    d.line([(24, 13), (27, 13)], fill=hexc("#6e1d33"))
    return c


def echo_wyrm():
    """BOSS 1-3. A blind serpent of the chasm, rising out of the stone. No eyes - great ear-fins instead.
    Every sound you make tells it where you are."""
    Y = 6

    def coil(t):
        t.ell(20, 50, 66, 72, STONE)

    def body(t):
        t.line([(44, 60), (52, 44), (46, 30), (32, 22)], STONE, 13)

    def fins(t):
        t.poly([(26, 10), (40, 0), (38, 18)], PALE)
        t.poly([(32, 14), (50, 8), (42, 22)], PALE)

    def head(t):
        t.ell(8, 12, 36, 32, STONE)

    def jaw(t):
        t.poly([(8, 24), (0, 30), (4, 34), (22, 32)], STONE)

    img = blank(70, 76 + Y)
    c = Canvas(70, 76 + Y)
    for p in (coil, body, fins, head, jaw):
        part(c, lambda t, p=p: _shift(t, p, 0, Y), thick=2)
    img.alpha_composite(c.img)
    d = ImageDraw.Draw(img)
    d.polygon([(4, 25 + Y), (20, 27 + Y), (6, 30 + Y)], fill=hexc("#140e20"))       # open maw
    for x in (6, 10, 14, 18):
        d.point((x, 26 + Y), fill=BONE)
        d.point((x - 1, 29 + Y), fill=BONE)
    for k, r in enumerate((6, 10, 14)):                                              # its own echo
        d.arc([-r, 22 + Y - r, r, 22 + Y + r], 120, 240, fill=TEAL_HI if k == 0 else TEAL_MID)
    for x, y in ((40, 40), (48, 50), (36, 60), (52, 64)):
        d.line([(x, y + Y), (x + 4, y + 2 + Y)], fill=hexc("#38344a"))              # scales
    d.point([(30, 4 + Y), (45, 12 + Y)], fill=TEAL_HI)
    return img


# ---------------------------------------------------------------- mobs

def echo_bat():
    """LIGHT, flies. Blind bats with ears bigger than their wings. They shriek, and the wyrm hears."""
    def wings(t):
        t.poly([(9, 6), (0, 2), (2, 7), (0, 11), (9, 10)], VIO)
        t.poly([(13, 6), (22, 2), (20, 7), (22, 11), (13, 10)], VIO)

    def body(t):
        t.ell(7, 4, 15, 13, VIO)

    def ears(t):
        t.poly([(8, 5), (7, -2), (11, 4)], VIO)
        t.poly([(14, 5), (15, -2), (11, 4)], VIO)

    c = sprite(23, 15, [wings, body, ears])
    d = ImageDraw.Draw(c)
    d.line([(9, 9), (13, 9)], fill=OUT)
    d.point([(10, 10), (12, 10)], fill=TEAL_HI)
    return c


def shrieker():
    """MEDIUM. A blind, hunched thing with a mouth to its chest. Its scream stuns, its long arms rake."""
    def legs(t):
        t.line([(9, 24), (8, 33)], PALE, 2)
        t.line([(14, 24), (16, 33)], PALE, 2)

    def body(t):
        t.ell(6, 8, 19, 27, PALE)

    def head(t):
        t.ell(4, 2, 15, 15, PALE)

    def arm(t):
        t.line([(8, 12), (3, 22), (2, 30)], PALE, 2)

    c = sprite(22, 35, [legs, body, head, arm])
    d = ImageDraw.Draw(c)
    d.ellipse([6, 7, 12, 16], fill=OUT)
    d.ellipse([7, 9, 11, 15], fill=hexc("#3a1a2a"))
    for x in (7, 9, 11):
        d.point((x, 8), fill=BONE)
    for k in range(3):
        d.arc([-6 - k * 3, 6 - k * 3, 4 + k * 3, 16 + k * 3], 140, 220, fill=TEAL_MID)
    d.point([(1, 30), (3, 31)], fill=BONE)          # claws
    return c


def turnkey():
    """MEDIUM. The Jailer's turnkeys: squat, leather-aproned, a cudgel and a ring of keys that jingles."""
    def legs(t):
        t.rect(8, 29, 11, 37, LEATHER)
        t.rect(14, 29, 17, 37, LEATHER)

    def body(t):
        t.ell(5, 12, 21, 32, RUST)

    def apron(t):
        t.poly([(8, 18), (18, 18), (19, 32), (7, 32)], LEATHER)

    def head(t):
        t.ell(7, 2, 18, 14, HULK)

    def cap(t):
        t.poly([(6, 6), (19, 6), (17, 1), (8, 1)], IRON)

    def club(t):
        t.line([(5, 22), (1, 8)], WOOD, 3)

    def fist(t):
        t.ell(3, 20, 8, 25, HULK)

    c = sprite(23, 39, [legs, body, apron, head, cap, club, fist])
    d = ImageDraw.Draw(c)
    d.point([(9, 9), (13, 9)], fill=EYE_RED)
    d.line([(10, 12), (14, 12)], fill=OUT)
    d.ellipse([15, 22, 20, 27], outline=GOLD)
    d.line([(17, 27), (17, 30)], fill=hexc("#b38f2e"))
    d.line([(19, 26), (20, 30)], fill=hexc("#b38f2e"))
    for x in (1, 2):
        d.point((x, 9), fill=hexc("#4c4f5e"))       # nails in the cudgel
    return c


def eye_courtier():
    """MEDIUM. Courtier of the Eyeless Sovereign: bone mask covered in other people's eyes, offering more on a tray."""
    def robe(t):
        t.poly([(8, 12), (16, 12), (21, 39), (3, 39)], CRIM)

    def head(t):
        t.ell(6, 1, 17, 14, BONE)

    def arm(t):
        t.line([(9, 17), (4, 21), (2, 21)], CRIM, 2)

    def tray(t):
        t.rect(0, 21, 8, 22, GOLD)

    c = sprite(23, 41, [robe, head, arm, tray])
    d = ImageDraw.Draw(c)
    for x, y in ((8, 5), (12, 5), (10, 9), (14, 9), (8, 11)):
        d.rectangle([x - 1, y - 1, x + 1, y], fill=hexc("#ffffff"))
        d.point((x, y), fill=EYE_RED if (x + y) % 3 else TEAL_MID)
    for x in (1, 4, 7):
        d.ellipse([x - 1, 18, x + 1, 20], fill=BONE)
        d.point((x, 19), fill=EYE_RED)
    d.line([(10, 24), (10, 38)], fill=hexc("#a8324a"))
    return c


def lidless_eye():
    """LIGHT, flies. One of the Sovereign's stolen eyes, grown wings of skin. It stares, then dives."""
    def wings(t):
        t.poly([(5, 6), (0, 1), (1, 8)], PALE)
        t.poly([(13, 6), (18, 1), (17, 8)], PALE)

    def ball(t):
        t.ell(3, 2, 15, 14, BONE)

    c = sprite(19, 16, [wings, ball])
    d = ImageDraw.Draw(c)
    d.ellipse([6, 5, 11, 10], fill=EYE_RED)
    d.rectangle([8, 7, 9, 8], fill=hexc("#140e1c"))
    d.point((7, 6), fill=hexc("#ffb0b0"))
    d.line([(4, 9), (6, 11)], fill=hexc("#de5050"))
    d.line([(14, 6), (12, 4)], fill=hexc("#de5050"))
    return c


# ---------------------------------------------------------------- props (sprite, feet)

@flat_shaded
def stalagmite():
    img = blank(14, 24)
    d = ImageDraw.Draw(img)
    d.polygon([(1, 23), (5, 8), (7, 1), (9, 9), (13, 23)], fill=hexc("#56506a"), outline=OUT)
    d.line([(6, 6), (5, 22)], fill=hexc("#38344a"))
    return img, (7, 23)


def echo_stone():
    img = blank(22, 20)
    glow(img, 11, 10, 10, TEAL_MID, 0.25, 3)
    d = ImageDraw.Draw(img)
    d.polygon([(4, 19), (6, 6), (11, 3), (16, 7), (18, 19)], fill=hexc("#38344a"), outline=OUT)
    for k, r in enumerate((2, 4)):
        d.arc([11 - r, 11 - r, 11 + r, 11 + r], 0, 360, fill=TEAL_HI if k == 0 else TEAL_MID)
    return img, (11, 19)


@flat_shaded
def hanging_rope():
    img = blank(10, 70)
    d = ImageDraw.Draw(img)
    for y in range(0, 62, 2):
        d.point((5 + (y // 2) % 2, y), fill=hexc("#6a4428"))
        d.point((4 + (y // 2) % 2, y + 1), fill=hexc("#432818"))
    d.line([(5, 62), (3, 69)], fill=hexc("#6a4428"))
    d.line([(6, 62), (8, 68)], fill=hexc("#6a4428"))
    return img, (5, 0)


def iron_brazier():
    img = blank(20, 30)
    glow(img, 10, 8, 10, hexc("#ff7a2a"), 0.3, 3)
    d = ImageDraw.Draw(img)
    d.line([(10, 16), (10, 29)], fill=hexc("#4c4f5e"), width=2)
    d.line([(4, 29), (16, 29)], fill=hexc("#4c4f5e"), width=2)
    d.polygon([(2, 12), (18, 12), (15, 18), (5, 18)], fill=hexc("#4c4f5e"), outline=OUT)
    d.polygon([(5, 12), (10, 2), (15, 12)], fill=hexc("#ff7a2a"))
    d.polygon([(8, 12), (10, 6), (12, 12)], fill=hexc("#ffc44a"))
    return img, (10, 29)


@flat_shaded
def cell_bars():
    """Wall prop: a cell window high in the wall, bars, a hand reaching out between them."""
    img = blank(30, 110)
    d = ImageDraw.Draw(img)
    d.rectangle([2, 20, 27, 50], fill=hexc("#120e1a"), outline=OUT)
    for x in (6, 11, 16, 21, 25):
        d.line([(x, 20), (x, 50)], fill=hexc("#4c4f5e"))
    d.line([(2, 35), (27, 35)], fill=hexc("#4c4f5e"))
    d.line([(13, 50), (12, 56)], fill=hexc("#c4aebc"), width=2)
    d.rectangle([0, 50, 29, 53], fill=hexc("#3a3152"), outline=OUT)
    return img, (15, 109)


@flat_shaded
def hanging_keys():
    img = blank(14, 54)
    d = ImageDraw.Draw(img)
    chain_line(img, 7, 0, 38, hexc("#4c4f5e"), hexc("#7a7e8c"))
    d.ellipse([3, 38, 11, 46], outline=hexc("#b38f2e"))
    for x, y in ((3, 46), (7, 47), (11, 45)):
        d.line([(x, y), (x, y + 6)], fill=hexc("#b38f2e"))
        d.point((x + 1, y + 5), fill=hexc("#b38f2e"))
    return img, (7, 0)


def eye_wall():
    """Wall prop: flesh grown up the stone from the floor, set with stolen eyes that follow you."""
    img = blank(40, 70)
    d = ImageDraw.Draw(img)
    d.polygon([(1, 69), (4, 44), (10, 30), (8, 16), (16, 6), (24, 12), (30, 4), (36, 18), (33, 34), (38, 50), (39, 69)],
              fill=hexc("#4a1630"), outline=OUT)
    d.polygon([(6, 66), (9, 46), (14, 32), (13, 18), (18, 11), (24, 17), (29, 10), (32, 20), (29, 36), (34, 52), (34, 66)],
              fill=hexc("#6e1d33"))
    for x, y in ((18, 20), (27, 18), (16, 36), (26, 40), (12, 54), (22, 58), (30, 54)):
        d.ellipse([x - 3, y - 2, x + 3, y + 2], fill=hexc("#fff6e0"), outline=OUT)
        d.point((x - 1, y), fill=EYE_RED if (x + y) % 2 else TEAL_MID)
    return img, (20, 69)


@flat_shaded
def candle_skulls():
    img = blank(20, 16)
    d = ImageDraw.Draw(img)
    for x in (2, 10):
        d.ellipse([x, 6, x + 7, 15], fill=hexc("#8a7078"), outline=OUT)
        d.point([(x + 2, 10), (x + 5, 10)], fill=OUT)
    d.rectangle([5, 1, 6, 6], fill=hexc("#fff6e0"))
    d.point((5, 0), fill=hexc("#ffc44a"))
    return img, (10, 15)


def eye_chandelier():
    img = blank(30, 60)
    d = ImageDraw.Draw(img)
    chain_line(img, 15, 0, 36, hexc("#4c4f5e"), hexc("#7a7e8c"))
    d.ellipse([3, 36, 27, 44], fill=hexc("#a89878"), outline=OUT)
    for x in (6, 12, 18, 24):
        glow(img, x, 50, 4, hexc("#ff2b4e"), 0.35, 2)
        d.line([(x, 44), (x, 48)], fill=hexc("#a89878"))
        d.ellipse([x - 2, 48, x + 2, 52], fill=hexc("#fff6e0"), outline=OUT)
        d.point((x, 50), fill=EYE_RED)
    return img, (15, 0)


# ---------------------------------------------------------------- stages

CHASM = dict(sky_top=hexc("#06080e"), sky_bot=hexc("#1a2440"), shaft=hexc("#a0c8ff", 16), mote=TEAL_MID,
             far=hexc("#141a2c"), far_rim=hexc("#263052"), mid=hexc("#0c0f1a"), mid_rim=hexc("#2a3a5a"),
             g_top=hexc("#5a6688"), g_mid=hexc("#2e3450"), g_dark=hexc("#0a0c14"), g_seam=hexc("#1c2136"),
             fg=hexc("#04050a"))


def rope_bridge(img, x0, x1, y, sag, color):
    d = ImageDraw.Draw(img)
    for xx in range(x0, x1 + 1):
        t = (xx - x0) / max(1, x1 - x0)
        yy = y + math.sin(t * math.pi) * sag
        d.point((xx, yy), fill=color)
        d.point((xx, yy - 5 - math.sin(t * math.pi) * 1), fill=color)
        if xx % 5 == 0:
            d.line([(xx, yy - 5), (xx, yy)], fill=color)


def chasm_layers():
    """1-3: a ledge along a bottomless chasm. Old rope bridges, rings of sound in the dark below."""
    L = cave_layers(CHASM, 31)
    far = L["1_far"]
    for x0, x1, y, sag in ((10, 130, 70, 14), (170, 300, 84, 10)):
        rope_bridge(far, x0, x1, y, sag, hexc("#2a3a5a"))
    d = ImageDraw.Draw(far)
    for cx, cy in ((90, 130), (240, 120)):
        for r in (8, 16, 26):
            d.arc([cx - r * 2, cy - r, cx + r * 2, cy + r], 200, 340, fill=hexc("#263052"))
    mid = L["2_mid"]
    md = ImageDraw.Draw(mid)
    md.rectangle([0, 156, W, H], fill=(0, 0, 0, 0))
    return L


def chasm_arena_layers():
    """Arena 1-3: the last ledge before the drop. The wyrm comes up out of the chasm at x = 230."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#06080e"), hexc("#16223a"), 0, H, 7)
    back = blank()
    fill_below(back, heights(81, 100, 18), hexc("#141a2c"), hexc("#263052"))
    stalactites(back, 82, hexc("#0e1220"), 0, 18, 34, 6, hexc("#263052"))
    rope_bridge(back, 40, 180, 60, 12, hexc("#2a3a5a"))
    d = ImageDraw.Draw(back)
    for r in (10, 20, 32, 46):
        d.arc([230 - r * 2, 150 - r, 230 + r * 2, 150 + r], 200, 340, fill=hexc("#2a4a6a"))
    gr = blank()
    ground(gr, 150, hexc("#5a6688"), hexc("#2e3450"), hexc("#0a0c14"), hexc("#1c2136"))
    lights = blank()
    glow(lights, 230, 120, 70, TEAL_MID, 0.18, 4)
    return {"0_sky": sky, "1_back": back, "3_ground": gr, "5_lights": lights}


def prison_layers():
    """1-4: the Jailer's prison, cut into the wall of the Abyss. Tier on tier of cells, chains, braziers."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#0c0810"), hexc("#2a1416"), 0, H, 7)
    particles(sky, 41, 20, [hexc("#ff7a2a")], 0, 140)

    far = blank()
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, W, 150], fill=hexc("#1e161e"))
    for row, y in enumerate((14, 52, 90)):
        d.line([(0, y + 32), (W, y + 32)], fill=hexc("#3a2a30"), width=2)      # walkway
        for x in range(8 + row * 10, W, 40):
            d.rectangle([x, y, x + 22, y + 30], fill=hexc("#0e0a10"))
            for bx in range(x + 3, x + 22, 4):
                d.line([(bx, y), (bx, y + 30)], fill=hexc("#3a2a30"))
    for x in (60, 220):
        chain_line(far, x, 0, 140, hexc("#3a2a30"))

    mid = blank()
    md = ImageDraw.Draw(mid)
    for x in (0, 160):
        for xx in (x, x + W):
            md.rectangle([xx + 30, 0, xx + 44, 150], fill=hexc("#140e12"))
            md.line([(xx + 30, 0), (xx + 30, 150)], fill=hexc("#3a2a30"))
    fill_above(mid, heights(42, 10, 5, 4, 2), hexc("#140e12"))
    for x in (100, 260):
        chain_line(mid, x, 0, 60, hexc("#140e12"))

    gr = blank()
    ground(gr, 150, hexc("#6a5054"), hexc("#3a2a30"), hexc("#100a0c"), hexc("#2a1c20"))
    gd = ImageDraw.Draw(gr)
    for x in range(10, W, 72):
        gd.rectangle([x, 153, x + 16, 160], fill=hexc("#0e0a10"))
        for bx in range(x + 2, x + 16, 3):
            gd.line([(bx, 153), (bx, 160)], fill=hexc("#4c4f5e"))
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": cave_layers(CHASM, 31)["4_fg"]}


def warden_arena_layers():
    """Arena 1-4: the warden's hall: a great barred gate behind him, chains from the dark, two braziers."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#0c0810"), hexc("#3a1416"), 0, H, 7)
    back = blank()
    d = ImageDraw.Draw(back)
    d.rectangle([0, 30, W, 150], fill=hexc("#1e161e"))
    d.rectangle([190, 50, 270, 150], fill=hexc("#0a060a"))
    d.pieslice([190, 20, 270, 80], 180, 360, fill=hexc("#0a060a"))
    for x in range(194, 270, 7):
        d.line([(x, 34), (x, 150)], fill=hexc("#4c4f5e"))
    for y in (70, 110):
        d.line([(190, y), (270, y)], fill=hexc("#4c4f5e"), width=2)
    for x in (30, 90, 140, 300):
        chain_line(back, x, 0, 60 + (x % 50), hexc("#3a2a30"))
    for y in range(36, 150, 10):
        d.line([(0, y), (186, y)], fill=hexc("#2a1e24"))
        d.line([(274, y), (W, y)], fill=hexc("#2a1e24"))
    gr = blank()
    ground(gr, 150, hexc("#6a5054"), hexc("#3a2a30"), hexc("#100a0c"), hexc("#2a1c20"))
    lights = blank()
    glow(lights, 230, 110, 70, hexc("#ff7a2a"), 0.12, 4)
    glow(lights, 230, 130, 36, hexc("#de5050"), 0.1, 3)
    return {"0_sky": sky, "1_back": back, "3_ground": gr, "5_lights": lights}


def eyes_layers():
    """1-5: the road to the Sovereign's throne. Walls of bone and flesh, thousands of eyes watching from them."""
    sky = Image.new("RGBA", (W, H), BLACK)
    bands(sky, hexc("#0a0710"), hexc("#2b0f1e"), 0, H, 7)
    far = blank()
    d = ImageDraw.Draw(far)
    d.rectangle([0, 0, W, 150], fill=hexc("#1e1222"))
    rnd = random.Random(91)
    for _ in range(70):
        x, y = rnd.randint(0, W - 1), rnd.randint(6, 140)
        for xx in (x, x - W):
            d.ellipse([xx - 2, y - 1, xx + 2, y + 1], fill=hexc("#6e5a64"))
            d.point((xx, y), fill=hexc("#ff2b4e") if rnd.random() < 0.3 else hexc("#2a1420"))
    mid = blank()
    md = ImageDraw.Draw(mid)
    for x in range(0, W, 64):
        md.rectangle([x + 10, 20, x + 24, 150], fill=hexc("#2a2030"))
        for y in range(28, 150, 12):
            md.ellipse([x + 9, y, x + 25, y + 8], fill=hexc("#3a2c40"))      # stacked vertebrae
        md.rectangle([x + 6, 14, x + 28, 22], fill=hexc("#3a2c40"))
    stalactites(mid, 92, hexc("#140c18"), 0, 16, 26, 6)
    gr = blank()
    ground(gr, 150, hexc("#6e1d33"), hexc("#2e1420"), hexc("#0a0508"), hexc("#1e0c14"))
    fg = cave_layers(CHASM, 31)["4_fg"]
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "4_fg": fg}


# ---------------------------------------------------------------- export + previews

MOBS = {}


def main():
    build_mobs()
    for name, fn in [("grave_gnawer", grave_gnawer), ("mother_of_murmurs", mother_of_murmurs), ("echo_wyrm", echo_wyrm),
                     ("echo_bat", echo_bat), ("shrieker", shrieker), ("turnkey", turnkey),
                     ("eye_courtier", eye_courtier), ("lidless_eye", lidless_eye)]:
        MOBS[name] = pad(trim(fn()))
        export_sprite(MOBS[name], f"Mobs/{name}.png")

    props = {"stalagmite": stalagmite(), "echo_stone": echo_stone(), "hanging_rope": hanging_rope(),
             "iron_brazier": iron_brazier(), "cell_bars": cell_bars(), "hanging_keys": hanging_keys(),
             "eye_wall": eye_wall(), "candle_skulls": candle_skulls(), "eye_chandelier": eye_chandelier()}
    for name, spr in props.items():
        export_sprite(spr, f"Backgrounds/Props/{name}.png")

    stages = {"1-3_ChasmOfEchoes": chasm_layers(), "1-3_EchoLedge": chasm_arena_layers(),
              "1-4_JailersDescent": prison_layers(), "1-4_WardensHall": warden_arena_layers(),
              "1-5_HallOfEyes": eyes_layers()}
    for folder, L in stages.items():
        shade_layers(L)
        export_layers(L, f"Backgrounds/{folder}")
        save(L["3_ground"].crop((0, 150, 36, H)), f"Backgrounds/{folder}/ground_tile.png")

    def chasm(img):
        put(img, props["stalagmite"], 30, 150)
        put(img, props["echo_stone"], 230, 150)
        put(img, props["hanging_rope"], 140, 0)
        put_hero(img, 80, 150)
        put(img, MOBS["shrieker"], 170, 150)
        put(img, MOBS["echo_bat"], 140, 100)
        put(img, WORLD_MOBS["crawler"], 210, 150)
        put(img, WORLD_MOBS["hulk"], 280, 150)
    p = flatten(stages["1-3_ChasmOfEchoes"], chasm)
    hud(p, 0.8, 0.5)
    save(p, "Previews/act1_1-3.png", SCALE)

    def ledge(img):
        put(img, MOBS["echo_wyrm"], 236, 150)
        put_hero(img, 96, 150, "atkA2")
    p = flatten(stages["1-3_EchoLedge"], ledge)
    n = "THE ECHO WYRM"
    text(p, (W - text_w(n)) // 2, H - 22, n, hexc("#e3d6b8"), shadow=OUT)
    bar(p, 60, H - 14, 200, 4, 0.7, hexc("#c8213c"))
    hud(p, 0.6, 0.8)
    save(p, "Previews/act1_1-3_arena.png", SCALE)

    def prison(img):
        put(img, props["iron_brazier"], 30, 150)
        put(img, props["cell_bars"], 250, 150)
        put(img, props["hanging_keys"], 200, 0)
        put_hero(img, 80, 150)
        put(img, MOBS["turnkey"], 160, 150)
        put(img, WORLD_MOBS["ghoul"], 196, 150)
        put(img, WORLD_MOBS["wisp"], 130, 104)
        put(img, WORLD_MOBS["hulk"], 290, 150)
    p = flatten(stages["1-4_JailersDescent"], prison)
    hud(p, 0.6, 0.6)
    save(p, "Previews/act1_1-4.png", SCALE)

    def hall(img):
        put(img, WORLD_MOBS["jailer"], 232, 150)
        put_hero(img, 96, 150)
    p = flatten(stages["1-4_WardensHall"], hall)
    n = "THE JAILER"
    text(p, (W - text_w(n)) // 2, H - 22, n, hexc("#e3d6b8"), shadow=OUT)
    bar(p, 60, H - 14, 200, 4, 0.85, hexc("#c8213c"))
    hud(p, 0.7, 0.4)
    save(p, "Previews/act1_1-4_arena.png", SCALE)

    def eyes(img):
        put(img, props["candle_skulls"], 30, 150)
        put(img, props["eye_wall"], 200, 150)
        put(img, props["eye_chandelier"], 120, 0)
        put_hero(img, 80, 150)
        put(img, MOBS["eye_courtier"], 170, 150)
        put(img, MOBS["lidless_eye"], 150, 100)
        put(img, WORLD_MOBS["sentinel"], 270, 150)
    p = flatten(stages["1-5_HallOfEyes"], eyes)
    hud(p, 0.5, 0.9)
    save(p, "Previews/act1_1-5.png", SCALE)

    def pit_boss(img):
        put(img, MOBS["grave_gnawer"], 232, 150)
        put_hero(img, 96, 150)
    from world import boss_layers
    boss = shade_layers(boss_layers())
    p = flatten(boss, pit_boss)
    hud(p)
    save(p, "Previews/act1_1-1_boss.png", SCALE)

    def mother(img):
        put(img, MOBS["mother_of_murmurs"], 232, 150)
        put_hero(img, 96, 150)
    p = flatten(boss, mother)
    hud(p)
    save(p, "Previews/act1_1-2_boss.png", SCALE)

    from pixel import sheet
    items = [("Grave Gnawer", "BOSS 1-1", MOBS["grave_gnawer"]),
             ("Mother of Murmurs", "BOSS 1-2", MOBS["mother_of_murmurs"]),
             ("Echo Wyrm", "BOSS 1-3", MOBS["echo_wyrm"]),
             ("Echo Bat", "1-3 LIGHT - flying, blind", MOBS["echo_bat"]),
             ("Shrieker", "1-3 MEDIUM - stunning scream", MOBS["shrieker"]),
             ("Turnkey", "1-4 MEDIUM - cudgel, keys", MOBS["turnkey"]),
             ("Eye Courtier", "1-5 MEDIUM - eye tray", MOBS["eye_courtier"]),
             ("Lidless Eye", "1-5 LIGHT - flying stare", MOBS["lidless_eye"]),
             ("Knight (scale ref)", "our hero", pad(trim(hero("idle0"))))]
    save(sheet(items, 5, 5), "Previews/act1_mobs.png")
    print("act I art written")


if __name__ == "__main__":
    main()
