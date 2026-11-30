"""
Socket gems: 9 kinds x 5 tiers, 12x12. The kind sets the colour, the tier the cut (rough chip ->
small round -> square -> marquise -> radiant star) and how much it sparkles. Order matches GemKind in Gems.cs.

  Assets/Resources/Art/Gems/<kind>_<tier>.png    tier 1..5
  Art/Previews/gem_icons.png

Run:  python Tools/ArtGen/gem_icons.py
"""
import os
from PIL import Image, ImageDraw
from pixel import hexc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = hexc("#272833")

KINDS = [  # (file name, dark, mid, light)
    ("ruby", "#5a0a18", "#d0283c", "#ff9aa6"),
    ("bloodstone", "#2a0608", "#7a1420", "#e0505a"),
    ("sunstone", "#6a3008", "#ff9a2a", "#fff0a0"),
    ("onyx", "#121018", "#3a3448", "#9a94b0"),
    ("jade", "#0c3a24", "#2fae6a", "#b4ffd4"),
    ("sapphire", "#0c1a5a", "#2f5ae0", "#a8c4ff"),
    ("emerald", "#063a2a", "#14c08a", "#a8ffe4"),
    ("amethyst", "#2a0c4a", "#9a46e0", "#f0dcff"),
    ("diamond", "#4a5a6a", "#cfe4f0", "#ffffff"),
]


def gem(dark, mid, light, tier):
    im = Image.new("RGBA", (12, 12), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    dk, md, lt = hexc(dark), hexc(mid), hexc(light)
    if tier == 1:      # rough chip
        d.polygon([(3, 5), (6, 3), (9, 5), (8, 9), (4, 9)], fill=md, outline=OUT)
        d.point((5, 5), fill=lt)
    elif tier == 2:    # small round
        d.ellipse([2, 2, 9, 9], fill=md, outline=OUT)
        d.point((4, 4), fill=lt); d.point((7, 7), fill=dk)
    elif tier == 3:    # square cut
        d.rectangle([2, 2, 9, 9], fill=md, outline=OUT)
        d.rectangle([4, 4, 7, 7], fill=lt)
        d.line([(3, 8), (8, 8)], fill=dk)
    elif tier == 4:    # marquise
        d.polygon([(6, 0), (10, 5), (6, 11), (2, 5)], fill=md, outline=OUT)
        d.line([(6, 1), (6, 10)], fill=dk)
        d.polygon([(6, 2), (8, 5), (6, 6), (4, 5)], fill=lt)
    else:              # radiant star
        d.polygon([(6, 0), (7, 4), (11, 5), (7, 7), (6, 11), (5, 7), (1, 5), (5, 4)], fill=md, outline=OUT)
        d.rectangle([5, 4, 6, 6], fill=lt)
        for x, y in ((1, 1), (10, 1), (10, 10)):
            im.putpixel((x, y), lt)
    return im


def main():
    out = os.path.join(ROOT, "Assets", "Resources", "Art", "Gems")
    os.makedirs(out, exist_ok=True)
    sheet = Image.new("RGBA", (5 * 16, len(KINDS) * 16), hexc("#1a1424"))
    for k, (name, dark, mid, light) in enumerate(KINDS):
        for t in range(1, 6):
            g = gem(dark, mid, light, t)
            g.save(os.path.join(out, f"{name}_{t}.png"))
            sheet.alpha_composite(g, ((t - 1) * 16 + 2, k * 16 + 2))
    p = os.path.join(ROOT, "Art", "Previews", "gem_icons.png")
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(p)
    print("gems:", len(KINDS) * 5, "->", p)


if __name__ == "__main__":
    main()
