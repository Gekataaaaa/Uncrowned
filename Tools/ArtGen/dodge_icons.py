"""
What the death screen's play (UI/DodgeScene.cs) throws at the hero, red so it reads at once: fx(name), written by glyphs.py
into UI/Hollows as fx_<name>.

  wave (runs along the floor), bolt (flies at him, to the left), fall (comes down), slash (a swing to the left),
  dome (a guard that returns blows), shadow (grows under what falls)

And the still scenes of the UI concepts (ui_concepts.py): the hero is the helmet of the map marker, his way out is a teal
arrow. 48 x 28 art pixels each.

  jump, roll, away, behind, hold (do not strike), minions (cut them down first), potion (fire and poison)

draw(name) gives one. Run on its own it writes the sheet Art/Concepts/UI/dodge_icons.png (x4).

Run:  python Tools/ArtGen/dodge_icons.py
"""
import math
import os

from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
W, H, FLOOR = 48, 28, 24
RED, DARK, HOT = (222, 62, 58, 255), (122, 28, 40, 255), (255, 168, 140, 255)
TEAL, LIT, STONE, STONE_D = (79, 196, 200, 255), (168, 244, 240, 255), (70, 92, 102, 255), (40, 58, 66, 255)
FOE, FOE_D = (112, 84, 140, 255), (66, 48, 88, 255)


def art(path):
    im = Image.open(os.path.join(ART, path + ".png")).convert("RGBA")
    return im.crop(im.getbbox())


def hero(im, cx, feet, ghost=False):
    h = art("WorldMap/Icons/hero_marker")
    if ghost:
        h.putalpha(h.getchannel("A").point(lambda a: a * 90 // 255))
    im.alpha_composite(h, (int(cx - h.width // 2), int(feet - h.height + 1)))


def head(d, x, y, dx, dy):
    """An arrow head at (x, y) pointing along (dx, dy), one of the four ways."""
    for k in range(4):
        if dx:
            d.line([(x - dx * k, y - k), (x - dx * k, y + k)], fill=LIT if k == 0 else TEAL)
        else:
            d.line([(x - k, y - dy * k), (x + k, y - dy * k)], fill=LIT if k == 0 else TEAL)


def arc(d, x0, y0, x1, top):
    """A dotted hop from (x0, y0) over `top` down to (x1, y0)."""
    for i in range(0, 19):
        u = i / 18
        if i % 3 == 2 or u > .86:
            continue
        x, y = x0 + (x1 - x0) * u, y0 - (y0 - top) * 4 * u * (1 - u)
        d.rectangle([round(x), round(y), round(x) + 1, round(y) + 1], fill=TEAL)
    head(d, x1, y0, 0, 1)


def floor(d, x0=2, x1=45):
    d.line([(x0, FLOOR), (x1, FLOOR)], fill=STONE)
    d.line([(x0 + 1, FLOOR + 1), (x1 - 1, FLOOR + 1)], fill=STONE_D)


def foe(im, x, flip=False):
    """A hunched brute facing left, its feet on the floor."""
    f = Image.new("RGBA", (17, 18))
    d = ImageDraw.Draw(f)
    d.polygon([(5, 17), (4, 9), (7, 4), (12, 2), (16, 7), (16, 17)], fill=FOE)
    d.rectangle([1, 5, 8, 11], fill=FOE)
    d.polygon([(11, 4), (16, 7), (16, 17), (12, 17)], fill=FOE_D)
    d.rectangle([8, 14, 10, 17], fill=(0, 0, 0, 0))
    d.rectangle([2, 7, 3, 8], fill=HOT)
    im.alpha_composite(f.transpose(Image.FLIP_LEFT_RIGHT) if flip else f, (x, FLOOR - 18))


def draw(name):
    im = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(im)
    if name == "jump":
        floor(d)
        for x in (20, 26):   # waves running at him
            d.polygon([(x - 3, FLOOR - 1), (x, FLOOR - 7), (x + 3, FLOOR - 5), (x + 1, FLOOR - 1)], fill=RED)
            d.line([(x - 2, FLOOR - 3), (x, FLOOR - 7)], fill=HOT)
        hero(im, 7, FLOOR - 1, ghost=True)
        arc(d, 9, 20, 41, 2)
        hero(im, 25, 14)
    elif name == "roll":
        floor(d)
        d.rectangle([2, 11, 14, 13], fill=DARK)   # a bolt at chest height, flying right
        d.rectangle([8, 10, 18, 14], fill=RED)
        d.rectangle([13, 11, 19, 12], fill=HOT)
        for a in range(40, 330, 6):   # he is a ball going through it
            x, y = 31 + 8 * math.cos(math.radians(a)), 14 - 8 * math.sin(math.radians(a))
            d.rectangle([round(x), round(y), round(x) + 1, round(y) + 1], fill=TEAL)
        head(d, 39, 20, 0, -1)
        hero(im, 32, 20)
        for k, x in enumerate((44, 46)):
            d.line([(x, 10 + k * 2), (x, 18 - k * 2)], fill=STONE)
    elif name == "away":
        floor(d)
        d.ellipse([3, FLOOR - 2, 23, FLOOR + 2], fill=DARK, outline=RED)
        for y in (2, 8):   # something coming down on the spot
            d.polygon([(10, y), (16, y), (13, y + 5)], fill=RED)
        d.line([(11, 2), (15, 2)], fill=HOT)
        d.rectangle([24, 15, 27, 16], fill=TEAL)
        head(d, 31, 15, 1, 0)
        hero(im, 39, FLOOR - 1)
    elif name == "behind":
        floor(d)
        foe(im, 17)
        for k in range(3):   # the swing in front of him
            d.arc([4 + k, 6, 18 + k, FLOOR - 2], 110, 250, fill=(DARK, RED, HOT)[k])
        arc(d, 13, 9, 41, 1)
        hero(im, 41, FLOOR - 1)
    elif name == "hold":
        floor(d, 12, 45)
        d.arc([14, 3, 44, 45], 180, 360, fill=LIT)
        d.arc([15, 4, 43, 44], 180, 360, fill=TEAL)
        foe(im, 21)
        s = art("Items/weapon_3_0")
        s.thumbnail((15, 15), Image.NEAREST)
        im.alpha_composite(s, (0, 6))
        for k in range(13):
            d.rectangle([1 + k, 7 + k, 2 + k, 8 + k], fill=RED)
    elif name == "minions":
        floor(d)
        foe(im, 29)
        sk = art("UI/i_skull")
        sk.thumbnail((11, 11), Image.NEAREST)
        for x in (2, 15):
            im.alpha_composite(sk, (x, FLOOR - 1 - sk.height))
            d.rectangle([x + 4, 4, x + 5, 7], fill=RED)
            for k in range(3):
                d.line([(x + 2 + k, 8 + k), (x + 7 - k, 8 + k)], fill=RED)
    elif name == "potion":
        fl = art("UI/s_burn")
        fl.thumbnail((18, 20), Image.NEAREST)
        im.alpha_composite(fl, (3, 4))
        d.rectangle([22, 13, 24, 14], fill=TEAL)
        head(d, 28, 13, 1, 0)
        p = art("UI/p_heal")
        p.thumbnail((16, 22), Image.NEAREST)
        im.alpha_composite(p, (31, 3))
    return im


FX = ("wave", "bolt", "fall", "slash", "dome", "shadow")


def fx(name):
    if name == "wave":
        im = Image.new("RGBA", (16, 11))
        d = ImageDraw.Draw(im)
        d.polygon([(0, 10), (3, 4), (7, 0), (9, 1), (7, 4), (10, 5), (15, 10)], fill=DARK)
        d.polygon([(2, 10), (4, 5), (7, 1), (6, 5), (9, 7), (12, 10)], fill=RED)
        d.line([(3, 8), (4, 5), (6, 2)], fill=HOT)
    elif name == "bolt":
        im = Image.new("RGBA", (24, 7))
        d = ImageDraw.Draw(im)
        d.polygon([(6, 1), (23, 3), (6, 5)], fill=DARK)
        d.ellipse([1, 0, 10, 6], fill=RED)
        d.line([(10, 3), (17, 3)], fill=RED)
        d.rectangle([2, 2, 6, 4], fill=HOT)
        d.point([(3, 3), (4, 3)], fill=(255, 236, 224, 255))
    elif name == "fall":
        im = Image.new("RGBA", (13, 20))
        d = ImageDraw.Draw(im)
        for x, y in ((3, 2), (6, 0), (9, 3)):
            d.line([(x, y), (x, y + 6)], fill=DARK)
        d.polygon([(6, 6), (11, 11), (10, 16), (6, 19), (2, 16), (1, 11)], fill=DARK)
        d.polygon([(6, 8), (9, 11), (9, 15), (6, 18), (3, 15), (3, 11)], fill=RED)
        d.line([(4, 11), (4, 14)], fill=HOT)
        d.point([(5, 10)], fill=HOT)
    elif name == "slash":
        im = Image.new("RGBA", (16, 28))
        for y in range(28):   # a crescent, thick in the middle, open to the right
            a = (y - 13.5) / 14
            x0 = round(15 - 14 * math.sqrt(max(0, 1 - a * a)))
            n = round(5 * (1 - a * a))
            for i in range(n + 1):
                if x0 + i < 16:
                    im.putpixel((x0 + i, y), HOT if i == 0 and abs(a) < .75 else RED if i <= n * .6 else DARK)
    elif name == "dome":
        im = Image.new("RGBA", (52, 46))
        d = ImageDraw.Draw(im)
        d.ellipse([0, 0, 51, 51], fill=(222, 62, 58, 44), outline=RED)
        d.arc([2, 2, 49, 49], 195, 260, fill=HOT)
    else:
        im = Image.new("RGBA", (26, 6))
        d = ImageDraw.Draw(im)
        d.ellipse([0, 0, 25, 5], fill=(60, 10, 22, 200))
        d.ellipse([4, 1, 21, 4], fill=(150, 30, 42, 220))
    return im


NAMES = ("jump", "roll", "away", "behind", "hold", "minions", "potion")

if __name__ == "__main__":
    sheet = Image.new("RGBA", (816, 264), (24, 36, 40, 255))
    for i, n in enumerate(NAMES):
        sheet.alpha_composite(draw(n).resize((W * 4, H * 4), Image.NEAREST), (12 + i % 4 * 200, 12 + i // 4 * 130))
    sheet.save(os.path.join(ROOT, "Art", "Concepts", "UI", "dodge_icons.png"))
