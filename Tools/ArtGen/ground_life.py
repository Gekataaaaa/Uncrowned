"""
Life on the ground, made from each zone's and town's own ground_tile so it matches its palette:

  <folder>/edge_0..5.png    small things on the ground line: pebbles, broken bricks, tufts of grass,
                            crystal shards, bones (by biome); they stick up over the edge so it isn't a ruler line
  <folder>/crack_0..2.png   cracks and stains laid over the ground strip, so its repeat doesn't show
  <folder>/road_top.png     36x12 top of the road going back, drawn above the ground line (two-plane road)
  <folder>/fg_0..4.png      dark near-camera silhouettes along the bottom of the screen (rock mounds, rubble,
                            grass clumps, roots, column stubs), drawn in front of the hero for depth
  Town/ and Towns/<town>/ledge.png, ledge_edge.png   the town square's retaining wall (dressed stone, a coping on top)
  Town/ and Towns/<town>/steps_12.png, steps_6.png    stone steps over the square's and the forge yard's ramps
  Backgrounds/Props/bird_0..1.png, bat_0..1.png     far fliers crossing the backdrop, two wing frames
  Art/Previews/ground_life.png

<folder> is every Backgrounds/<zone>, Town and Towns/<town> that has a ground_tile.
  <folder>/tuft_0..2.png    tufts of grass (grassy biomes only): the wind and the hero bend them (Core/GroundLife.cs)
Run:  python Tools/ArtGen/ground_life.py
"""
import glob
import os
import random
from PIL import Image, ImageDraw
from pixel import hexc
import level_kit

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
OUT = hexc("#140e1c")

# Biome of each folder: which small things lie on its ground, and the colour of its plants.
BIOMES = {
    "1-1_PitOfExiles": ("crystal", "#b46bff"), "1-2_WeepingHollows": ("grass", "#4fa6b8"),
    "1-3_ChasmOfEchoes": ("crystal", "#8a86e8"), "1-3_EchoLedge": ("crystal", "#8a86e8"),
    "1-4_JailersDescent": ("bones", None), "1-4_WardensHall": ("bones", None),
    "1-5_HallOfEyes": ("bones", None), "1-5_BossArena": ("bones", None),
    "2-1_AshenWilds": ("grass", "#7a7064"), "2-1_BurningGrove": ("grass", "#6a4a34"),
    "2-2_FortCourtyard": ("grass", "#6a8048"), "2-2_ShatteredMarch": ("grass", "#8a9a50"),
    "3-1_GildedGate": ("rubble", None), "3-2_CathedralOfTheEye": ("rubble", None),
    "3-3_RoyalHalls": ("rubble", None), "3-3_ThroneRoom": ("rubble", None),
    "Town": ("crystal", "#b46bff"), "Lastlight": ("crystal", "#b46bff"),
    "GallowsRest": ("grass", "#6a6a58"), "Cinderwatch": ("grass", "#5a4a3a"), "Lowgate": ("grass", "#5a7048"),
}


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


def palette(tile):
    """Lip (top rows), body and dark colours of a ground tile."""
    px = tile.load()
    w, h = tile.size

    def avg(rows):
        cs = [px[x, y] for y in rows for x in range(w) if px[x, y][3] > 200]
        return tuple(sum(c[i] for c in cs) // len(cs) for i in range(3)) + (255,)
    lip = avg(range(0, 3))
    body = avg(range(4, 14))
    return lip, body, shade(body, 0.55)


def blank(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def outline(img):
    src = img.copy().load()
    px = img.load()
    w, h = img.size
    for y in range(h):
        for x in range(w):
            if src[x, y][3] == 0 and any(0 <= x + dx < w and 0 <= y + dy < h and src[x + dx, y + dy][3] > 0
                                         for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = OUT
    return img


def stone(d, x, y, w, h, c):
    d.ellipse([x, y, x + w, y + h], fill=c)
    d.line([(x + 1, y), (x + w - 1, y)], fill=shade(c, 1.25))
    d.line([(x + 1, y + h), (x + w - 1, y + h)], fill=shade(c, 0.7))


def pebbles(rnd, lip, body):
    img = blank(14, 6)
    d = ImageDraw.Draw(img)
    x = 1
    for _ in range(rnd.randint(2, 4)):
        s = rnd.randint(2, 4)
        if x + s >= 13:
            break
        stone(d, x, 5 - s, s, s, shade(lip, rnd.uniform(0.75, 1.05)))
        x += s + rnd.randint(0, 2)
    return outline(img)


def brick(rnd, lip, body):
    img = blank(10, 7)
    d = ImageDraw.Draw(img)
    pts = [(1, 6), (8, 6), (8, 3), (2, 1)] if rnd.random() < 0.5 else [(1, 6), (8, 6), (7, 1), (1, 3)]
    d.polygon(pts, fill=shade(body, 1.1))
    d.line(pts[2:], fill=shade(lip, 1.1))
    return outline(img)


def tuft(rnd, color):
    h = rnd.randint(6, 10)
    img = blank(11, h + 1)
    d = ImageDraw.Draw(img)
    c = hexc(color)
    for i in range(rnd.randint(4, 7)):
        bx = rnd.randint(2, 8)
        lean = rnd.choice((-2, -1, 1, 2))
        top = rnd.randint(1, h - 3)
        d.line([(bx, h), (bx + lean, top)], fill=shade(c, rnd.uniform(0.8, 1.25)))
    return img


def shard(rnd, color):
    h = rnd.randint(5, 9)
    img = blank(8, h + 1)
    d = ImageDraw.Draw(img)
    c = hexc(color)
    d.polygon([(2, h), (5, h), (4, 0)], fill=c)
    d.line([(4, 1), (4, h - 1)], fill=shade(c, 1.5))
    if rnd.random() < 0.6:
        d.polygon([(4, h), (7, h), (7, h - 4)], fill=shade(c, 0.8))
    return outline(img)


def bone(rnd, lip, body):
    img = blank(12, 5)
    d = ImageDraw.Draw(img)
    bc = hexc("#d8ccb0")
    c = tuple(int(bc[i] * 0.55 + lip[i] * 0.45) for i in range(3)) + (255,)   # old bone, dusty with the floor
    if rnd.random() < 0.5:
        d.line([(2, 3), (9, 2)], fill=c, width=2)
        for x, y in ((1, 2), (1, 4), (10, 1), (10, 3)):
            d.point((x, y), fill=c)
    else:   # a little skull
        d.ellipse([3, 0, 8, 4], fill=c)
        d.point([(4, 2), (6, 2)], fill=OUT)
    return outline(img)


def crack(rnd, lip, body):
    w, h = rnd.randint(10, 16), rnd.randint(6, 12)
    img = blank(w, h)
    px = img.load()
    dark = shade(body, 0.45)
    x, y = rnd.randint(2, w - 3), 0
    while y < h:
        px[x, y] = dark
        if rnd.random() < 0.3 and 0 < x + 1 < w:
            px[x + 1, y] = shade(dark, 1.2)
        x = max(0, min(w - 1, x + rnd.choice((-1, 0, 1))))
        y += 1
        if rnd.random() < 0.25:   # a branch
            bx = x
            for k in range(rnd.randint(2, 4)):
                bx = max(0, min(w - 1, bx + rnd.choice((-1, 1))))
                if y + k < h:
                    px[bx, y + k] = dark
    return img


def fg_shape(rnd, kind, lip, body, accent):
    """A dark silhouette in front of the hero, with a dim rim of light on its top edge."""
    w, h = rnd.randint(34, 64), rnd.randint(14, 30)
    img = blank(w, h)
    d = ImageDraw.Draw(img)
    sil = shade(body, 0.28)
    rim = shade(lip, 0.55)
    if kind == "mound":
        d.ellipse([0, h // 3, w - 1, h * 2], fill=sil)
        for _ in range(4):
            r = rnd.randint(4, 9)
            cx = rnd.randint(r, w - r)
            d.ellipse([cx - r, h // 3 - r // 2, cx + r, h // 3 + r * 2], fill=sil)
    elif kind == "rubble":
        x = 0
        while x < w - 4:
            bw, bh = rnd.randint(6, 12), rnd.randint(5, h - 2)
            d.rectangle([x, h - bh, min(w - 1, x + bw), h], fill=shade(sil, rnd.uniform(0.9, 1.15)))
            x += bw - rnd.randint(0, 3)
    elif kind == "grass":
        d.ellipse([2, h - 6, w - 3, h + 4], fill=sil)
        c = shade(hexc(accent), 0.35) if accent else sil
        for _ in range(w):
            bx = rnd.randint(1, w - 2)
            d.line([(bx, h), (bx + rnd.randint(-4, 4), rnd.randint(0, h - 4))], fill=c)
    elif kind == "roots":
        d.ellipse([0, h - 8, w - 1, h + 6], fill=sil)
        for _ in range(5):
            x0 = rnd.randint(0, w - 1)
            pts = [(x0, h)]
            for _ in range(5):
                x0 += rnd.randint(-5, 5)
                pts.append((x0, pts[-1][1] - rnd.randint(2, 5)))
            d.line(pts, fill=sil, width=2)
    else:   # column stub
        cw = rnd.randint(12, 18)
        x0 = rnd.randint(4, w - cw - 4)
        d.rectangle([x0, 2, x0 + cw, h], fill=sil)
        d.rectangle([x0 - 2, 0, x0 + cw + 2, 3], fill=sil)
        d.ellipse([0, h - 6, w - 1, h + 6], fill=sil)
    # Rim: the topmost opaque pixel of each column catches a little light.
    px = img.load()
    for x in range(w):
        for y in range(h):
            if px[x, y][3] > 0:
                px[x, y] = rim
                break
    return img


def kit(folder, tile):
    kind, accent = BIOMES.get(os.path.basename(folder), ("rubble", None))
    rnd = random.Random(folder)
    lip, body, dark = palette(tile)
    edges = [pebbles(rnd, lip, body), pebbles(rnd, lip, body), brick(rnd, lip, body)]
    tufts = [tuft(rnd, accent) for _ in range(3)] if kind == "grass" else []
    if kind == "grass":
        edges += [pebbles(rnd, lip, body)]
    elif kind == "crystal":
        edges += [shard(rnd, accent), shard(rnd, accent), pebbles(rnd, lip, body)]
    elif kind == "bones":
        edges += [bone(rnd, lip, body), bone(rnd, lip, body), brick(rnd, lip, body)]
    else:
        edges += [brick(rnd, lip, body), pebbles(rnd, lip, body), brick(rnd, lip, body)]
    cracks = [crack(rnd, lip, body) for _ in range(3)]
    shapes = {"grass": ["grass", "mound", "grass", "roots", "rubble"], "crystal": ["mound", "rubble", "mound", "roots", "mound"],
              "bones": ["rubble", "mound", "rubble", "column", "mound"]}.get(kind, ["column", "rubble", "column", "rubble", "mound"])
    fgs = [fg_shape(rnd, s, lip, body, accent) for s in shapes]
    return edges + tufts, tufts, cracks, fgs


def flier(kind, frame):
    """Far-away silhouettes crossing the backdrop (Core/GroundLife.cs BackgroundLife): wings up, wings down."""
    img = blank(9, 5)
    d = ImageDraw.Draw(img)
    c = hexc("#0e0b14")
    if kind == "bird":
        d.point((4, 2), fill=c)
        d.point((5, 2), fill=c)
        wing = [(0, 0), (2, 1), (4, 2), (6, 1), (8, 0)] if frame == 0 else [(0, 3), (2, 3), (4, 2), (6, 3), (8, 3)]
    else:   # bat: jagged wings
        d.rectangle([4, 1, 4, 3], fill=c)
        wing = [(0, 1), (1, 0), (2, 2), (3, 1), (4, 2), (5, 1), (6, 2), (7, 0), (8, 1)] if frame == 0 else [(0, 3), (2, 4), (4, 2), (6, 4), (8, 3)]
    d.line(wing, fill=c)
    return img


def save(img, rel):
    path = os.path.join(ART, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path)


def road_top(tile):
    """
    The top of the road seen going back (36x12, tiles sideways): a dark far kerb, then rows of stones that grow
    taller and lighter toward the viewer, ending in a light near edge. Drawn above the ground line in game
    (ArtKit.RoadDepth); houses and townsfolk stand on its far edge, the hero walks on its near edge.
    """
    lip, body, dark = palette(tile)
    # In the dark caves (1-1, 1-3...) the band in the floor's own colour melted into the backdrop and the far row of
    # props seemed to float: lift it to a minimum brightness so the road reads as a surface everywhere.
    lum = (0.2126 * lip[0] + 0.7152 * lip[1] + 0.0722 * lip[2]) / 255
    if lum < 0.34:
        lip = shade(lip, 0.34 / max(lum, 0.05))
    img = blank(36, 12)
    d = ImageDraw.Draw(img)
    d.line([(0, 0), (35, 0)], fill=shade(lip, 0.32))
    y = 1
    for i, (rh, step) in enumerate(((2, 6), (3, 9), (3, 12), (3, 18))):
        c = shade(lip, 0.55 + 0.45 * i / 3)
        d.rectangle([0, y, 35, y + rh - 1], fill=c)
        off = (i * 5) % step
        for jx in range(off, 36, step):
            d.line([(jx, y), (jx, y + rh - 1)], fill=shade(c, 0.7))
        if rh > 2:
            d.line([(0, y + rh - 1), (35, y + rh - 1)], fill=shade(c, 0.82))
        y += rh
    d.line([(0, 11), (35, 11)], fill=shade(lip, 1.2))
    return img


def retaining_wall(tile):
    """
    Towns' raised square and yard (36x96, tiles sideways, top on the ground line of the raised stretch):
    a light coping slab with a shadow under it, then dressed stone courses darkening downward, so the square
    reads as a built terrace in front of the backdrop rather than as a lump of rock.
    """
    lip, body, dark = palette(tile)
    img = blank(36, 96)
    d = ImageDraw.Draw(img)
    rnd = random.Random(36)
    d.rectangle([0, 0, 35, 2], fill=shade(lip, 1.1))            # coping
    d.line([(0, 0), (35, 0)], fill=shade(lip, 1.3))
    d.line([(0, 3), (35, 3)], fill=shade(body, 0.35))           # its shadow
    y, row = 4, 0
    while y < 96:
        k = 1.0 - 0.6 * min(1.0, (y - 4) / 50)
        off = (row % 2) * 6
        for x in range(-off, 36, 12):
            c = shade(body, k * rnd.uniform(0.88, 1.08))
            d.rectangle([max(0, x), y, min(35, x + 10), y + 4], fill=c)
            d.line([(max(0, x), y), (min(35, x + 10), y)], fill=shade(c, 1.18))
        y += 6
        row += 1
    return img


def steps(tile, rise, run):
    """
    Stone steps over a ramp of the town's relief (run x rise+12 px): a lower road band's height at the left,
    climbing in treads to the raised stretch's band at the right. Flipped in game for a way down.
    """
    lip, body, dark = palette(tile)
    h = rise + 12
    img = blank(run, h)
    d = ImageDraw.Draw(img)
    n = max(2, round(rise / 4))
    for i in range(n + 1):                      # step i covers from its x to the right edge
        x0 = int(i * run / (n + 1))
        top = h - 12 - int(i * rise / n) if i > 0 else h - 12
        top = max(0, min(h - 1, top))
        d.rectangle([x0, top, run - 1, h - 1], fill=shade(body, 0.9 - 0.05 * (n - i)))
        d.line([(x0, top), (run - 1, top)], fill=shade(lip, 1.15))     # tread edge catches the light
        d.line([(x0, top), (x0, h - 1)], fill=shade(body, 0.55))     # riser shadow
    return img


def main():
    tiles = sorted(glob.glob(os.path.join(ART, "Backgrounds", "*", "ground_tile.png")))
    tiles += [os.path.join(ART, "Town", "ground_tile.png")] + sorted(glob.glob(os.path.join(ART, "Towns", "*", "ground_tile.png")))
    for kind in ("bird", "bat"):
        for f in (0, 1):
            save(flier(kind, f), f"Backgrounds/Props/{kind}_{f}.png")
    rows = []
    for tp in tiles:
        folder = os.path.relpath(os.path.dirname(tp), ART).replace("\\", "/")
        tile = Image.open(tp).convert("RGBA")
        edges, tufts, cracks, fgs = kit(folder, tile)
        for i, im in enumerate(edges[:len(edges) - len(tufts)]):
            save(im, f"{folder}/edge_{i}.png")
        for i, im in enumerate(tufts):
            save(im, f"{folder}/tuft_{i}.png")
        for i, im in enumerate(cracks):
            save(im, f"{folder}/crack_{i}.png")
        for i, im in enumerate(fgs):
            save(im, f"{folder}/fg_{i}.png")
        save(road_top(tile), f"{folder}/road_top.png")
        if folder.startswith("Towns/") or folder == "Town":
            L = retaining_wall(tile)
            save(L, f"{folder}/ledge.png")
            save(level_kit.edge(L), f"{folder}/ledge_edge.png")
            save(steps(tile, 12, 29), f"{folder}/steps_12.png")   # the square: 0.75 up over a 1.8 ramp
            save(steps(tile, 6, 16), f"{folder}/steps_6.png")     # the forge yard: 0.4 up over a 0.96 ramp
        rows.append((tile, edges, cracks, fgs))

    # Preview: per folder, the tile with its edge things standing on it, cracks on it, silhouettes after.
    row_h = 44
    sheet = Image.new("RGBA", (620, row_h * len(rows)), hexc("#1a1622"))
    for r, (tile, edges, cracks, fgs) in enumerate(rows):
        y0 = r * row_h + 12
        for k in range(4):
            sheet.alpha_composite(tile, (k * 36, y0))
        x = 2
        for im in edges:
            sheet.alpha_composite(im, (x, y0 - im.height + 1))
            x += im.width + 8
        for i, im in enumerate(cracks):
            sheet.alpha_composite(im, (20 + i * 40, y0 + 6))
        x = 160
        for im in fgs:
            sheet.alpha_composite(im, (x, r * row_h + row_h - im.height))
            x += im.width + 6
    out = os.path.join(ROOT, "Art", "Previews", "ground_life.png")
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(out)
    print("ground life for", len(rows), "folders ->", out)


if __name__ == "__main__":
    main()
