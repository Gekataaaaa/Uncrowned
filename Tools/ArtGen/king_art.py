"""King Aurelian, the final boss, "the crown grew in" (approved 2026-12-10): the art behind his animation frames.
Phase 1 in his crimson mantle (boss_src/king_aurelian_base.png), phase 2 in old plate, the crown's veins blazing
through it. Drawn in the game's style: mid values, cel planes lit from the left, a 1 px rim, a dark coloured outline
round every part, a big readable head.

body(armour) draws everything but the near arm and the sceptre on the 84 x 120 body canvas; rig(...) draws those two
in any pose (grip point, staff angle, elbow) on a bigger canvas, so the animations in boss_anims.py swing them
without resampling. king(armour) = body + rig in the approved pose: it reproduces the approved frames exactly.

Run:  python Tools/ArtGen/king_art.py     (concept sheets into Art/Concepts/KingAurelian)
"""
import os, sys, math
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
BW, BH = 84, 120             # the body canvas
W, H = BW, BH                # the canvas the helpers draw on now (canvas() switches it)
FL = BH - 1


def canvas(w, h):
    global W, H
    W, H = w, h


def hx(s):
    s = s.lstrip('#')
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4)) + (255,)


OUT = hx("#1e0f22")
CRIM = [hx(c) for c in ("#5c1a2e", "#8c2a3c", "#b8404c", "#de6a6a")]
ERM = [hx(c) for c in ("#a8a2b8", "#dcd8e6", "#f6f4fa")]
SPOT = hx("#2a2232")
GOLD = [hx(c) for c in ("#8a5a1c", "#c48e2a", "#eec04a", "#fff0a0")]
SKIN = [hx(c) for c in ("#a8705e", "#d4997c", "#efc2a0")]
BEARD = [hx(c) for c in ("#9c98ae", "#cfcbdc", "#f2f0f8")]
ROBE = [hx(c) for c in ("#3c3a6a", "#52508a", "#6e6cae")]        # the deep blue robe under the mantle
IRON = [hx(c) for c in ("#3a3446", "#5a5268", "#7e7690")]
EYE = [hx(c) for c in ("#5a0a1a", "#a8182e", "#e8344c", "#ffb0b8")]

def pm(pts):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).polygon(pts, fill=255); return m
def lm(pts, w):
    m = Image.new("L", (W, H)); ImageDraw.Draw(m).line(pts, fill=255, width=w); return m

class Fig:
    def __init__(self):
        self.im = Image.new("RGBA", (W, H))
    def part(self, m, ramp, lit=0.3, dark=0.3, rim=True, outline=True):
        """A part in cel planes: the left `lit` share of each row in the light tone, the right `dark` share in the
        shadow tone, the rest mid; a 1 px highlight on its top-left edge; then a dark outline round it drawn over
        whatever is under it (so parts stay separate)."""
        mp = m.load(); px = self.im.load()
        bb = m.getbbox()
        if not bb:
            return m
        lay = Image.new("RGBA", (W, H)); lp = lay.load()
        ins = lambda x, y: 0 <= x < W and 0 <= y < H and mp[x, y]
        for y in range(bb[1], bb[3]):
            xs = [x for x in range(bb[0], bb[2]) if mp[x, y]]
            if not xs:
                continue
            x0, x1 = xs[0], xs[-1]
            for x in xs:
                t = (x - x0) / max(1, x1 - x0)
                c = ramp[2] if t < lit else (ramp[0] if t > 1 - dark else ramp[1])
                if rim and (not ins(x - 1, y) or not ins(x, y - 1)) and len(ramp) > 3 and t < 0.6:
                    c = ramp[3]
                elif rim and (not ins(x - 1, y) or not ins(x, y - 1)) and t < 0.6:
                    c = ramp[2]
                lp[x, y] = c
        if outline:
            for y in range(max(0, bb[1] - 1), min(H, bb[3] + 1)):
                for x in range(max(0, bb[0] - 1), min(W, bb[2] + 1)):
                    if not mp[x, y] and any(ins(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        lp[x, y] = OUT
        self.im.alpha_composite(lay)
        return m
    def dots(self, pts, c):
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H:
                self.im.putpixel((round(x), round(y)), c)


def quad(p0, p1, w0, w1):
    dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) or 1
    nx, ny = -dy / L, dx / L
    return [(p0[0] + nx * w0 / 2, p0[1] + ny * w0 / 2), (p1[0] + nx * w1 / 2, p1[1] + ny * w1 / 2),
            (p1[0] - nx * w1 / 2, p1[1] - ny * w1 / 2), (p0[0] - nx * w0 / 2, p0[1] - ny * w0 / 2)]

def limb(f, p0, p1, r0, r1, ramp, rim=True):
    """A limb as a tapered capsule (round joints), shaded across its own axis: the side facing the light (up-left)
    lit with a 1 px highlight on its edge, the underside in shadow, as Halvard's and the Seer's arms are."""
    (x0, y0), (x1, y1) = p0, p1
    dx, dy = x1 - x0, y1 - y0; L2 = dx * dx + dy * dy or 1
    L = math.sqrt(L2); nx, ny = -dy / L, dx / L
    if nx * -1 + ny * -1 < 0:          # make the normal point toward the light (up-left)
        nx, ny = -nx, -ny
    m = Image.new("L", (W, H)); mp = m.load()
    lay = Image.new("RGBA", (W, H)); lp = lay.load()
    across = {}
    R = max(r0, r1) + 1
    for y in range(max(0, int(min(y0, y1) - R)), min(H, int(max(y0, y1) + R) + 2)):
        for x in range(max(0, int(min(x0, x1) - R)), min(W, int(max(x0, x1) + R) + 2)):
            t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L2))
            cx, cy = x0 + dx * t, y0 + dy * t
            r = r0 + (r1 - r0) * t
            d = math.hypot(x - cx, y - cy)
            if d <= r:
                mp[x, y] = 255
                across[(x, y)] = ((x - cx) * nx + (y - cy) * ny) / max(r, 0.5)
    for (x, y), a in across.items():
        c = ramp[2] if a > 0.25 else (ramp[0] if a < -0.45 else ramp[1])
        if rim and a > 0.62 and len(ramp) > 3:
            c = ramp[3]
        lp[x, y] = c
    bb = m.getbbox() or (0, 0, 0, 0)
    for y in range(max(0, bb[1] - 1), min(H, bb[3] + 1)):
        for x in range(max(0, bb[0] - 1), min(W, bb[2] + 1)):
            if not mp[x, y] and any(0 <= x + ex < W and 0 <= y + ey < H and mp[x + ex, y + ey] for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                lp[x, y] = OUT
    f.im.alpha_composite(lay)
    return m

def limb_union(f, segs, ramp, rim=True):
    """Several capsules (p0, p1, r0, r1) as one shape with one outline; each pixel shaded across its nearest one."""
    return limb_chain(f, None, None, ramp, rim, segs)

def limb_chain(f, pts, radii, ramp, rim=True, raw=None):
    """A whole limb (shoulder, elbow, wrist...) as ONE shape: each pixel is shaded across the segment nearest to it,
    and only the outside of the union gets the outline, so no seam crosses the elbow."""
    m = Image.new("L", (W, H)); mp = m.load()
    lay = Image.new("RGBA", (W, H)); lp = lay.load()
    segs = []
    pairs = [((a, b), (c, d)) for a, b, c, d in raw] if raw else list(zip(zip(pts, pts[1:]), zip(radii, radii[1:])))
    for (p0, p1), (r0, r1) in pairs:
        dx, dy = p1[0] - p0[0], p1[1] - p0[1]; L = math.hypot(dx, dy) or 1
        nx, ny = -dy / L, dx / L
        if -nx - ny < 0:
            nx, ny = -nx, -ny
        segs.append((p0, dx, dy, L * L, nx, ny, r0, r1))
    R = max(max(r0, r1) for (_, _), (r0, r1) in pairs) + 1
    xs = [p[0] for (a, b), _ in pairs for p in (a, b)]; ys = [p[1] for (a, b), _ in pairs for p in (a, b)]
    for y in range(max(0, int(min(ys) - R)), min(H, int(max(ys) + R) + 2)):
        for x in range(max(0, int(min(xs) - R)), min(W, int(max(xs) + R) + 2)):
            best = None
            for (x0, y0), dx, dy, L2, nx, ny, r0, r1 in segs:
                t = max(0, min(1, ((x - x0) * dx + (y - y0) * dy) / L2))
                cx, cy = x0 + dx * t, y0 + dy * t
                r = r0 + (r1 - r0) * t
                d = math.hypot(x - cx, y - cy)
                if d <= r and (best is None or d / r < best[0]):
                    best = (d / r, ((x - cx) * nx + (y - cy) * ny) / max(r, 0.5))
            if best:
                mp[x, y] = 255
                a = best[1]
                c = ramp[2] if a > 0.25 else (ramp[0] if a < -0.45 else ramp[1])
                if rim and a > 0.62 and len(ramp) > 3:
                    c = ramp[3]
                lp[x, y] = c
    bb = m.getbbox() or (0, 0, 0, 0)
    for y in range(max(0, bb[1] - 1), min(H, bb[3] + 1)):
        for x in range(max(0, bb[0] - 1), min(W, bb[2] + 1)):
            if not mp[x, y] and any(0 <= x + ex < W and 0 <= y + ey < H and mp[x + ex, y + ey] for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                lp[x, y] = OUT
    f.im.alpha_composite(lay)
    return m


STEEL = [hx(c) for c in ("#4a4458", "#787088", "#aaa2b8", "#e2dcea")]
STEEL_FAR = [hx(c) for c in ("#3a3446", "#5a5268", "#7e7690", "#8e86a0")]
BLAZE = hx("#fff4c0")


def crack(f, pts):
    """A gold vein blazing through a crack in the plate: a bright core, gold beside it, a dark lip under it."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(1, round(max(abs(x1 - x0), abs(y1 - y0))))
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            f.dots([(x + 1, y)], GOLD[1])
            f.dots([(x, y)], BLAZE if i % 3 else GOLD[3])


LEG_DX = 5                   # the legs sit 5 px back under the hips (the user's correction)


def armour_body(f, legs=None):
    """Phase 2: the mantle is gone. Old royal plate, tarnished, gold-trimmed, a torn crimson cape and tabard; the
    crown's veins blaze through cracks in it. Same skeleton as the mantle king: legs from the hips (y 74) to the
    floor, the near foot ahead. legs: {"n": (dx, dy), "f": (dx, dy)} moves each foot (the knee half as far), for
    the walk; the hips stay."""
    lg = legs or {}
    def leg(key, pts):
        dx, dy = lg.get(key, (0, 0))
        knee = lambda q: (q[0] + LEG_DX + dx / 2, q[1] + min(0, dy) / 2)
        foot = lambda q: (q[0] + LEG_DX + dx, q[1] + dy)
        return knee, foot
    # the torn cape behind, from the shoulders to the knees
    f.part(pm([(44, 40), (60, 40), (66, 58), (72, 98), (67, 94), (64, 102), (60, 95), (56, 103), (52, 94), (48, 70)]), CRIM, lit=0.15, dark=0.5)
    # the far leg, a tone darker: thigh, knee, greave, the sabaton pointing ahead
    K, Fo = leg("f", None)
    limb_chain(f, [(47 + LEG_DX, 74), K((47, 95)), Fo((48, 113))], [5, 4.4, 3.6], STEEL_FAR)
    f.part(pm([Fo(q) for q in ((39, 113), (51, 112), (52, FL), (35, FL), (35, 117))]), STEEL_FAR, lit=0.3, dark=0.3)
    f.part(pm([K(q) for q in ((43, 92), (47, 90), (51, 93), (49, 98), (44, 98))]), STEEL_FAR, lit=0.4, dark=0.3)   # its knee cop
    # the near leg
    K, Fo = leg("n", None)
    limb_chain(f, [(40 + LEG_DX, 74), K((37, 95)), Fo((35, 113))], [5.2, 4.6, 3.8], STEEL)
    f.part(pm([Fo(q) for q in ((26, 114), (38, 112), (39, FL), (24, FL), (24, 117))]), STEEL, lit=0.3, dark=0.3)
    f.part(pm([K(q) for q in ((33, 92), (37, 90), (41, 93), (39, 98), (34, 98))]), STEEL, lit=0.4, dark=0.3)       # the knee cop
    f.dots([K((36, 93))], STEEL[3])
    greave = [K(q) for q in ((36, 99), (37, 104), (35, 109))]
    # the breastplate: a barrel chest, the plackart under it
    f.part(pm([(36, 42), (52, 37), (58, 44), (58, 68), (54, 75), (37, 75), (34, 64), (33, 52)]), STEEL, lit=0.35, dark=0.3)
    f.dots([(36 + (y - 44) // 10, y) for y in range(44, 72)], STEEL[1])                              # the ridge down the front
    f.dots([(x, 62) for x in range(36, 57)], STEEL[0])                                               # the plackart's edge
    # tassets on the hip, the belt, the tabard hanging in front, its bottom torn
    f.part(pm([(46, 74), (57, 73), (58, 86), (49, 89)]), STEEL, lit=0.35, dark=0.35)
    f.part(pm([(35, 75), (49, 75), (49, 91), (46, 96), (43, 91), (40, 98), (37, 92), (35, 95)]), CRIM, lit=0.35, dark=0.3)
    f.dots([(37, y) for y in range(77, 92)], GOLD[2])
    f.part(pm([(34, 71), (58, 71), (58, 74), (34, 74)]), GOLD, lit=0.3, dark=0.3)
    f.dots([(37, 72), (38, 72)], EYE[2])
    # the crown's veins blaze through cracks in the plate
    crack(f, [(43, 41), (41, 47), (44, 53), (42, 60)])
    crack(f, [(52, 46), (55, 52), (53, 58)])
    crack(f, [(round(x), round(y)) for x, y in greave])
    crack(f, [(54, 64), (51, 68)])


# ------------------------------------------------------------------------------------------------- the skeleton
# Profile left. Skull top 14 (under the crown), brow 22, chin 33, neck 33-38, shoulder joint SH, elbow EL, the
# forearm's end (under the cuff) C0, the grip G0 (centre of the fist on the staff), hips y 74 (phase 2 legs).
SH0, EL0, C0, G0 = (46, 43), (41, 61), (25, 62), (14, 61)
ROBE4 = ROBE + [hx("#8c8acc")]
SK4 = SKIN + [hx("#ffdcbc")]


def body(armour=False, legs=None):
    """Everything but the near arm and the sceptre, on the body canvas."""
    canvas(BW, BH)
    f = Fig()
    if armour:
        armour_body(f, legs)
    else:
        # the standing collar: a smooth stiff half-wheel behind the neck up to the ears, crimson with a gold rim
        arc = [(54 + 11 * math.cos(math.radians(a)), 40 - 14 * math.sin(math.radians(a))) for a in range(180, -1, -15)]
        cm = f.part(pm([(45, 41)] + arc + [(65, 41)]), CRIM, lit=0.2, dark=0.4)
        for a in range(150, 0, -6):
            x, y = round(54 + 11 * math.cos(math.radians(a))), round(40 - 14 * math.sin(math.radians(a)))
            f.dots([(x, y)], GOLD[2] if a > 70 else GOLD[1])
        # the mantle hangs from both shoulders down the back to a train; its front edge falls from the near shoulder
        mm = f.part(pm([(42, 40), (58, 39), (64, 46), (66, 70), (82, FL), (40, FL), (38, 70), (40, 50)]), CRIM, lit=0.25, dark=0.4)
        mp = mm.load()
        for fx, top, lean in ((50, 72, 0.05), (58, 64, 0.2), (68, 84, 0.36)):   # folds: a shadow plane, a lit ridge
            for y in range(top, FL - 4):
                x = round(fx + (y - top) * lean); w = min(3, 1 + (y - top) // 10)
                for k in range(w):
                    if mp[x + k, y]: f.im.putpixel((x + k, y), CRIM[0])
                if mp[x - 1, y]: f.im.putpixel((x - 1, y), CRIM[2])
        for x in range(W):
            for y in (FL - 4, FL - 3):
                if mp[x, y] and mp[x, FL]:
                    f.im.putpixel((x, y), GOLD[2] if y == FL - 4 else GOLD[1])
        # the body in its robe: chest, belly, the long skirt to the floor (deep blue), shoe tips
        f.part(pm([(38, 38), (46, 38), (46, 70), (44, FL - 2), (28, FL - 2), (32, 80), (35, 60), (35, 44)]), ROBE, lit=0.35, dark=0.3)
        f.dots([(37, y) for y in range(46, 64)] + [(36 - (y - 64) // 8, y) for y in range(64, FL - 3)], GOLD[2])   # a gold stripe down the front
        f.part(pm([(34, 66), (46, 66), (46, 69), (34, 69)]), GOLD, lit=0.3, dark=0.3)          # the belt
        f.dots([(37, 67), (38, 67)], EYE[2])
        # ermine down the mantle's front edge and round the shoulders
        f.part(pm([(39, 50), (44, 50), (44, FL - 3), (38, FL - 3)]), ERM, lit=0.4, dark=0.3)
        f.dots([(41, y) for y in range(56, FL - 6, 9)] + [(42, y) for y in range(60, FL - 6, 9)], SPOT)
        f.part(pm([(40, 39), (52, 36), (60, 38), (64, 46), (54, 44), (42, 46)]), ERM, lit=0.4, dark=0.3)
        f.dots([(45, 41), (52, 39), (58, 41), (62, 44)], SPOT)
    # long white hair down the back of the head
    f.part(pm([(46, 16), (53, 19), (54, 36), (49, 38), (46, 28)]), BEARD, lit=0.3, dark=0.4)
    # the neck
    f.part(pm([(41, 30), (47, 30), (48, 39), (41, 39)]), SKIN, lit=0.3, dark=0.4)
    # the head: a long skull, the brow, a long nose, a gaunt cheek, the jaw
    f.part(pm([(36, 14), (49, 14), (51, 20), (50, 28), (46, 33), (38, 34), (35, 31), (32, 29), (30, 27), (33, 24), (34, 18)]), SKIN, lit=0.35, dark=0.3)
    f.dots([(34, 20), (35, 20), (36, 20), (37, 20), (38, 21)], BEARD[2])                   # the brow, white and heavy
    f.dots([(35, 21), (36, 21), (37, 21), (38, 22)], BEARD[1])
    f.dots([(35, 22), (38, 22), (35, 23), (38, 23)], SKIN[0])                               # the socket
    f.dots([(36, 22), (37, 22)], GOLD[3]); f.dots([(36, 23), (37, 23)], GOLD[2])             # the eye glows gold: the crown looks out
    f.dots([(36, 24), (37, 24), (38, 24)], SKIN[0])
    f.dots([(41, 23), (41, 24), (42, 25), (42, 26), (41, 27)], SKIN[0])                     # the hollow under the cheekbone
    f.dots([(39, 23), (40, 23)], SKIN[2])
    f.dots([(33, 22), (32, 23), (31, 24), (31, 25), (30, 26)], SKIN[2])                     # the nose's lit ridge
    f.dots([(32, 27), (33, 27)], SKIN[0])
    f.dots([(46, 21), (47, 22), (47, 23), (47, 24), (46, 25)], SKIN[0]); f.dots([(46, 23)], SKIN[2])   # the ear
    # the beard: from the jaw and chin, long, down the chest
    bm = f.part(pm([(33, 28), (38, 31), (46, 31), (47, 36), (44, 52), (38, 62), (35, 54), (33, 40), (32, 32)]), BEARD, lit=0.3, dark=0.3)
    f.dots([(32, 28), (33, 28), (34, 29), (35, 29), (36, 30)], BEARD[2])                    # the moustache
    f.dots([(33, 30), (34, 30), (35, 31)], OUT)                                             # the hard mouth
    for sx, top in ((38, 36), (42, 35)):
        f.dots([(sx - (y - top) // 8, y) for y in range(top, 56) if bm.load()[sx - (y - top) // 8, y]], BEARD[0])
    # the crown grown into the skull: its band sinks into the brow, roots of gold run down from it
    f.part(pm([(35, 17), (35, 10), (37, 6), (39, 9), (43, 3), (47, 9), (50, 5), (52, 9), (53, 7), (52, 17)]), GOLD, lit=0.35, dark=0.3)
    f.dots([(37, 7), (43, 4), (50, 6), (53, 8)], GOLD[3])
    f.part(pm([(40, 11), (43, 9), (46, 11), (43, 15)]), EYE, lit=0.3, dark=0.3)
    f.dots([(43, 10), (43, 11), (43, 12), (43, 13)], EYE[0]); f.dots([(41, 11)], EYE[3])
    f.dots([(36, 18), (36, 19), (41, 18), (41, 19), (40, 20), (48, 18), (49, 19), (49, 20), (49, 26), (48, 27),
            (48, 28), (47, 29), (46, 30), (45, 31)], GOLD[2])
    f.dots([(36, 19), (41, 19), (49, 19)], GOLD[3])
    return f.im


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _ang(p, q):
    return math.atan2(q[1] - p[1], q[0] - p[0])


def _xf(o0, a0, o1, a1):
    """The rigid move of a segment from (origin o0, angle a0) to (o1, a1), as a function on points."""
    da = a1 - a0
    return lambda p: (lambda r: (o1[0] + r[0], o1[1] + r[1]))(_rot((p[0] - o0[0], p[1] - o0[1]), da))


def ik(sh, c, bend=None):
    """Elbow for shoulder sh and forearm end c, segment lengths from the approved pose. A human elbow folds one way
    only: of the two solutions take the one where the forearm turns from the upper arm the way it does in the
    approved pose (cross(upper, forearm) > 0 in screen coordinates)."""
    l1, l2 = math.dist(SH0, EL0), math.dist(EL0, C0)
    d = max(abs(l1 - l2) + 0.01, min(math.dist(sh, c), l1 + l2 - 0.01))
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = _ang(sh, c)
    best = None
    for s in (1, -1):
        e = (sh[0] + l1 * math.cos(base + s * a), sh[1] + l1 * math.sin(base + s * a))
        cr = (e[0] - sh[0]) * (c[1] - e[1]) - (e[1] - sh[1]) * (c[0] - e[0])
        if cr >= 0:
            best = e
    return best or e


def wrist_bend(pose):
    """Degrees between the forearm and the hand (wrist -> fist) for a pose: over ~50 the wrist looks broken."""
    p = dict(POSE0, **pose)
    a = math.radians(p["a"])
    d = (-math.sin(a), math.cos(a)); n = (math.cos(a), math.sin(a))
    G = p["g"]
    for side in (1, -1):
        nw = (n[0] * side, n[1] * side)
        c = (G[0] + 11 * nw[0] + d[0], G[1] + 11 * nw[1] + d[1])
        el = pose.get("el") or ik(p["sh"], c)
        if side == 1 and (el[0] - G[0]) * n[0] + (el[1] - G[1]) * n[1] < 0:
            continue
        fa = _ang(el, c); hand = _ang(c, G)
        return abs((math.degrees(hand - fa) + 180) % 360 - 180), el
    return None, None


def fk(u, f, w=0, flip=False, sh=SH0, up=27, down=None):
    """A pose from joint angles, so it stays human: u the upper arm's direction from the shoulder (screen degrees:
    0 back, 90 down, 180 forward, 270 up), f the elbow's flex (0 straight .. 150 folded; it folds one way only), w the
    wrist's bend (-40..40). The fist and the staff follow: the staff lies across the hand, flip turns its head the
    other way. Returns the pose dict for rig()."""
    assert 0 <= f <= 150 and -45 <= w <= 45, (f, w)
    l1, l2 = math.dist(SH0, EL0), math.dist(EL0, C0)
    ru = math.radians(u)
    el = (sh[0] + l1 * math.cos(ru), sh[1] + l1 * math.sin(ru))
    rf = ru + math.radians(f)
    c = (el[0] + l2 * math.cos(rf), el[1] + l2 * math.sin(rf))
    rh = rf + math.radians(w)
    h = (math.cos(rh), math.sin(rh))                 # wrist -> fist
    n0 = h if flip else (-h[0], -h[1])
    a = math.atan2(n0[1], n0[0])
    if abs(math.degrees(a)) < 0.5:           # upright: exactly upright (a metal staff a degree off steps and looks bent)
        a = 0.0
    assert a == 0 or abs(math.degrees(a)) >= 10, f"staff {math.degrees(a):.1f} deg off upright: tilt 0 or 10+"
    d = (-math.sin(a), math.cos(a))
    side = -1 if flip else 1
    g = (c[0] + 11 * h[0] - d[0] * side * 0 - d[0], c[1] + 11 * h[1] - d[1])
    pose = dict(g=g, a=math.degrees(a), el=el, sh=sh, side=side, up=up)
    if down is not None:
        pose["down"] = down
    return pose


POSE0 = dict(g=G0, a=0, el=EL0, sh=SH0)


def rig(armour=False, pose=None, ox=0, oy=0, cw=BW, ch=BH, glow=0, split=False, no_arm=False):
    """The sceptre and the near arm on a cw x ch canvas, body coordinates shifted by (ox, oy). pose: g (grip
    centre), a (staff angle in degrees, + tilts its top back), up/down (shaft above/below the grip), sh (shoulder; moves with the body), el (elbow; by IK
    when left out), bend (IK side), down (staff length below the grip, 58 when planted). glow 0..1 lights the orb. split: return (staff, arm) layers."""
    p = dict(POSE0, **(pose or {}))
    if pose and "el" not in pose:
        p["el"] = None
    canvas(cw, ch)
    f = Fig()
    T = lambda q: (q[0] + ox, q[1] + oy)
    G, a = p["g"], math.radians(p["a"])
    d = (-math.sin(a), math.cos(a))          # down the staff
    n0 = (math.cos(a), math.sin(a))          # across it, toward the back
    S = lambda x, y, n=n0: T((G[0] + x * n[0] + y * d[0], G[1] + x * n[1] + y * d[1]))
    # the sceptre: shaft, the gold cage, the crimson eye-orb
    up = p.get("up", 27)                     # shaft length above the grip (85 in all with `down`)
    down = p.get("down", 85 - up)
    k = 27 - up
    if p["a"] == 0:
        f.part(lm([S(0, -up), S(0, down)], 3), GOLD, lit=0.34, dark=0.34, rim=False)
    else:
        limb(f, S(0, -up), S(0, down), 1.5, 1.5, GOLD, rim=False)
    f.part(pm([S(-5, k - 35), S(0, k - 43), S(5, k - 35), S(4, k - 27), S(-4, k - 27)]), GOLD, lit=0.35, dark=0.3)
    orb = EYE if glow < 0.5 else [EYE[1], EYE[2], EYE[3], hx("#fff0f2")]
    f.part(pm([S(-3, k - 35), S(0, k - 38), S(3, k - 35), S(2, k - 30), S(-2, k - 30)]), orb, lit=0.3, dark=0.3)
    f.dots([S(0, k + y) for y in range(-36, -32)], orb[0]); f.dots([S(-2, k - 35)], orb[3])
    staff_im = f.im
    if no_arm:
        canvas(BW, BH)
        return f.im
    if split:   # the staff on its own layer (it can go behind the body), the arm on another
        f = Fig()
    # the arm: shoulder fixed on the body, the forearm's end beside the fist, the elbow between
    sh = p["sh"]
    nw = n0 if p.get("side", 1) > 0 else (-n0[0], -n0[1])
    el = p["el"]
    c = (G[0] + 11 * nw[0] + d[0], G[1] + 11 * nw[1] + d[1])
    if "side" in p:
        c = p.get("c", c)
    if el is None:
        el = ik(sh, c, p.get("bend", -1))
        if (el[0] - G[0]) * n0[0] + (el[1] - G[1]) * n0[1] < 0:   # the elbow on the other side of the staff:
            nw = (-n0[0], -n0[1])                                  # the wrist comes in from that side
            c = (G[0] + 11 * nw[0] + d[0], G[1] + 11 * nw[1] + d[1])
            el = ik(sh, c, p.get("bend", -1))
    U = _xf(SH0, _ang(SH0, EL0), sh, _ang(sh, el))
    F = _xf(EL0, _ang(EL0, C0), el, _ang(el, c))
    du = _ang(sh, el) - _ang(SH0, EL0)
    Sw = lambda x, y: S(x, y, nw)
    TU = lambda q: T(U(q))
    TF = lambda q: T(F(q))
    if armour:
        # the gauntlet first, the vambrace and its flared cuff over it: the glove goes in under the sleeve
        limb_union(f, [(Sw(0, -3), Sw(0, 3), 3.2, 3.2), (Sw(8, 0), Sw(2, 0), 3.4, 3.4)], STEEL)
        limb_chain(f, [T(sh), T(el), T(c)], [4.6, 4.2, 4.4], STEEL)
        f.part(pm([TF(q) for q in ((37, 58), (42, 55), (46, 59), (43, 64), (38, 63))]), STEEL, lit=0.4, dark=0.3)   # the couter
        f.dots([TF((40, 58))], STEEL[3])
        f.part(pm([TF(q) for q in ((20, 57), (27, 58), (27, 66), (20, 66))]), STEEL, lit=0.4, dark=0.3)             # the gauntlet cuff, flared
        f.dots([TF((x, 61)) for x in range(21, 27)], GOLD[2])
        f.dots([Sw(x, y) for y in (-3, -1, 1, 3) for x in (-3, -2)], STEEL[0])
        f.dots([Sw(-2, -5), Sw(-1, -5), Sw(0, -5), Sw(1, -5), Sw(2, -4)], STEEL[3])
        f.dots([Sw(-1, -4), Sw(0, -4), Sw(1, -4)], STEEL[0])
        # the pauldron: one dome capping the shoulder joint, its lip wrapping round the top of the upper arm, turned
        # to the arm's slope; the lames curved bands across it
        cx, cy = TU((47, 45))
        th = math.radians(28) + du
        R = lambda x, y: (cx + x * math.cos(th) - y * math.sin(th), cy + x * math.sin(th) + y * math.cos(th))
        dome = [R(8 * math.cos(math.radians(k)), -2 + 9 * math.sin(math.radians(k))) for k in range(180, 361, 10)]
        lip = [R(8 * math.cos(math.radians(k)), 6 * math.sin(math.radians(k))) for k in range(0, 181, 10)]
        mp = f.part(pm(dome + lip), STEEL, lit=0.35, dark=0.3).load()
        for up, col in ((1, GOLD[2]), (5, STEEL[0]), (9, STEEL[0])):
            seen = set()
            for i in range(0, 61):
                u = -7.5 + i * 0.25
                x, y = R(u, 6 * math.sqrt(max(0, 1 - (u / 8) ** 2)) - up)
                x, y = round(x), round(y)
                if (x, y) in seen or not (0 <= x < W and 0 <= y < H) or not mp[x, y]:
                    continue
                seen.add((x, y))
                f.dots([(x, y)], col)
                lx, ly = R(u, 6 * math.sqrt(max(0, 1 - (u / 8) ** 2)) - up + 1)
                lx, ly = round(lx), round(ly)
                if up > 1 and mp[lx, ly] and (lx, ly) != (x, y):
                    f.dots([(lx, ly)], STEEL[3] if u < 0 else STEEL[2])
        crack(f, [TU(q) for q in ((50, 37), (52, 41), (50, 44))])
    else:
        limb_chain(f, [T(sh), T(el), T(c)], [4.6, 4.2, 5.0], ROBE4)
        f.dots([TU(q) for q in ((42, 51), (43, 52), (43, 53))], ROBE[0])                 # a crease down the upper arm
        f.dots([TF(q) for q in ((36, 64), (33, 64), (30, 64))], ROBE[0])                 # creases under the forearm
        limb(f, T(c), TF((22, 61)), 5.2, 5.2, ERM + [ERM[2]], rim=False)                 # the ermine cuff
        f.dots([TF((23, 59)), TF((22, 63))], SPOT)
        # the grip: the wrist and the fist round the staff are one shape; the staff shows above and below the fist;
        # finger gaps on the front edge, the thumb across the top
        limb_union(f, [(Sw(0, -3), Sw(0, 3), 3.2, 3.2), (Sw(7, 0), Sw(2, 0), 2.6, 2.9)], SK4)
        f.dots([Sw(x, y) for y in (-3, -1, 1, 3) for x in (-3, -2)], SKIN[0])
        f.dots([Sw(-2, -5), Sw(-1, -5), Sw(0, -5), Sw(1, -5), Sw(2, -4)], SK4[3])
        f.dots([Sw(-1, -4), Sw(0, -4), Sw(1, -4)], SKIN[0])
        f.dots([Sw(4, -1), Sw(5, 0)], GOLD[2])                                            # a gold vein over the hand
    canvas(BW, BH)
    return (staff_im, f.im) if split else f.im


def king(armour=False):
    """The approved frame: body + the arm and sceptre in the approved pose."""
    im = body(armour)
    im.alpha_composite(rig(armour))
    return im


if __name__ == "__main__":
    from world import hero, trim
    out = os.path.join(HERE, "..", "..", "Art", "Concepts", "KingAurelian")
    for arm in (False, True):
        k = trim(king(arm))
        b = Image.new("RGBA", k.size, (46, 42, 58, 255)); b.alpha_composite(k)
        b.resize((k.width * 5, k.height * 5), Image.NEAREST).save(os.path.join(out, f"king_art_p{2 if arm else 1}.png"))
