"""
King Aurelian's move effects, redrawn 2026-12-11 for the new king (king_art.py): his crimson and gold, the same soft
light as the zone bosses' fx (boss_fx.py) for spells, pixel shapes with an outline for solid things.
Never in the body frames (rule: no projectiles in boss animations); KingBoss.cs places them.

  smash_<f>      Sceptre Smash: the sceptre's blow cracks the floor, gold sparks and dust, a shock of dust and stone
                 runs along the floor over the hit (0.75..6.6 units ahead). Drawn facing right, the blow at the
                 canvas centre (pivot bottom-centre), 5 frames.
  floor_eye_<f>  Edict of the Eye: a royal circle on the floor under the hero, a crimson eye opening in it.
                 0 = the circle opening, 1 = full, eye open. Centre row on the ground line (KingBoss lift = h / 2).
  pillar_<f>     Edict: the pillar of gold light out of the eye, 4 frames (thin, full, wide and fading, last wisp).
                 About 29 px across at full: the 2.7-unit hit span. Bottom on the ground (lift 1.5).
  wave_<f>       Crimson Sweep: a crimson crescent of light that flies at head height, faces left (the game flips it),
                 2 frames flickering, 30 px tall; KingBoss sets its bottom 10 px above the floor, its middle at the head (roll through it).
  guard_light    Royal Guard: the shaft of gold light where a halberdier steps in.
  dome_<kind>_<f>  Mirror Dome (phase 1, KingBoss.Reflect): the gold glass bell over the king, 152 x 142, its middle
                 20 px ahead of his body; open 3, loop 4, hit 2 (a blow thrown back), end 3 frames.
  bolt_<v>, reflect_spark_<f>   the thrown-back blow: lightning from the orb to the hero (3 variants, 96 x 25, both
                 ends on the middle row: the game stretches it so its end is on the hero), a star on him.

Writes Assets/Resources/Art/Bosses/KingAurelian/fx/ and Art/Bosses/KingAurelian/fx/, plus a x4 preview with the
king's smash frame and the knight for scale: Art/Previews/king_fx.png.
Run:  python Tools/ArtGen/king_fx.py   (optional argument: another output folder, for previews)
"""
import math
import os
import random
import sys
import numpy as np
from PIL import Image
from pixel import Canvas, hexc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GAME = os.path.join(ROOT, "Assets", "Resources", "Art", "Bosses", "KingAurelian", "fx")
ART = os.path.join(ROOT, "Art", "Bosses", "KingAurelian", "fx")
PREVIEW = os.path.join(ROOT, "Art", "Previews", "king_fx.png")


def ramp(*hs):
    return [hexc(h) for h in hs]


# the king's own ramps (king_art.py CRIM, GOLD, EYE), the floor's dust in the arena's grey-violet stone
CRIM = ramp("#5c1a2e", "#8c2a3c", "#b8404c", "#de6a6a")
GOLD = ramp("#8a5a1c", "#c48e2a", "#eec04a", "#fff0a0")
EYE = ramp("#5a0a1a", "#a8182e", "#e8344c", "#ffb0b8")
DUST = ramp("#3a3448", "#5e5670", "#8a8098", "#b4aac0")
OUTL = hexc("#2a0e18")


def soft(alpha, lo, hi, a_max=235):
    """A soft-light sprite from an alpha field: dim parts in colour `lo`, bright middles towards `hi`."""
    alpha = np.clip(alpha, 0, 1)
    h, w = alpha.shape
    img = np.zeros((h, w, 4), dtype=np.uint8)
    core = np.clip((alpha - 0.4) / 0.5, 0, 1)
    for i in range(3):
        img[..., i] = (lo[i] + (hi[i] - lo[i]) * core).astype(np.uint8)
    img[..., 3] = (alpha * a_max).astype(np.uint8)
    img[alpha < 0.04] = 0
    return Image.fromarray(img, "RGBA").copy()


# ---- Sceptre Smash ---------------------------------------------------------------------------------------------
SMASH_W, SMASH_H = 224, 44
SMASH_REACH = 104          # px ahead of the blow where the shock dies (6.6 units of hit)


def smash(f):
    """Frame f of 5: 0 the blow (flash, sparks up, cracks), 1-3 the shock runs along the floor, 4 dust settles."""
    c = Canvas(SMASH_W, SMASH_H)
    ox, fy = SMASH_W // 2, SMASH_H - 1          # the blow, the floor row
    rnd = random.Random(31)
    # cracks in the floor from the blow, glowing gold, growing then cooling
    crack_len = (18, 30, 36, 36, 36)[f]
    heat = (3, 3, 2, 1, 0)[f]
    for side, n in ((1, 3), (-1, 2)):
        for k in range(n):
            x, y = ox, fy
            seg = random.Random(k * 7 + (side > 0))
            length = crack_len * (1.0 if k == 0 else 0.55) * (1 if side > 0 else 0.5)
            for s in range(int(length)):
                x += side
                if seg.random() < 0.35:
                    y = max(fy - 2, min(fy, y + seg.choice((-1, 1))))
                t = s / max(length, 1)
                col = GOLD[min(3, max(0, heat - int(t * 2)))] if heat else DUST[0]
                c.px(x, y, col)
    # the flash and sparks of the blow
    if f <= 1:
        r = (7, 4)[f]
        for yy in range(-r, 1):
            for xx in range(-r - 3, r + 4):
                if (xx / (r + 3)) ** 2 + (yy / r) ** 2 <= 1:
                    c.px(ox + xx, fy + yy, GOLD[3] if (xx / (r + 3)) ** 2 + (yy / r) ** 2 < 0.35 else GOLD[2])
        sp = random.Random(5)
        for k in range(9):
            a = math.radians(sp.uniform(20, 160))
            d = sp.uniform(6, 16) * (1 + f * 0.8)
            x, y = ox + math.cos(a) * d * 1.3, fy - math.sin(a) * d
            c.px(int(x), int(y), GOLD[3] if f == 0 else GOLD[2])
            if f == 0:
                c.px(int(x - math.cos(a)), int(y + math.sin(a)), GOLD[1])
    # the shock: a low crest of dust and thrown stones running ahead
    if 1 <= f <= 4:
        front = ox + (0, 34, 72, SMASH_REACH, SMASH_REACH)[f]
        tail = ox + (0, 6, 30, 66, 96)[f]
        crest = (0, 9, 8, 6, 3)[f]
        for x in range(tail, front + 1):
            t = (x - tail) / max(front - tail, 1)             # 0 tail, 1 front
            hgt = crest * (0.35 + 0.65 * math.sin(t * math.pi * 0.95)) if f < 4 else crest * 0.6
            hgt *= 1 + 0.25 * math.sin(x * 0.9)
            for y in range(int(fy - hgt), fy + 1):
                u = (fy - y) / max(hgt, 1)
                col = DUST[3] if (u > 0.7 and t > 0.6) else DUST[2] if u > 0.35 else DUST[1]
                if f == 4 and (x + y) % 2:
                    continue
                c.px(x, y, col)
        st = random.Random(f * 13)
        if f < 4:
            for k in range(6):
                x = st.randint(max(tail, front - 30), front)
                y = fy - crest - st.randint(2, 7)
                c.px(x, y, DUST[2]); c.px(x + 1, y, DUST[1]); c.px(x, y + 1, DUST[1])
            # the shockwave: a low gold arc over the floor from the blow to the front, thinning as it spreads
            rx, ry = front - ox, max(4, (front - ox) / 6)
            n = int(rx * 3)
            for k in range(n + 1):
                t = math.pi * k / n
                x, y = ox + rx * math.cos(t), fy - ry * math.sin(t)
                if x < ox + 3:
                    continue
                if f == 3 and k % 3 == 0:
                    continue
                c.px(round(x), round(y), GOLD[(3, 2, 1)[f - 1]])
                if f == 1:
                    c.px(round(x), round(y) + 1, GOLD[1])
            # a gold glint at the front of the shock
            c.px(front, fy - 1, GOLD[2]); c.px(front - 1, fy - 2, GOLD[2]); c.px(front + 1, fy, GOLD[3])
    return c.img


# ---- Edict of the Eye -------------------------------------------------------------------------------------------
EYE_W, EYE_H = 53, 15


def floor_eye(f):
    """The royal circle seen on the floor: two gold rings, crown points round the outer one, a crimson eye inside.
    f 0: the inner ring only, eye shut (a slit); f 1: everything, eye open."""
    c = Canvas(EYE_W, EYE_H)
    cx, cy = (EYE_W - 1) / 2, (EYE_H - 1) / 2

    def ring(rx, ry, col):
        n = int(2 * math.pi * rx * 1.5)
        for k in range(n):
            t = 2 * math.pi * k / n
            c.px(round(cx + rx * math.cos(t)), round(cy + ry * math.sin(t)), col)

    if f == 0:
        ring(14, 3.5, GOLD[1])
        for x in range(-5, 6):
            c.px(round(cx + x), round(cy), EYE[1])
        return c.img
    ring(25, 6.5, GOLD[2])
    ring(19, 5, GOLD[1])
    for k in range(10):                               # crown points between the rings
        t = 2 * math.pi * (k + 0.5) / 10
        x, y = cx + 22 * math.cos(t), cy + 5.75 * math.sin(t)
        c.px(round(x), round(y), GOLD[3] if math.sin(t) > 0 else GOLD[2])
    # the eye: an almond of crimson, the iris and a pale glint
    for x in range(-11, 12):
        hh = 3.2 * (1 - (x / 11.5) ** 2)
        for y in range(-int(hh), int(hh) + 1):
            edge = abs(y) >= int(hh)
            c.px(round(cx + x), round(cy + y), EYE[0] if edge else EYE[1])
    for x in range(-2, 3):
        for y in range(-2, 3):
            if x * x + y * y * 1.6 <= 5:
                c.px(round(cx + x), round(cy + y), EYE[2])
    c.px(round(cx), round(cy), OUTL)
    c.px(round(cx - 1), round(cy - 1), EYE[3])
    return c.img


PILLAR_W, PILLAR_H = 33, 180


def pillar(f):
    """Gold light from the floor up: a white-hot core, gold round it, fading towards the top; a glow on the floor and
    motes rising in it. Half-width and strength per frame."""
    half, power, top = ((3, 0.95, 1.0), (13, 1.0, 1.0), (10, 0.75, 0.7), (4, 0.45, 0.45))[f]
    xs = np.arange(PILLAR_W)[None, :] + 0.5
    ys = np.arange(PILLAR_H)[:, None] + 0.5
    cx = PILLAR_W / 2
    u = 1 - ys / PILLAR_H                                       # 0 at the floor, 1 at the top
    sway = np.sin(u * 9 + f) * 0.8
    d = np.abs(xs - cx - sway)
    body = np.exp(-(d / half) ** 2.5) * power * np.clip(1 - (u / top) ** 2, 0, 1)
    core = np.exp(-(d / (half * 0.35 + 0.5)) ** 2) * power * np.clip(1 - (u / top) ** 1.5, 0, 1)
    base = np.exp(-(((xs - cx) / (half + 5)) ** 2 + ((ys - PILLAR_H + 1.5) / 2.5) ** 2)) * power
    alpha = np.clip(np.maximum(np.maximum(body * 0.75, core), base), 0, 1)
    img = soft(alpha, GOLD[2], (255, 252, 236), 255)
    px = img.load()
    rnd = random.Random(40 + f)
    for k in range(12 if f < 3 else 5):                         # motes
        x = int(cx + rnd.uniform(-half - 3, half + 3))
        y = rnd.randint(int(PILLAR_H * (1 - top * 0.9)), PILLAR_H - 8)
        if 0 <= x < PILLAR_W:
            px[x, y] = (*GOLD[3][:3], 255)
    return img


# ---- Crimson Sweep ----------------------------------------------------------------------------------------------
def wave(f):
    """A crescent standing on the floor, its belly forward (left): crimson body, gold-hot edge, flame licks behind."""
    w, h = 30, 30
    c = Canvas(w, h)
    rnd = random.Random(70 + f)
    for y in range(2, h):
        t = (y - (h + 1) / 2) / ((h - 2) / 2)                 # -1 top .. 1 floor
        t = max(-1, min(1, t))
        x0 = 4 + 12 * t * t                                   # the leading edge (left)
        thick = 8 * (1 - abs(t)) ** 0.7 + 1.5
        for x in range(int(x0), int(x0 + thick) + 1):
            k = (x - x0) / max(thick, 1)
            col = GOLD[3] if k < 0.15 else GOLD[2] if k < 0.3 else CRIM[3] if k < 0.55 else CRIM[2] if k < 0.8 else CRIM[1]
            c.px(x, y, col)
        # flame licks trailing behind (right), flickering per frame
        if abs(t) < 0.85 and rnd.random() < 0.6:
            lx = int(x0 + thick) + 1
            for x in range(lx, lx + rnd.randint(2, 6)):
                c.px(x, y, CRIM[1] if (x - lx) > 1 else CRIM[2])
    c.outline(OUTL)
    return c.img


def guard_light():
    """A shaft of gold light 11 px wide, brighter at the floor, with a few motes."""
    w, h = 11, 96
    xs = np.arange(w)[None, :] + 0.5
    ys = np.arange(h)[:, None] + 0.5
    u = 1 - ys / h
    alpha = np.exp(-((xs - w / 2) / 3.2) ** 2) * (0.85 - 0.6 * u)
    img = soft(alpha, GOLD[1], GOLD[3], 220)
    px = img.load()
    rnd = random.Random(9)
    for k in range(6):
        px[rnd.randint(2, w - 3), rnd.randint(8, h - 10)] = (*GOLD[3][:3], 255)
    return img


# ---- Mirror Dome ----------------------------------------------------------------------------------------------
DOME_W, DOME_H = 152, 142
DOME_RX, DOME_RY = 72, 136          # a bell over the king (his frames span 59 px ahead, 38 behind, 125 up, the orb
DOME_SHAPE = 2.6                    # 59 ahead and 125 up): a superellipse, steeper sides than an ellipse
DOME_AHEAD = 20                     # its middle this many px ahead of the king's body


def dome(kind, f):
    """The Mirror Dome round the king, seen from the side: a gold glass half-ellipse, bright at the rim and faint in
    the middle (like glass seen edge-on), faint diamond panes of mirror, a sheen sweeping across, glints on the rim,
    a glowing seam where it stands on the floor. kind: "open" (3 frames, rising out of the floor), "loop" (4 frames,
    the sheen moves), "hit" (2 frames, the whole dome flares: a blow was thrown back), "end" (3 frames, fading out
    with motes). Centred on the canvas, bottom on the floor (pivot bottom-centre)."""
    xs = np.arange(DOME_W)[None, :] + 0.5
    ys = np.arange(DOME_H)[:, None] + 0.5
    cx, fy = DOME_W / 2, DOME_H - 2.5
    grow = {"open": (0.35, 0.7, 1.0)}.get(kind, (1, 1, 1, 1))[f]
    power = {"end": (0.7, 0.4, 0.18)}.get(kind, (1, 1, 1, 1))[f]
    rx, ry = DOME_RX * (0.8 + 0.2 * grow), DOME_RY * grow
    if kind == "end":                                       # it lets go: swells a little as it fades, motes rise
        rx, ry = rx * (1.02, 1.04, 1.06)[f], ry * (1.0, 1.01, 1.02)[f]
    dx, dy = (xs - cx) / rx, (fy - ys) / ry
    r = (np.abs(dx) ** DOME_SHAPE + np.clip(dy, 0, None) ** DOME_SHAPE) ** (1 / DOME_SHAPE)
    inside = (r < 1) & (ys <= fy + 0.5)
    fill = (0.08 + 0.42 * np.clip(r, 0, 1) ** 7) * inside
    rim = np.exp(-((r - 0.985) / 0.018) ** 2) * (ys <= fy + 0.5)
    # mirror panes: two families of slanted lines, fainter in the middle
    pane = 12.0
    l1 = np.abs(((xs * 0.8 + ys) / pane) % 1 - 0.5) > 0.46
    l2 = np.abs(((-xs * 0.8 + ys) / pane) % 1 - 0.5) > 0.46
    panes = (l1 | l2) * inside * (0.1 + 0.2 * np.clip(r, 0, 1) ** 2)
    # the sheen: a soft diagonal band crossing the dome
    ph = {"loop": (-0.9, -0.3, 0.3, 0.9), "open": (-0.6, -0.6, -0.6), "hit": (0.0, 0.0), "end": (0.4, 0.6, 0.8)}[kind][f]
    u = dx * 0.7 + dy * 0.7 - 0.35
    sheen = np.exp(-((u - ph) / 0.13) ** 2) * inside * 0.28
    seam = np.exp(-(((xs - cx) / (rx * 1.02)) ** 8) - ((ys - fy) / 1.6) ** 2) * 0.8
    alpha = fill + rim * 0.95 + panes + sheen + seam
    if kind == "hit":
        alpha = alpha * (1.6, 1.25)[f] + inside * (0.22, 0.1)[f]
    if kind == "open":
        alpha = alpha + rim * 0.4
    alpha = np.clip(alpha * power, 0, 1)
    img = soft(alpha, GOLD[2], (255, 250, 228), 235)
    px = img.load()
    rnd = random.Random({"open": 1, "loop": 2, "hit": 3, "end": 4}[kind] * 10 + f)
    for k in range(6 if kind != "end" else 10):           # glints on the rim (motes rising as it fades)
        t = rnd.uniform(0.1, math.pi - 0.1)
        c_, s_ = math.cos(t), math.sin(t)
        k_ = (abs(c_) ** DOME_SHAPE + s_ ** DOME_SHAPE) ** (-1 / DOME_SHAPE)
        x, y = cx + rx * c_ * k_, fy - ry * s_ * k_
        if kind == "end":
            y -= rnd.uniform(0, 30) * (f + 1)
        x, y = int(x), int(y)
        if 1 <= x < DOME_W - 1 and 1 <= y < DOME_H - 1:
            px[x, y] = (255, 252, 236, 255)
            if kind != "end":
                for ox_, oy_ in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    px[x + ox_, y + oy_] = (*GOLD[3][:3], 220)
    return img


BOLT_W, BOLT_H = 96, 25


def bolt(v):
    """The blow thrown back: lightning from the sceptre's orb into the hero, variant v of 3. Starts at the left edge's
    middle row and ends at the right edge's middle row (the game stretches it along x and turns it so that end sits on
    the hero). A jagged path by midpoint displacement, a short fork or two, a white core, gold round it, a soft glow."""
    rnd = random.Random(101 + v * 17)
    cy = BOLT_H // 2
    pts = [(0.0, 0.0), (BOLT_W - 1.0, 0.0)]
    amp = 9.0
    for _ in range(4):                                     # midpoint displacement, 16 segments
        nxt = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            nxt.append(((x0 + x1) / 2, (y0 + y1) / 2 + rnd.uniform(-amp, amp)))
            nxt.append((x1, y1))
        pts, amp = nxt, amp * 0.5
    pts = [(x, max(-cy + 3, min(cy - 3, y))) for x, y in pts]
    pts[0], pts[-1] = (0.0, 0.0), (BOLT_W - 1.0, 0.0)       # the ends on the middle row
    core = np.zeros((BOLT_H, BOLT_W))

    def line(a, b, val):
        (x0, y0), (x1, y1) = a, b
        n = int(max(abs(x1 - x0), abs(y1 - y0))) + 1
        for k in range(n + 1):
            t = k / n
            x, y = round(x0 + (x1 - x0) * t), round(cy + y0 + (y1 - y0) * t)
            if 0 <= x < BOLT_W and 0 <= y < BOLT_H:
                core[y, x] = max(core[y, x], val)

    for a_, b_ in zip(pts, pts[1:]):
        line(a_, b_, 1.0)
    for k in range(2):                                     # forks: off a bend, short, thinner
        i = rnd.randint(3, len(pts) - 5)
        x, y = pts[i]
        end = (x + rnd.uniform(8, 16), y + rnd.choice((-1, 1)) * rnd.uniform(4, 8))
        mid = ((x + end[0]) / 2 + rnd.uniform(-2, 2), (y + end[1]) / 2 + rnd.uniform(-2, 2))
        line((x, y), mid, 0.7); line(mid, end, 0.5)
    # glow: the core spread, gold, then white where it is the core itself
    from PIL import ImageFilter
    g = Image.fromarray((core * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1.6))
    glow = np.asarray(g, dtype=float) / 255 * 2.2
    alpha = np.clip(np.maximum(core, glow * 0.75), 0, 1)
    img = np.zeros((BOLT_H, BOLT_W, 4), dtype=np.uint8)
    white = core >= 0.95
    for i in range(3):
        img[..., i] = np.where(white, (255, 252, 236)[i], np.where(core > 0, GOLD[3][i], GOLD[2][i]))
    img[..., 3] = (alpha * 255).astype(np.uint8)
    img[alpha < 0.06] = 0
    return Image.fromarray(img, "RGBA").copy()


def reflect_spark(f):
    """Where the thrown-back blow lands on the hero: a gold star, 2 frames (big, small)."""
    c = Canvas(13, 13)
    r = (6, 3)[f]
    for k in range(-r, r + 1):
        col = GOLD[3] if abs(k) < r - 1 else GOLD[2]
        c.px(6 + k, 6, col); c.px(6, 6 + k, col)
        if abs(k) <= r // 2:
            c.px(6 + k, 6 + k, GOLD[2]); c.px(6 + k, 6 - k, GOLD[2])
    c.px(6, 6, (255, 255, 255))
    return c.img


def sprites():
    fx = {f"smash_{f}": smash(f) for f in range(5)}
    fx.update({f"floor_eye_{f}": floor_eye(f) for f in range(2)})
    fx.update({f"pillar_{f}": pillar(f) for f in range(4)})
    fx.update({f"wave_{f}": wave(f) for f in range(2)})
    fx["guard_light"] = guard_light()
    for kind, n in (("open", 3), ("loop", 4), ("hit", 2), ("end", 3)):
        for f in range(n):
            fx[f"dome_{kind}_{f}"] = dome(kind, f)
    fx.update({f"bolt_{v}": bolt(v) for v in range(3)})
    fx.update({f"reflect_spark_{f}": reflect_spark(f) for f in range(2)})
    return fx


def preview(fx, path):
    """x3 strips on the arena's dusk colour, the knight for scale: the smash (king frames 2-4 with the shock run from
    the sceptre, 32 px ahead of the body centre), the edict over the knight (eye, then pillar frames), the wave and
    the guard light."""
    kdir = os.path.join(ROOT, "Assets", "Resources", "Art", "Bosses", "KingAurelian")
    K = lambda a, i: Image.open(os.path.join(kdir, a, f"{a}_{i}.png")).convert("RGBA")
    kp = os.path.join(ROOT, "Assets", "Resources", "Art", "Hero", "knight_idle0.png")
    knight = Image.open(kp).convert("RGBA")
    bg, ground = hexc("#2a2638"), hexc("#1c1a26")

    def panel(w, h):
        im = Image.new("RGBA", (w, h), bg)
        im.paste(ground, (0, h - 10, w, h))
        return im, h - 10

    rows = []
    # smash: king frame per fx frame
    for f, kf in enumerate((2, 2, 3, 3, 4)):
        im, fl = panel(260, 150)
        king = K("smash", kf)
        im.alpha_composite(king, (260 - 232, fl - 150))
        sx = 260 - 116 - 32
        s = fx[f"smash_{f}"].transpose(Image.FLIP_LEFT_RIGHT)
        im.alpha_composite(s, (sx - SMASH_W // 2, fl - SMASH_H + 1))
        im.alpha_composite(knight, (40, fl - knight.height))
        rows.append(im)
    smash_row = Image.new("RGBA", (260 * 5 + 16, 150), bg)
    for i, im in enumerate(rows):
        smash_row.paste(im, (i * 264, 0))
    # edict: eye 0, eye 1, eye + pillar 0..3 over the knight; then the two waves and the guard light
    cells = []
    for k in range(6):
        im, fl = panel(60, 200)
        im.alpha_composite(knight, (30 - knight.width // 2, fl - knight.height))
        if k >= 2:
            im.alpha_composite(fx[f"pillar_{k - 2}"], (30 - PILLAR_W // 2, fl - PILLAR_H + 1))
        im.alpha_composite(fx[f"floor_eye_{min(k, 1)}"], (30 - EYE_W // 2, fl - EYE_H // 2))
        cells.append(im)
    for n in ("wave_0", "wave_1", "guard_light"):
        im, fl = panel(60, 200)
        im.alpha_composite(knight, (4, fl - knight.height))
        im.alpha_composite(fx[n], (30, fl - fx[n].height))
        cells.append(im)
    edict_row = Image.new("RGBA", (smash_row.width, 200), bg)
    for i, im in enumerate(cells):
        edict_row.paste(im, (i * 64, 0))
    sheet = Image.new("RGBA", (smash_row.width, 360), bg)
    sheet.paste(smash_row, (0, 0)); sheet.paste(edict_row, (0, 158))
    sheet.resize((sheet.width * 2, sheet.height * 2), Image.NEAREST).save(path)


def main():
    out = [sys.argv[1]] if len(sys.argv) > 1 else [GAME, ART]
    fx = sprites()
    for d in out:
        os.makedirs(d, exist_ok=True)
        for n, im in fx.items():
            im.save(os.path.join(d, f"{n}.png"))
    preview(fx, PREVIEW if len(sys.argv) == 1 else os.path.join(out[0], "_preview.png"))
    print(len(fx), "sprites ->", out)


if __name__ == "__main__":
    main()
