"""
Level pieces for the segmented locations (see Docs/Darkrise.md), built from each zone's own ground_tile
so they match its palette:

  Backgrounds/<zone>/ledge.png       36x96  raised terrain / walls: the ground tile on top, rock below (tiles sideways)
  Backgrounds/<zone>/ledge_edge.png   3x96  dark rim for the left end of a ledge (flipped for the right end)
  Backgrounds/<zone>/platform.png    36x10  floating one-way platform (tiles sideways)
  Backgrounds/<zone>/ceiling.png     36x96  low ceiling of a narrow passage (rock with the rim at the bottom)
  Backgrounds/Props/chest_closed.png, chest_open.png, coin.png
  Backgrounds/Props/portal0..3.png    enemy portal, 4 frames
  Previews/level_kit.png              all of it x4

Run:  python Tools/ArtGen/level_kit.py
"""
import glob
import math
import os
from PIL import Image
from pixel import Canvas, hexc
import lighting

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
OUT = hexc("#272833")


def lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3)) + (255,)


def ledge(tile):
    w, th = tile.size
    img = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
    img.alpha_composite(tile, (0, 0))
    src = tile.load()
    px = img.load()
    # Below the tile: its lower rows repeated, darkening with depth, with a few cracks.
    body = list(range(th - 12, th))
    for y in range(th, 96):
        row = body[(y - th) % len(body)]
        k = min(1.0, (y - th) / 50.0)
        for x in range(w):
            c = src[x, row]
            px[x, y] = lighting.dark(c, 0.4 + 0.6 * k)[:3] + (255,)
    for cx, cy, n in ((7, 40, 9), (25, 58, 11), (14, 78, 7)):
        for i in range(n):
            x = cx + (i % 3) - 1 + i // 4
            y = cy + i
            if 0 <= x < w and y < 96:
                px[x, y] = lighting.dark(px[x, y], 0.9)
    return img


def edge(ledge_img):
    w = 3
    img = Image.new("RGBA", (w, 96), (0, 0, 0, 0))
    src = ledge_img.load()
    px = img.load()
    for y in range(96):
        px[0, y] = OUT
        px[1, y] = lighting.dark(src[0, y], 0.8)
        px[2, y] = lighting.dark(src[1, y], 0.4)
    return img


def platform(tile):
    w, _ = tile.size
    img = Image.new("RGBA", (w, 10), (0, 0, 0, 0))
    img.alpha_composite(tile.crop((0, 0, w, 7)), (0, 0))
    px = img.load()
    # Ragged underside: rock drips hanging from the slab.
    for x in range(w):
        depth = 7 + (1 if (x * 7) % 5 < 2 else 0) + (1 if (x * 3) % 11 == 0 else 0)
        for y in range(7, min(depth + 1, 10)):
            px[x, y] = lighting.dark(px[x, 6] if px[x, 6][3] else (60, 50, 70, 255), 0.7)
        if depth + 1 < 10:
            px[x, depth + 1] = OUT
    return img


def ceiling(ledge_img):
    img = ledge_img.transpose(Image.FLIP_TOP_BOTTOM)
    px = img.load()
    for x in range(img.width):
        px[x, 95] = OUT
    return img


def chest(open_):
    c = Canvas(18, 16)
    wood, wood_dk, band, gold = hexc("#7a4a2c"), hexc("#4e2c1c"), hexc("#3a3346"), hexc("#eed878")
    c.rect(1, 7, 16, 15, wood)
    c.rect(1, 12, 16, 15, wood_dk)
    for x in (3, 14):
        c.rect(x, 7, x, 15, band)
    if open_:
        c.rect(1, 2, 16, 4, wood_dk)            # lid tipped back
        c.rect(2, 5, 15, 7, hexc("#1a1220"))     # dark inside
        for x, y in ((5, 6), (8, 5), (11, 6), (13, 5)):
            c.px(x, y, gold)
    else:
        c.rect(1, 3, 16, 7, wood)
        c.rect(1, 3, 16, 3, lighting.light(wood))
        for x in (3, 14):
            c.rect(x, 3, x, 7, band)
        c.rect(8, 7, 9, 9, gold)
    c.outline(OUT)
    return lighting.shaded(c.img)


def coin():
    c = Canvas(7, 7)
    c.ell(0, 0, 6, 6, hexc("#eed878"))
    c.ell(2, 2, 4, 4, hexc("#c9a640"))
    c.px(1, 2, hexc("#fff4c0"))
    return c.img


def portal(f):
    w, h = 26, 36
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    px = img.load()
    cx, cy = w / 2 - 0.5, h / 2 - 0.5
    rim, mid, core = hexc("#b46bff"), hexc("#6a2fb0"), hexc("#1a0b2e")
    for y in range(h):
        for x in range(w):
            dx, dy = (x - cx) / (w / 2), (y - cy) / (h / 2)
            r = math.hypot(dx, dy)
            if r > 1:
                continue
            a = math.atan2(dy, dx)
            swirl = (math.sin(a * 3 + r * 9 - f * math.pi / 2) + 1) / 2
            if r > 0.86:
                px[x, y] = OUT if r > 0.95 else rim
            elif r > 0.55:
                px[x, y] = lerp(mid, rim, swirl * 0.6)
            else:
                px[x, y] = lerp(core, mid, swirl * r)
    return img


def save(img, rel):
    path = os.path.join(ART, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def main():
    pieces = []
    for tile_path in sorted(glob.glob(os.path.join(ART, "Backgrounds", "*", "ground_tile.png"))):
        zone = os.path.basename(os.path.dirname(tile_path))
        tile = Image.open(tile_path).convert("RGBA")
        L = ledge(tile)
        for name, img in (("ledge", L), ("ledge_edge", edge(L)), ("platform", platform(tile)), ("ceiling", ceiling(L))):
            save(img, f"Backgrounds/{zone}/{name}.png")
        pieces.append(L)
    props = [chest(False), chest(True), coin()] + [portal(f) for f in range(4)]
    for name, img in zip(["chest_closed", "chest_open", "coin", "portal0", "portal1", "portal2", "portal3"], props):
        save(img, f"Backgrounds/Props/{name}.png")

    # Preview: every zone's ledge in a row, the props under it.
    pw = sum(p.width + 4 for p in pieces)
    sheet = Image.new("RGBA", (pw, 140), hexc("#0e0b14"))
    x = 0
    for p in pieces:
        sheet.alpha_composite(p, (x, 0))
        x += p.width + 4
    x = 0
    for p in props:
        sheet.alpha_composite(p, (x, 100))
        x += p.width + 6
    out = os.path.join(ROOT, "Art", "Previews", "level_kit.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(out)
    print("level kit for", len(pieces), "zones ->", out)


if __name__ == "__main__":
    main()
