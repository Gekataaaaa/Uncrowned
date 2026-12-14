"""King Aurelian, "the crown grew in", in the game's own style (beside Halvard, the Seer, the Sovereign and the old
king): mid values, broad cel planes lit from the left, a 1 px rim highlight, a dark coloured outline round every
part, a big readable head. Crimson mantle with ermine (violet is the Sovereign's), white beard, gold crown grown
into the skull with a crimson Eye, gold veins. Pose C: upright, the sceptre planted ahead at arm's length."""
import sys, math, random
sys.path.insert(0, 'C:/Users/20260183/Uncrowned/Tools/ArtGen')
from PIL import Image, ImageDraw
from world import hero, trim
W, H = 84, 120
FL = H - 1
def hx(s): s = s.lstrip('#'); return tuple(int(s[i:i+2], 16) for i in (0, 2, 4)) + (255,)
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
        lay = Image.new("RGBA", (W, H)); lp = lay.load()
        ins = lambda x, y: 0 <= x < W and 0 <= y < H and mp[x, y]
        for y in range(H):
            xs = [x for x in range(W) if mp[x, y]]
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
            for y in range(H):
                for x in range(W):
                    if not mp[x, y] and any(ins(x + dx, y + dy) for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                        lp[x, y] = OUT
        self.im.alpha_composite(lay)
        return m
    def dots(self, pts, c):
        for x, y in pts:
            if 0 <= x < W and 0 <= y < H:
                self.im.putpixel((round(x), round(y)), c)

# The skeleton first (profile left), then clothes over it:
#   skull top 14 (under the crown), brow 22, chin 33, neck 33-38, shoulder joint (46, 42), shoulder line y 40
#   from x 38 to 58; elbow (43, 60); wrist (22, 59); the hand round the staff at x 14; chest front x 36;
#   hips y 70; the robe to the floor, shoe tips at the floor. Arm lengths: upper 18, forearm 21 (with the hand).
SH, EL, WR = (46, 43), (41, 61), (24, 62)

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
    for y in range(H):
        for x in range(W):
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
    for y in range(H):
        for x in range(W):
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
    for y in range(H):
        for x in range(W):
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
    for y in range(H):
        for x in range(W):
            if not mp[x, y] and any(0 <= x + ex < W and 0 <= y + ey < H and mp[x + ex, y + ey] for ex, ey in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                lp[x, y] = OUT
    f.im.alpha_composite(lay)
    return m

SHOES = True
ARMOUR = False
STEEL = [hx(c) for c in ("#4a4458", "#787088", "#aaa2b8", "#e2dcea")]
STEEL_FAR = [hx(c) for c in ("#3a3446", "#5a5268", "#7e7690", "#8e86a0")]
BLAZE = hx("#fff4c0")


def crack(f, pts):
    """A gold vein blazing through a crack in the plate: a bright core, gold beside it, a dark lip under it."""
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        n = max(abs(x1 - x0), abs(y1 - y0))
        for i in range(n + 1):
            x, y = round(x0 + (x1 - x0) * i / n), round(y0 + (y1 - y0) * i / n)
            f.dots([(x + 1, y)], GOLD[1])
            f.dots([(x, y)], BLAZE if i % 3 else GOLD[3])


def armour_body(f):
    """Phase 2: the mantle is gone. Old royal plate, tarnished, gold-trimmed, a torn crimson cape and tabard; the
    crown's veins blaze through cracks in it. Same skeleton as the mantle king: legs from the hips (y 74) to the
    floor, the near foot ahead."""
    # the torn cape behind, from the shoulders to the knees
    f.part(pm([(44, 40), (60, 40), (66, 58), (72, 98), (67, 94), (64, 102), (60, 95), (56, 103), (52, 94), (48, 70)]), CRIM, lit=0.15, dark=0.5)
    # the far leg, a tone darker: thigh, knee, greave, the sabaton pointing ahead
    limb_chain(f, [(47, 74), (47, 95), (48, 113)], [5, 4.4, 3.6], STEEL_FAR)
    f.part(pm([(41, 113), (51, 112), (52, FL), (39, FL), (39, 116)]), STEEL_FAR, lit=0.3, dark=0.3)
    f.part(pm([(43, 92), (47, 90), (51, 93), (49, 98), (44, 98)]), STEEL_FAR, lit=0.4, dark=0.3)   # its knee cop
    # the near leg
    limb_chain(f, [(40, 74), (37, 95), (35, 113)], [5.2, 4.6, 3.8], STEEL)
    f.part(pm([(26, 114), (38, 112), (39, FL), (24, FL), (24, 117)]), STEEL, lit=0.3, dark=0.3)
    f.part(pm([(33, 92), (37, 90), (41, 93), (39, 98), (34, 98)]), STEEL, lit=0.4, dark=0.3)       # the knee cop
    f.dots([(36, 93)], STEEL[3])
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
    crack(f, [(36, 99), (37, 104), (35, 109)])
    crack(f, [(54, 64), (51, 68)])


def armour_arm(f):
    """The near arm in plate: a big layered pauldron, rerebrace, a round couter, vambrace, a flared gauntlet cuff,
    the steel fist round the staff."""
    limb_chain(f, [SH, EL, (25, 62)], [4.6, 4.2, 4.4], STEEL)
    f.part(pm([(37, 58), (42, 55), (46, 59), (43, 64), (38, 63)]), STEEL, lit=0.4, dark=0.3)         # the couter
    f.dots([(40, 58)], STEEL[3])
    f.part(pm([(22, 57), (27, 58), (27, 66), (22, 66)]), STEEL, lit=0.4, dark=0.3)                    # the gauntlet cuff
    f.dots([(x, 61) for x in range(23, 27)], GOLD[2])
    limb_union(f, [((14, 58), (14, 64), 3.2, 3.2), ((21, 61), (16, 61), 2.6, 2.9)], STEEL)
    f.dots([(11, 58), (12, 58), (11, 60), (12, 60), (11, 62), (12, 62), (11, 64), (12, 64)], STEEL[0])
    f.dots([(12, 56), (13, 56), (14, 56), (15, 56), (16, 57)], STEEL[3])
    f.dots([(13, 57), (14, 57), (15, 57)], STEEL[0])
    # the pauldron: one dome capping the shoulder joint, its lip wrapping round the top of the upper arm; the whole
    # thing turned to the arm's own slope (bottom toward the elbow and the hand), the lames curved bands across it
    cx, cy = 47, 45
    th = math.radians(28)
    R = lambda x, y: (cx + x * math.cos(th) - y * math.sin(th), cy + x * math.sin(th) + y * math.cos(th))
    dome = [R(8 * math.cos(math.radians(a)), -2 + 9 * math.sin(math.radians(a))) for a in range(180, 361, 10)]
    lip = [R(8 * math.cos(math.radians(a)), 6 * math.sin(math.radians(a))) for a in range(0, 181, 10)]
    pmask = f.part(pm(dome + lip), STEEL, lit=0.35, dark=0.3)
    mp = pmask.load()
    for up, col in ((1, GOLD[2]), (5, STEEL[0]), (9, STEEL[0])):
        seen = set()
        for i in range(0, 61):
            u = -7.5 + i * 0.25
            x, y = R(u, 6 * math.sqrt(max(0, 1 - (u / 8) ** 2)) - up)
            x, y = round(x), round(y)
            if (x, y) in seen or not mp[x, y]:
                continue
            seen.add((x, y))
            f.dots([(x, y)], col)
            lx, ly = R(u, 6 * math.sqrt(max(0, 1 - (u / 8) ** 2)) - up + 1)
            lx, ly = round(lx), round(ly)
            if up > 1 and mp[lx, ly] and (lx, ly) != (x, y):
                f.dots([(lx, ly)], STEEL[3] if u < 0 else STEEL[2])
    crack(f, [(50, 37), (52, 41), (50, 44)])

def king():
    f = Fig()
    if ARMOUR:
        armour_body(f)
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
        if SHOES:
            f.part(pm([(28, FL), (34, FL), (35, FL - 2), (29, FL - 2)]), IRON, lit=0.4, dark=0.3)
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
    # the sceptre planted ahead; a gold cage round a crimson eye-orb on top
    f.part(lm([(14, 34), (14, FL)], 3), GOLD, lit=0.34, dark=0.34, rim=False)
    f.part(pm([(9, 26), (14, 18), (19, 26), (18, 34), (10, 34)]), GOLD, lit=0.35, dark=0.3)
    f.part(pm([(11, 26), (14, 23), (17, 26), (16, 31), (12, 31)]), EYE, lit=0.3, dark=0.3)
    f.dots([(14, 25), (14, 26), (14, 27), (14, 28)], EYE[0]); f.dots([(12, 26)], EYE[3])
    if ARMOUR:
        armour_arm(f)
    else:
        # the near arm, nearest of all: the upper arm down from the shoulder to a round elbow, the forearm rising
        # forward to the staff at chest height; a bell sleeve with an ermine cuff; a round fist on the staff
        ROBE4 = ROBE + [hx("#8c8acc")]
        limb_chain(f, [SH, EL, (25, 62)], [4.6, 4.2, 5.0], ROBE4)
        f.dots([(42, 51), (43, 52), (43, 53)], ROBE[0])                                   # a crease down the upper arm
        f.dots([(36, 64), (33, 64), (30, 64)], ROBE[0])                                   # creases under the forearm
        limb(f, (25, 62), (22, 61), 5.2, 5.2, ERM + [ERM[2]], rim=False)                  # the ermine cuff
        f.dots([(23, 59), (22, 63)], SPOT)
        SK4 = SKIN + [hx("#ffdcbc")]
        # the grip: the wrist under the cuff and the fist round the staff are one shape; the staff runs through the
        # fist and shows above and below it; the fingers curl round its front (short creases at the knuckles), the
        # thumb lies across the top of the index finger
        limb_union(f, [((14, 58), (14, 64), 3.2, 3.2), ((21, 61), (16, 61), 2.6, 2.9)], SK4)   # fist round the staff + wrist
        f.dots([(11, 58), (12, 58), (11, 60), (12, 60), (11, 62), (12, 62), (11, 64), (12, 64)], SKIN[0])   # gaps between the fingers
        f.dots([(12, 56), (13, 56), (14, 56), (15, 56), (16, 57)], SK4[3])               # the thumb across the top, lit
        f.dots([(13, 57), (14, 57), (15, 57)], SKIN[0])                                  # its shadow on the index finger
        f.dots([(18, 60), (19, 61)], GOLD[2])                                              # a gold vein over the back of the hand
    return f.im

def strip(k):
    names = ['ser_halvard', 'high_seer', 'eyeless_sovereign', 'king_aurelian']
    ims = [k] + [Image.open(f'C:/Users/20260183/Uncrowned/Assets/Resources/Art/Mobs/{n}.png').convert('RGBA') for n in names] + [trim(hero("idle0"))]
    Hh = max(i.height for i in ims); Ww = sum(i.width for i in ims) + 8 * len(ims)
    s = Image.new('RGBA', (Ww, Hh), (46, 42, 58, 255)); x = 0
    for i in ims:
        s.alpha_composite(i, (x, Hh - i.height)); x += i.width + 8
    return s

if __name__ == "__main__" and len(sys.argv) > 1 and sys.argv[1] == "p2":
    ARMOUR = True
    k = trim(king()); k.save("king4_p2.png")
    st = strip(k); st.resize((st.width * 3, st.height * 3), Image.NEAREST).save("king4_p2_strip.png")
    p1 = Image.open("king4.png")
    b = Image.new("RGBA", (p1.width + k.width + 10, max(p1.height, k.height)), (46, 42, 58, 255))
    b.alpha_composite(p1, (0, b.height - p1.height)); b.alpha_composite(k, (p1.width + 10, b.height - k.height))
    b.resize((b.width * 5, b.height * 5), Image.NEAREST).save("king4_p2_x5.png")
    sys.exit()
if __name__ == "__main__":
    k = trim(king()); k.save("king4.png")
    strip(k).resize((strip(k).width * 3, strip(k).height * 3), Image.NEAREST).save("king4_strip.png")
    b = Image.new("RGBA", k.size, (46, 42, 58, 255)); b.alpha_composite(k); b.resize((k.width * 6, k.height * 6), Image.NEAREST).save("king4_x6.png")
