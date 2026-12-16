"""
Nodes of the passive star web (SkillTreeUi) and the rank diamond of the skills window (SkillsUi), in the UI
skin's palette. Rings are light grey so the game tints them (gold when learned, dim violet when not).
Only these files are written; the rest of the skin (ui_skin.py) is left alone.

  Assets/Resources/Art/UI/
    tree_minor      18 px small node, a plus to a stat: a hairline ring just round its 14 px sign
    tree_notable    34 px notable node, a passive skill: a thick bevelled ring, room for two signs
    tree_hex        50 px keystone: hexagon frame around a dark well for a 20 px sign
    tree_diamond     9 px rank diamond (tinted: cyan learned, grey not)
  Art/Previews/tree_nodes.png

Run:  python Tools/ArtGen/tree_nodes.py
"""
import math
import os
from PIL import Image, ImageDraw
from pixel import hexc
from ui_skin import OUT_DIR, ROOT, INK, OUTL, img

LIGHT, MID, DARK = hexc("#e6e4ee"), hexc("#a6a2b4"), hexc("#5c586a")
WELL, WELL_HI = hexc("#17121f"), hexc("#241c30")


def disc(d, r, fill, c):
    d.ellipse([c - r, c - r, c + r, c + r], fill=fill)


def node(s, rim):
    """A round node of s px: ink edge, bevelled ring `rim` px wide, a dark well for the sign."""
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c, r = s / 2 - 0.5, s / 2 - 0.5
    disc(d, r, INK, c)
    disc(d, r - 1, DARK if rim > 1 else MID, c)
    if rim > 1:
        disc(d, r - 2, MID, c)
    box = [c - r + 1, c - r + 1, c + r - 1, c + r - 1]
    d.arc(box, 190, 320, fill=LIGHT)
    disc(d, r - 1 - rim, OUTL, c)
    disc(d, r - 2 - rim, WELL, c)
    return im


def minor():
    s = 18
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c = s / 2 - 0.5
    disc(d, 8.5, INK, c)
    disc(d, 7.5, MID, c)
    disc(d, 6.5, WELL, c)
    return im


def notable():
    return node(34, 3)


def hexagon(r, c):
    return [(c + r * math.cos(math.radians(a)), c + r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]


def hex_frame():
    s = 50
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c = s / 2 - 0.5
    d.polygon(hexagon(24.5, c), fill=INK)
    d.polygon(hexagon(23.5, c), fill=DARK)
    d.polygon(hexagon(22.5, c), fill=MID)
    pts = hexagon(22.5, c)
    d.line([pts[4], pts[5], pts[0], pts[1]], fill=LIGHT)      # light on the upper left
    d.polygon(hexagon(18.5, c), fill=OUTL)
    d.polygon(hexagon(17.5, c), fill=WELL)
    return im


def diamond():
    s = 9
    im = img(s, s)
    d = ImageDraw.Draw(im)
    d.polygon([(4, 0), (8, 4), (4, 8), (0, 4)], fill=INK)
    d.polygon([(4, 1), (7, 4), (4, 7), (1, 4)], fill=MID)
    d.polygon([(4, 1), (5.5, 2.5), (4, 4), (2.5, 2.5)], fill=LIGHT)
    return im


def main():
    parts = {"tree_minor": minor(), "tree_notable": notable(), "tree_hex": hex_frame(), "tree_diamond": diamond()}
    for n, im in parts.items():
        im.save(os.path.join(OUT_DIR, n + ".png"))
    sheet = Image.new("RGBA", (len(parts) * 54 + 4, 54), hexc("#3a3a44"))
    for i, im in enumerate(parts.values()):
        sheet.alpha_composite(im, (2 + i * 54, 2))
    p = os.path.join(ROOT, "Art", "Previews", "tree_nodes.png")
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(p)
    print("tree nodes:", len(parts), "->", p)


if __name__ == "__main__":
    main()
