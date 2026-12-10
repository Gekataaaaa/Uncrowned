"""
Aurelian's Crown: the final boss's cursed crown (ItemCatalog.Crown), 16x16 like the other item icons.
Tarnished royal gold, a crimson Eye open in the centre point, gold roots torn out of the skull hanging below.

  Assets/Resources/Art/Items/crown_aurelian.png
  Art/Previews/crown_aurelian.png     x8 on the inventory's dark cell

Run:  python Tools/ArtGen/crown_icon.py
"""
import os
from PIL import Image, ImageDraw
from pixel import Canvas, hexc
import lighting

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = hexc("#272833")
GOLD = hexc("#eed878")
GOLD_SH = hexc("#b38f2e")
TARNISH = hexc("#7a6224")
EYE = hexc("#ff2b4e")
EYE_SH = hexc("#8e1230")
PUPIL = hexc("#1a0c14")
AZURE = hexc("#4472bc")
WHITE = hexc("#f0e6d0")
BLOOD = hexc("#8e1230")


def draw(c):
    # roots first, so the band sits over their tops
    for pts, tip in (([(3, 11), (3, 13), (2, 14)], (2, 15)),
                     ([(6, 11), (6, 14)], (6, 15)),
                     ([(9, 11), (10, 13), (10, 14)], (10, 15)),
                     ([(12, 11), (12, 12), (13, 13)], (13, 14))):
        c.line(pts, GOLD_SH)
        c.px(*tip, BLOOD)
    # points, apart from each other: small ones at the ends, two middle ones, the tall centre one with the Eye
    c.poly([(1, 7), (2, 7), (1, 4)], GOLD)
    c.poly([(13, 7), (14, 7), (14, 4)], GOLD)
    c.poly([(3, 7), (5, 7), (4, 2)], GOLD)
    c.poly([(10, 7), (12, 7), (11, 2)], GOLD)
    c.rect(6, 2, 9, 7, GOLD)
    c.rect(7, 0, 8, 1, GOLD)
    # band
    c.rect(1, 8, 14, 11, GOLD)
    c.rect(1, 11, 14, 11, GOLD_SH)
    c.px(3, 9, AZURE); c.px(12, 9, AZURE)
    # the Eye, wide open: pale white, crimson iris, slit pupil
    c.rect(6, 3, 9, 3, EYE_SH)                    # lids
    c.rect(6, 6, 9, 6, EYE_SH)
    c.rect(5, 4, 10, 5, WHITE)
    c.rect(7, 4, 8, 5, EYE)
    c.px(8, 4, PUPIL); c.px(8, 5, PUPIL)
    # crack across the band and the curse's tarnish
    c.line([(9, 8), (10, 9), (10, 10)], OUT)
    for x, y in ((4, 10), (5, 10), (11, 10), (13, 7), (2, 7)):
        c.px(x, y, TARNISH)


def main():
    c = Canvas(16, 16)
    draw(c)
    c.img = lighting.shaded(c.img)
    c.d = ImageDraw.Draw(c.img)
    c.outline(OUT)
    out = os.path.join(ROOT, "Assets", "Resources", "Art", "Items", "crown_aurelian.png")
    c.img.save(out)
    prev = Image.new("RGBA", (20, 20), hexc("#0e0b14"))
    prev.alpha_composite(c.img, (2, 2))
    p = os.path.join(ROOT, "Art", "Previews", "crown_aurelian.png")
    prev.resize((160, 160), Image.NEAREST).save(p)
    print("crown icon ->", out, "|", p)


if __name__ == "__main__":
    main()
