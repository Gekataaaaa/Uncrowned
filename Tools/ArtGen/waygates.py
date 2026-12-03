"""
The way out of a town or a location: a cut-stone arch with a veil of light in it (Core/Waygate.cs brings it to life).

  Assets/Resources/Art/Transitions/waygate_<look>.png   the arch; looks: abyss, ash, kingdom and the four towns
  Assets/Resources/Art/Transitions/waygate_veil_0..5    the swirling veil, white, tinted in the game
  Assets/Resources/Art/Transitions/waygate_runes        the carved runes, white, tinted in the game
  Art/Previews/waygates.png

Every picture is 96x100 with its foot at (48, 99). Run:  python Tools/ArtGen/waygates.py
"""
import math
import random
from PIL import Image, ImageDraw
from pixel import hexc
import lighting
import world as w
from towns import shade, stones

W, H, CX, BASE = 96, 100, 48, 99
IN, OUT_R, SPRING = 17, 29, BASE - 52   # half width of the opening, of the arch, and where the arch starts to curve

LOOKS = {   # stone, trim, jewel, has lanterns on brackets (towns)
    "abyss": ("#4c4464", "#6e6490", "#b46bff", False),
    "ash": ("#574842", "#7c655a", "#ff9a4a", False),
    "kingdom": ("#7e7c8e", "#c8a24e", "#7fb4f0", False),
    "lastlight": ("#564a4c", "#846a52", "#ffb860", True),
    "gallows": ("#4e455c", "#776a88", "#6fe6d8", True),
    "cinder": ("#5a4a44", "#8a5a3a", "#ff8a3a", True),
    "lowgate": ("#626a7e", "#b8964e", "#7fb4f0", True),
}


def ring(x, y):
    """Distance from the arch's centre line (above the spring), or sideways from it (below)."""
    return math.hypot(x - CX, y - SPRING) if y < SPRING else abs(x - CX)


def arch(look):
    stone, trim, jewel, lanterns = LOOKS[look]
    stone, trim, jewel = hexc(stone), hexc(trim), hexc(jewel)
    dark, joint = shade(stone, 0.35), shade(stone, 0.6)
    rnd = random.Random(look)
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    stones(d, CX - OUT_R, SPRING, CX - IN - 1, BASE, stone, rnd, course=8, block=12)
    stones(d, CX + IN + 1, SPRING, CX + OUT_R, BASE, stone, rnd, course=8, block=12)
    px = img.load()
    for y in range(0, SPRING):                       # voussoirs
        for x in range(W):
            r = ring(x, y)
            if IN < r <= OUT_R + 0.4:
                a = math.atan2(SPRING - y, x - CX) / math.pi * 11
                edge = min(a % 1, 1 - a % 1) * math.pi / 11 * r < 0.5
                k = 0.88 + (hash((look == "", int(a) * 7919)) % 5) * 0.06
                c = joint if edge else shade(stone, k * (1.18 if r > OUT_R - 1.2 else 1.0))
                px[x, y] = c
    for y in range(H):                                # inner reveal (depth) and the trim along it
        for x in range(W):
            r = ring(x, y)
            if px[x, y][3] and r <= IN + 2.2:
                px[x, y] = dark
            elif px[x, y][3] and IN + 3.0 < r <= IN + 4.1:
                px[x, y] = trim
    for y in range(SPRING, BASE):                      # courses the joints left empty
        for x in (*range(CX - OUT_R, CX - IN), *range(CX + IN + 1, CX + OUT_R + 1)):
            if not px[x, y][3]:
                px[x, y] = joint
    for s in (-1, 1):                                 # plinths, imposts
        x0, x1 = sorted((CX + s * (IN + 1), CX + s * (OUT_R + 3)))
        d.rectangle([x0, BASE - 8, x1, BASE], fill=shade(stone, 0.9))
        d.line([(x0, BASE - 8), (x1, BASE - 8)], fill=shade(stone, 1.35))
        d.rectangle([x0, SPRING - 1, x1, SPRING + 3], fill=shade(stone, 1.05))
        d.line([(x0, SPRING - 1), (x1, SPRING - 1)], fill=trim)
        d.line([(x0, SPRING + 4), (x1, SPRING + 4)], fill=dark)
    ky = SPRING - OUT_R                               # keystone with a jewel, and a little crown of spikes
    d.polygon([(CX - 7, ky - 4), (CX + 7, ky - 4), (CX + 5, ky + 12), (CX - 5, ky + 12)], fill=shade(stone, 1.15), outline=dark)
    for x, hh in ((-6, 6), (0, 10), (6, 6)):
        d.polygon([(CX + x - 2, ky - 4), (CX + x, ky - 4 - hh), (CX + x + 2, ky - 4)], fill=trim)
    d.polygon([(CX, ky - 1), (CX + 3, ky + 4), (CX, ky + 9), (CX - 3, ky + 4)], fill=jewel, outline=dark)
    d.point((CX - 1, ky + 2), fill=hexc("#ffffff"))
    for _ in range(9):                                # moss, soot and chips
        x, y = rnd.choice((-1, 1)) * rnd.randint(IN + 5, OUT_R) + CX, rnd.randint(SPRING + 8, BASE - 10)
        d.line([(x, y), (x + rnd.randint(-1, 1), y + rnd.randint(1, 3))], fill=joint)
    img = lighting.shade_flat(img, skip=(jewel, trim))
    if lanterns:                                      # iron brackets fixed to the pillars, a lantern on each
        d = ImageDraw.Draw(img)
        iron, hi = hexc("#2c2830"), hexc("#5a5460")
        for s in (-1, 1):
            x0, x1 = CX + s * OUT_R, CX + s * (OUT_R + 11)
            y = SPRING + 10
            d.line([(x0, y), (x1, y)], fill=hi)
            d.line([(x0, y + 1), (x1, y + 1)], fill=iron)
            d.line([(x0, y + 8), (x0 + s * 7, y + 1)], fill=iron)
            d.rectangle([min(x0, x0 - s), y - 2, max(x0, x0 - s), y + 9], fill=iron)
            lx = x1 - s
            d.line([(lx, y + 2), (lx, y + 4)], fill=hi)
            d.rectangle([lx - 3, y + 5, lx + 3, y + 13], fill=iron)
            d.rectangle([lx - 1, y + 7, lx + 1, y + 11], fill=hexc("#ffc46b"))
            d.line([(lx - 2, y + 5), (lx + 2, y + 5)], fill=hi)
    return img


def veil(f, n=6):
    """Light turning into a distance, brightest in the middle: four flat steps of alpha, white."""
    img = Image.new("RGBA", (W, H))
    px = img.load()
    cy = BASE - 34
    t = f / n * math.tau
    for y in range(H):
        for x in range(W):
            if ring(x, y) > IN or y > BASE:
                continue
            dx, dy = (x - CX) / IN, (y - cy) / 36
            r = math.hypot(dx, dy)
            a = math.atan2(dy, dx)
            s = math.sin(2 * a + 5.5 * r - t) * 0.5 + math.sin(3 * a - 9 * r + t) * 0.28   # whole turns: loops
            v = 1.0 - r * 0.75 + s * 0.32 + (0.1 if ring(x, y) > IN - 1.2 else 0)
            step = 0 if v < 0.2 else 1 if v < 0.48 else 2 if v < 0.8 else 3
            px[x, y] = (255, 255, 255, (54, 96, 150, 225)[step])
    return img


def runes():
    img = Image.new("RGBA", (W, H))
    d = ImageDraw.Draw(img)
    glyphs = [[(0, 0, 0, 5), (0, 0, 3, 2), (0, 4, 3, 2)], [(0, 0, 3, 5), (3, 0, 0, 5)], [(2, 0, 2, 5), (0, 2, 2, 0), (2, 0, 4, 2)],
              [(0, 0, 3, 0), (3, 0, 0, 5), (0, 5, 3, 5)], [(0, 0, 0, 5), (3, 0, 3, 5), (0, 2, 3, 3)], [(1, 0, 3, 2), (3, 2, 0, 5)]]
    mid = (IN + 4 + OUT_R) / 2
    spots = [(CX + s * mid, SPRING + 10 + k * 11) for s in (-1, 1) for k in range(3)]
    spots += [(CX + math.cos(math.radians(a)) * mid, SPRING - math.sin(math.radians(a)) * mid) for a in (20, 48, 132, 160)]
    for i, (x, y) in enumerate(spots):
        for x0, y0, x1, y1 in glyphs[i % len(glyphs)]:
            ox, oy = round(x) - 1, round(y) - 2
            d.line([(ox + x0, oy + y0), (ox + x1, oy + y1)], fill=(255, 255, 255, 255))
    return img


def main():
    v, rn = [veil(f) for f in range(6)], runes()
    for f, im in enumerate(v):
        w.save(im, f"Transitions/waygate_veil_{f}.png")
    w.save(rn, "Transitions/waygate_runes.png")
    prev = Image.new("RGBA", (W * len(LOOKS), H + 8), hexc("#17131f"))
    for i, look in enumerate(LOOKS):
        a = arch(look)
        w.save(a, f"Transitions/waygate_{look}.png")
        jewel = Image.new("RGBA", (W, H), hexc(LOOKS[look][2]))
        for layer in (v[i % 6], rn):
            j = jewel.copy()
            j.putalpha(layer.split()[3])
            prev.alpha_composite(j, (i * W, 4)) if layer is not rn else None
        prev.alpha_composite(a, (i * W, 4))
        j = jewel.copy()
        j.putalpha(rn.split()[3])
        prev.alpha_composite(j, (i * W, 4))
    w.save(prev, "Previews/waygates.png", 3)
    print("waygates done")


if __name__ == "__main__":
    main()
