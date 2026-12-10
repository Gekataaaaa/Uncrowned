"""
Zone bosses' move effects (2026-12-10, telegraph redesign: no glowing floor bands, see Docs/BossAttacks.md):
things the bosses throw or drop, and the magic circles of their spells. BossMoves.cs loads them as Bosses/Fx/<name>.
All centred on their canvas (the importer pivots Bosses/Fx/ at the centre), drawn facing right / falling down.

  web            Mother of Murmurs' Silk Snare, a whole web flung at the hero, her full height   2 frames (web_0, web_1)
  tear           Weeping Rain, a tear falling from above
  hook, link     The Jailer's hook and one link of its chain (Hook and Chain, Hook Flail)
  grate          Falling Grates, a short iron grate falling flat side down
  sound          Echo Wyrm's Sound Lance / Deafening Shriek, rings of sound                     2 frames
  stalactite     Cave-in, a rock spike falling point down
  ember          Falling Embers, a burning coal                                                 2 frames
  arrow          Garrison Volley, a ghost arrow (flies right; the game turns it)
  blade          Ser Halvard's Kingsguard Sweep, a crescent of light along the floor
  rock           the plain boss's Downpour
  fire<v>_<f>    a tongue of the Ashen Stag's burning trail (Antler Charge), v 0 taller / 1 short, 6 frames
  coals          the burning floor under them, a 16 x 5 tile
  circle<W>_open<f>, circle<W>_burst<f>   it opening (2 frames), its attack (6 frames: a soft eruption of light out of
                 it, tongues from a small one, all along the rim of a big one; canvas = circle + 112 px above)
  circle<W>_<f>  a magic circle seen on the floor, W px wide (29, 43, 62, 120, 174), 4 frames of the runes turning;
                 drawn in light greys, the game tints it in the boss's colour

Writes Assets/Resources/Art/Bosses/Fx/*.png and a x4 contact sheet Art/Previews/boss_fx.png (with the knight for scale).
Run:  python Tools/ArtGen/boss_fx.py
"""
import math
import os
import random
import numpy as np
from PIL import Image
from pixel import Canvas, hexc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Resources", "Art", "Bosses", "Fx")
PREVIEW = os.path.join(ROOT, "Art", "Previews", "boss_fx.png")
CIRCLES = (29, 43, 62, 120, 174)


def ramp(*hs):
    return [hexc(h) for h in hs]


SILK = ramp("#4a4660", "#8e8aa6", "#cfcbe0", "#f2f0fa")
TEAR = ramp("#1d3a5c", "#3f7fb8", "#7cc4ee", "#d8f4ff")
IRON = ramp("#2a2630", "#55505e", "#8a8494", "#c4bfcc")
RUST = ramp("#4a2a1e", "#7a4630", "#a8673e")
STONE = ramp("#2e2840", "#4f4766", "#776d92", "#a79cc4")
SOUND = ramp("#3c2f78", "#7a68d8", "#b4a6ff", "#ece6ff")
EMBER = ramp("#3a1a14", "#8a2c14", "#e0601c", "#ffb040", "#fff0a0")
GHOST = ramp("#2c3c5a", "#6886b0", "#a8c4e8", "#eef6ff")
GOLD = ramp("#6a4a14", "#b8862a", "#f0cc5a", "#fff4c0")
ROCK = ramp("#3a302c", "#645650", "#94847a", "#c2b4a8")


def outlined(c, col):
    c.outline(col)
    return c.img


def web(f):
    """A whole web flung flat at the hero, as tall as the spider (80 px, 5 units): no jumping it, roll through.
    Spokes from a knot, a spiral of sticky thread, torn strands trailing behind; frame 1 bellies with the flight."""
    w, h = 46, 80
    c = Canvas(w, h)
    cx, cy, rx, ry = 22.5, 39.5, 21, 38
    bow = 1.5 if f else 0.0                          # the middle sags back as it flies
    spokes = 14
    ends = []
    for i in range(spokes):
        a = 2 * math.pi * (i + 0.3) / spokes
        jag = 0.86 + 0.14 * ((i * 7) % 5) / 4       # uneven rim: a torn-off web, not a disc
        ends.append((cx + rx * jag * math.cos(a), cy + ry * jag * math.sin(a)))
        c.line([(cx - bow, cy), ends[-1]], SILK[1])
    for k in range(2, 11):                           # the spiral: thread between neighbouring spokes
        t = k / 10.5
        for i in range(spokes):
            j = (i + 1) % spokes
            p = lambda e: (cx - bow * (1 - t) + (e[0] - cx) * t, cy + (e[1] - cy) * t)
            p0, p1 = p(ends[i]), p(ends[j])
            mid = ((p0[0] + p1[0]) / 2 + (cx - (p0[0] + p1[0]) / 2) * 0.06, (p0[1] + p1[1]) / 2 + (cy - (p0[1] + p1[1]) / 2) * 0.06)
            col = SILK[3] if (k + i) % 5 == 0 else SILK[2]
            c.line([p0, mid, p1], col)
    c.ell(cx - 3 - bow, cy - 3, cx + 2 - bow, cy + 2, SILK[3])     # the knot
    rnd = random.Random(11 + f)
    for _ in range(5):                                # dew drops of sorrow on the threads
        a, k = rnd.uniform(0, 2 * math.pi), rnd.uniform(0.3, 0.8)
        c.px(round(cx + rx * k * math.cos(a)), round(cy + ry * k * math.sin(a)), TEAR[3])
    for y0 in (12, 30, 52, 68):                        # torn strands streaming behind (it flies right)
        y1 = y0 + (2 if f else -1)
        c.line([(4, y0), (0, y1)], SILK[1])
    return outlined(c, SILK[0])


def tear():
    c = Canvas(8, 12)
    c.poly([(3.5, 0), (6, 6), (1, 6)], TEAR[1])
    c.ell(1, 4, 6, 10, TEAR[1])
    c.ell(2, 5, 5, 9, TEAR[2])
    c.px(3, 6, TEAR[3]); c.px(3, 3, TEAR[2])
    return outlined(c, TEAR[0])


def hook():
    c = Canvas(14, 16)
    c.rect(2, 1, 5, 4, IRON[2])            # the eye the chain hangs from
    c.rect(3, 2, 4, 3, (0, 0, 0, 0))
    c.rect(3, 5, 4, 11, IRON[2])           # shank
    c.px(3, 6, IRON[3]); c.px(3, 7, IRON[3])
    for i, (x, y) in enumerate(((4, 12), (5, 13), (7, 13), (9, 12), (10, 11), (11, 10), (11, 8), (10, 7))):
        c.rect(x, y, x + 1, y + 1, IRON[2] if i < 5 else IRON[1])
    c.px(10, 6, IRON[3]); c.px(11, 7, IRON[2])   # the barb's point
    c.px(6, 12, RUST[2]); c.px(4, 9, RUST[1])
    return outlined(c, IRON[0])


def link():
    c = Canvas(7, 5)
    c.rect(1, 1, 5, 3, IRON[2])
    c.rect(2, 2, 4, 2, IRON[0])
    c.px(1, 1, IRON[3]); c.px(2, 1, IRON[3])
    return outlined(c, IRON[0])


def grate():
    w, h = 24, 26
    c = Canvas(w, h)
    for y in (2, h - 4):                   # top and bottom bands
        c.rect(1, y, w - 2, y + 1, IRON[1])
        c.line([(1, y), (w - 2, y)], IRON[2])
    for x in range(2, w - 2, 5):           # the bars with spikes at the bottom
        c.rect(x, 1, x + 1, h - 2, IRON[2])
        c.px(x, 2, IRON[3]); c.px(x, 3, IRON[3])
        c.px(x, h - 1, IRON[1]); c.px(x + 1, h - 1, IRON[1])
    rnd = random.Random(3)
    for _ in range(9):
        c.px(rnd.randrange(2, w - 2), rnd.randrange(2, h - 2), RUST[rnd.randrange(3)])
    return outlined(c, IRON[0])


def sound(f):
    c = Canvas(14, 22)
    for i, r in enumerate((5, 8, 11)):
        col = SOUND[3 - i] if f == 0 else SOUND[2 - min(i, 1)]
        for k in range(-60, 61, 6):
            a = math.radians(k)
            x = 2 + r * math.cos(a) - (1 if f else 0) * (i == 2)
            y = 10.5 + (r + 2) * math.sin(a)
            c.px(round(x), round(y), col)
            c.px(round(x) - 1, round(y), SOUND[1])
    return c.img


def stalactite():
    c = Canvas(14, 28)
    c.poly([(1, 0), (12, 0), (9, 14), (6.5, 27), (4, 14)], STONE[1])
    c.poly([(3, 0), (8, 0), (6.5, 20)], STONE[2])
    c.line([(4, 1), (6, 15)], STONE[3])
    c.px(9, 4, STONE[0]); c.px(8, 9, STONE[0]); c.px(3, 6, STONE[0])
    c.rect(1, 0, 12, 1, STONE[1])          # broken-off top
    return outlined(c, STONE[0])


def ember(f):
    c = Canvas(10, 14)
    c.ell(2, 7, 7, 12, EMBER[1])
    c.ell(3, 8, 6, 11, EMBER[2])
    c.px(4, 9, EMBER[3])
    flame = [(4, 6), (5, 5), (4, 4), (5, 3), (4, 2)] if f == 0 else [(5, 6), (4, 5), (5, 4), (4, 3), (5, 1)]
    for i, (x, y) in enumerate(flame):
        c.px(x, y, EMBER[3] if i < 2 else EMBER[2])
        if i < 3:
            c.px(x - 1 if f else x + 1, y, EMBER[2])
    c.px(4, 7, EMBER[4])
    return outlined(c, EMBER[0])


def arrow():
    c = Canvas(18, 7)
    c.line([(2, 3), (13, 3)], GHOST[2])
    c.poly([(13, 1), (17, 3), (13, 5)], GHOST[3])
    for x in (1, 3):                       # fletching
        c.px(x, 2, GHOST[1]); c.px(x, 4, GHOST[1]); c.px(x + 1, 1, GHOST[1]); c.px(x + 1, 5, GHOST[1])
    c.px(8, 3, GHOST[3])
    return outlined(c, GHOST[0])


def blade():
    w, h = 16, 26
    c = Canvas(w, h)
    for y in range(h):
        t = (y - h / 2 + 0.5) / (h / 2)
        x1 = 13 - 11 * t * t               # outer edge of the crescent
        x0 = x1 - 5 * (1 - abs(t)) - 1
        for x in range(int(x0), int(x1) + 1):
            k = (x - x0) / max(x1 - x0, 1)
            c.px(x, y, GOLD[1] if k < 0.35 else GOLD[2] if k < 0.8 else GOLD[3])
    return outlined(c, GOLD[0])


def rock():
    c = Canvas(12, 11)
    c.poly([(2, 3), (5, 1), (9, 2), (10, 6), (8, 9), (3, 9), (1, 6)], ROCK[1])
    c.poly([(3, 3), (5, 2), (8, 3), (7, 5), (4, 6)], ROCK[2])
    c.px(4, 3, ROCK[3]); c.px(5, 3, ROCK[3])
    return outlined(c, ROCK[0])


def circle(w, f):
    """A rune circle lying on the floor: two rings, runes between them, a star inside; 4 frames turn the runes."""
    rx = (w - 1) / 2
    ry = max(3, round(rx / 3.2))
    h = 2 * ry + 3
    c = Canvas(w, h)
    cx, cy = rx, ry + 1
    bright, mid, dim = hexc("#ffffff"), hexc("#d8d8e4", 230), hexc("#a8a8bc", 170)

    def ring(k, col, step=1):
        n = int(2 * math.pi * rx * k) * 2 + 16
        for i in range(0, n, step):
            a = 2 * math.pi * i / n
            c.px(round(cx + rx * k * math.cos(a)), round(cy + ry * k * math.sin(a)), col)
    ring(1.0, bright)
    ring(0.78, mid)
    # runes between the rings: short marks at even angles, turning with the frames
    n = max(6, int(w / 7))
    for i in range(n):
        a = 2 * math.pi * (i + f / 4) / n
        k = 0.89
        x, y = cx + rx * k * math.cos(a), cy + ry * k * math.sin(a)
        c.px(round(x), round(y), bright)
        if w >= 43:
            c.px(round(x) + (1 if i % 2 else -1), round(y), mid)
            if i % 3 == 0:
                c.px(round(x), round(y) - 1, mid)
    # inner star: a pentagram squashed to the floor, turning the other way
    pts = [(cx + rx * 0.7 * math.cos(-math.pi / 2 + 4 * math.pi * j / 5 - f * math.pi / 10),
            cy + ry * 0.7 * math.sin(-math.pi / 2 + 4 * math.pi * j / 5 - f * math.pi / 10)) for j in range(6)]
    for p, q in zip(pts, pts[1:]):
        c.line([p, q], dim)
    c.px(round(cx), round(cy), bright)
    return c.img


FIRE_FRAMES = 6


def floor_fire(f, v):
    """One tongue of the Ashen Stag's burning trail, variant v (0 taller, 1 short), frame f of FIRE_FRAMES: a pixel
    flame in the ember ramp that sways side to side, swells and shrinks, and throws its tip off as a spark now and
    then; its bottom row sits on the coals. Canvas 12 x 16 (both variants, so they share a pivot)."""
    w, h = 12, 16
    full = (16, 11)[v]
    rnd = random.Random(31 + v)
    phase = rnd.uniform(0, 6.28)
    a = 2 * math.pi * f / FIRE_FRAMES
    grow = 0.82 + 0.18 * math.sin(a * 2 + phase)               # swells and shrinks twice a loop
    tall = max(5, round(full * grow))
    c = Canvas(w, h)
    for y in range(h - tall, h):
        u = (h - 1 - y) / (tall - 1)                            # 0 at the bottom, 1 at the tip
        sway = math.sin(u * 4 + a + phase) * 2.2 * u ** 1.3      # the tip whips more than the base
        half = 4.4 * (1 - u) ** 0.75 + 0.3
        for x in range(w):
            d = abs(x + 0.5 - (w / 2 + sway)) / half
            if d > 1:
                continue
            k = (1 - d) * (1 - u * 0.65)
            col = EMBER[4] if k > 0.7 else EMBER[3] if k > 0.42 else EMBER[2] if k > 0.18 else EMBER[1]
            c.px(x, y, col)
    # a spark torn off the tip, rising over the next frames
    lift = (f + v * 3) % FIRE_FRAMES
    if lift < 3:
        sx = round(w / 2 + math.sin(a + phase) * 2.5)
        sy = h - tall - 1 - lift * 2
        if sy >= 0:
            c.px(sx, sy, EMBER[3] if lift < 2 else EMBER[2])
            if lift == 0 and sy + 1 < h:
                c.px(sx, sy + 1, EMBER[2])
    return c.img


def coals():
    """The burning floor under the flames: a 16 x 5 tile of glowing coals and ash, repeated along the trail."""
    c = Canvas(16, 5)
    rnd = random.Random(5)
    for x in range(16):
        top = 2 + (1 if rnd.random() < 0.35 else 0)
        for y in range(top, 5):
            c.px(x, y, EMBER[1] if y > top else EMBER[0])
    for _ in range(9):
        x, y = rnd.randrange(16), rnd.randrange(2, 5)
        c.px(x, y, EMBER[3] if rnd.random() < 0.4 else EMBER[2])
    c.px(4, 3, EMBER[4]); c.px(11, 4, EMBER[4])
    return c.img


def circle_open(w, f):
    """The circle drawing itself: frame 0 the outer ring only at half size, frame 1 both rings at 80%."""
    full = circle(w, 0)
    k = (0.5, 0.8)[f]
    small = full.resize((max(3, round(w * k) | 1), max(3, round(full.height * k) | 1)), Image.NEAREST)
    out = Image.new("RGBA", full.size, (0, 0, 0, 0))
    out.alpha_composite(small, ((w - small.width) // 2, (full.height - small.height) // 2))
    return out


BURST_H = 112   # the eruption rises up to 7 units above the floor
BURST_FRAMES = 6


def burst(w, f):
    """The attack of a magic circle `w` wide, frame f of BURST_FRAMES: a short eruption out of it, soft and smooth
    (alpha falls off gradually, no hard bands): tongues of light burst up swaying, detach and rise, thin out and are
    gone; a soft glow sits on the circle at the start. A small circle (a strike on one spot) erupts from its inner
    ring; a big ring round the boss erupts all along its rim. Light greys, the game tints it like the circle.
    The canvas is the circle's own height plus BURST_H above it: its bottom rows hold the circle's ellipse."""
    rx = (w - 1) / 2
    ry = max(3, round(rx / 3.2))
    ch = 2 * ry + 3
    h = ch + BURST_H
    cx, cy = rx, BURST_H + ry + 1
    alpha = np.zeros((h, w))
    xs = np.arange(w)[None, :] + 0.5
    ys = np.arange(h)[:, None] + 0.5
    # where the eruption is in its life: the tongues' bottom (lo) and top (hi) as shares of their height, and strength
    lo = (0.0, 0.0, 0.05, 0.25, 0.5, 0.72)[f]
    hi = (0.5, 0.85, 1.05, 1.05, 1.05, 1.05)[f]
    power = (0.9, 1.0, 0.95, 0.75, 0.5, 0.25)[f]
    rnd = random.Random(w * 7)
    if w <= 62:
        n = 5
        roots = [(cx + rnd.uniform(-0.45, 0.45) * rx, cy + rnd.uniform(-0.3, 0.3) * ry) for _ in range(n)]
        roots[0] = (cx, cy)
        tall = [BURST_H * rnd.uniform(0.7, 1.0) for _ in range(n)]
        tall[0] = BURST_H
        widths = [rx * rnd.uniform(0.18, 0.3) for _ in range(n)]
        widths[0] = rx * 0.38
    else:
        n = int(w / 6)
        roots, tall, widths = [], [], []
        for i in range(n):
            t = 2 * math.pi * (i + rnd.uniform(-0.3, 0.3)) / n
            roots.append((cx + rx * 0.92 * math.cos(t), cy + ry * 0.92 * math.sin(t)))
            tall.append(BURST_H * rnd.uniform(0.35, 0.75))
            widths.append(rnd.uniform(1.6, 2.8))
    for (x0, y0), H, sig, ph in zip(roots, tall, widths, [rnd.uniform(0, 6.28) for _ in roots]):
        u = (y0 - ys) / H                                   # 0 at the root, 1 at the tip
        inside = (u > lo - 0.08) & (u < hi + 0.08)
        # soft ends: fade in above lo and out below hi
        ends = np.clip((u - lo) / 0.08 + 1, 0, 1) * np.clip((hi - u) / 0.2, 0, 1) ** 0.7
        sway = np.sin(u * 7 + ph + f * 0.9) * (1.5 + sig * 0.6) * u     # curling more as it rises
        width = sig * (1.0 - 0.65 * np.clip(u, 0, 1)) + 0.4
        prof = np.exp(-((xs - x0 - sway) / width) ** 2)
        a = prof * np.clip(1 - u, 0, 1) ** 0.8 * ends * inside * power
        alpha = np.maximum(alpha, a) + a * 0.25             # overlapping tongues brighten a little
    if f < 3 and w <= 62:                                    # the glow on the circle as it bursts
        g = np.exp(-(((xs - cx) / (rx * 0.42)) ** 2 + ((ys - cy) / (ry * 1.2 + 1)) ** 2)) * (0.6, 0.5, 0.25)[f]
        g *= np.clip(np.minimum(xs, w - xs) / 4, 0, 1)            # never cut off by the canvas edge
        alpha = np.maximum(alpha, g)
    alpha = np.clip(alpha, 0, 1)
    img = np.zeros((h, w, 4), dtype=np.uint8)
    core = np.clip((alpha - 0.45) / 0.45, 0, 1)             # bright middles go white, the rest pale grey
    for i, (lo_c, hi_c) in enumerate(((196, 255), (196, 255), (214, 255))):
        img[..., i] = (lo_c + (hi_c - lo_c) * core).astype(np.uint8)
    img[..., 3] = (alpha * 235).astype(np.uint8)
    img[alpha < 0.03] = 0
    return Image.fromarray(img, "RGBA")


def sprites():
    out = {"tear": tear(), "hook": hook(), "link": link(), "grate": grate(), "stalactite": stalactite(),
           "arrow": arrow(), "blade": blade(), "rock": rock()}
    for f in range(2):
        out[f"web_{f}"] = web(f)
        out[f"sound_{f}"] = sound(f)
        out[f"ember_{f}"] = ember(f)
    for f in range(FIRE_FRAMES):
        for v in range(2):
            out[f"fire{v}_{f}"] = floor_fire(f, v)
    out["coals"] = coals()
    for w in CIRCLES:
        for f in range(4):
            out[f"circle{w}_{f}"] = circle(w, f)
        for f in range(BURST_FRAMES):
            out[f"circle{w}_burst{f}"] = burst(w, f)
        for f in range(2):
            out[f"circle{w}_open{f}"] = circle_open(w, f)
    return out


def preview(imgs):
    """x4 contact sheet on the arena dusk colour, the knight's idle beside for scale; circles tinted in boss colours."""
    knight = None
    kp = os.path.join(ROOT, "Assets", "Resources", "Art", "Hero", "knight_angry_idle0.png")
    if os.path.exists(kp):
        knight = Image.open(kp).convert("RGBA")
    tints = [hexc("#73e6ff"), hexc("#d959ff"), hexc("#80f2d9"), hexc("#ff8040"), hexc("#ffd966")]
    items = [(n, im) for n, im in imgs.items() if not n.startswith("circle") or n.endswith("_0") or "burst1" in n]
    pad, row_h = 6, 0
    rows, row, x = [], [], 0
    for n, im in items:
        if x + im.width > 260 and row:
            rows.append(row); row, x = [], 0
        row.append((n, im)); x += im.width + pad
    rows.append(row)
    heights = [max(im.height for _, im in r) + pad for r in rows]
    W = 270 + (knight.width if knight else 0)
    sheet = Image.new("RGBA", (W, sum(heights) + pad), hexc("#2a2638"))
    y, ti = pad, 0
    for r, hgt in zip(rows, heights):
        x = pad
        for n, im in r:
            if n.startswith("circle"):
                px = im.load()
                tint = tints[ti % len(tints)]; ti += 1
                im = im.copy(); pt = im.load()
                for yy in range(im.height):
                    for xx in range(im.width):
                        p = px[xx, yy]
                        if p[3]:
                            pt[xx, yy] = (p[0] * tint[0] // 255, p[1] * tint[1] // 255, p[2] * tint[2] // 255, p[3])
            sheet.alpha_composite(im, (x, y + hgt - pad - im.height))
            x += im.width + pad
        y += hgt
    if knight:
        sheet.alpha_composite(knight, (272, sheet.height - knight.height))
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(PREVIEW)


def main():
    os.makedirs(OUT, exist_ok=True)
    imgs = sprites()
    for n, im in imgs.items():
        im.save(os.path.join(OUT, f"{n}.png"))
    preview(imgs)
    print(len(imgs), "sprites ->", OUT)


if __name__ == "__main__":
    main()
