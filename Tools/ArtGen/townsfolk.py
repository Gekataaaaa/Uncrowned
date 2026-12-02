"""
Townsfolk: one look per person, so no two in a town share a sprite (the merchant, smith and elder stay in world.py).
Same tiny style as world.py's npc_*: parts are shaded and outlined by `sprite`, faces look left, feet on the bottom row.

Writes:
  Assets/Resources/Art/Town/Objects/npc_<name>.png
  Art/Previews/townsfolk.png      (everyone side by side, with the old three)
Run:  python Tools/ArtGen/townsfolk.py
"""
from PIL import Image, ImageDraw
from pixel import hexc
import world as w
from world import sprite, pad, ramp, SKIN, CLOAK, ROBE, WOOD, IRON, CLOTH, RUST, GOLD, BONE, TEAL, GLOW, CRIM, OUT

INK = ramp("#4a4458", "#2e2a3a", "#1c1a26")       # black hoods and habits
LEATHER = ramp("#8a6a4a", "#5e4430", "#3e2c1e")
DEEP = ramp("#6a5aa8", "#4a3c82", "#2e2558")      # enchanter's robe
STEEL = ramp("#d6dae6", "#9ca2b4", "#646a7e")
LINEN = ramp("#f4f0e6", "#d8d2c4", "#a49e92")
MOSS = ramp("#9ab070", "#6a8048", "#44562e")


def npc_artisan():
    """Gem-cutter: short and round, leather apron, a glowing loupe over one eye, a teal gem in hand."""
    c = sprite(18, 22, [lambda t: (t.rect(5, 16, 7, 21, CLOTH), t.rect(10, 16, 12, 21, CLOTH)),
                        lambda t: t.ell(3, 7, 15, 19, MOSS),
                        lambda t: t.poly([(5, 10), (13, 10), (14, 19), (4, 19)], LEATHER),
                        lambda t: t.ell(4, 0, 13, 9, SKIN),
                        lambda t: t.ell(3, -1, 14, 4, LEATHER),
                        lambda t: t.ell(0, 10, 4, 14, TEAL)])
    d = ImageDraw.Draw(c)
    d.rectangle([4, 3, 7, 6], fill=hexc("#2a2430"))          # loupe rim
    d.rectangle([5, 4, 6, 5], fill=hexc("#9ff0e8"))          # its lens
    d.point((9, 4), fill=OUT)
    d.point((1, 11), fill=hexc("#e0fffa"))
    return pad(c)


def npc_enchanter():
    """Tall, in a deep violet robe and a crooked pointed hat, a staff with a violet orb."""
    c = sprite(18, 30, [lambda t: t.rect(1, 6, 2, 29, WOOD),
                        lambda t: t.poly([(6, 12), (13, 12), (16, 29), (3, 29)], DEEP),
                        lambda t: t.ell(5, 8, 12, 15, SKIN),
                        lambda t: t.poly([(3, 9), (15, 9), (12, 5), (10, -1), (7, 5)], DEEP),
                        lambda t: t.ell(-1, 2, 4, 7, GLOW)])
    d = ImageDraw.Draw(c)
    d.rectangle([4, 8, 14, 9], fill=hexc("#eed878"))         # gold hat band
    d.polygon([(6, 13), (10, 13), (8, 19)], fill=hexc("#e3d6b8"))   # beard
    d.point((7, 11), fill=OUT)
    d.point((1, 3), fill=hexc("#f0dcff"))
    return pad(c)


def npc_armorer():
    """In his own plate: a barrel chest of steel, a helm with a red plume, a round shield on the arm."""
    c = sprite(20, 25, [lambda t: (t.rect(6, 18, 8, 24, IRON), t.rect(11, 18, 13, 24, IRON)),
                        lambda t: t.ell(4, 8, 16, 20, STEEL),
                        lambda t: t.ell(6, 2, 14, 10, STEEL),
                        lambda t: t.poly([(12, 2), (17, 0), (16, 4)], CRIM),
                        lambda t: t.ell(0, 10, 7, 19, RUST)])
    d = ImageDraw.Draw(c)
    d.rectangle([6, 5, 11, 6], fill=hexc("#1c1a26"))         # visor slit
    d.point((3, 14), fill=hexc("#eed878"))                   # shield boss
    d.line([(10, 11), (10, 19)], fill=hexc("#646a7e"))
    return pad(c)


def npc_hangman():
    """Oskar: big and broad, a black executioner's hood with eye holes, a noose coiled over the shoulder."""
    c = sprite(20, 27, [lambda t: (t.rect(6, 20, 8, 26, CLOTH), t.rect(12, 20, 14, 26, CLOTH)),
                        lambda t: t.ell(3, 8, 17, 22, INK),
                        lambda t: t.poly([(5, 10), (8, 4), (12, 4), (15, 10), (14, 12), (6, 12)], INK),
                        lambda t: t.ell(6, 0, 14, 9, INK),
                        lambda t: t.ell(11, 9, 17, 16, LEATHER)])
    d = ImageDraw.Draw(c)
    d.point([(7, 4), (9, 4)], fill=hexc("#ffdcc2"))           # eyes through the hood
    for y in range(10, 16, 2):                               # the coiled rope
        d.line([(12, y), (16, y + 1)], fill=hexc("#c8a870"))
    d.line([(15, 16), (15, 19)], fill=hexc("#c8a870"))      # and its noose end
    d.rectangle([4, 18, 16, 19], fill=hexc("#3e2c1e"))       # belt
    return pad(c)


def npc_captain():
    """Brann: a soldier of the watch, red tabard over mail, open helm, a spear held upright, a cape."""
    c = sprite(19, 30, [lambda t: t.rect(1, 0, 2, 29, WOOD),
                        lambda t: t.poly([(9, 10), (16, 10), (17, 28), (10, 28)], CRIM),
                        lambda t: (t.rect(6, 23, 8, 29, IRON), t.rect(11, 23, 13, 29, IRON)),
                        lambda t: t.rect(5, 11, 14, 24, IRON),
                        lambda t: t.rect(6, 12, 13, 23, CRIM),
                        lambda t: t.ell(5, 4, 13, 12, SKIN),
                        lambda t: t.ell(5, 3, 13, 8, STEEL)])
    d = ImageDraw.Draw(c)
    d.rectangle([1, 0, 2, 3], fill=(0, 0, 0, 0))
    d.polygon([(0, 4), (3, 4), (2, 0), (1, 0)], fill=hexc("#d6dae6"))   # spearhead
    d.line([(1, 1), (1, 3)], fill=hexc("#9ca2b4"))
    d.line([(9, 13), (9, 22)], fill=hexc("#eed878"))         # gold stripe
    d.rectangle([6, 10, 12, 10], fill=hexc("#6a4428"))       # beard line
    d.point((7, 8), fill=OUT)
    return pad(c)


def npc_sister():
    """Ilse: a nun in a black habit and white wimple, a lit candle held before her."""
    c = sprite(16, 24, [lambda t: t.poly([(4, 7), (12, 7), (15, 23), (1, 23)], INK),
                        lambda t: t.ell(3, 0, 12, 10, INK),
                        lambda t: t.ell(4, 2, 10, 9, LINEN),
                        lambda t: t.ell(5, 3, 9, 8, SKIN),
                        lambda t: t.rect(1, 9, 3, 13, BONE)])
    d = ImageDraw.Draw(c)
    d.point((5, 5), fill=OUT)
    d.rectangle([2, 7, 2, 8], fill=hexc("#ffc46b"))          # flame
    d.point((2, 6), fill=hexc("#fff3b0"))
    d.line([(8, 12), (8, 18)], fill=hexc("#eed878"))         # a gold cord with its pendant
    d.point((8, 19), fill=hexc("#fff3b0"))
    return pad(c)


FOLK = {"npc_artisan": npc_artisan, "npc_enchanter": npc_enchanter, "npc_armorer": npc_armorer,
        "npc_hangman": npc_hangman, "npc_captain": npc_captain, "npc_sister": npc_sister}


def main():
    imgs = []
    for name, fn in FOLK.items():
        img = fn()
        w.export_sprite(img, f"Town/Objects/{name}.png")
        imgs.append(img)
    imgs = [w.npc_merchant(), w.npc_smith(), w.npc_elder()] + imgs
    hh = max(i.height for i in imgs) + 4
    prev = Image.new("RGBA", (sum(i.width + 6 for i in imgs) + 6, hh), hexc("#2a2638"))
    x = 6
    for i in imgs:
        prev.alpha_composite(i, (x, hh - 2 - i.height))
        x += i.width + 6
    w.save(prev, "Previews/townsfolk.png", 6)
    print("townsfolk done")


if __name__ == "__main__":
    main()
