"""
Crafting resources, 14x14: one material per zone (dropped there), one relic per boss (rare boss drop,
needed for that boss's unique recipe) and scrap (metal shavings from salvaged gear). Order matches
Crafting.cs (zones 1-1 .. etheraion).

  Assets/Resources/Art/Craft/mat_<zone>.png, relic_<zone>.png, scrap.png, abyss_key.png
  Art/Previews/craft_icons.png

Run:  python Tools/ArtGen/craft_icons.py
"""
import os
from PIL import Image, ImageDraw
from pixel import hexc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = hexc("#272833")
ZONES = ["1-1", "1-2", "1-3", "1-4", "1-5", "2-1", "2-2", "3-1", "3-2", "etheraion"]


def canvas():
    im = Image.new("RGBA", (14, 14), (0, 0, 0, 0))
    return im, ImageDraw.Draw(im)


def material(i):
    im, d = canvas()
    if i == 0:    # abyss iron ore
        d.polygon([(2, 9), (4, 4), (9, 2), (12, 6), (11, 11), (5, 12)], fill=hexc("#4a4458"), outline=OUT)
        for p in ((5, 6), (8, 5), (9, 9), (6, 9)): d.point(p, fill=hexc("#b46bff"))
    elif i == 1:  # weeping silk
        d.ellipse([2, 3, 11, 11], fill=hexc("#cfe8f0"), outline=OUT)
        d.arc([4, 5, 9, 10], 0, 300, fill=hexc("#8ab4c8"))
        d.line([(10, 10), (13, 13)], fill=hexc("#cfe8f0"))
    elif i == 2:  # echo bone
        d.line([(3, 11), (10, 3)], fill=hexc("#e3d6b8"), width=3)
        for p in ((2, 10), (3, 12), (10, 2), (12, 4)): d.ellipse([p[0] - 1, p[1] - 1, p[0] + 1, p[1] + 1], fill=hexc("#e3d6b8"), outline=OUT)
    elif i == 3:  # jailer's chain
        for k in range(3):
            d.ellipse([1 + k * 4, 4 + (k % 2) * 2, 6 + k * 4, 9 + (k % 2) * 2], outline=hexc("#9a9cab"), width=2)
    elif i == 4:  # eye shard
        d.polygon([(7, 1), (11, 7), (7, 13), (3, 7)], fill=hexc("#e3d6b8"), outline=OUT)
        d.ellipse([5, 5, 9, 9], fill=hexc("#6e1d33")); d.point((7, 7), fill=hexc("#ff2b4e"))
    elif i == 5:  # ash wood
        d.rectangle([2, 4, 12, 9], fill=hexc("#3a2e2a"), outline=OUT)
        d.ellipse([10, 4, 13, 9], fill=hexc("#6a5048"), outline=OUT)
        for x in (4, 7): d.point((x, 6), fill=hexc("#ff8a3a"))
    elif i == 6:  # banner cloth
        d.polygon([(3, 2), (11, 2), (11, 12), (7, 10), (3, 12)], fill=hexc("#6a809c"), outline=OUT)
        d.ellipse([5, 4, 9, 8], fill=hexc("#d8d1c2")); d.point((7, 6), fill=hexc("#4472bc"))
    elif i == 7:  # gilded steel ingot
        d.polygon([(1, 10), (4, 5), (13, 5), (11, 10)], fill=hexc("#c9a640"), outline=OUT)
        d.line([(4, 6), (12, 6)], fill=hexc("#fff3b0"))
    elif i == 8:  # stained glass
        d.rectangle([3, 2, 11, 12], fill=hexc("#4472bc"), outline=OUT)
        d.rectangle([4, 3, 7, 7], fill=hexc("#de5050")); d.rectangle([8, 8, 10, 11], fill=hexc("#eed878"))
    else:         # royal velvet
        d.polygon([(2, 4), (12, 3), (11, 11), (3, 12)], fill=hexc("#7a1830"), outline=OUT)
        d.line([(3, 5), (11, 4)], fill=hexc("#eed878"))
    return im


RELIC_COL = ["#b46bff", "#9fe0e8", "#82d7f0", "#c47a44", "#ff2b4e", "#ff8a3a", "#9fe0e8", "#eed878", "#f0dcff", "#ff2b4e"]


def relic(i):
    im, d = canvas()
    c = hexc(RELIC_COL[i])
    # A glowing core in a dark setting: every boss leaves one behind.
    d.ellipse([0, 0, 13, 13], fill=(c[0], c[1], c[2], 60))
    d.polygon([(7, 1), (12, 5), (11, 11), (7, 13), (3, 11), (2, 5)], fill=hexc("#231b36"), outline=OUT)
    d.ellipse([4, 4, 9, 9], fill=c)
    d.point((5, 5), fill=hexc("#ffffff"))
    if i == len(RELIC_COL) - 1:
        for x in (4, 7, 10): d.point((x, 1), fill=hexc("#eed878"))
    return im


def scrap():
    im, d = canvas()
    for x, y in ((2, 9), (5, 6), (8, 9), (10, 5), (4, 11), (9, 11), (6, 3)):
        d.polygon([(x, y), (x + 2, y - 1), (x + 3, y + 1), (x + 1, y + 2)], fill=hexc("#9a9cab"), outline=OUT)
    return im


def tome(t):
    """Skill tomes: Minor (worn leather), Greater (crimson, gold corners), Ancient (black, glowing rune)."""
    im, d = canvas()
    cover, edge = [(hexc("#7a4a2c"), hexc("#4e2c1c")), (hexc("#a8324a"), hexc("#eed878")), (hexc("#231b36"), hexc("#b46bff"))][t]
    d.rectangle([2, 2, 11, 12], fill=cover, outline=OUT)
    d.line([(3, 12), (11, 12)], fill=hexc("#e3d6b8"))
    d.line([(4, 3), (4, 11)], fill=edge)
    d.rectangle([6, 5, 9, 8], fill=edge)
    if t == 2:
        d.point((7, 6), fill=hexc("#ffffff"))
    return im


def key():
    """Abyss key (dropped by monsters, 10 open one run on the third difficulty): dark iron, violet glowing bit."""
    im, d = canvas()
    glow = hexc("#b46bff")
    d.ellipse([1, 1, 7, 7], fill=hexc("#4a4458"), outline=OUT)      # the bow
    d.ellipse([3, 3, 5, 5], fill=hexc("#231b36"))
    d.point((4, 4), fill=glow)
    d.line([(6, 6), (12, 12)], fill=OUT, width=3)                     # the shank
    d.line([(6, 6), (12, 12)], fill=hexc("#9a9cab"))
    d.line([(9, 11), (10, 12)], fill=glow); d.line([(11, 9), (12, 10)], fill=glow)   # the bit
    return im


def main():
    out = os.path.join(ROOT, "Assets", "Resources", "Art", "Craft")
    os.makedirs(out, exist_ok=True)
    sheet = Image.new("RGBA", (11 * 16, 2 * 16), hexc("#1a1424"))
    for i, z in enumerate(ZONES):
        m, r = material(i), relic(i)
        m.save(os.path.join(out, f"mat_{z}.png"))
        r.save(os.path.join(out, f"relic_{z}.png"))
        sheet.alpha_composite(m, (i * 16 + 1, 1))
        sheet.alpha_composite(r, (i * 16 + 1, 17))
    for t in range(3):
        tome(t).save(os.path.join(out, f"tome_{t + 1}.png"))
    s = scrap()
    s.save(os.path.join(out, "scrap.png"))
    key().save(os.path.join(out, "abyss_key.png"))
    sheet.alpha_composite(s, (10 * 16 + 1, 1))
    p = os.path.join(ROOT, "Art", "Previews", "craft_icons.png")
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(p)
    print("craft icons ->", p)


if __name__ == "__main__":
    main()
