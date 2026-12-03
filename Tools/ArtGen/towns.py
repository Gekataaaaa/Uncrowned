"""
The three towns after Lastlight, in the same style as world.py's town (Lastlight), each in its region's palette:

  Gallows Rest  (II. Deep Abyss)   - exiles' tents under cliff gallows, cages and ropes, teal lanterns
  Cinderwatch   (III. Ashen Border) - a deserters' camp in a ruined border fort, red dusk, a watchfire tower
  Lowgate       (IV. Etheraion)    - slums in the shadow of Etheraion's walls at dusk, muted azure banners

  Assets/Resources/Art/Towns/<town>/0_sky, 1_far, 2_mid, 3_ground, 5_lights, ground_tile,
                                     house_small, house_large, landmark
  Assets/Resources/Art/Town/Objects/salvage_altar.png   (the altar of salvage, in every town)
  Art/Previews/town_<town>.png

Run:  python Tools/ArtGen/towns.py
"""
import math
import os
import random
from PIL import Image, ImageDraw
from pixel import hexc
import world as w
from world import W, H, blank, bands, heights, fill_below, fill_above, stalactites, glow, ground, particles, flat_shaded

ART = w.OUT_DIR


def shade(c, k):
    return tuple(int(v * k) for v in c[:3]) + (255,)


def house(wid, h, wall, seam, roof, roof_hi, window, tent=False, seed=1, sign=None):
    """
    A two-storey town house: stone footing, timber-framed walls, shingled roof with a smoking chimney,
    shuttered lit windows, an arched door with a lantern, an awning or a hanging sign.
    tent=True draws a big camp tent instead (patched canvas, a pole with a pennant, guy ropes).
    """
    rnd = random.Random(seed)
    m = 16
    roof_h = h // 2 + 8
    img = blank(wid + 2 * m + 1, h + roof_h + 24)
    d = ImageDraw.Draw(img)
    x, base = m, img.height - 1
    dark = shade(wall, 0.55)
    if tent:
        top = base - h - roof_h + 6
        d.polygon([(x - 8, base), (x + wid // 2, top), (x + wid + 8, base)], fill=roof)
        for k in range(1, 5):
            px = x - 8 + (wid + 16) * k // 5
            d.line([(px, base), (x + wid // 2, top)], fill=shade(roof, 0.8))
        for _ in range(5):
            pxx, pyy = rnd.randint(x + 4, x + wid - 10), rnd.randint(base - h // 2, base - 8)
            d.rectangle([pxx, pyy, pxx + 6, pyy + 5], fill=roof_hi)
        d.line([(x - 8, base), (x + wid // 2, top)], fill=roof_hi)
        d.line([(x + wid // 2, top - 12), (x + wid // 2, top)], fill=hexc("#3a2a22"), width=2)
        d.polygon([(x + wid // 2, top - 12), (x + wid // 2 + 11, top - 9), (x + wid // 2, top - 6)], fill=window)
        d.polygon([(x + wid // 2 - 14, base), (x + wid // 2, base - h // 2 - 6), (x + wid // 2 + 14, base)], fill=hexc("#140e14"))
        glow(img, x + wid // 2, base - 10, 22, window, 0.4, 4)
        for sx in (x - 12, x + wid + 10):
            d.line([(sx, base), (sx + (10 if sx < x else -10), base - h // 2)], fill=hexc("#6a5a4a"))
        return img, (m, base)

    top = base - h
    mid_y = top + (h - 10) // 2
    beam = max(12, wid // 6)
    # Stone footing.
    d.rectangle([x - 2, base - 10, x + wid + 2, base], fill=hexc("#4e4868"))
    for bx in range(x - 2, x + wid + 2, 8):
        d.line([(bx, base - 10), (bx, base)], fill=hexc("#38324c"))
    d.line([(x - 2, base - 5), (x + wid + 2, base - 5)], fill=hexc("#38324c"))
    # Plaster between dark timber, two floors, braces upstairs.
    d.rectangle([x, top, x + wid, base - 10], fill=wall)
    for bx in range(x, x + wid + 1, beam):
        d.line([(bx, top), (bx, base - 10)], fill=dark, width=2)
    d.line([(x, mid_y), (x + wid, mid_y)], fill=dark, width=2)
    d.line([(x, top), (x + wid, top)], fill=dark, width=2)
    for bx in range(x, x + wid - beam, beam * 2):
        d.line([(bx, mid_y), (bx + beam, top)], fill=dark)
    # Shingled roof with an overhang, ridge light and a chimney (its smoke is live: Core/Ambience.cs Chimney).
    rt = top - roof_h
    # The chimney comes up behind the roof: drawn first and carried down past the slope that covers its foot.
    cx = x + wid * 3 // 4
    cy = rt + roof_h // 2
    d.rectangle([cx, cy - 18, cx + 7, top - 2], fill=hexc("#4e4868"))
    d.rectangle([cx - 1, cy - 20, cx + 8, cy - 18], fill=hexc("#38324c"))
    d.polygon([(x - 8, top + 2), (x + wid // 2, rt), (x + wid + 8, top + 2)], fill=roof)
    for k, ry in enumerate(range(rt + 6, top, 5)):
        half = (ry - rt) * (wid // 2 + 8) / (top - rt)
        d.line([(x + wid // 2 - half, ry), (x + wid // 2 + half, ry)], fill=shade(roof, 0.72))
        for sx in range(int(x + wid // 2 - half) + (k % 2) * 3, int(x + wid // 2 + half), 6):
            d.point((sx, ry + 1), fill=shade(roof, 0.72))
    d.line([(x - 8, top + 2), (x + wid // 2, rt)], fill=roof_hi, width=2)

    def window_at(wx, wy, ww=9, wh=9):
        glow(img, wx + ww // 2, wy + wh // 2, 16, window, 0.32, 3)
        d.rectangle([wx - 1, wy - 1, wx + ww + 1, wy + wh + 1], fill=dark)
        d.rectangle([wx, wy, wx + ww, wy + wh], fill=window)
        d.line([(wx + ww // 2, wy), (wx + ww // 2, wy + wh)], fill=dark)
        d.line([(wx, wy + wh // 2), (wx + ww, wy + wh // 2)], fill=dark)
        d.rectangle([wx - 5, wy - 1, wx - 2, wy + wh + 1], fill=roof)
        d.rectangle([wx + ww + 2, wy - 1, wx + ww + 5, wy + wh + 1], fill=roof)
        d.line([(wx - 2, wy + wh + 2), (wx + ww + 2, wy + wh + 2)], fill=hexc("#4e4868"))

    n_up = max(2, wid // 28)
    for i in range(n_up):
        window_at(x + 9 + i * (wid - 26) // max(1, n_up - 1), top + 7)
    small = wid < 60
    if not small:
        window_at(x + 9, mid_y + 7)
    # Arched door and its lantern.
    dx = x + wid // 2 - 6 if small else x + wid - 22
    d.rectangle([dx, base - 22, dx + 12, base - 10], fill=hexc("#2a1a10"))
    d.pieslice([dx, base - 28, dx + 12, base - 16], 180, 360, fill=hexc("#2a1a10"))
    d.line([(dx + 6, base - 26), (dx + 6, base - 10)], fill=hexc("#1a0e08"))
    d.point((dx + 9, base - 16), fill=window)
    if not small:   # on a small house it would hang over the window
        glow(img, dx - 5, base - 24, 10, window, 0.4, 3)
        d.rectangle([dx - 6, base - 26, dx - 4, base - 22], fill=window)
    if small:
        pass
    elif sign is None:   # striped awning over the lower window
        d.polygon([(x + 2, mid_y + 3), (x + 24, mid_y + 3), (x + 27, mid_y + 9), (x - 1, mid_y + 9)], fill=roof_hi)
        for sx in range(x, x + 26, 4):
            d.line([(sx, mid_y + 9), (sx + 2, mid_y + 9)], fill=roof)
    else:              # a sign on a bracket
        d.line([(x + wid + 1, mid_y + 2), (x + wid + 13, mid_y + 2)], fill=dark, width=2)
        d.rectangle([x + wid + 4, mid_y + 5, x + wid + 14, mid_y + 14], fill=sign, outline=dark)
    return img, (m, base)


def gallows(img, x, base, col, rope):
    d = ImageDraw.Draw(img)
    d.rectangle([x, base - 60, x + 3, base], fill=col)
    d.rectangle([x, base - 60, x + 28, base - 57], fill=col)
    d.line([(x + 3, base - 48), (x + 14, base - 58)], fill=col, width=2)
    d.line([(x + 24, base - 57), (x + 24, base - 40)], fill=rope)
    d.ellipse([x + 21, base - 42, x + 27, base - 36], outline=rope)


TOWNS = {
    # Lastlight keeps its own layers (world.py, Art/Town); only its houses come from here.
    "Lastlight": dict(
        sky=("#0c0a10", "#2a1c22"), crack="#3a4870", far=("#221820", "#3a2a30"), mid="#140e14", mid_rim="#2a1c24",
        ground=("#6a4c3e", "#3a2a24", "#100a0a", "#2a1c18"), light="#ff9a3a",
        wall="#b8a888", seam="#2a180e", roof="#5e2630", roof_hi="#8a3a3e", window="#ffc46b", tent=False),
    # name: palette
    "GallowsRest": dict(
        sky=("#0a0810", "#2a1430"), crack="#5a2a6a", far=("#1c1424", "#34243e"), mid="#120c16", mid_rim="#2a1830",
        ground=("#5a4a62", "#2e2436", "#0c0810", "#1e1626"), light="#5fe0d8",
        wall="#2e2836", seam="#1e1a26", roof="#6a5a7a", roof_hi="#8a7a9a", window="#7fe8d8", tent=True),
    "Cinderwatch": dict(
        sky=("#1a0c0c", "#6a2414"), crack="#ff6a2a", far=("#2a1a1a", "#3e2620"), mid="#140c0a", mid_rim="#3a1e14",
        ground=("#6a5a52", "#3a302c", "#120c0a", "#2a201c"), light="#ff8a3a",
        wall="#8a7a6a", seam="#2e262e", roof="#5a3a2a", roof_hi="#8a5a3a", window="#ffb84a", tent=False),
    # Dusk, and the wall in its own shadow (cold grey-blue at about half brightness), so the town in front
    # of it (houses, townsfolk, name tags) reads against it instead of melting into a white backdrop.
    "Lowgate": dict(
        sky=("#121630", "#5e5244"), crack="#b8904e", far=("#4a5266", "#5e6a7e"), mid="#1a1622", mid_rim="#342e40",
        ground=("#8a8070", "#4e463e", "#1a1614", "#36302a"), light="#eed878",
        wall="#c8bca8", seam="#3a2e24", roof="#4472bc", roof_hi="#6a94dc", window="#ffd48a", tent=False),
}


def layers(name, p, seed):
    rnd = random.Random(seed)
    sky = Image.new("RGBA", (W, H), w.BLACK)
    bands(sky, hexc(p["sky"][0]), hexc(p["sky"][1]), 0, H, 7)
    glow(sky, 160, 120 if name == "Lowgate" else 110, 90, hexc(p["crack"]), 0.2 if name == "Lowgate" else 0.25, 5, sky=True)
    particles(sky, seed, 14, [hexc(p["light"])], 0, 90)

    far = blank()
    d = ImageDraw.Draw(far)
    if name == "Lowgate":
        # The walls of Etheraion in shadow, with spires and muted azure banners; the last of the sunset
        # catches the battlements, and a haze at the foot of the wall sets the slums and the town apart.
        d.rectangle([0, 70, W, 140], fill=hexc(p["far"][1]))
        for x in range(0, W, 16):
            d.rectangle([x, 64, x + 8, 70], fill=hexc(p["far"][1]))
            d.line([(x, 64), (x + 8, 64)], fill=hexc("#8a7a62"))
        for y in range(84, 140, 14):   # courses of stone
            d.line([(0, y), (W, y)], fill=hexc("#545e72"))
        for x in (40, 120, 210, 290):
            d.rectangle([x, 30, x + 18, 70], fill=hexc(p["far"][0]))
            d.polygon([(x - 2, 30), (x + 20, 30), (x + 9, 8)], fill=hexc("#2a3e66"))
            d.rectangle([x + 5, 74, x + 13, 104], fill=hexc("#2a3e66"))
            d.ellipse([x + 6, 82, x + 12, 88], fill=hexc("#9a8448"))
            d.point((x + 9, 44), fill=hexc("#c8a060"))   # a lit arrow slit
        haze = hexc("#3a3848")
        hz = Image.new("RGBA", (W, H))
        hd = ImageDraw.Draw(hz)
        for i, y in enumerate(range(112, 141, 4)):
            hd.rectangle([0, y, W, y + 3], fill=haze[:3] + (40 + i * 22,))
        far.alpha_composite(hz)
    else:
        fill_below(far, heights(seed, 84, 22), hexc(p["far"][0]), hexc(p["far"][1]))
        if name == "GallowsRest":
            hills, far = far, blank()   # behind the hills, so the posts stand in them
            for x in (60, 170, 260):
                gallows(far, x, 100 + rnd.randint(-8, 8), hexc("#3a2c40"), hexc("#6a5a7a"))   # light enough to see what the noose hangs from
            far.alpha_composite(hills)
        else:   # ruined fort towers and burnt trees
            for x in (50, 140, 250):
                d.rectangle([x, 60, x + 22, 120], fill=hexc("#1e1416"))
                for k in range(0, 22, 6):
                    d.rectangle([x + k, 54, x + k + 3, 60], fill=hexc("#1e1416"))
            for x in range(10, W, 37):
                d.line([(x, 120), (x + 2, 70)], fill=hexc("#120a0a"), width=3)
    mid = blank()
    if name == "Lowgate":
        # Crooked slum roofs against the wall.
        md = ImageDraw.Draw(mid)
        x = 0
        while x < W:
            ww = rnd.randint(22, 40)
            top = rnd.randint(104, 122)
            peak = top - rnd.randint(8, 16)
            md.rectangle([x, top, x + ww, 150], fill=hexc(p["mid"]))
            md.polygon([(x - 3, top), (x + ww // 2, peak), (x + ww + 3, top)], fill=hexc(p["mid_rim"]))
            md.line([(x - 3, top), (x + ww // 2, peak), (x + ww + 3, top)], fill=hexc("#5a5068"))   # rim against the wall
            for _ in range(rnd.randint(0, 2)):   # a few lit windows
                wx, wy = rnd.randint(x + 3, x + ww - 5), rnd.randint(top + 6, 140)
                md.rectangle([wx, wy, wx + 2, wy + 2], fill=hexc("#d8a050"))
            x += ww + rnd.randint(2, 8)
    else:
        stalactites(mid, seed + 1, hexc(p["mid"]), 0, 20, 30, 6, hexc(p["mid_rim"]))
        fill_above(mid, heights(seed + 2, 10, 6, 4, 2), hexc(p["mid"]))
        if name == "Cinderwatch":
            md = ImageDraw.Draw(mid)
            for x in range(0, W, 9):   # palisade
                hh = rnd.randint(18, 30)
                md.polygon([(x, 150), (x, 150 - hh), (x + 3, 150 - hh - 4), (x + 6, 150 - hh), (x + 6, 150)], fill=hexc("#1a1210"))
    gr = blank()
    g = p["ground"]
    ground(gr, 150, hexc(g[0]), hexc(g[1]), hexc(g[2]), hexc(g[3]))
    lights = blank()
    glow(lights, 150, 140, 54, hexc(p["light"]), 0.32, 5)
    return {"0_sky": sky, "1_far": far, "2_mid": mid, "3_ground": gr, "5_lights": lights}


def stones(d, x0, y0, x1, y1, base, rnd, course=5, block=9):
    """Cut stone in courses: blocks of a few shades, dark joints, a light top edge on each block."""
    y = y0
    row = 0
    while y <= y1:
        off = (row % 2) * (block // 2)
        x = x0 - off
        while x <= x1:
            c = shade(base, rnd.uniform(0.85, 1.1))
            d.rectangle([max(x0, x), y, min(x1, x + block - 2), min(y1, y + course - 2)], fill=c)
            d.line([(max(x0, x), y), (min(x1, x + block - 2), y)], fill=shade(c, 1.2))
            x += block
        y += course
        row += 1


@flat_shaded
def landmark(name, p):
    """
    The town's landmark in the square, drawn in its houses' scale and its backdrop's palette (no painted glow:
    its fire and lamps get real lights in TownBootstrap). Pivot: the left foot.
      Gallows Rest - the hangman's scaffold: a plank platform on posts, steps, a beam with a noose, a cage
      Cinderwatch  - the watchfire tower: cut stone tapering up, a crenellated top with an iron fire basket
      Lowgate      - the town well: a stone ring under a little roof of the town's blue shingles
    """
    rnd = random.Random(name)
    wood, wood_dk = hexc("#4a3a30"), hexc("#2e241e")
    if name == "GallowsRest":
        img = blank(60, 78)
        d = ImageDraw.Draw(img)
        base = 77
        plat = base - 22
        for x in (6, 30, 54):                                   # posts under the platform
            d.rectangle([x, plat, x + 3, base], fill=wood_dk)
        d.line([(9, base - 2), (30, plat + 2)], fill=wood_dk, width=2)   # cross braces
        d.line([(33, plat + 2), (54, base - 2)], fill=wood_dk, width=2)
        d.rectangle([4, plat - 4, 58, plat], fill=wood)            # planks
        for x in range(6, 58, 5):
            d.line([(x, plat - 4), (x, plat)], fill=wood_dk)
        for i in range(5):                                          # steps up on the left
            d.rectangle([-1 + i * 1, base - 4 - i * 4, 4 + i * 1, base - i * 4], fill=wood)
        d.rectangle([46, 8, 49, plat - 4], fill=wood)              # upright and beam
        d.rectangle([22, 6, 52, 9], fill=wood)
        d.line([(40, 9), (47, 18)], fill=wood_dk, width=2)
        rope = hexc("#a89ab8")
        d.line([(27, 10), (27, 28)], fill=rope)                    # the noose
        d.ellipse([24, 28, 30, 35], outline=rope)
        d.rectangle([33, 9, 41, 9], fill=rope)                     # a cage on a chain
        d.line([(37, 10), (37, 14)], fill=rope)
        d.rectangle([33, 14, 41, 26], outline=hexc("#6a5a7a"))
        for x in (35, 37, 39):
            d.line([(x, 14), (x, 26)], fill=hexc("#6a5a7a"))
        return img, (4, 77)
    if name == "Cinderwatch":
        img = blank(40, 100)
        d = ImageDraw.Draw(img)
        base = 99
        stone = hexc("#5a4a44")
        for y in range(22, base + 1):                               # tapering body
            k = (y - 22) / (base - 22)
            half = int(11 + 5 * k)
            d.line([(20 - half, y), (19 + half, y)], fill=stone)
        tower = Image.new("RGBA", img.size)
        td = ImageDraw.Draw(tower)
        stones(td, 3, 22, 36, base, stone, rnd, course=6, block=8)
        mask = img.split()[3]
        img.paste(tower, (0, 0), mask)
        d = ImageDraw.Draw(img)
        d.rectangle([6, 16, 33, 22], fill=shade(stone, 1.05))       # the parapet and its merlons
        for x in range(6, 33, 7):
            d.rectangle([x, 11, x + 3, 16], fill=shade(stone, 1.05))
        d.rectangle([16, 80, 23, base], fill=hexc("#1a0e08"))       # door and arrow slits
        d.pieslice([16, 76, 23, 84], 180, 360, fill=hexc("#1a0e08"))
        for y in (40, 58):
            d.rectangle([19, y, 20, y + 6], fill=hexc("#1a0e08"))
        iron = hexc("#2a2226")                                     # the fire basket
        d.polygon([(12, 4), (27, 4), (24, 11), (15, 11)], fill=iron)
        for x in (14, 18, 22, 25):
            d.line([(x, 4), (x, 10)], fill=hexc("#4a3a3a"))
        tall = blank(40, 114)                                       # room above for the flames
        tall.alpha_composite(img, (0, 14))
        d = ImageDraw.Draw(tall)
        for i, c in enumerate(w.FIRE[::-1]):                        # outer red to white heart
            s_ = 8 - i * 2
            d.polygon([(19 - s_, 19), (17 + i, 2 + i * 3), (20, 8 + i * 2), (23 - i, 4 + i * 3), (20 + s_, 19)], fill=c)
        return tall, (4, 113)
    # Lowgate: the well
    img = blank(48, 58)
    d = ImageDraw.Draw(img)
    base = 57
    stone = hexc("#6a7286")
    ring = Image.new("RGBA", img.size)
    stones(ImageDraw.Draw(ring), 4, base - 16, 43, base, stone, rnd, course=4, block=7)
    d.ellipse([3, base - 20, 44, base - 12], fill=shade(stone, 1.15))   # the rim seen from a little above
    img.alpha_composite(ring.crop((0, base - 15, 48, base + 1)), (0, base - 15))
    d.ellipse([8, base - 19, 39, base - 14], fill=hexc("#120e18"))      # the dark water
    d.rectangle([7, 14, 9, base - 17], fill=wood)                       # posts and winch
    d.rectangle([38, 14, 40, base - 17], fill=wood)
    d.rectangle([9, 24, 38, 25], fill=wood_dk)
    d.line([(24, 25), (24, 34)], fill=hexc("#a89878"))
    d.rectangle([21, 34, 27, 39], fill=hexc("#6a4c30"))                # the bucket
    roof, roof_hi = hexc(p["roof"]), hexc(p["roof_hi"])
    d.polygon([(0, 16), (24, 2), (47, 16)], fill=roof)                 # the little blue roof
    for k, ry in enumerate(range(6, 16, 3)):
        half = (ry - 2) * 23 / 14
        d.line([(24 - half, ry), (24 + half, ry)], fill=shade(roof, 0.72))
    d.line([(0, 16), (24, 2)], fill=roof_hi, width=2)
    return img, (3, 57)


@flat_shaded
def salvage_altar():
    """A stone altar with a violet abyss flame: put gear on it and it breaks into scrap and crystals."""
    img = blank(40, 40)
    d = ImageDraw.Draw(img)
    glow(img, 20, 14, 18, hexc("#b46bff"), 0.45, 4)
    d.rectangle([6, 22, 34, 39], fill=hexc("#3a3448"))
    d.rectangle([3, 18, 37, 23], fill=hexc("#5a5270"))
    d.rectangle([12, 26, 28, 34], fill=hexc("#2a2438"))
    d.line([(14, 30), (26, 30)], fill=hexc("#b46bff"))
    for i, c in enumerate([hexc("#7a35c8"), hexc("#b46bff"), hexc("#f0dcff")]):
        s = 7 - i * 2
        d.polygon([(20 - s, 18), (20, 2 + i * 4), (20 + s, 18)], fill=c)
    return img, (3, 39)


def main():
    for k, (name, p) in enumerate(TOWNS.items()):
        L = w.shade_layers(layers(name, p, 300 + k * 11))
        folder = f"Towns/{name}"
        for n, im in L.items():
            w.save(im, f"{folder}/{n}.png")
        w.save(L["3_ground"].crop((0, 150, 36, H)), f"{folder}/ground_tile.png")
        for j, (nm, (wid, h)) in enumerate((("house_small", (46, 42)), ("house_large", (66, 50)))):
            spr, _ = house(wid, h, hexc(p["wall"]), hexc(p["seam"]), hexc(p["roof"]), hexc(p["roof_hi"]), hexc(p["window"]), p["tent"],
                           seed=k * 7 + j, sign=hexc(p["window"]) if j == 1 else None)
            w.save(spr, f"{folder}/{nm}.png")
        lm, _ = landmark(name, p)
        w.save(lm, f"{folder}/landmark.png")
        # Preview: the layers flattened with a house and the landmark.
        prev = Image.new("RGBA", (W, H))
        for n in ("0_sky", "1_far", "2_mid", "3_ground", "5_lights"):
            prev.alpha_composite(L[n])
        for j, (wid, h) in enumerate(((66, 50), (46, 42))):
            hs, _ = house(wid, h, hexc(p["wall"]), hexc(p["seam"]), hexc(p["roof"]), hexc(p["roof_hi"]), hexc(p["window"]), p["tent"],
                          seed=k * 7 + j, sign=hexc(p["window"]) if j == 0 else None)
            prev.alpha_composite(hs, (6 + j * 124, 150 - hs.height + 1))
        prev.alpha_composite(lm, (200, 150 - lm.height + 1))
        w.save(prev, f"Previews/town_{name}.png", 3)
    alt, _ = salvage_altar()
    w.save(alt, "Town/Objects/salvage_altar.png")
    print("towns done")


if __name__ == "__main__":
    main()
