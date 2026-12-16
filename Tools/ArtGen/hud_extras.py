"""
Small pieces of the fight HUD and the map card, in the slate-and-teal Hollows palette (menu_skin.py):

  Assets/Resources/Art/UI/Hollows/
    xp_ring_back, xp_ring   the ring of experience ticks round the portrait: dark, and lit (filled radially by Hud)
    news                    the yellow diamond on a menu button that has something new behind it
    better                  the green arrow of a find that beats what is worn (HudLoot)
    map_pip                 the mark under a map stop, one per difficulty (tinted by WorldMapBootstrap)

Run:  python Tools/ArtGen/hud_extras.py
"""
import math
import os

from PIL import Image, ImageDraw

OUT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "Assets", "Resources", "Art", "UI", "Hollows"))
INK, DIM, LIT, SHADE = (7, 13, 16, 255), (34, 58, 66, 255), (168, 244, 240, 255), (79, 196, 200, 255)
TICKS = 24


def ring(lit):
    n, c = 62, 30.5
    im = Image.new("RGBA", (n, n))
    for y in range(n):
        for x in range(n):
            r = math.hypot(x - c, y - c)
            a = (math.degrees(math.atan2(x - c, c - y)) + 360) % 360 * TICKS / 360 % 1
            on = 26.4 <= r < 28.6 and .14 < a < .86
            if lit:
                if on:
                    im.putpixel((x, y), LIT if r >= 27.4 else SHADE)
            elif 25.4 <= r < 29.8:
                im.putpixel((x, y), DIM if on else INK)
    return im


def news():
    im = Image.new("RGBA", (9, 9))
    d = ImageDraw.Draw(im)
    d.polygon([(4, 0), (8, 4), (4, 8), (0, 4)], fill=(255, 219, 77, 255), outline=(60, 38, 8, 255))
    d.line([(3, 3), (4, 2)], fill=(255, 246, 190, 255))
    return im


def better():
    im = Image.new("RGBA", (9, 9))
    d = ImageDraw.Draw(im)
    d.polygon([(4, 0), (8, 4), (0, 4)], fill=(122, 232, 140, 255))
    d.rectangle([3, 4, 5, 8], fill=(122, 232, 140, 255))
    d.line([(3, 8), (5, 8)], fill=(64, 160, 88, 255))
    return im


def pip():
    im = Image.new("RGBA", (5, 5))
    d = ImageDraw.Draw(im)
    d.polygon([(2, 0), (4, 2), (2, 4), (0, 2)], fill=(24, 24, 24, 255))
    for p in ((2, 1), (1, 2), (2, 2), (3, 2), (2, 3)):
        im.putpixel(p, (255, 255, 255, 255))
    return im


if __name__ == "__main__":
    for name, im in (("xp_ring_back", ring(False)), ("xp_ring", ring(True)), ("news", news()), ("better", better()), ("map_pip", pip())):
        im.save(os.path.join(OUT, name + ".png"))
        print(name, im.size)
