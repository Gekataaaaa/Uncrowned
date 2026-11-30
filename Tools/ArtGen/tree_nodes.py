"""
Nodes of the passive star web (SkillTreeUi) and the rank diamond of the skills window (SkillsUi), in the UI
skin's palette. Rings are light grey so the game tints them (gold when learned, dim violet when not).
Only these files are written; the rest of the skin (ui_skin.py) is left alone.

  Assets/Resources/Art/UI/
    tree_minor      16 px small node: dark core, light ring
    tree_notable    26 px notable node: bevelled ring around a dark well (an icon goes inside)
    tree_hex        34 px keystone: hexagon frame around a dark well
    tree_hex_fill   34 px the same hexagon, solid white (glow / mask)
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


def minor():
    s = 16
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c = s / 2 - 0.5
    disc(d, 7.5, INK, c)
    disc(d, 6.5, MID, c)
    d.arc([1, 1, 14, 14], 190, 320, fill=LIGHT)
    disc(d, 4.5, OUTL, c)
    disc(d, 3.5, WELL, c)
    return im


def notable():
    s = 26
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c = s / 2 - 0.5
    disc(d, 12.5, INK, c)
    disc(d, 11.5, DARK, c)
    disc(d, 10.5, MID, c)
    d.arc([2, 2, 23, 23], 190, 320, fill=LIGHT)
    d.arc([2, 2, 23, 23], 20, 150, fill=DARK)
    disc(d, 8.5, OUTL, c)
    disc(d, 7.5, WELL, c)
    d.arc([5, 5, 20, 20], 200, 330, fill=INK)
    d.arc([5, 5, 20, 20], 30, 150, fill=WELL_HI)
    return im


def hexagon(r, c):
    return [(c + r * math.cos(math.radians(a)), c + r * math.sin(math.radians(a))) for a in range(-90, 270, 60)]


def hex_frame():
    s = 34
    im = img(s, s)
    d = ImageDraw.Draw(im)
    c = s / 2 - 0.5
    d.polygon(hexagon(16.5, c), fill=INK)
    d.polygon(hexagon(15.5, c), fill=DARK)
    d.polygon(hexagon(14.5, c), fill=MID)
    pts = hexagon(14.5, c)
    d.line([pts[4], pts[5], pts[0], pts[1]], fill=LIGHT)      # light on the upper left
    d.polygon(hexagon(11.5, c), fill=OUTL)
    d.polygon(hexagon(10.5, c), fill=WELL)
    return im


def hex_fill():
    s = 34
    im = img(s, s)
    ImageDraw.Draw(im).polygon(hexagon(16.5, s / 2 - 0.5), fill=(255, 255, 255, 255))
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
    parts = {"tree_minor": minor(), "tree_notable": notable(), "tree_hex": hex_frame(), "tree_hex_fill": hex_fill(), "tree_diamond": diamond()}
    for n, im in parts.items():
        im.save(os.path.join(OUT_DIR, n + ".png"))
    sheet = Image.new("RGBA", (len(parts) * 40 + 4, 40), hexc("#3a3a44"))
    for i, im in enumerate(parts.values()):
        sheet.alpha_composite(im, (2 + i * 40, 2))
    p = os.path.join(ROOT, "Art", "Previews", "tree_nodes.png")
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(p)
    print("tree nodes:", len(parts), "->", p)


if __name__ == "__main__":
    main()
