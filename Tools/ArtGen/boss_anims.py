"""
Animations of the zone bosses, drawn as posable figures: every frame is the boss's own list of parts (the same as
the still sprite in boss_sprites.py) with new joint positions and, where a part crosses the body, a new layer order.
Rules: Docs/BossAnimation.md (layers, anatomy, timings, checks).

Pilot: Iron Marshal (2-2) - idle, walk, strike (the banner brought down overhead).

Writes, per boss and animation:
  Art/Bosses/<Boss>/<anim>/<anim>_N.png   frames, all on one canvas, feet on the bottom row, body in a fixed column
  Art/Bosses/<Boss>/timings.txt           frame times in ms
  Art/Previews/BossAnims/<boss>_<anim>.gif  x4 on the arena floor colour, with the knight for scale
  Assets/Resources/Art/Bosses/<Boss>/...    the game's copies: same frames centred on the body (CENTRE), plus timings.txt

Run:  python Tools/ArtGen/boss_anims.py
"""
import math
import os
from PIL import Image, ImageDraw
from pixel import hexc, Canvas
from world import ROOT, ramp, trim, hero, part, RAMPS, RUST, IRON, WOOD, BONE, OUT
from act1 import LEATHER
from act2 import FADED, OLDRED, GHOST, GHOST_HI
from kingdom import eye
from boss_concepts import fig, tube, along, DARK, SMOKE

ART = os.path.join(ROOT, "Art", "Bosses")
PREV = os.path.join(ROOT, "Art", "Previews", "BossAnims")
BG = (46, 42, 58, 255)

IRON_FAR = ramp("#8c909c", "#5c606c", "#383a46")    # plate on the far side of the body, one step into shadow
RUST_SPOT = hexc("#8a4524")
SEAM = hexc("#4c4f5e")
SMEAR = ramp("#e8ffff", "#9fe0e8", "#5e9aa6")        # the ghost light the banner leaves behind in a swing


# ---------------------------------------------------------------- geometry

def add(a, b):
    return (a[0] + b[0], a[1] + b[1])


def ik(root, end, l1, l2, bend):
    """Middle joint of a two-bone limb from root to end. bend=-1 puts the joint on the left of the root->end line
    (knees and elbows pointing forward for a figure facing left), +1 on the right."""
    dx, dy = end[0] - root[0], end[1] - root[1]
    d = max(1e-6, min(math.hypot(dx, dy), l1 + l2 - 0.01))
    a = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx)
    # screen y points down, so a positive angle turns clockwise on screen
    ang = base + a if bend > 0 else base - a
    j = (root[0] + l1 * math.cos(ang), root[1] + l1 * math.sin(ang))
    # make sure the joint is on the asked side in screen terms (left of the limb = smaller x for a hanging limb)
    other = (root[0] + l1 * math.cos(base - a if bend > 0 else base + a), root[1] + l1 * math.sin(base - a if bend > 0 else base + a))
    if (bend < 0 and other[0] < j[0]) or (bend > 0 and other[0] > j[0]):
        j = other
    return j


def slab(t, a, b, w0, w1, col):
    """A straight limb segment from a to b, w0 wide at a and w1 at b, with straight edges (tube() is a chain of discs
    and leaves bumps on the outline), round caps at both ends for the joints."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    d = math.hypot(dx, dy) or 1.0
    nx, ny = -dy / d, dx / d
    t.poly([(a[0] + nx * w0 / 2, a[1] + ny * w0 / 2), (b[0] + nx * w1 / 2, b[1] + ny * w1 / 2),
            (b[0] - nx * w1 / 2, b[1] - ny * w1 / 2), (a[0] - nx * w0 / 2, a[1] - ny * w0 / 2)], col)
    for (x, y), w in ((a, w0), (b, w1)):
        t.ell(x - w / 2 + 0.5, y - w / 2 + 0.5, x + w / 2 - 0.5, y + w / 2 - 0.5, col)


def rot(p, origin, deg):
    """Rotate p round origin; positive deg turns clockwise on screen."""
    a = math.radians(deg)
    x, y = p[0] - origin[0], p[1] - origin[1]
    return (origin[0] + x * math.cos(a) - y * math.sin(a), origin[1] + x * math.sin(a) + y * math.cos(a))


def pole_axis(grip, ang, up, down):
    """Top and butt of a straight pole held at `grip`; ang 0 = upright, positive tips the top back (to the right)."""
    s, c = math.sin(math.radians(ang)), math.cos(math.radians(ang))
    return (grip[0] + up * s, grip[1] - up * c), (grip[0] - down * s, grip[1] + down * c)


def build(w, h, items):
    """Like boss_concepts.fig, but ("raw", fn) items draw flat marks straight onto the picture at their place in the
    layer order (no shading, outline or cast shadow), so nearer parts drawn later cover them."""
    c = Canvas(w, h)
    for it in items:
        if isinstance(it, tuple) and it[0] == "raw":
            it[1](ImageDraw.Draw(c.img))
        elif isinstance(it, tuple):
            part(c, *it)
        else:
            part(c, it)
    return c.img


# ---------------------------------------------------------------- Iron Marshal, posable

POLE_LEN = 80
ARM = (13, 12)             # upper arm, forearm
LEG = (12.5, 12.8)         # thigh, shin: straight at rest (hip to ankle is 25 px)

MARSHAL_IDLE = dict(
    body=(0, 0),           # shift of everything from the hips up
    head=(0, 0),           # extra shift of the helm (nod, lag)
    near_foot=(28, 84), far_foot=(38, 84),   # ankles; the sabot sits under them
    near_toe=0, far_toe=0,                   # sabot tilt in degrees (toe down > 0)
    far_knee=None,                           # set the far knee by hand (kneeling: knee on the floor), else IK
    grip=(10, 46),         # the near fist; the pole runs through it
    pole=0, grip_at=41,    # pole angle, how far up the pole from the butt the fist holds it
    pole_layer="front",    # "front": before the near arm; "top": over the near pauldron too (laid on the shoulder); "back"
    far_hand=(47, 51),
    hem=0,                 # cloak and tabard hem lag (px, + = back)
    flag_wave=0,           # cloth tip flutter (px)
    smear=None,            # (from_angle, to_angle) of a swing trail behind the pole head
    near_bend=0,           # force the near elbow's side (+1 back/down, -1 forward); 0 = by the hand's height
    flag_flip=False,       # cloth on the other side of the pole (hangs down when the pole is levelled forward)
    streak=0,              # straight smear behind the spearhead along the pole (a thrust), its length in px
    visor=1.0,             # the ghost light in the visor: 1 full, 0.5 dim (no highlight), 0 out
    wisp=None,             # his soul leaving: how far above the helm the little flame is (px), None = none
    alpha=1.0,             # the whole figure's opacity (the empty armour fading at the end of the death)
)


def marshal_pose(**over):
    p = dict(MARSHAL_IDLE)
    p.update(over)
    return p


def marshal_frame(p, W=176, H=132, OX=72, OY=44):
    """One frame of the Iron Marshal. Local coordinates are those of the still sprite (feet on y 87); the frame
    canvas puts local (0, 0) at (OX, OY), so there is room for the banner swinging round him."""
    def L(x, y):
        return (x + OX, y + OY)

    # A pole tilted by a few degrees comes out as a straight line with one or two steps in it, which reads as bent
    # wood. Near-upright poles are drawn exactly upright; sway is given by moving the fist instead.
    if abs(p["pole"]) < 10:
        p = dict(p, pole=0)
    B = p["body"]
    Hd = add(B, p["head"])

    def b(x, y):          # a point that moves with the body
        return L(x + B[0], y + B[1])

    def h(x, y):          # a point that moves with the helm
        return L(x + Hd[0], y + Hd[1])

    near_sh, far_sh = (23 + B[0], 29 + B[1]), (45 + B[0], 30 + B[1])
    near_hip, far_hip = (27.5 + B[0], 59 + B[1]), (37.5 + B[0], 59 + B[1])
    grip = p["grip"]
    top, butt = pole_axis(grip, p["pole"], POLE_LEN - p["grip_at"], p["grip_at"])
    hem = p["hem"]

    def cloak(t):   # from both shoulders down his back, torn at the hem
        t.poly([b(28, 24), b(46, 24), b(52, 44), L(56 + B[0] + hem, 84), L(51 + B[0] + hem, 80), L(47 + B[0] + hem, 86),
                L(42 + B[0] + hem, 79), L(38 + B[0] + hem, 84), b(34, 60)], OLDRED)

    def flag(t):   # crossbar 2 px below the spearhead socket, cloth hanging back from it, both turn with the pole
        o, a, w = top, p["pole"], p["flag_wave"]
        sx = -1 if p["flag_flip"] else 1   # flipped: the cloth hangs on the other side (under a levelled pole)
        def f(x, y):
            return L(*rot((o[0] + sx * x, o[1] + y), o, a))
        t.poly([f(1, 2), f(25, 2), f(25, 4), f(1, 4)], WOOD)
        t.poly([f(1, 4), f(25, 4), f(25, 23 + w), f(18, 19 + w), f(11, 24), f(1, 20)], FADED)

    def leg(t, hip, foot, toe, col, knee=None):   # thigh, greave, sabot pointing left
        knee = knee or ik(hip, foot, LEG[0], LEG[1], -1)
        # Only the lower half of the thigh: the upper half is always under the tabard, and its edge was what poked
        # out past the tabard's front as a 1 px hook whenever the knee bent.
        mid = ((hip[0] + knee[0]) / 2, (hip[1] + knee[1]) / 2)
        slab(t, L(*mid), L(*knee), 7, 7, col)
        slab(t, L(*knee), L(*foot), 7, 6, col)
        sab = [(-7, 0), (3, 0), (3, 3), (-8, 3)]
        t.poly([L(*rot((foot[0] + x, foot[1] + y), foot, toe)) for x, y in sab], col)

    def far_arm(t):   # hangs behind the body, fist at the hip
        hand = p["far_hand"]
        el = ik(far_sh, hand, ARM[0], ARM[1], +1)
        slab(t, L(*far_sh), L(*el), 6, 5, IRON_FAR)
        slab(t, L(*el), L(*hand), 5, 5, IRON_FAR)
        t.ell(*L(hand[0] - 4, hand[1] - 2), *L(hand[0] + 4, hand[1] + 6), IRON_FAR)

    def cuirass(t):
        t.poly([b(21, 25), b(45, 25), b(47, 33), b(44, 46), b(42, 54), b(24, 54), b(22, 46), b(19, 33)], IRON)
        t.poly([b(23, 52), b(43, 52), b(44, 60), b(22, 60)], IRON)

    def pauldron(t, sh, dx0, dy0, dx1, dy1, col):   # a dome over the shoulder with lames below
        x0, y0, x1, y1 = sh[0] + dx0, sh[1] + dy0, sh[0] + dx1, sh[1] + dy1
        t.ell(*L(x0, y0), *L(x1, y1), col)
        t.rect(*L(x0 + 1, (y0 + y1) / 2), *L(x1 - 1, y1 + 2), col)

    def tabard(t):
        t.poly([b(23, 50), b(42, 50), L(45 + B[0] + hem, 69 + B[1]), L(40 + B[0] + hem, 66 + B[1]),
                L(34 + B[0] + hem, 70 + B[1]), L(28 + B[0] + hem, 66 + B[1]), L(16 + B[0] + min(hem, 0), 70 + B[1])], OLDRED)   # front edge covers a bent thigh; it never swings back off it

    def belt(t):
        t.rect(*b(23, 49), *b(43, 51), LEATHER)
        t.rect(*b(31, 48), *b(35, 52), RUST)

    def helm(t):
        t.ell(*h(26, 4), *h(40, 14), IRON)
        t.rect(*h(26, 9), *h(40, 21), IRON)
        t.poly([h(26, 18), h(40, 18), h(38, 23), h(28, 23)], IRON)

    def plume(t):
        t.poly([h(33, 5), h(40, 0), h(47, 1), h(44, 4), h(40, 7)], OLDRED)

    def pole(t):
        t.line([L(*top), L(*butt)], WOOD, 2)
        tip = [(-1, 0), (-1, -3), (0, -6), (1, -6), (2, -3), (2, 0)]
        t.poly([L(*rot((top[0] + x - 0.5, top[1] + y), top, p["pole"])) for x, y in tip], IRON)

    def smear(t):   # one frame: a trail of ghost light where the pole head just was, only along the swing
        a0, a1 = p["smear"]
        up = POLE_LEN - p["grip_at"]
        n = 10
        outer = [pole_axis(grip, a0 + (a1 - a0) * k / n, up + 1, 0)[0] for k in range(n + 1)]
        inner = [pole_axis(grip, a0 + (a1 - a0) * k / n, up * (0.97 - 0.2 * k / n), 0)[0] for k in range(n, -1, -1)]
        t.poly([L(*q) for q in outer + inner], SMEAR)

    def streak(t):   # a thrust: two lines of ghost light trail the spearhead along the pole
        ax, ay = top[0] - butt[0], top[1] - butt[1]
        d = math.hypot(ax, ay)
        ux, uy, nx, ny = ax / d, ay / d, -ay / d, ax / d
        for off, k in ((-3, 1.0), (3, 0.7)):
            a = (top[0] - ux * 3 + nx * off, top[1] - uy * 3 + ny * off)
            b = (a[0] - ux * p["streak"] * k, a[1] - uy * p["streak"] * k)
            t.line([L(*a), L(*b)], SMEAR, 1)

    def near_arm(t):   # shoulder to the fist on the pole
        bend = p["near_bend"] or (-1 if grip[1] < near_sh[1] - 4 else +1)   # raised: elbow forward; lowered: back
        el = ik(near_sh, grip, ARM[0], ARM[1], bend)
        slab(t, L(*near_sh), L(*el), 7, 6, IRON)
        slab(t, L(*el), L(*grip), 6, 6, IRON)

    def fist(t):   # gauntlet closed round the pole; the pole shows on both sides
        t.rect(*L(grip[0] - 3, grip[1] - 3), *L(grip[0] + 3, grip[1] + 4), IRON)
        t.rect(*L(grip[0] + 2, grip[1] - 2), *L(grip[0] + 5, grip[1] + 3), IRON)

    # Small marks (visor, ridge, lames, rust, fingers, the flag's eye) are drawn right after the part they belong
    # to, as ("raw", fn) layers, so whatever lies nearer (pole, arm, fist) covers them like it covers the part.
    def flag_marks(d):
        # the march's eye on the cloth in every pose; its almond is laid out in the flag's own coordinates and
        # turned with the pole, so it follows the cloth's tilt instead of staying level
        sx = -1 if p["flag_flip"] else 1
        cx, cy = top[0] + sx * 8, top[1] + 10
        ring = [rot((cx + 3.2 * math.cos(k * math.tau / 16), cy + 1.9 * math.sin(k * math.tau / 16)), top, p["pole"])
                for k in range(16)]
        d.polygon([L(*q) for q in ring], fill=BONE, outline=OUT)
        ex, ey = L(*rot((cx, cy), top, p["pole"]))
        d.point((round(ex), round(ey)), fill=GHOST)

    def cuirass_marks(d):
        bx, by = b(0, 0)
        d.line([(bx + 33, by + 28), (bx + 33, by + 48)], fill=SEAM)         # cuirass ridge
        for x, y in ((25, 38), (40, 35), (30, 46)):
            d.point([(bx + x, by + y), (bx + x + 1, by + y)], fill=RUST_SPOT)

    def lames(d, sh, x0, x1, col):
        sx, sy = L(*sh)
        for dy in (0, 3):
            d.line([(round(sx + x0), round(sy + dy)), (round(sx + x1), round(sy + dy))], fill=col)

    def helm_marks(d):
        hx, hy = h(0, 0)
        d.rectangle([hx + 27, hy + 12, hx + 36, hy + 13], fill=DARK)       # visor slit, face turned left
        if p["visor"] > 0:
            d.point([(hx + 28, hy + 12), (hx + 29, hy + 12), (hx + 33, hy + 12), (hx + 34, hy + 12)], fill=GHOST)
        if p["visor"] >= 1:
            d.point([(hx + 28, hy + 13), (hx + 33, hy + 13)], fill=GHOST_HI)
        d.line([(hx + 31, hy + 15), (hx + 31, hy + 21)], fill=SEAM)
        for x in (29, 33):
            d.point([(hx + x, hy + 17), (hx + x, hy + 19)], fill=DARK)

    def fingers(d):
        gx, gy = round(L(*grip)[0]), round(L(*grip)[1])
        d.line([(gx + 1, gy - 1), (gx + 1, gy + 2)], fill=SEAM)            # fingers round the grip
        d.line([(gx + 3, gy - 1), (gx + 3, gy + 2)], fill=SEAM)

    back = p["pole_layer"] == "back"
    parts = [cloak, flag, ("raw", flag_marks)]
    if back:
        parts += [pole]
    parts += [lambda t: leg(t, far_hip, p["far_foot"], p["far_toe"], IRON_FAR, p["far_knee"]), far_arm,
              lambda t: leg(t, near_hip, p["near_foot"], p["near_toe"], IRON),
              cuirass, ("raw", cuirass_marks),
              lambda t: pauldron(t, far_sh, -7, -8, 6, 3, IRON_FAR), ("raw", lambda d: lames(d, far_sh, -6, 5, hexc("#383a46"))),
              tabard, belt, lambda t: t.rect(*b(27, 20), *b(39, 27), IRON), plume, helm, ("raw", helm_marks)]
    if p["smear"]:
        parts.append((smear, False, False))
    if p["streak"]:
        parts.append((streak, False, False))
    if p["pole_layer"] == "front":
        parts.append(pole)
    parts += [near_arm, lambda t: pauldron(t, near_sh, -8, -7, 6, 3, IRON), ("raw", lambda d: lames(d, near_sh, -7, 5, SEAM))]
    if p["pole_layer"] == "top":
        parts.append(pole)
    parts += [fist, ("raw", fingers)]
    if p["wisp"] is not None:
        def wisp(d):   # a small ghost flame rising out of the helm: a bright core, a pale tongue that sways
            hx, hy = h(0, 0)
            x, y = hx + 31, hy + 4 - p["wisp"]
            sway = 1 if p["wisp"] % 8 >= 4 else 0
            d.polygon([(x - 2, y + 2), (x + sway, y - 5), (x + 2, y + 2), (x, y + 4)], fill=GHOST)
            d.line([(x, y - 1), (x, y + 2)], fill=GHOST_HI)
        parts.append(("raw", wisp))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        a = img.getchannel("A").point(lambda v: round(v * p["alpha"]))
        img.putalpha(a)
    return img


def marshal_still():
    """The still sprite (Mobs/iron_marshal.png): idle frame 0."""
    return trim(marshal_frame(marshal_pose()))


# ---------------------------------------------------------------- Iron Marshal, animations

def marshal_idle():
    """Breath: chest and shoulders up 1 px, the helm a frame later; the fist stays on the planted pole."""
    P = marshal_pose
    return [(P(), 300),
            (P(body=(0, -1), hem=0, flag_wave=1), 260),
            (P(body=(0, -1), head=(0, 0), hem=1, flag_wave=1), 300),
            (P(body=(0, 0), head=(0, -1), hem=1, flag_wave=0), 260)]


def marshal_walk():
    """Six frames, three per step. The ground slides back under the planted foot (the game moves the boss);
    the body is lowest at contact and highest before the next one; the banner is carried, butt off the floor."""
    # The swinging foot passes under the knee or just ahead of it, so the shin hangs nearly upright; a foot left
    # behind the hip while lifted folds the leg into a "<" (the user's catch).
    near_x = [-4, -2, 1, 4, 0, -3]          # ankle x relative to the hip: a short, heavy stride
    near_y = [0, 0, 0, -1, -2, -1]          # lift of the swinging foot
    toe = [-6, 0, 0, 8, 0, -4]              # heel strike toe up, toe off toe down
    bob = [1, 0, 0, 1, 0, 0]                # down 1 px at contact; more bob folds the knees forward
    frames = []
    for i in range(6):
        j = (i + 3) % 6
        by = bob[i]
        frames.append((marshal_pose(
            body=(0, by),
            near_foot=(27.5 + near_x[i], 84 + near_y[i]), near_toe=toe[i],
            far_foot=(37.5 + near_x[j], 84 + near_y[j]), far_toe=toe[j],
            grip=(10 + (1 if i in (1, 4) else 0) - (1 if i in (2, 5) else 0), 44 + by),
            pole=0,
            far_hand=(47 - near_x[i] * 0.4, 51 + by),     # the far arm swings against the far leg
            hem=1 if i in (0, 3) else 0, flag_wave=i % 2), 110 if i in (0, 3) else 100))
    return frames


def marshal_strike():
    """The banner brought down overhead onto the floor in front of him.
    anticipation (the pole laid on the near shoulder, in front of the body and pauldron, under the helm's chin) - smear - hit (held) - follow-through - recover - overshoot."""
    P = marshal_pose
    return [(P(), 120),
            (P(body=(2, 1), head=(1, 0), grip=(15, 31), pole=74, grip_at=14, pole_layer="top", near_bend=1,
               far_hand=(49, 50), hem=-1), 220),
            (P(body=(3, 1), head=(1, 0), grip=(15, 32), pole=77, grip_at=14, pole_layer="top", near_bend=1,
               far_hand=(50, 50), hem=-1, flag_wave=1), 160),
            (P(body=(-2, 1), grip=(8, 30), pole=-55, grip_at=38, pole_layer="top", far_hand=(46, 50), hem=1,
               smear=(77, -55)), 60),
            (P(body=(-3, 2), head=(-1, 1), grip=(1, 48), pole=-116, grip_at=36, pole_layer="top", far_hand=(45, 52), hem=2), 190),
            (P(body=(-3, 2), head=(-1, 1), grip=(0, 49), pole=-120, grip_at=36, pole_layer="top", far_hand=(45, 52), hem=2), 120),
            (P(body=(-1, 1), grip=(6, 40), pole=-45, grip_at=38, pole_layer="top", hem=1), 110),
            (P(body=(1, 0), hem=-1), 100)]


# The moves (Docs/BossAttacks.md, BossMoves.cs). Each has a hold frame that the game loops while the move is
# telegraphed (the boss glows 0.8-1.1 s), marked in its docstring; the frames after it are the action.

def marshal_lunge():
    """Banner Lunge: the banner levelled at the hip, drawn back (hold: frame 2), then a step and a thrust 5 forward."""
    P = marshal_pose
    lv = dict(pole_layer="top", flag_flip=True, grip_at=30)
    return [(P(), 100),
            (P(body=(2, 1), grip=(22, 46), pole=-90, near_bend=1, far_hand=(49, 50), hem=-1, **lv), 160),
            (P(body=(3, 2), grip=(25, 47), pole=-92, near_bend=1, far_hand=(50, 50), hem=-1, flag_wave=1, **lv), 300),
            (P(body=(-5, 2), near_foot=(20, 84), grip=(-1, 45), pole=-90, streak=16, hem=1, **lv), 60),
            (P(body=(-7, 2), near_foot=(18, 84), grip=(-5, 45), pole=-89, hem=2, **lv), 190),
            (P(body=(-7, 2), near_foot=(18, 84), grip=(-6, 46), pole=-88, hem=2, flag_wave=1, **lv), 120),
            (P(body=(-3, 1), near_foot=(23, 84), grip=(5, 46), pole=-60, grip_at=36, pole_layer="top", hem=1), 120),
            (P(body=(1, 0), hem=-1), 100)]


def marshal_standard():
    """Planted Standard: the banner lifted high (hold: frame 2), then driven butt-first into the floor in front of
    him; he crouches over it while the ring goes out, then pulls it free."""
    P = marshal_pose
    return [(P(), 100),
            (P(body=(0, -1), grip=(12, 36), pole=0, flag_wave=1), 160),
            (P(body=(1, -1), head=(0, -1), grip=(13, 30), pole=3, flag_wave=2), 300),
            (P(body=(-1, 2), grip=(10, 50), pole=-2, hem=1, flag_wave=-1), 60),
            (P(body=(-1, 3), head=(0, 1), grip=(10, 53), pole=-2, hem=2, far_hand=(46, 55)), 220),
            (P(body=(-1, 3), head=(0, 1), grip=(10, 53), pole=-2, hem=1, far_hand=(46, 55), flag_wave=1), 200),
            (P(body=(0, 1), grip=(10, 49), pole=-1, hem=0), 140),
            (P(), 100)]


def marshal_volley():
    """Garrison Volley: the banner raised and waved (hold: frames 2-3, loop), then swept forward at the hero, the
    order to loose."""
    P = marshal_pose
    return [(P(), 100),
            (P(body=(1, -1), grip=(12, 38), pole=4, flag_wave=1), 140),
            (P(body=(1, -1), grip=(13, 36), pole=0, flag_wave=3), 260),
            (P(body=(1, -1), grip=(11, 36), pole=0, flag_wave=-1), 260),
            (P(body=(-2, 0), grip=(6, 34), pole=-50, pole_layer="top", smear=(6, -50), hem=1), 60),
            (P(body=(-3, 1), grip=(4, 35), pole=-58, pole_layer="top", hem=2, flag_wave=2), 260),
            (P(body=(-1, 0), grip=(8, 40), pole=-25, pole_layer="top", hem=1), 120),
            (P(body=(1, 0), hem=-1), 100)]


def marshal_charge_start():
    """Cavalry Charge, start: he crouches with the banner levelled like a lance (hold: frame 2)."""
    P = marshal_pose
    lv = dict(pole_layer="top", flag_flip=True, grip_at=30)
    return [(P(), 100),
            (P(body=(2, 2), grip=(20, 47), pole=-88, near_bend=1, far_hand=(49, 51), hem=-1, **lv), 160),
            (P(body=(3, 3), grip=(22, 48), pole=-90, near_bend=1, far_hand=(50, 52), hem=-1, flag_wave=1, **lv), 300)]


def marshal_charge_loop():
    """Cavalry Charge, the run (loops while he crosses the arena): leaning in, a long stride, the cloth streaming."""
    # Legs stay nearly straight at contact (no extra crouch) and the swinging foot is carried ahead of the knee,
    # so no leg folds into a "<".
    near_x = [-6, 0, 5, -3]
    near_y = [0, 0, 0, -2]
    toe = [-8, 0, 8, -4]
    bob = [0, -1, 0, -1]
    lv = dict(pole_layer="top", flag_flip=True, grip_at=30)
    out = []
    for i in range(4):
        j = (i + 2) % 4
        out.append((marshal_pose(body=(-4, bob[i]), near_foot=(23.5 + near_x[i], 84 + near_y[i]), near_toe=toe[i],
                                 far_foot=(33.5 + near_x[j], 84 + near_y[j]), far_toe=toe[j],
                                 grip=(6, 46 + bob[i]), pole=-89, far_hand=(44 - near_x[i] * 0.4, 51),
                                 hem=3, flag_wave=(i % 2) * 2, **lv), 80))
    return out


def marshal_charge_stop():
    """Cavalry Charge, the stop at the wall: heels dug in, the lance up, back to idle."""
    P = marshal_pose
    return [(P(body=(2, 2), near_foot=(22, 84), near_toe=-10, grip=(16, 44), pole=-70, grip_at=32, pole_layer="top",
               hem=-2), 160),
            (P(body=(1, 1), grip=(12, 44), pole=-30, grip_at=38, pole_layer="top", hem=-1), 120),
            (P(body=(1, 0)), 100)]


def marshal_ranks():
    """Form Ranks: the banner raised straight up overhead and held while the cloth flies (hold: frames 2-4, loop);
    the ghosts of his garrison answer it. Then it comes down to the floor."""
    P = marshal_pose
    up = dict(pole_layer="front")   # the raised arm lies over the upright pole; "top" would cut the forearm in two
    return [(P(), 100),
            (P(body=(0, -1), grip=(14, 32), pole=0, flag_wave=1, **up), 150),
            (P(body=(0, -2), head=(0, -1), grip=(14, 5), pole=0, flag_wave=2, **up), 220),
            (P(body=(0, -2), head=(0, -1), grip=(14, 4), pole=1, flag_wave=-1, **up), 220),
            (P(body=(0, -2), head=(0, -1), grip=(14, 4), pole=-1, flag_wave=3, **up), 220),
            (P(body=(0, 1), grip=(11, 48), pole=0, hem=1), 140),
            (P(), 100)]


def marshal_death():
    """Death, 5 s: the blow throws him back, his knees go, he sinks onto one knee leaning on the banner, the helm
    bows and the light in the visor dims and goes out; his soul leaves the helm as a little flame and rises, and
    the empty armour fades. The last frame is empty (the game removes the boss after it).

    The kneel, side view: the front leg's thigh runs forward almost level, its shin stands upright and the sabot
    lies flat, toe forward; the back knee is on the floor, its shin lies back along the floor and the sabot shows
    behind him, toe back. The banner's butt is planted ahead of the front toe and the pole leans back to his fist,
    so no limb end is hidden behind it."""
    P = marshal_pose
    kneel = dict(body=(-4, 10), near_foot=(11, 84), far_foot=(51, 80), far_toe=-90, far_knee=(39, 84),
                 grip=(6, 56), pole=21, grip_at=33, pole_layer="top", far_hand=(40, 62), hem=0,
                 flag_flip=True)
    bow = dict(head=(-1, 3), visor=0, **kneel)
    return [(P(body=(3, 1), head=(1, 0), grip=(13, 44), hem=-1, far_hand=(50, 50)), 200),
            (P(body=(0, 2), head=(1, 1), near_foot=(24, 84), grip=(11, 48), grip_at=36, hem=0, far_hand=(47, 53)), 300),
            (P(**kneel), 900),
            (P(head=(-1, 3), visor=0.5, **kneel), 800),
            (P(wisp=2, **bow), 250),
            (P(wisp=6, **bow), 250),
            (P(wisp=10, **bow), 250),
            (P(wisp=14, **bow), 250),
            (P(wisp=19, **bow), 250),
            (P(wisp=24, **bow), 250),
            (P(alpha=0.75, **bow), 350),
            (P(alpha=0.5, **bow), 350),
            (P(alpha=0.25, **bow), 350),
            (P(alpha=0.0, **bow), 250)]

MARSHAL = ("IronMarshal", "iron_marshal", marshal_frame,
           {"idle": marshal_idle, "walk": marshal_walk, "strike": marshal_strike, "lunge": marshal_lunge,
            "standard": marshal_standard, "volley": marshal_volley, "charge_start": marshal_charge_start,
            "charge_loop": marshal_charge_loop, "charge_stop": marshal_charge_stop, "ranks": marshal_ranks,
            "death": marshal_death})



# ---------------------------------------------------------------- Mother of Murmurs (1-2), posable

# Her eight legs at rest, as in the still sprite: (hip, knee, tip). Far legs first (in shadow), near legs after; in
# each side I, II reach forward and III, IV back. The femur and the rest of the leg keep their rest lengths in every
# pose (the knee is solved, always up: a spider's patella stands above both hip and tip).
MOTHER_FAR = [((38, 52), (26, 31), (13, 81)), ((44, 52), (37, 33), (29, 81)),
              ((52, 52), (60, 33), (62, 81)), ((56, 52), (72, 31), (82, 81))]
MOTHER_NEAR = [((36, 58), (18, 37), (3, 81)), ((42, 60), (30, 41), (19, 81)),
               ((52, 60), (64, 45), (70, 81)), ((57, 58), (81, 48), (91, 81))]
FACES = ((68, 29), (82, 29), (75, 40))

MOTHER_IDLE = dict(
    body=(0, 0),        # the spider: cephalothorax, stalk, abdomen and the legs' hips
    abdomen=(0, 0),     # extra shift of the abdomen (a breath, raising it to spin)
    torso=(0, 0),       # the woman from the waist up, on top of body
    head=(0, 0),        # extra shift of her head and hair
    feet=None,          # 8 tips (far I-IV, near I-IV) as offsets (dx, dy) from rest; None = all at rest
    lift={},            # raised legs, {index: (femur, tibia, metatarsus)} screen angles in degrees (0 right, 90
                        # down, 180 left, -90 up); segment lengths stay. A raised near leg is drawn over her body.
    tear=0,             # how far down her chest the tears have run this frame (0-3)
    drip=None,          # phase 0..1 of the tears falling from the faces on her abdomen to the floor; None = none
    arms=None,          # None: both palms over her eyes; else dict(near=(elbow, hand), far=(elbow, hand)), torso-local:
                        # the hands leave her face, the empty sockets show, the far arm goes behind her body
    mouth=0,            # her sob: 0 a slit, 1 open, 2 a wail
    wail=0,             # the faces on the abdomen: 0 weeping, 1 mouths open, 2 screaming
    freed=False,        # the lost have left: the faces are empty
    angry=False,        # the faces turn on the hero: a scowl (or the open scream), the tear still running
    wisps=(),           # ghost flames of the lost (abdomen-local points)
    fly=(),             # tears thrown up into the air (head-local points)
    trail=(),           # a smear behind a stabbing leg tip (floor-local polyline)
    ball=None,          # a ball of silk (floor-local centre) held or thrown by the front legs
    thread=None,        # a silk line from the spinnerets to this floor-local point
    alpha=1.0,
)


def mother_pose(**over):
    p = dict(MOTHER_IDLE)
    p.update(over)
    return p


def knee_up(hip, tip, l1, l2):
    """The knee of a spider leg: of the two places a femur l1 and the rest of the leg l2 can meet, the higher one."""
    dx, dy = tip[0] - hip[0], tip[1] - hip[1]
    d = max(1e-6, min(math.hypot(dx, dy), l1 + l2 - 0.01))
    a = math.acos(max(-1.0, min(1.0, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d))))
    base = math.atan2(dy, dx)
    ks = [(hip[0] + l1 * math.cos(base + s * a), hip[1] + l1 * math.sin(base + s * a)) for s in (1, -1)]
    return min(ks, key=lambda k: k[1])


def mother_frame(p, W=160, H=104, OX=33, OY=22):
    """One frame of the Mother. Local coordinates are the still sprite's (94 x 82, tips on y 81); the canvas puts
    local (0, 0) at (OX, OY): room for raised arms, a lifted abdomen and legs thrown forward."""
    from boss_sprites import HAIR, SPIDER, SPIDER_FAR, PALE_FAR, PALE_SH
    from act1 import PALE, TEAL_HI, TEAL_MID
    B, A = p["body"], add(p["body"], p["abdomen"])
    T = add(B, p["torso"])
    Hd = add(T, p["head"])
    feet = p["feet"] or [(0, 0)] * 8

    def at(o):
        return lambda x, y: (x + o[0] + OX, y + o[1] + OY)
    b, a, t, h = at(B), at(A), at(T), at(Hd)
    F = lambda x, y: (x + OX, y + OY)      # the floor does not move with her

    def leg(c, rest, off, col, angles=None):
        hip0, knee0, tip0 = rest
        l1, l2 = math.dist(hip0, knee0), math.dist(knee0, tip0)
        hip = b(*hip0)
        if angles:   # a raised leg, set by its joint angles
            fa, ta, ma = (math.radians(v) for v in angles)
            knee = (hip[0] + l1 * math.cos(fa), hip[1] + l1 * math.sin(fa))
            ankle = (knee[0] + 0.72 * l2 * math.cos(ta), knee[1] + 0.72 * l2 * math.sin(ta))
            tip = (ankle[0] + 0.3 * l2 * math.cos(ma), ankle[1] + 0.3 * l2 * math.sin(ma))
        else:
            tip = F(tip0[0] + off[0], tip0[1] + off[1])
            knee = knee_up(hip, tip, l1, l2)
            ankle = (knee[0] + (tip[0] - knee[0]) * 0.8, knee[1] + (tip[1] - knee[1]) * 0.55)
        tube(c, [hip, knee], 2.6, 2, col, 24)
        tube(c, [knee, ankle], 2, 1.4, col, 24)
        tube(c, [ankle, tip], 1.4, 0.6, col, 16)

    def torso(c):   # shoulders, a narrow waist that sinks into the spider, the neck
        c.poly([t(42, 56), t(50, 56), t(51, 47), t(53, 37), t(52, 31), t(40, 31), t(39, 37), t(41, 47)], PALE)
        c.rect(*t(43, 23), *t(48, 32), PALE)

    def hair_back(c):   # long grey hair down her back onto the spider
        c.poly([h(40, 8), h(46, 4), h(53, 8), t(56, 20), t(60, 36), t(57, 34), t(58, 47), t(53, 40), t(51, 49), t(48, 36)], HAIR)

    def fringe(c):   # over the crown and down the near side of the face
        c.poly([h(37, 14), h(39, 7), h(45, 4), h(51, 6), h(54, 12), h(53, 24), h(51, 14), h(46, 9), h(41, 11), h(39, 22), t(36, 31)], HAIR)

    def arm(c, shoulder, elbow, hand, col):   # elbow out to the side, forearm up and in, palm over the eye
        tube(c, [shoulder, elbow], 2.4, 2, col, 16)
        tube(c, [elbow, hand], 2, 1.8, col, 16)
        c.ell(hand[0] - 3, hand[1] - 4, hand[0] + 3, hand[1] + 3, col)

    def faces(d):   # the lost, on her abdomen: black mouths, blue eyes (the user's call)
        MOUTH = hexc("#07050b")
        for fx, fy in FACES:
            x, y = a(fx, fy)
            w = p["wail"]
            if p["freed"]:   # the souls are gone: an empty, faded mask
                d.ellipse([x - 4, y - 5, x + 4, y + 5], fill=hexc("#4a3d63"), outline=hexc("#2c2340"))
                continue
            d.ellipse([x - 4, y - 5, x + 4, y + 5], fill=hexc("#6e5a86"), outline=DARK)
            if p["angry"]:
                d.point([(x - 2, y - 1), (x + 2, y - 1)], fill=TEAL_HI)      # no brows (the user's call)
                d.line([(x - 2, y), (x - 2, y + 2)], fill=TEAL_MID)          # still weeping, as when calm
                if w:
                    d.ellipse([x - 1 - (w > 1), y + 2 - w, x + 1 + (w > 1), y + 3 + (w > 0)], fill=MOUTH)
                else:                                                         # a scowl, corners down
                    d.line([(x - 1, y + 2), (x + 1, y + 2)], fill=MOUTH)
                    d.point([(x - 2, y + 3), (x + 2, y + 3)], fill=MOUTH)
                continue
            d.point([(x - 2, y - 1), (x + 2, y - 1)], fill=TEAL_HI)
            d.line([(x - 2, y), (x - 2, y + 2)], fill=TEAL_MID)
            d.ellipse([x - 1 - (w > 1), y + 2 - w, x + 1 + (w > 1), y + 3 + (w > 0)], fill=MOUTH)

    def drips(d):
        # Tears of the lost: a bead swells on a face's chin, stretches, falls and splashes on the floor. Two faces,
        # half a cycle apart. The faces are on the near side of the abdomen, so the falling drop passes in front of
        # the near legs (drawn after them).
        if p["drip"] is None:
            return
        for (fx, fy), shift in ((FACES[2], 0.0), (FACES[1], 0.5)):
            f = (p["drip"] + shift) % 1.0
            x, chin = a(fx - 1, fy + 6)
            floor = F(0, 81)[1]
            if f < 0.25:
                d.point((x, chin), fill=TEAL_HI)
            elif f < 0.5:
                d.line([(x, chin), (x, chin + 1)], fill=TEAL_HI)
            elif f < 0.75:
                y = chin + (floor - chin) * (0.4 + 0.5 * (f - 0.5) / 0.25)
                d.line([(x, y - 1), (x, y + 1)], fill=TEAL_HI)
            else:
                d.point([(x - 2, floor - 1), (x + 2, floor - 1)], fill=TEAL_MID)
                d.line([(x - 1, floor), (x + 1, floor)], fill=TEAL_HI)

    def effects_back(d):   # behind the near legs: the smear of a stab
        if p["trail"]:
            hi, mid, _ = RAMPS[SMEAR]
            pts = [F(*q) for q in p["trail"]]
            d.line(pts, fill=mid, width=3)
            d.line(pts, fill=hi, width=1)

    def thread(d):   # silk from the spinnerets, under her body to the front legs: behind everything
        if p["thread"]:
            d.line([a(91, 44), F(*p["thread"])], fill=hexc("#d8d4e4"))

    def ball(c):   # the silk ball, in front of the legs that hold it
        x, y = F(*p["ball"])
        c.ell(x - 3, y - 3, x + 3, y + 3, ramp("#ecebf4", "#bdb8cc", "#7f7896"))

    def airborne(d):   # over everything: tears thrown up, the lost leaving as little flames
        for x, y in p["fly"]:
            q = h(x, y)
            d.line([q, (q[0], q[1] + 1)], fill=TEAL_HI)
        for x, y in p["wisps"]:
            x, y = a(x, y)
            sway = 1 if (int(y) // 4) % 2 else 0
            d.polygon([(x - 2, y + 2), (x + sway, y - 5), (x + 2, y + 2), (x, y + 4)], fill=GHOST)
            d.line([(x, y - 1), (x, y + 2)], fill=GHOST_HI)

    def chitin_marks(d):
        for x, y in ((40, 60), (48, 62), (56, 59)):
            d.point(b(x, y), fill=TEAL_MID)

    def mouth(d):   # a sob under the hands; open, or a wail
        m = p["mouth"]
        d.rectangle([*h(45, 24 - (1 if m == 2 else 0)), *h(46, 25 + m)], fill=DARK)

    open_ = p["arms"] is not None

    def eyes(d):   # what the hands hid: two empty sockets, tear tracks down the cheeks
        if not open_:
            return
        for x in (42, 48):
            d.rectangle([*h(x, 15), *h(x + 1, 17)], fill=DARK)
            d.line([h(x, 18), h(x, 22)], fill=TEAL_HI)

    def hand_marks(d):   # fingers when the palms cover the eyes
        if not open_:
            for x in (40, 42):
                d.line([h(x, 15), h(x, 19)], fill=PALE_SH)
            d.line([h(49, 15), h(49, 19)], fill=hexc("#5e4a5e"))

    def tears(d):   # down her chin and chest: marks of her body, so her arms cover them (the user's catch)
        k = p["tear"]
        d.line([h(43, 22), t(42, 27 + k)], fill=TEAL_HI)
        d.line([h(48, 22), t(49, 28 + k)], fill=TEAL_HI)
        for x, y in ((41, 36), (50, 37), (45, 40)):
            d.point(t(x, y + k), fill=TEAL_MID)

    if open_:
        (ne, nh), (fe, fh) = p["arms"]["near"], p["arms"]["far"]
        near_arm = lambda c: arm(c, t(41, 33), t(*ne), t(*nh), PALE)
        far_arm = lambda c: arm(c, t(51, 33), t(*fe), t(*fh), PALE_FAR)
    else:
        near_arm = lambda c: arm(c, t(41, 33), t(33, 31), h(42, 18), PALE)
        far_arm = lambda c: arm(c, t(51, 33), t(59, 31), h(50, 18), PALE_FAR)
    lift = p["lift"]
    parts = [("raw", thread),
             lambda c: [leg(c, r, feet[i], SPIDER_FAR, lift.get(i)) for i, r in enumerate(MOTHER_FAR)],
             lambda c: c.ell(*a(58, 18), *a(93, 58), SPIDER), ("raw", faces),
             lambda c: c.ell(*b(52, 44), *b(64, 56), SPIDER),
             hair_back,
             lambda c: c.ell(*b(30, 46), *b(62, 66), SPIDER), ("raw", effects_back),
             lambda c: [leg(c, r, feet[4 + i], SPIDER) for i, r in enumerate(MOTHER_NEAR) if 4 + i not in lift],
             ("raw", drips)]
    if p["ball"]:
        parts.append(ball)
    parts += [torso,
              lambda c: c.ell(*b(37, 50), *b(55, 58), SPIDER), ("raw", chitin_marks),   # chitin closes round her waist
              lambda c: c.ell(*h(38, 9), *h(52, 26), PALE), ("raw", mouth), ("raw", eyes), ("raw", tears),
              fringe]
    # The far arm is always in front of her head, hands on her face or not: moving it behind her body when the hands
    # leave the face made it jump behind her head in one frame (the user's catch on Embrace of Sorrow).
    # With the hands off her face the darker arm goes over the light one (the user's call on the Embrace's hug).
    parts += [near_arm, far_arm, ("raw", hand_marks)] if open_ else [far_arm, near_arm, ("raw", hand_marks)]
    for i in sorted(k for k in lift if k >= 4):   # a raised near leg: the spider's flank is nearer than the woman
        parts.append(lambda c, i=i: leg(c, MOTHER_NEAR[i - 4], (0, 0), SPIDER, lift[i]))
    parts.append(("raw", airborne))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def mother_still():
    """The still sprite (Mobs/mother_of_murmurs.png): idle frame 0."""
    return trim(mother_frame(mother_pose()))


def mother_idle():
    """Weeping: a sob lifts her shoulders, the head follows a frame later, the tears run on down her chest; the
    abdomen breathes. The spider's legs stand still."""
    P = mother_pose
    return [(P(drip=0.0), 300),
            (P(torso=(0, -1), tear=1, drip=0.25), 260),
            (P(torso=(0, -1), head=(0, -1), abdomen=(0, -1), tear=2, drip=0.5), 300),
            (P(head=(0, -1), tear=3, drip=0.75), 260)]


def mother_walk():
    """Spider gait: two sets of four legs step in turn (near I and III with far II and IV, then the others). The
    planted tips slide back under her (the game moves the boss); a stepping tip lifts and swings forward. The body
    hardly moves, the knees do the work; the woman sways 1 px."""
    dx = [-3, 0, 3, 1.5, -1, -3]          # tip x from rest: planted -3 .. +3, then swung forward
    lift = [0, 0, 0, 2, 3, 1]
    A = (4, 1, 6, 3)                        # indices in (far I-IV, near I-IV): near I, near III, far II, far IV
    frames = []
    for k in range(6):
        feet = []
        for i in range(8):
            j = k if i in A else (k + 3) % 6
            feet.append((dx[j], -lift[j]))
        frames.append((mother_pose(feet=feet, torso=(0, -1 if k in (1, 4) else 0), tear=k % 4,
                                  drip=k / 6), 110 if k in (0, 3) else 100))
    return frames


def legs(n1=(0, 0), f1=(0, 0)):
    """Tip offsets with the front pair moved: n1 = near I, f1 = far I (the others stay planted)."""
    return [f1, (0, 0), (0, 0), (0, 0), n1, (0, 0), (0, 0), (0, 0)]


def lifted_tip(i, angles, body=(0, 0)):
    """Where the tip of raised leg i ends up (local floor coordinates), for the silk ball and the smear trails."""
    hip0, knee0, tip0 = (MOTHER_FAR + MOTHER_NEAR)[i]
    l1, l2 = math.dist(hip0, knee0), math.dist(knee0, tip0)
    fa, ta, ma = (math.radians(v) for v in angles)
    x, y = hip0[0] + body[0], hip0[1] + body[1]
    x, y = x + l1 * math.cos(fa), y + l1 * math.sin(fa)
    x, y = x + 0.72 * l2 * math.cos(ta), y + 0.72 * l2 * math.sin(ta)
    return (x + 0.3 * l2 * math.cos(ma), y + 0.3 * l2 * math.sin(ma))


def arc(a, b, bulge=4, n=4):
    """A curved smear from a to b, bowed out to the front (left)."""
    return [(a[0] + (b[0] - a[0]) * k / n - bulge * math.sin(math.pi * k / n), a[1] + (b[1] - a[1]) * k / n)
            for k in range(n + 1)]


RAISE_N = (-120, 170, 130)     # near front leg reared: femur up and forward, knee high, tibia forward, tip hooked down
RAISE_F = (-110, 180, 140)     # far front leg reared
HALF_N = (-150, 150, 110)      # half raised (the first frame of a rear)
HALF_F = (-145, 155, 115)


# The moves (Docs/BossAttacks.md, BossMoves.cs): each docstring names its hold frames (Holds in BossAnimator.cs).

def mother_death():
    """Death, 4.4 s: the blow throws her back and the faces scream; her legs buckle outward and the spider sinks to
    the floor; she lowers her hands at last, her head bows; the lost leave the faces as little flames and the faces
    go empty; it all fades with the legs still splayed (the user dropped the leg curl). The last frame is empty."""
    P = mother_pose
    splay1 = [(-2, 0), (-1, 0), (1, 0), (2, 0), (-3, 0), (-2, 0), (2, 0), (3, 0)]
    splay2 = [(-6, 0), (-3, 0), (3, 0), (6, 0), (-8, 0), (-5, 0), (5, 0), (8, 0)]
    flat = [(-9, 0), (-5, 0), (5, 0), (9, 0), (-12, 0), (-7, 0), (7, 0), (12, 0)]
    # Limp arms: elbows out past her sides (or the arms melt into her body), hands in her lap.
    limp = dict(near=((33, 41), (41, 50)), far=((58, 41), (51, 50)))
    down = dict(body=(0, 12), torso=(-1, 1), head=(-1, 3), arms=limp, mouth=1)
    wisps = [[(68, 22), (82, 22), (75, 33)], [(67, 15), (83, 14), (75, 26)], [(68, 7), (82, 6), (76, 18)],
             [(66, -1), (84, -3), (75, 9)], [(67, -10), (83, -12), (76, 0)], [(68, -20), (82, -22), (75, -10)]]
    return [(P(body=(2, -1), torso=(2, -1), head=(1, 0), mouth=2, wail=2), 200),
            (P(body=(0, 3), torso=(1, 0), mouth=2, wail=2, feet=splay1), 300),
            (P(body=(0, 7), torso=(0, 1), head=(0, 1), mouth=1, wail=1, feet=splay2,
               arms=dict(near=((34, 32), (38, 26)), far=((58, 32), (54, 26)))), 300),
            (P(feet=flat, **down), 800),
            (P(feet=flat, wisps=wisps[0], **down), 250),
            (P(feet=flat, wisps=wisps[1], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[2], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[3], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[4], freed=True, **down), 250),
            (P(feet=flat, wisps=wisps[5], freed=True, **down), 250),
            (P(feet=flat, freed=True, alpha=0.66, **down), 350),
            (P(feet=flat, freed=True, alpha=0.33, **down), 350),
            (P(feet=flat, freed=True, alpha=0.12, **down), 350),
            (P(feet=flat, freed=True, alpha=0.0, **down), 250)]


def rage(frames):
    """The faces on her abdomen are angry from the wind-up to the recovery; the first and last frames stay calm so
    the attack starts from idle and goes back to it."""
    return [(dict(p, angry=0 < i < len(frames) - 1), ms) for i, (p, ms) in enumerate(frames)]


def mother_strike():
    """Her plain blow: the near front leg rears, knee high, and stabs down into the floor in front of her.
    Hold: frame 2."""
    P = mother_pose
    hold = lifted_tip(4, RAISE_N, (3, -2))
    return [(P(), 120),
            (P(body=(2, -1), lift={4: HALF_N}), 220),
            (P(body=(3, -2), torso=(1, 0), lift={4: RAISE_N}), 160),
            (P(body=(-1, 0), feet=legs(n1=(-8, -12)), trail=arc(hold, (-5, 69))), 60),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs(n1=(-12, 0))), 190),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs(n1=(-13, 0))), 120),
            (P(body=(-1, 0), feet=legs(n1=(-5, -4))), 110),
            (P(body=(1, 0)), 100)]


def mother_flurry():
    """Leg Flurry: both front legs rear, the near one stabs, rears again, then the far one stabs.
    Holds: frame 2 (before the first blow), frame 6 (before the second)."""
    P = mother_pose
    hn = lifted_tip(4, RAISE_N, (3, -2))
    hf = lifted_tip(0, RAISE_F, (2, -2))
    return [(P(), 100),
            (P(body=(2, -1), lift={4: HALF_N, 0: HALF_F}), 160),
            (P(body=(3, -2), lift={4: RAISE_N, 0: RAISE_F}), 200),
            (P(body=(0, -1), feet=legs(n1=(-8, -12)), lift={0: RAISE_F}, trail=arc(hn, (-5, 69))), 60),
            (P(body=(-2, 0), feet=legs(n1=(-12, 0)), lift={0: RAISE_F}), 180),
            (P(body=(1, -1), lift={4: HALF_N, 0: RAISE_F}), 150),
            (P(body=(2, -2), lift={4: RAISE_N, 0: RAISE_F}), 200),
            (P(body=(-1, -1), feet=legs(f1=(-8, -12)), lift={4: HALF_N}, trail=arc(hf, (5, 69))), 60),
            (P(body=(-3, 1), torso=(-1, 0), feet=legs((2, -6), (-12, 0))), 180),
            (P(body=(-1, 0), feet=legs((-2, -3), (-4, -3))), 120),
            (P(body=(1, 0)), 100)]


def mother_rain():
    """Weeping Rain: she throws her head back and wails at the sky, her tears flying up (they come down on the
    marks as the strikes). Hold: frames 2-3, loop."""
    P = mother_pose
    up = dict(torso=(1, -2), head=(2, -2), mouth=2)
    return [(P(), 100),
            (P(torso=(1, -1), head=(1, -1), mouth=1), 160),
            (P(fly=[(44, 2), (48, 0)], **up), 260),
            (P(fly=[(43, -2), (49, -4), (46, 0)], **up), 260),
            (P(torso=(0, -3), head=(1, -3), mouth=2, fly=[(40, -6), (45, -9), (50, -7), (47, -3)]), 60),
            (P(body=(0, 1), torso=(0, -3), head=(1, -4), mouth=2,
               fly=[(36, -12), (41, -16), (46, -18), (51, -15), (56, -11), (44, -8), (49, -9)]), 200),
            (P(torso=(0, -1), head=(0, -1), mouth=1, fly=[(33, -20), (40, -24), (47, -26), (54, -23), (60, -18)]), 160),
            (P(torso=(0, -1)), 120),
            (P(torso=(0, 1)), 100)]


def mother_snare():
    """Silk Snare: the abdomen rises and spins, the front legs rear with a ball of silk between their tips, then
    throw it down along the floor at the hero. Hold: frame 2."""
    P = mother_pose
    up = {4: (-125, 165, 100), 0: (-115, 172, 105)}
    half = {4: HALF_N, 0: HALF_F}
    b2 = lifted_tip(4, up[4], (2, 1))
    b1 = lifted_tip(4, half[4], (1, 1))
    return [(P(), 100),
            (P(body=(1, 1), abdomen=(2, -4), lift=half, thread=b1), 160),
            (P(body=(2, 1), abdomen=(3, -6), lift=up, ball=(b2[0], b2[1] + 2), thread=b2), 260),
            (P(body=(-1, 1), abdomen=(2, -4), feet=legs((-8, -12), (-10, -12)), ball=(-6, 66), thread=(-6, 66),
               trail=arc(b2, (-6, 66))), 60),
            (P(body=(-3, 2), abdomen=(1, -2), feet=legs((-10, 0), (-12, -2)), ball=(-4, 77), thread=(-4, 77)), 180),
            (P(body=(-3, 2), abdomen=(1, -2), feet=legs((-10, 0), (-12, 0))), 120),
            (P(body=(-1, 1), abdomen=(1, -1), feet=legs((-3, -3), (-3, -3))), 110),
            (P(body=(1, 0)), 100)]


def mother_embrace():
    """Embrace of Sorrow: for once her hands leave her face - the sockets are empty - she opens her arms wide, lunges
    and closes them on the hero, then covers her eyes again. Hold: frames 2-3, loop."""
    P = mother_pose
    wide = dict(near=((30, 24), (22, 14)), far=((62, 24), (70, 14)))
    wider = dict(near=((29, 23), (21, 12)), far=((63, 23), (71, 12)))
    return [(P(), 100),
            (P(arms=dict(near=((33, 30), (38, 24)), far=((59, 30), (54, 24))), mouth=1), 160),
            (P(body=(1, -1), torso=(1, -1), arms=wide, mouth=2), 300),
            (P(body=(1, -1), torso=(1, -2), arms=wider, mouth=2), 300),
            (P(body=(-3, 0), torso=(-2, 0), arms=dict(near=((28, 30), (18, 30)), far=((58, 28), (30, 26))), mouth=2), 60),
            (P(body=(-4, 1), torso=(-3, 1), arms=dict(near=((27, 34), (16, 36)), far=((50, 26), (22, 30))), mouth=2), 200),
            (P(body=(-4, 1), torso=(-3, 2), arms=dict(near=((28, 35), (20, 38)), far=((50, 27), (24, 33))), mouth=1), 160),
            (P(body=(-1, 0)), 140),
            (P(body=(1, 0)), 100)]


def mother_call():
    """Call the Lost: she lifts her hands to the sky, the faces on her abdomen scream and the lost rise out of them
    as little flames (the game brings them in as despair wisps). Hold: frames 2-4, loop."""
    P = mother_pose
    half = dict(near=((32, 26), (34, 16)), far=((60, 26), (58, 16)))
    up = dict(near=((33, 20), (35, 4)), far=((59, 20), (57, 4)))
    return [(P(), 100),
            (P(arms=half, mouth=1, wail=1), 150),
            (P(arms=up, mouth=2, wail=2, wisps=[(68, 24), (82, 24)]), 220),
            (P(arms=up, mouth=2, wail=2, wisps=[(68, 18), (82, 18), (75, 30)]), 220),
            (P(arms=up, mouth=2, wail=1, wisps=[(68, 12), (82, 12), (75, 24)]), 220),
            (P(arms=up, torso=(0, -1), mouth=2, wail=2, wisps=[(64, 0), (86, -2), (75, 8)]), 140),
            (P(arms=half, mouth=1, wisps=[(60, -12), (90, -14)]), 120),
            (P(), 100)]


MOTHER = ("MotherOfMurmurs", "mother_of_murmurs", mother_frame,
          {"idle": mother_idle, "walk": mother_walk, "death": mother_death,
           # every attack: the faces on her abdomen turn angry (rage)
           **{name: (lambda f=f: rage(f())) for name, f in (
               ("strike", mother_strike), ("flurry", mother_flurry), ("rain", mother_rain), ("snare", mother_snare),
               ("embrace", mother_embrace), ("call", mother_call))}})


# ---------------------------------------------------------------- Grave Gnawer (1-1), posable

# A blind pale grub as long as a cart, fat on what the kingdom throws into the pit. Side view, facing left.
# Segments from the head (0) to the tail (8): centre x, half width, half height, bottom y (local, floor at y 55).
# The three thoracic segments (1-3) stand a little off the floor on three pairs of short legs; the abdomen drags.
GNAW_SEGS = [(16, 12, 13, 46), (29, 9, 14, 46), (40, 9, 16, 47), (50, 10, 18, 49), (59, 10, 18, 53),
             (70, 10, 17, 54), (80, 9, 14, 54), (89, 8, 11, 54), (96, 6, 8, 54)]
GNAW_LEGS = [1, 2, 3]            # segments that carry a pair of legs
GNAW_LEG = (6, 7)                # femur, tibia
GNAW_FLOOR = 55

GNAWER_IDLE = dict(
    segs=None,     # per segment (dx, dy, dw, dh): shift and swelling, None = rest
    feet=None,     # six leg tips (near 1-3, far 1-3): (dx, lift) from rest
    maw=0.0,       # 0 closed ring, 1 wide open
    glow=1.0,      # the violet light in the throat
    sink=0,        # px below the floor (burrowing): everything under the floor line is cut off
    bones=None,    # spat bones in the air: (x, y, angle) local
    dirt=None,     # clods of earth: (x, y) local
    trail=None,    # a swing trail behind the head: polyline, local (not used: a neon line read as a stray beam)
    ghost=None,    # smear: where the head was on its way into the blow, as head offsets (dx, dy); drawn as the head
                   # itself stretched along the path, in its own pale colour
    suck=None,     # dust drawn into the maw: phase 0..1, None = none
    motes=None,    # the abyss light leaving her (death): violet motes (x, y) local
    smear="lines", # how `ghost` is shown (the user picked speed lines): "body" the head stretched, "none", "lines" speed lines, "echo" faded copies
    alpha=1.0,
)

# How much each segment follows the head when the front half rears, lunges or squashes (head 1 .. tail 0).
GNAW_FOLLOW = [1.0, 0.85, 0.65, 0.45, 0.25, 0.1, 0.0, 0.0, 0.0]


def gnaw_shape(rear=0, back=0, lunge=0, squash=0, swell=None, sag=None):
    """Segment offsets for a pose: rear = px the head rises (the thorax follows less and less), back = px the front
    pulls back (+) before a blow, lunge = px it throws forward (-), squash = px the front is flattened on impact,
    swell = {segment: px} a bulge (a bone coming up the throat, a swallow), sag = {segment: px} lost height only
    (an emptied skin going slack: shrinking the length too broke the tail into separate beads)."""
    segs = []
    for i, f in enumerate(GNAW_FOLLOW):
        up = rear * f * (1.15 - 0.15 * f)
        w = (swell or {}).get(i, 0)
        h = round((sag or {}).get(i, 0))
        segs.append((round(back * f + lunge * f), -round(up) + round(squash * f), w + round(squash * f * 0.6),
                     w - round(squash * f) - h))
    return segs


def gnawer_pose(**over):
    p = dict(GNAWER_IDLE)
    p.update(over)
    return p


def gnawer_frame(p, W=150, H=72, OX=38, OY=16):
    """One frame of the Gnawer. Layers: far legs (a step darker) - segments from the tail to the head, each with the
    junk stuck in it and its spots - the maw on the head's front - near legs."""
    from boss_concepts import maw as _unused  # noqa: F401  (the still sprite's round maw, redrawn here in profile)
    from act1 import PALE, VIOLET
    from world import GLOW_HI, VIO
    from boss_sprites import PALE_SH
    LEGC = ramp("#7a6896", "#54456f", "#362b50")    # chitin legs, a little lighter than the abyss flesh
    LEGF = VIO                                        # the far side, a step into shadow
    segs = p["segs"] or [(0, 0, 0, 0)] * len(GNAW_SEGS)
    feet = p["feet"] or [(0, 0)] * 6
    L = lambda x, y: (x + OX, y + OY)

    def seg_box(i):
        cx, rx, ry, bot = GNAW_SEGS[i]
        dx, dy, dw, dh = segs[i]
        rx, ry = rx + dw, ry + dh
        cx, bot = cx + dx, bot + dy + p["sink"]
        return cx - rx, bot - 2 * ry, cx + rx, bot

    def seg(i):
        def draw(t):
            x0, y0, x1, y1 = seg_box(i)
            t.ell(*L(x0, y0), *L(x1, y1), PALE)
        return draw

    def leg_tip(k):
        i = GNAW_LEGS[k % 3]
        cx, _, _, _ = GNAW_SEGS[i]
        dx, lift = feet[k]
        follow = segs[i][0] if abs(segs[i][0]) > 2 else 0   # a lunge or pull-back: the legs step along with it
        return L(cx - 4 + dx + follow + (2 if k >= 3 else 0), GNAW_FLOOR - lift)

    def leg(k, col):
        def draw(t):
            i = GNAW_LEGS[k % 3]
            x0, y0, x1, y1 = seg_box(i)
            hip = L((x0 + x1) / 2 + (2 if k >= 3 else 0), y1 - 3)
            tip = leg_tip(k)
            if tip[1] - hip[1] > sum(GNAW_LEG) - 1:      # reared off the floor: the legs hang, folded forward
                tip = (hip[0] - 4, hip[1] + 9)
            knee = knee_up(hip, tip, *GNAW_LEG)
            tube(t, [hip, knee], 1.5, 1.1, col, 16)
            tube(t, [knee, tip], 1.0, 0.5, col, 16)
        return draw

    def junk(i):
        # what it swallowed and could not digest, stuck in its back: an iron cage staple, a thigh bone, a rib
        x0, y0, x1, y1 = seg_box(i)
        cx = (x0 + x1) / 2
        if i == 3:
            return lambda t: (t.rect(*L(cx - 4, y0 - 11), *L(cx - 3, y0 + 3), IRON),
                              t.rect(*L(cx + 2, y0 - 11), *L(cx + 3, y0 + 3), IRON),
                              t.rect(*L(cx - 4, y0 - 12), *L(cx + 3, y0 - 11), IRON))
        if i == 5:
            return lambda t: (t.line([L(cx - 2, y0 + 3), L(cx + 2, y0 - 10)], BONE, 2),
                              t.ell(*L(cx, y0 - 13), *L(cx + 5, y0 - 8), BONE))
        if i == 6:
            return lambda t: t.line([L(cx - 1, y0 + 3), L(cx + 4, y0 - 7)], BONE, 2)
        return None

    def spots(i):
        x0, y0, x1, y1 = seg_box(i)
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        pts = {2: [(1, -3)], 3: [(-2, 4)], 4: [(1, -4), (-3, 6)], 5: [(2, 3)], 6: [(-1, -2)], 7: [(1, 2)]}.get(i, [])
        return lambda d: [d.point(L(cx + a, cy + b), fill=VIOLET) for a, b in pts]

    def mouth(d):
        # the round lamprey mouth on the front of the head, seen from the side: a narrow upright oval of teeth
        x0, y0, x1, y1 = seg_box(0)
        cy = (y0 + y1) / 2 + 1
        rx, ry = 3 + 2 * p["maw"], 8 + 2 * p["maw"]
        cx = x0 + rx - 1
        d.ellipse([*L(cx - rx, cy - ry), *L(cx + rx, cy + ry)], fill=DARK)
        for k in range(12):
            a = k * math.tau / 12
            ox, oy = cx + math.cos(a) * (rx - 0.5), cy + math.sin(a) * (ry - 1)
            ix, iy = cx + math.cos(a) * max(0.5, rx - 2.5), cy + math.sin(a) * (ry - 4)
            d.line([L(ox, oy), L(ix, iy)], fill=BONE)
        if p["glow"] > 0:
            g = 1 + p["maw"]
            d.ellipse([*L(cx - g, cy - 2 - g), *L(cx + g, cy + 2 + g)], fill=VIOLET)
            if p["glow"] >= 1:
                d.point(L(cx - 1, cy - 2), fill=GLOW_HI)

    def body(t):
        # one soft volume: the segments from the first thoracic one to the tail, so it shades and outlines as one
        for i in range(1, len(GNAW_SEGS)):
            x0, y0, x1, y1 = seg_box(i)
            t.ell(*L(x0, y0), *L(x1, y1), PALE)

    def folds(d):
        # the creases between segments: a dark line where the next segment tucks under, a light one on its lip
        for i in range(1, len(GNAW_SEGS) - 1):
            a, b = seg_box(i), seg_box(i + 1)
            x = (a[2] + b[0]) / 2 + 1
            top, bot = max(a[1], b[1]) + 3, min(a[3], b[3]) - 2
            if bot - top < 4:
                continue
            d.line([L(x, top), L(x - 1, bot)], fill=PALE_SH)
            d.line([L(x + 1, top + 1), L(x, bot - 1)], fill=PALE[0])

    parts = [leg(k, LEGF) for k in (3, 4, 5)]
    style = p["smear"] if p["ghost"] else "none"
    if style == "lines":   # under the body: they show only in the empty air the head came through
        def lines(d):
            # three straight speed lines behind the head, along the way it came, in the shadow tone of its own skin
            x0, y0, x1, y1 = seg_box(0)
            gx, gy = p["ghost"][0]
            n = math.hypot(gx, gy) or 1
            ux, uy = gx / n, gy / n
            cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
            if abs(uy) > abs(ux):      # a blow from above: the lines stand in the air over the head
                for off, ln in ((-7, 14), (0, 20), (7, 12)):
                    sx, sy = cx + ux * 12 - uy * off, cy + uy * 12 + ux * off
                    d.line([L(sx, sy), L(sx + ux * ln, sy + uy * ln)], fill=PALE_SH, width=1)
            else:                      # a lunge along the floor: the body is behind the head, so they run over its back
                for k, (dx0, ln) in enumerate(((2, 14), (6, 20), (3, 12))):
                    sx, sy = x0 + 6 + dx0, y0 - 2 - 3 * k
                    d.line([L(sx, sy), L(sx + ux * ln, sy + uy * ln * 0.5)], fill=PALE_SH, width=1)
        parts.append(("raw", lines))
    parts += [body, ("raw", folds)]
    for i in range(1, len(GNAW_SEGS)):
        parts.append(("raw", spots(i)))
    for i in (6, 5, 3):
        parts.append(junk(i))
    if style == "body":
        def smear(t):
            x0, y0, x1, y1 = seg_box(0)
            for gx, gy in p["ghost"]:
                t.ell(*L(x0 + gx + 2, y0 + gy + 2), *L(x1 + gx - 2, y1 + gy - 2), PALE)
        parts.append(smear)
    parts += [seg(0), ("raw", mouth)]

    def effects(d):
        SM = RAMPS[ramp("#efe2ff", "#b46bff", "#6e3aa8")]   # ramp() gives the mid colour; the shades are in RAMPS
        if p["trail"]:
            pts = [L(*q) for q in p["trail"]]
            d.line(pts, fill=SM[2], width=5)
            d.line(pts, fill=SM[1], width=3)
            d.line(pts, fill=SM[0], width=1)
        BN = RAMPS[BONE]
        for x, y, a in p["bones"] or []:
            # a gnawed thigh bone: a shaft with a knob at each end, outlined so it reads against the dark
            dx, dy = 3.5 * math.cos(math.radians(a)), 3.5 * math.sin(math.radians(a))
            ends = (L(x - dx, y - dy), L(x + dx, y + dy))
            d.line(ends, fill=OUT, width=3)
            for q in ends:
                d.ellipse([q[0] - 1.5, q[1] - 1.5, q[0] + 1.5, q[1] + 1.5], fill=OUT)
            d.line(ends, fill=BN[1], width=1)
            for q in ends:
                d.rectangle([q[0] - 1, q[1] - 1, q[0], q[1]], fill=BN[0])
        for x, y in p["motes"] or []:
            d.rectangle([L(x, y), L(x + 1, y + 1)], fill=VIOLET)
            d.point(L(x, y), fill=GLOW_HI)
        for x, y in p["dirt"] or []:
            d.rectangle([L(x - 1, y - 1), L(x + 1, y + 1)], fill=hexc("#3e3028"))
            d.rectangle([L(x - 1, y - 1), L(x, y)], fill=hexc("#6e5848"))
            d.point(L(x - 1, y - 1), fill=hexc("#9a8270"))
        if p["suck"] is not None:
            x0, y0, x1, y1 = seg_box(0)
            mx, my = x0 + 2, (y0 + y1) / 2 + 1
            for j, (sx, sy) in enumerate(((-30, -8), (-34, 6), (-26, 14), (-38, -2), (-22, -14), (-40, 10), (-18, 4))):
                f = (p["suck"] + j * 0.37) % 1.0
                a, b = L(mx + sx * (1 - f), my + sy * (1 - f)), L(mx + sx * (1 - f) * 0.8, my + sy * (1 - f) * 0.8)
                d.line([a, b], fill=hexc("#8a8290"), width=1)          # a streak of grit pulled toward the maw
                d.point(b, fill=hexc("#cbbf9f"))

    parts.append(("raw", effects))
    parts += [leg(k, LEGC) for k in (0, 1, 2)]
    img = build(W, H, parts)
    if style == "echo":
        # faded copies of the head on its way into the blow, fainter the further back, under the whole body
        back = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        gs = p["ghost"]
        for j, (gx, gy) in enumerate(gs):
            x0, y0, x1, y1 = seg_box(0)
            one = build(W, H, [lambda t, gx=gx, gy=gy: t.ell(*L(x0 + gx, y0 + gy), *L(x1 + gx, y1 + gy), PALE)])
            a = 0.25 + 0.3 * (j + 1) / len(gs)
            one.putalpha(one.getchannel("A").point(lambda v, a=a: int(v * a)))
            back.alpha_composite(one)
        back.alpha_composite(img)
        img = back
    if p["sink"]:
        floor = OY + GNAW_FLOOR
        img.paste((0, 0, 0, 0), (0, floor + 1, W, H))
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def gnawer_still():
    """The still sprite (Mobs/grave_gnawer.png): idle frame 0."""
    return trim(gnawer_frame(gnawer_pose()))


def gnawer_idle():
    """Breathing: a slow swell runs from the tail to the head, the throat light pulses, the legs stay planted."""
    P = gnawer_pose
    n = len(GNAW_SEGS)
    frames = []
    for k in range(4):
        segs = []
        for i in range(n):
            w = math.sin(math.tau * (k / 4 + (n - 1 - i) / n))
            segs.append((0, 0, 0, round(max(0.0, w))))
        frames.append((P(segs=segs, glow=1.0 if k in (1, 2) else 0.5), 300 if k in (0, 2) else 260))
    return frames


def gnawer_walk():
    """Crawl: a wave of contraction runs from the tail to the head (a segment bunches up, rises and swells as it
    passes, then stretches forward), and the three pairs of legs step in two tripods (near I and III with far II,
    then the others). Planted tips slide back under her at the game's speed."""
    P = gnawer_pose
    n = len(GNAW_SEGS)
    dx = [-3, 0, 3, 1.5, -1, -3]
    lift = [0, 0, 0, 2, 3, 1]
    A = (0, 2, 4)                       # near I, near III, far II
    frames = []
    for k in range(6):
        segs = []
        for i in range(n):
            ph = math.tau * (k / 6 - (n - 1 - i) / n)
            hump = max(0.0, math.cos(ph))
            segs.append((round(-1.5 * math.sin(ph)), -round(2 * hump), 0, round(hump)))
        feet = [(dx[k if j in A else (k + 3) % 6], lift[k if j in A else (k + 3) % 6]) for j in range(6)]
        frames.append((P(segs=segs, feet=feet), 100))
    return frames


def gnawer_strike():
    """Her plain bite: the front half rears and pulls back, the maw opening; she throws the head forward along the
    floor and the ring of teeth snaps shut. Hold: frame 2."""
    P, S = gnawer_pose, gnaw_shape
    return [(P(), 120),
            (P(segs=S(rear=7, back=4), maw=0.3), 200),
            (P(segs=S(rear=12, back=6), maw=0.8), 200),
            (P(segs=S(rear=1, lunge=-9), maw=1.0, ghost=[(13, -10), (9, -6), (5, -3)]), 60),
            (P(segs=S(lunge=-10, squash=1), maw=0.0), 180),
            (P(segs=S(lunge=-8)), 120),
            (P(segs=S(lunge=-3)), 110),
            (P(segs=S(back=1)), 100)]


def gnawer_spit():
    """Bone Spit: she rears, a bulge of bones works up her throat into the head, and she retches them up with the
    maw wide. Hold: frames 2-3, loop. The bones themselves are not in the frames: the game throws them as objects
    (fx/bone.png) in an arc from her maw to the marks, and they hurt only where they land."""
    P, S = gnawer_pose, gnaw_shape
    spit = high = None
    return [(P(), 100),
            (P(segs=S(rear=14, back=3), maw=0.3), 160),
            (P(segs=S(rear=20, back=4, swell={2: 2, 3: 1}), maw=0.4), 260),
            (P(segs=S(rear=21, back=4, swell={0: 1, 1: 2}), maw=0.5), 260),
            (P(segs=S(rear=18, lunge=-2), maw=1.0, bones=spit), 60),
            (P(segs=S(rear=16, lunge=-1), maw=0.7, bones=high), 200),
            (P(segs=S(rear=6), maw=0.2), 160),
            (P(segs=S(rear=1)), 100)]


def gnawer_burrow():
    """Burrow, the dive: she rears, then drives her head into the floor and pours in after it, clods flying.
    Hold: frame 2 (reared). The game hides her when the frames end; she comes up again with 'emerge'."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(4, 50), (-2, 46), (10, 44), (16, 49)]
    return [(P(), 80),
            (P(segs=S(rear=8, back=3), maw=0.3), 140),
            (P(segs=S(rear=12, back=4), maw=0.5), 200),
            (P(segs=S(rear=-8, lunge=-4), sink=2, dirt=clods), 90),
            (P(segs=S(rear=-20, lunge=-5), sink=6, dirt=[(x - 3, y - 6) for x, y in clods]), 90),
            (P(segs=S(rear=-30, lunge=-6), sink=18, dirt=[(x - 5, y - 9) for x, y in clods[:3]]), 90),
            (P(segs=S(rear=-30, lunge=-6), sink=34, dirt=[(x - 6, y - 7) for x, y in clods[:2]]), 90)]


def gnawer_emerge():
    """Burrow, the rise: she bursts up through the floor under the hero, maw open, earth thrown up round her, and
    settles. No hold: the hit lands as she breaks the floor."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(0, 44), (10, 38), (22, 42), (-6, 48), (32, 46)]
    return [(P(segs=S(rear=16), sink=30, maw=1.0, dirt=clods), 70),
            (P(segs=S(rear=16), sink=14, maw=1.0, dirt=[(x - 2, y - 10) for x, y in clods]), 80),
            (P(segs=S(rear=14), sink=4, maw=0.8, dirt=[(x - 3, y - 12) for x, y in clods]), 160),
            (P(segs=S(rear=8), maw=0.3, dirt=[(x - 4, y - 6) for x, y in clods[:3]]), 140),
            (P(segs=S(rear=2), dirt=[(x - 4, y + 2) for x, y in clods[:2]]), 120),
            (P(), 100)]


def gnawer_maw():
    """Gnawing Maw: she pulls back and her mouth opens to the full ring; dust and grit stream into it (the game drags
    the hero in for a second), then she throws herself forward and bites. Hold: frame 2."""
    P, S = gnawer_pose, gnaw_shape
    wide = dict(segs=S(rear=2, back=3, swell={0: 2}), maw=1.6)   # the ring opened past its rest size
    return [(P(), 100),
            (P(segs=S(rear=4, back=4), maw=0.4), 160),
            (P(**wide), 200),
            *[(P(**dict(wide, segs=S(rear=2, back=3, swell={0: 2 + k % 2, 1: k % 2})), suck=k / 4), 250) for k in range(4)],
            (P(segs=S(lunge=-8), maw=1.0, ghost=[(9, -2), (5, -1)]), 60),
            (P(segs=S(lunge=-9, squash=1), maw=0.0), 180),
            (P(segs=S(lunge=-4)), 120),
            (P(segs=S(back=1)), 100)]


def gnawer_quake():
    """Grave Quake: she rears as high as she can, trembling, and slams her whole front down on the floor; earth
    jumps up on both sides. Hold: frames 2-3, loop."""
    P, S = gnawer_pose, gnaw_shape
    clods = [(-4, 50), (6, 46), (16, 48), (-12, 52), (28, 50), (36, 52)]
    return [(P(), 100),
            (P(segs=S(rear=14, back=2), maw=0.2), 160),
            (P(segs=S(rear=26, back=3), maw=0.3), 300),
            (P(segs=S(rear=27, back=4), maw=0.3), 300),
            (P(segs=S(rear=4, lunge=-2), maw=0.6, ghost=[(5, -22), (4, -15), (2, -9)]), 60),
            (P(segs=S(lunge=-3, squash=3), dirt=clods), 200),
            (P(segs=S(lunge=-2, squash=1), dirt=[(x + (1 if x > 10 else -1), y - 6) for x, y in clods]), 160),
            (P(segs=S(lunge=-1), dirt=[(x + (2 if x > 10 else -2), y) for x, y in clods[:3]]), 120),
            (P(), 100)]


def gnawer_bone():
    """The spat bone (fx/bone.png): a gnawed thigh bone, centred on an 11 x 11 canvas so it spins round its middle."""
    def bone(t):
        t.line([(3, 5), (7, 5)], BONE, 2)
        for x in (2, 8):
            t.ell(x - 1.5, 3, x + 0.5, 5, BONE)
            t.ell(x - 1.5, 5, x + 0.5, 7, BONE)
    return build(11, 11, [bone])


def gnawer_death():
    """Death, 4.4 s: she rears with the maw wide, whips her head down into the floor, rears once more, weaker, and
    collapses, the little legs curling up under her. Then she goes slack like an emptied skin, from the tail up, the
    violet light of the abyss leaves her maw as motes and goes out, and she fades. The last frame is empty."""
    P, S = gnawer_pose, gnaw_shape
    curl = [(-5, 0)] * 6                   # limp legs splayed forward on the floor (curled up they read as blobs)
    half = [(-2, 1)] * 6
    slack = lambda k: {i: -k * (0.5 + 0.5 * (i - 3) / 5) for i in range(3, 9)} | {0: -min(k, 2) / 2, 1: -k / 3, 2: -k / 2.5}
    flat = lambda k, **o: P(segs=S(squash=3, lunge=-2, sag={i: -v for i, v in slack(k).items()}), feet=curl, **o)
    mouth = (-2, 44)                       # where the maw rests on the floor (local)
    rise = lambda n: [(mouth[0] + a, mouth[1] - n * 5 - b) for a, b in ((0, 0), (4, 3), (-3, 5), (2, 8))]
    clods = [(-4, 50), (6, 47), (14, 50)]
    return [(P(segs=S(rear=14, back=5), maw=1.4), 200),
            (P(segs=S(rear=-4, lunge=-3, squash=2), maw=0.6, dirt=clods), 300),
            (P(segs=S(rear=8, back=2), maw=1.0, feet=half), 300),
            (P(segs=S(squash=3, lunge=-2), maw=0.4, feet=curl, dirt=[(x - 2, y - 4) for x, y in clods]), 900),
            (flat(2, maw=0.3, glow=0.5, motes=rise(0)[:2]), 300),
            (flat(4, maw=0.3, glow=0.5, motes=rise(1)), 300),
            (flat(6, maw=0.2, glow=0.0, motes=rise(2)), 300),
            (flat(6, maw=0.2, glow=0.0, motes=rise(3)[1:]), 250),
            (flat(6, maw=0.2, glow=0.0, motes=rise(4)[2:]), 250),
            (flat(6, maw=0.2, glow=0.0, alpha=0.66), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.33), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.12), 350),
            (flat(6, maw=0.2, glow=0.0, alpha=0.0), 250)]


# ---------------------------------------------------------------- Echo Wyrm (1-3), posable

# A blind cave serpent that hunts by sound. Cobra pose, side view, facing left: the back two thirds lie on the floor
# and run back to a thin tail, the front third rears up in an S with the belly forward, under a big wedge head.
# Behind the head an echo hood: a fan of membrane on long ribs (a cobra's hood), the far half behind the neck, the
# near half over it. Snake anatomy kept: belly scutes (one wide plate per vertebra) on the ventral side, small dorsal
# scales with a row of dark blotches down the back (each with a violet resonance spot), the thickest girth at mid
# body, the head wider than the neck, the mouth line rising at the back, two front fangs, a forked tongue.
WYRM_FLOOR = 106
WYRM_SPINE = ((182, 97), (172, 103), (154, 100.5), (132, 95.5), (108, 94.5), (88, 94.5), (70, 90), (60, 78),
              (63, 62), (73, 50), (74, 38), (68, 31))

WYRM_IDLE = dict(
    spine=WYRM_SPINE,   # control points of the centre line, tail tip first, neck end last
    slide=0.0,          # px the skin has slid along the body (scales and blotches travel with it as it crawls)
    head=(0, 0),        # extra shift of the head
    tilt=0.0,           # head tilt in degrees (+ = snout down, - = snout up)
    jaw=0.0,            # 0 shut .. 1 wide open
    tongue=0.0,         # 0 in .. 1 flicked all the way out
    hood=0.5,           # 0 laid flat .. 1 spread wide
    hump=None,          # (phase 0..1, height px): humps running tail -> head along the part on the floor (crawl)
    lines=None,         # (dx, dy): the way the head just moved fast; speed lines trail behind it (the smear)
    burst=None,         # (radius px, "lance" | "shriek"): sound waves from the mouth
    dust=0,             # dust kicked up where the head hit the floor: 0 none, 1, 2 (bigger, settling)
    flash=False,        # the resonance spots flare (the echo of Coil Strike)
    motes=0,            # px the resonance spots' light has risen off the body as motes (dying)
    glow=1.0,           # brightness of the violet spots and teal pits
    alpha=1.0,
)

WYRM_SKIN = ramp("#7a7294", "#565070", "#36324a")
WYRM_BELLY = ramp("#a8a2bc", "#7e7896", "#56506e")
WYRM_HOOD = ramp("#7fd0dc", "#3f8ea2", "#215a6a")
WYRM_HOOD_FAR = ramp("#4a94a4", "#29606e", "#163c48")


def wyrm_pose(**over):
    """A pose: the rest pose with some keys changed."""
    p = dict(WYRM_IDLE)
    p.update(over)
    return p


def spline(pts, n=16):
    """Catmull-Rom curve through the points."""
    P = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        for k in range(n):
            t = k / n
            out.append(tuple(0.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t
                                    + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    out.append(tuple(pts[-1]))
    return out


def wyrm_girth(u):
    """Radius at u (0 tail tip .. 1 neck end): a thin tail swelling to the mid body, a little narrower at the neck."""
    if u < 0.42:
        return 1 + 10.5 * (u / 0.42) ** 0.7
    if u < 0.74:
        return 11.5
    return 11.5 - 3 * (u - 0.74) / 0.26


def spine_len(spine):
    c = spline(spine)
    return sum(math.dist(c[i - 1], c[i]) for i in range(1, len(c)))


def wyrm_samples(spine):
    """The centre line resampled every px: (x, y, r, tangent tail->head, back normal, arc length). The girth goes by
    the length from the tail tip against the rest pose, so a pose that sways the raised part leaves the tail alone."""
    c = spline(spine)
    acc = [0.0]
    for i in range(1, len(c)):
        acc.append(acc[-1] + math.dist(c[i - 1], c[i]))
    tot, out, j = acc[-1], [], 0
    base = WYRM_LEN
    s = 0.0
    while s <= tot:
        while j < len(c) - 2 and acc[j + 1] < s:
            j += 1
        f = (s - acc[j]) / ((acc[j + 1] - acc[j]) or 1)
        x = c[j][0] + (c[j + 1][0] - c[j][0]) * f
        y = c[j][1] + (c[j + 1][1] - c[j][1]) * f
        dx, dy = c[j + 1][0] - c[j][0], c[j + 1][1] - c[j][1]
        n = math.hypot(dx, dy) or 1
        tx, ty = dx / n, dy / n
        out.append((x, y, wyrm_girth(min(1.0, s / base)), (tx, ty), (-ty, tx), s))
        s += 1
    return out


WYRM_LEN = spine_len(WYRM_SPINE)
WYRM_RISE = 104     # arc length (px from the tail tip) where the body leaves the floor


# Offsets of the raised part's control points (7 .. 11, the neck end last) at full lunge and full slam.
WYRM_LUNGE = ((-4, 4), (-14, 10), (-26, 14), (-34, 18), (-38, 22))     # the neck thrown forward and down, head level
WYRM_SLAM = ((-4, 8), (-12, 22), (-22, 38), (-30, 52), (-34, 63))      # the whole front laid on the floor, chin down


def wyrm_spine(sway=0.0, rise=0.0, lunge=0.0, slam=0.0, tail=(0, 0)):
    """The rest spine with the raised part swayed forward (sway < 0) or back and lifted (rise), more toward the head,
    thrown forward (lunge 0..1) or brought down onto the floor (slam 0..1); the part on the floor stays put.
    tail moves the tail tip."""
    pts = [list(q) for q in WYRM_SPINE]
    for k, (i, w) in enumerate(zip(range(7, 12), (0.15, 0.4, 0.65, 0.85, 1.0))):
        pts[i][0] += sway * w + WYRM_LUNGE[k][0] * lunge + WYRM_SLAM[k][0] * slam
        pts[i][1] += -rise * w + WYRM_LUNGE[k][1] * lunge + WYRM_SLAM[k][1] * slam
    pts[0][0] += tail[0]
    pts[0][1] += tail[1]
    return tuple(tuple(q) for q in pts)


def wyrm_frame(p, W=192, H=112, OX=40, OY=34):
    """One frame, drawn on W x H and laid on a canvas OX wider on the left (the lunge reaches past the old snout) and
    OY taller on top (the rear and the shriek), feet still on the bottom row."""
    q = dict(p)
    q["spine"] = tuple((x + OX, y + OY) for x, y in p["spine"])
    return wyrm_draw(q, W + OX, H + OY)


def wyrm_draw(p, W, H):
    S = wyrm_samples(p["spine"])
    n = len(S)
    if p["hump"]:
        # humps along the floor part, fading out at the tail tip and where the body rises
        ph, h = p["hump"]
        out = []
        for x, y, r, tg, bk, s in S:
            fade = min(1.0, max(0.0, (s - 8) / 16), max(0.0, (WYRM_RISE - 6 - s) / 16))
            b = max(0.0, math.sin(math.tau * (x / 40 + ph))) ** 2
            out.append((x, y - h * b * fade, r, tg, bk, s))
        S = out
    hx, hy = S[-1][0] + p["head"][0], S[-1][1] + p["head"][1]
    ANCHOR = (39, 19)                       # back-bottom of the skull, on the neck's end
    HS = 1.25                               # head scale: a big head on a thinner neck

    def Hd(x, y):
        x, y = rot((x, y), ANCHOR, -p["tilt"])
        return (hx + (x - ANCHOR[0]) * HS, hy + (y - ANCHOR[1]) * HS)

    hinge = (36, 19)
    J = lambda x, y: Hd(*rot((x, y), hinge, -18 * p["jaw"]))   # a modest gape: the mouth stays a slot
    glow = p["glow"]
    mix = lambda a, b, f: tuple(int(a[i] + (b[i] - a[i]) * min(1.0, f)) for i in range(3)) + (255,)

    # the hood: a fan on the neck's back a little below the head
    hk = S[max(0, n - 10)]
    hc = (hk[0] + hk[4][0] * 4, hk[1] + hk[4][1] * 4)
    reach = 14 + 11 * p["hood"]

    def fan(a0, a1, r, ribs=7):
        pts = [hc]
        for k in range(2 * ribs - 1):
            a = math.radians(a0 + (a1 - a0) * k / (2 * ribs - 2))
            rr = r if k % 2 == 0 else r * 0.8
            pts.append((hc[0] + math.cos(a) * rr, hc[1] + math.sin(a) * rr))
        return pts

    def hood_far(t):
        t.poly([(x + 3, y - 2) for x, y in fan(-135, 35, reach + 2)], WYRM_HOOD_FAR)

    def hood_near(t):
        t.poly(fan(-118, 22, reach), WYRM_HOOD)

    def hood_ribs(d):
        for k in range(7):
            a = math.radians(-118 + 140 * k / 6)
            tip = (hc[0] + math.cos(a) * (reach - 1), hc[1] + math.sin(a) * (reach - 1))
            d.line([(hc[0] + math.cos(a) * 5, hc[1] + math.sin(a) * 5), tip], fill=hexc("#215a6a"))
            d.point(tip, fill=mix(hexc("#3f8ea2"), hexc("#d8fbff"), glow))

    def body(t):
        for x, y, r, *_ in S:
            t.ell(x - r, y - r, x + r, y + r, WYRM_SKIN)

    def belly(t):
        for x, y, r, _, (bx, by), s in S[int(n * 0.06):]:
            o, rr = r * 0.62, r * 0.4
            t.ell(x - bx * o - rr, y - by * o - rr, x - bx * o + rr, y - by * o + rr, WYRM_BELLY)

    def skin(d):
        sl = p["slide"]
        for x, y, r, (tx, ty), (bx, by), s in S[int(n * 0.08):]:
            k = int(math.floor(s - sl))
            # belly scutes: a line across the plate every 3 px
            if k % 3 == 0:
                d.line([(x - bx * (r * 0.32), y - by * (r * 0.32)), (x - bx * (r - 1.5), y - by * (r - 1.5))],
                       fill=hexc("#56506e"))
            # dorsal scales: sparse dark ticks in staggered rows on the flank
            if k % 4 == 0 and r > 6:
                for f in ((0.05, 0.5) if (k // 4) % 2 else (0.28, 0.72)):
                    d.point((x + bx * r * f - tx, y + by * r * f - ty), fill=hexc("#3a3550"))
            # blotches down the back, each with a resonance spot
            if k % 12 == 0 and r > 5:
                cx, cy = x + bx * r * 0.42, y + by * r * 0.42
                d.polygon([(cx - tx * 3, cy - ty * 3), (cx + bx * 2, cy + by * 2), (cx + tx * 3, cy + ty * 3),
                           (cx - bx * 2, cy - by * 2)], fill=hexc("#28243a"))
                if p["flash"]:
                    d.line([(cx - 1, cy), (cx + 1, cy)], fill=hexc("#c58cff"))
                    d.line([(cx, cy - 1), (cx, cy + 1)], fill=hexc("#c58cff"))
                    d.point((cx, cy), fill=hexc("#f0dcff"))
                else:
                    d.point((cx, cy), fill=mix(hexc("#3a3550"), hexc("#c58cff"), glow))
                if p["motes"]:
                    # the light leaves each spot as a mote that rises and drifts a little, fading as it goes
                    m = p["motes"]
                    drift = (1 if (k // 12) % 2 else -1) * round(m / 8)
                    col = hexc("#f0dcff") if m < 10 else hexc("#c58cff") if m < 18 else hexc("#8a5ad0")
                    mx_, my_ = round(cx + drift), round(cy - m)
                    if m < 18:   # a small cross of light, shrinking to a point as it fades
                        d.line([(mx_ - 1, my_), (mx_ + 1, my_)], fill=hexc("#8a5ad0"))
                        d.line([(mx_, my_ - 1), (mx_, my_ + 1)], fill=hexc("#8a5ad0"))
                    d.point((mx_, my_), fill=col)

    # head: upper head down to the mouth line, the lower jaw hinged at the back
    # a rounded snout, a high crown and a wide back of the head (the jaw muscles), the jaw corner low at the back
    upper = [(0, 14), (2, 10), (8, 7), (16, 4), (26, 3), (34, 5), (40, 9), (43, 14), (42, 19), (36, 20), (28, 19),
             (12, 19), (3, 19)]
    lower = [(38, 19), (4, 19), (2, 21), (6, 24), (20, 26), (34, 26), (41, 23)]

    def mouth(d):
        if p["jaw"] > 0.05:
            d.polygon([Hd(36, 19), Hd(3, 19), J(4, 20), J(34, 20)], fill=hexc("#1c1424"))
            d.line([J(8, 20), J(32, 21)], fill=hexc("#8a3a6a"))          # the gums of the lower jaw

    def tongue(d):
        if p["tongue"] > 0.05:
            L = 4 + 10 * p["tongue"]
            a, b = Hd(1, 20), Hd(1 - L, 20)
            d.line([a, b], fill=hexc("#b0407a"))
            d.line([b, Hd(-2 - L, 18)], fill=hexc("#b0407a"))
            d.line([b, Hd(-2 - L, 22)], fill=hexc("#b0407a"))

    def head_marks(d):
        # mouth line, rising at the back
        if p["jaw"] <= 0.05:
            d.line([Hd(3, 19), Hd(30, 19), Hd(37, 17)], fill=hexc("#1c1828"))
        # upper lip scales with the glowing sound pits between them
        for x in range(6, 31, 5):
            d.line([Hd(x, 15), Hd(x, 18)], fill=hexc("#8a84a0"))
            d.point(Hd(x + 2, 17), fill=mix(hexc("#3a3550"), hexc("#9fe0e8"), glow))
        # big head plates on top, the brow scale over the blind eye, the milky eye, the nostril
        d.line([Hd(12, 6), Hd(14, 10)], fill=hexc("#3a3550"))
        d.line([Hd(19, 4), Hd(21, 9)], fill=hexc("#3a3550"))
        d.line([Hd(36, 7), Hd(38, 12)], fill=hexc("#3a3550"))
        d.line([Hd(19, 8), Hd(29, 8)], fill=hexc("#9a94ae"))
        d.ellipse([Hd(21, 9), Hd(25, 13)], fill=hexc("#b9c2d6"), outline=hexc("#5e6680"))
        d.point(Hd(22, 10), fill=hexc("#eef2fa"))
        d.point(Hd(3, 13), fill=hexc("#1c1828"))
        # chin plates
        d.line([J(8, 24), J(32, 25)], fill=hexc("#8a84a0"))
        # two front fangs over the lower lip
        for fx, ln in ((5, 5), (10, 3)):
            d.polygon([Hd(fx, 19), Hd(fx + 2, 19), Hd(fx + 1, 19 + ln)], fill=BONE)

    def lines(d):
        # three speed lines trailing behind the head the way it came, under everything (they show in the empty air)
        dx, dy = p["lines"]
        m = math.hypot(dx, dy) or 1
        ux, uy = -dx / m, -dy / m                 # back along the motion
        for (hx0, hy0), ln in (((6, 0), 16), ((16, -2), 24), ((26, 0), 12)):   # from the air over the head
            sx, sy = Hd(hx0, hy0)
            d.line([(sx + ux * 4, sy + uy * 4), (sx + ux * (4 + ln), sy + uy * (4 + ln))], fill=hexc("#6e6888"))

    def burst(d):
        # sound waves: arcs in front of the mouth (a lance), or rings broken into dashes all round the head (a shriek)
        r, kind = p["burst"]
        mx, my = Hd(2, 19)
        for k, rr in enumerate((r, r * 0.65, r * 0.35)):
            if rr < 3:
                continue
            col = hexc("#d8fbff") if k == 0 else hexc("#7fd0dc") if k == 1 else hexc("#3f8ea2")
            if kind == "lance":
                d.arc([mx - rr, my - rr * 0.8, mx + rr, my + rr * 0.8], 140, 220, fill=col)
            else:
                for a in range(0, 360, 36):
                    d.arc([mx + 10 - rr, my - 6 - rr, mx + 10 + rr, my - 6 + rr], a + k * 12, a + 22 + k * 12, fill=col)

    def dust(t):
        sx, _ = Hd(10, 26)
        big = p["dust"]
        for dx, r in ((-10, 4), (-2, 6), (8, 5), (18, 3)):
            rr = r + 2 * (big - 1)
            t.ell(sx + dx * (0.8 + 0.3 * big) - rr, H - 1 - rr * 1.4, sx + dx * (0.8 + 0.3 * big) + rr, H - 1, SMOKE)

    parts = [("raw", lines)] if p["lines"] else []
    parts += [hood_far, body, belly, ("raw", skin), hood_near, ("raw", hood_ribs),
             ("raw", mouth), lambda t: t.poly([J(*q) for q in lower], WYRM_SKIN),
             lambda t: t.poly([Hd(*q) for q in upper], WYRM_SKIN), ("raw", head_marks), ("raw", tongue)]
    if p["dust"]:
        parts.append(dust)
    if p["burst"]:
        parts.append(("raw", burst))
    img = build(W, H, parts)
    if p["alpha"] < 1:
        img.putalpha(img.getchannel("A").point(lambda v: int(v * p["alpha"])))
    return img


def wyrm_idle():
    """Breathing and listening: the raised part rises 1 px and sways back on the in-breath, the hood swells with it,
    and once a cycle the tongue flicks out twice (fast frames). The part on the floor stays still."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(), hood=0.5), 300),
            (P(spine=sp(sway=1, rise=1), hood=0.6, glow=0.8), 280),
            (P(spine=sp(sway=1.5, rise=1.5), hood=0.65, glow=0.6), 280),
            (P(spine=sp(sway=1, rise=1), hood=0.6, tongue=1.0, glow=0.8), 90),
            (P(spine=sp(sway=1, rise=1), hood=0.6, tongue=0.3), 90),
            (P(spine=sp(sway=0.5, rise=0.5), hood=0.55, tongue=0.9), 90),
            (P(spine=sp(), hood=0.5), 260)]


def wyrm_walk():
    """Crawl: humps run along the part on the floor from the tail to the head, the raised part rocks forward with each
    push and the head bobs 1 px, the tail tip drags and flicks. The scales stay with the body (the whole sprite moves)."""
    P, sp = wyrm_pose, wyrm_spine
    frames = []
    for k in range(6):
        a = math.sin(math.tau * k / 6)
        frames.append((P(spine=sp(sway=-1.5 * a, rise=round(0.5 + 0.5 * a), tail=(0, -round(1 + a))),
                         hump=(k / 6, 3), hood=0.45), 100))
    return frames


def wyrm_strike():
    """The plain bite: the neck draws back into a tight S, the hood rises, the mouth opens; the head is thrown forward
    and down, the jaw snaps shut on the hit. Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=4, rise=2), jaw=0.2, hood=0.6), 120),
            (P(spine=sp(sway=10, rise=5), tilt=-6, jaw=0.5, hood=0.8), 200),
            (P(spine=sp(sway=13, rise=7), tilt=-8, jaw=0.8, hood=0.9), 220),
            (P(spine=sp(lunge=0.75), tilt=4, jaw=1.0, hood=0.9, lines=(-38, 22)), 60),
            (P(spine=sp(lunge=1.0), tilt=8, jaw=0.0, hood=0.8), 180),
            (P(spine=sp(lunge=0.7), tilt=5, hood=0.7), 120),
            (P(spine=sp(lunge=0.3), tilt=2, hood=0.6), 110),
            (P(spine=sp(sway=1), hood=0.5), 100)]


def wyrm_lance():
    """Sound Lance: it rears a little, the hood spreads wide and the spots pulse while it draws breath (the shot's
    telegraph), then the head jerks forward and a lance of sound leaves the open mouth; the game flies the shot.
    Hold: frames 2-3, loop."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=3), hood=0.8, jaw=0.2), 140),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=1.0, jaw=0.5), 180),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=1.0, jaw=0.6, glow=0.5), 150),
            (P(spine=sp(sway=4, rise=5), tilt=-6, hood=0.95, jaw=0.6, glow=1.0), 150),
            (P(spine=sp(lunge=0.25), tilt=0, hood=1.0, jaw=1.0, burst=(10, "lance")), 80),
            (P(spine=sp(lunge=0.2), hood=0.9, jaw=0.8, burst=(18, "lance")), 140),
            (P(spine=sp(lunge=0.1), hood=0.7, jaw=0.3), 140),
            (P(spine=sp(), hood=0.5), 120)]


def wyrm_cave():
    """Cave-in: it rears high, chin up, then brings its whole front down on the floor, chin first, and the dust jumps
    (the rocks fall from the ceiling in the game). Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=4), hood=0.6), 140),
            (P(spine=sp(sway=5, rise=13), tilt=-10, hood=0.8, jaw=0.2), 180),
            (P(spine=sp(sway=6, rise=16), tilt=-14, hood=0.9, jaw=0.3), 200),
            (P(spine=sp(slam=0.6), tilt=6, hood=0.7, lines=(-20, 40)), 60),
            (P(spine=sp(slam=1.0), tilt=0, hood=0.5, dust=1), 200),
            (P(spine=sp(slam=0.9), hood=0.5, dust=2), 160),
            (P(spine=sp(slam=0.4, rise=2), hood=0.5), 160),
            (P(spine=sp(sway=1), hood=0.5), 120)]


def wyrm_coil():
    """Coil Strike: it sinks low and draws the neck into a tight coil aimed along the floor, strikes low and far, and
    its resonance spots flare - the echo of the blow, which the game repeats a second later on the same span.
    Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=5, rise=-4), tilt=3, hood=0.6), 140),
            (P(spine=sp(sway=8, rise=-8), tilt=6, hood=0.7, jaw=0.3), 180),
            (P(spine=sp(sway=8, rise=-8), tilt=6, hood=0.8, jaw=0.4, glow=0.6), 200),
            (P(spine=sp(lunge=0.7, slam=0.2), tilt=6, jaw=1.0, hood=0.8, lines=(-40, 30)), 60),
            (P(spine=sp(lunge=0.9, slam=0.3), tilt=8, jaw=0.0, hood=0.8), 180),
            (P(spine=sp(lunge=0.6, slam=0.2), tilt=5, hood=1.0, flash=True), 150),
            (P(spine=sp(lunge=0.2), tilt=2, hood=0.7, flash=True), 140),
            (P(spine=sp(sway=1), hood=0.5), 120)]


def wyrm_shriek():
    """Deafening Shriek: it rears tall and folds the hood as it draws a long breath (the telegraph), then throws the
    head back and screams, hood flung wide, rings of sound around its head (the game's ring stuns). Hold: frame 2."""
    P, sp = wyrm_pose, wyrm_spine
    return [(P(spine=sp(sway=2, rise=5), hood=0.7), 140),
            (P(spine=sp(sway=5, rise=12), tilt=4, hood=0.35, jaw=0.2), 200),
            (P(spine=sp(sway=6, rise=15), tilt=6, hood=0.25, jaw=0.3, glow=0.5), 200),
            (P(spine=sp(sway=0, rise=16), tilt=-18, hood=1.2, jaw=1.2, burst=(12, "shriek")), 80),
            (P(spine=sp(sway=0, rise=16), tilt=-18, hood=1.2, jaw=1.2, burst=(22, "shriek")), 160),
            (P(spine=sp(sway=1, rise=14), tilt=-14, hood=1.1, jaw=0.9, burst=(32, "shriek")), 160),
            (P(spine=sp(sway=1, rise=5), tilt=-4, hood=0.7, jaw=0.3), 160),
            (P(spine=sp(), hood=0.5), 140)]


def wyrm_death():
    """Death, about 5 s: it rears back with a last open-mouthed shriek, sways, and the raised part falls on the floor,
    chin down, tongue out, the hood folded; the violet light leaves its spots as motes rising off the body, then the
    body fades. Last frame empty."""
    P, sp = wyrm_pose, wyrm_spine
    dead = dict(spine=sp(slam=1.0), tilt=10, jaw=0.5, hood=0.0, tongue=0.4)
    return [(P(spine=sp(sway=7, rise=5), tilt=-10, jaw=1.0, hood=1.1, flash=True, burst=(10, "shriek")), 200),
            (P(spine=sp(sway=3, rise=2), tilt=-4, jaw=0.6, hood=0.8), 300),
            (P(spine=sp(slam=0.5), tilt=8, jaw=0.4, hood=0.4, lines=(-20, 40)), 200),
            (P(spine=sp(slam=1.0), tilt=12, jaw=0.6, hood=0.1, dust=1), 250),
            (P(**dead, dust=2), 900),
            (P(**dead, glow=0.7, motes=3), 300),
            (P(**dead, glow=0.4, motes=9), 300),
            (P(**dead, glow=0.1, motes=16), 300),
            (P(**dead, glow=0.0, motes=24), 300),
            (P(**dead, glow=0.0, alpha=0.75), 300),
            (P(**dead, glow=0.0, alpha=0.5), 300),
            (P(**dead, glow=0.0, alpha=0.25), 300),
            (P(**dead, alpha=0.0), 300)]


def wyrm_still():
    """The still sprite (Mobs/echo_wyrm.png): idle frame 0."""
    return trim(wyrm_frame(wyrm_pose(tongue=0.6)))

WYRM = ("EchoWyrm", "echo_wyrm", wyrm_frame,
        {"idle": wyrm_idle, "walk": wyrm_walk, "strike": wyrm_strike, "lance": wyrm_lance, "cave": wyrm_cave,
         "coil": wyrm_coil, "shriek": wyrm_shriek, "death": wyrm_death})

GNAWER = ("GraveGnawer", "grave_gnawer", gnawer_frame,
          {"idle": gnawer_idle, "walk": gnawer_walk, "strike": gnawer_strike, "spit": gnawer_spit,
           "burrow": gnawer_burrow, "emerge": gnawer_emerge, "maw": gnawer_maw, "quake": gnawer_quake,
           "death": gnawer_death})


# ---------------------------------------------------------------- output

# The game's copies (Assets/Resources/Art/Bosses/<folder>/<anim>/<anim>_N.png): each frame is laid on a wider canvas
# with the body's centre column in the middle, so the importer's bottom-centre pivot sits under his feet and the
# sprite flips round the body, not round the banner. CENTRE is the body's column on the drawing canvas.
GAME = os.path.join(ROOT, "Assets", "Resources", "Art", "Bosses")
CENTRE = {"IronMarshal": (104, 192), "MotherOfMurmurs": (80, 160), "GraveGnawer": (90, 180), "EchoWyrm": (105, 256)}   # the wyrm: under its raised part   # body column, game canvas width

def game_frame(folder, img):
    cx, w = CENTRE[folder]
    out = Image.new("RGBA", (w, img.height), (0, 0, 0, 0))
    out.alpha_composite(img.crop((max(0, cx - w // 2), 0, img.width, img.height)), (max(0, w // 2 - cx), 0))
    return out

PREVIEW_CHAINS = {"IronMarshal": {"charge": [("charge_start", 1), ("charge_loop", 3), ("charge_stop", 1)]},
                  "GraveGnawer": {"burrow_full": [("burrow", 1), ("emerge", 1)]}}

def write(boss):
    folder, look, draw, anims = boss
    os.makedirs(PREV, exist_ok=True)
    knight = trim(hero("idle0"))
    lines = []
    for name, make in anims.items():
        frames = [(draw(p), ms) for p, ms in make()]
        out = os.path.join(ART, folder, name)
        os.makedirs(out, exist_ok=True)
        game = os.path.join(GAME, folder, name)
        os.makedirs(game, exist_ok=True)
        for i, (img, _) in enumerate(frames):
            img.save(os.path.join(out, f"{name}_{i}.png"))
            game_frame(folder, img).save(os.path.join(game, f"{name}_{i}.png"))
        lines.append(f"{name}: " + " ".join(str(ms) for _, ms in frames))
        gif = []
        for img, ms in frames:
            w, h = img.width + knight.width + 12, img.height + 4
            g = Image.new("RGBA", (w, h), BG)
            g.alpha_composite(img, (0, h - 2 - img.height))
            g.alpha_composite(knight, (img.width + 6, h - 2 - knight.height))
            ImageDraw.Draw(g).line([(0, h - 2), (w, h - 2)], fill=(30, 27, 40, 255))
            gif.append((g.convert("RGB").resize((w * 4, h * 4), Image.NEAREST), ms))
        gif[0][0].save(os.path.join(PREV, f"{look}_{name}.gif"), save_all=True, append_images=[g for g, _ in gif[1:]],
                       duration=[ms for _, ms in gif], loop=0)
        strip = Image.new("RGBA", (sum(f.width for f, _ in frames), frames[0][0].height), BG)
        x = 0
        for f, _ in frames:
            strip.alpha_composite(f, (x, 0))
            x += f.width
        strip.resize((strip.width * 3, strip.height * 3), Image.NEAREST).save(os.path.join(PREV, f"{look}_{name}_strip.png"))
    for name, seq in PREVIEW_CHAINS.get(folder, {}).items():   # moves split into parts for the game, joined for a look
        chain = [(Image.open(os.path.join(PREV, f"{look}_{part}.gif")), n) for part, n in seq]
        frames, times = [], []
        for gif, n in chain:
            part = []
            for k in range(gif.n_frames):
                gif.seek(k)
                part.append((gif.convert("RGB").copy(), gif.info["duration"]))
            for _ in range(n):
                frames += [f for f, _ in part]
                times += [ms for _, ms in part]
        frames[0].save(os.path.join(PREV, f"{look}_{name}.gif"), save_all=True, append_images=frames[1:], duration=times, loop=0)
    for where in (os.path.join(ART, folder), os.path.join(GAME, folder)):   # the game reads its copy (BossAnimator)
        with open(os.path.join(where, "timings.txt"), "w") as fh:
            fh.write("Frame times in ms, in the order of <anim>_0, _1, ...\n" + "\n".join(lines) + "\n")
    print("wrote", os.path.join(ART, folder), ",", os.path.join(GAME, folder), "and", PREV)


if __name__ == "__main__":
    import sys
    for boss in (MARSHAL, MOTHER, GNAWER, WYRM):
        if len(sys.argv) < 2 or boss[0] in sys.argv[1:]:
            write(boss)
            if boss is GNAWER:   # the thrown bone of Bone Spit, a sprite of its own
                for where in (os.path.join(ART, "GraveGnawer", "fx"), os.path.join(GAME, "GraveGnawer", "fx")):
                    os.makedirs(where, exist_ok=True)
                    gnawer_bone().save(os.path.join(where, "bone.png"))
