"""Hero's dodge roll: the knight drawn in the pack's style, posed by the 3D stand-in (Tools/ArtGen/roll_rig3d.py).

The rig only says where things are in each pose: the helm's centre, which way its top and its face point (and
whether the face is turned to us), the torso's place and tilt, shoulders, elbows, fists, hips, knees, boots, the
sword's guard. The knight itself is drawn here the way the pack draws him:
  helm   a dome with a squarer chin side, 20 px; light from the top right (a light band on that edge, a shadow band
         on the lower left), the hood's red rim along the back of the head, the dark face mask with the T slit and
         the pack's own eye stamps, only where the face looks at us
  torso  a short tunic, the belt across it and the gold buckle at the front
  limbs  short purple stubs, red gauntlets and boots
  sword  the pack's own greatsword (cut from knight_ult0), lying level behind him
Every part gets its own dark outline and they stack by the rig's depth.

Writes Tools/ArtGen/hero_src/knight_roll<N>.png (eyes.py bakes the moods into Assets/Resources/Art/Hero),
Art/Previews/hero_roll.gif (x4, travelling over a floor line), Art/Previews/hero_roll_strip.png (x6, the rig's
pose under every frame).

Run:  python Tools/ArtGen/hero_roll.py
Then: python Tools/ArtGen/eyes.py
"""
import os

import numpy as np
from PIL import Image, ImageDraw

import roll_rig3d as rig

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SRC = os.path.join(ROOT, "Tools", "ArtGen", "hero_src")
PREV = os.path.join(ROOT, "Art", "Previews")
W, H = 112, 64
FLOOR = 56      # world y = 0 is the bottom edge of row 55, the idle's sole row
CX = 53.5       # body column of the idle frame

# the pack's palette
OL = (39, 40, 51, 255)
MID = (123, 123, 171, 255)
DK = (104, 83, 138, 255)
LT = (172, 187, 208, 255)
RED = (222, 80, 80, 255)
RED_D = (166, 69, 69, 255)
GOLD = (238, 216, 120, 255)
EYE = (242, 242, 242, 255)
GREY = (166, 166, 166, 255)
DUST = (150, 146, 160, 255)
DUST_L = (190, 186, 200, 255)
LIGHT2 = np.array([0.6, 0.8])   # screen light, x right / y up: the pack lights him from the top right

# the pack's eyes (idle0): back eye 4 wide, front eye 3 wide; h white, g grey
EYE_BACK = [".gg.", "ghhg", "hhhh", ".hh."]
EYE_FRONT = ["gg.", "hhg", "hhh", "hh."]


# ------------------------------------------------------------------ helpers
def scr(p):
    """World point (y up) -> screen (x right, y down), continuous."""
    return np.array([p[0] + CX, FLOOR - p[1]])


def sdir(v):
    """World direction -> screen direction (unit, y down) and its z (towards us)."""
    d = np.array([v[0], -v[1]])
    n = np.linalg.norm(d)
    return (d / n if n > 1e-6 else np.array([0.0, 0.0])), v[2]


def layer():
    return np.zeros((H, W, 4), np.uint8)


def outline(a):
    """Dark outline round a part, on the empty pixels next to it."""
    filled = a[..., 3] > 0
    ring = np.zeros_like(filled)
    ring[1:] |= filled[:-1]; ring[:-1] |= filled[1:]; ring[:, 1:] |= filled[:, :-1]; ring[:, :-1] |= filled[:, 1:]
    a[ring & ~filled] = OL
    return a


def disc(a, c, r, col):
    for y in range(H):
        for x in range(W):
            if (x + 0.5 - c[0]) ** 2 + (y + 0.5 - c[1]) ** 2 <= r * r:
                a[y, x] = col


def stub(a, p, q, r, col):
    """A limb between screen points p and q, radius r."""
    pq = q - p
    L = pq @ pq
    for y in range(H):
        for x in range(W):
            v = np.array([x + 0.5, y + 0.5]) - p
            t = 0 if L == 0 else np.clip(v @ pq / L, 0, 1)
            if np.linalg.norm(v - t * pq) <= r:
                a[y, x] = col


def stamp(a, rows, at, turn=0):
    """Paste a small pack stamp (h white, g grey, . empty) at its centre, turned by quarter turns."""
    g = np.array([list(r) for r in rows])
    g = np.rot90(g, -turn)
    h, w = g.shape
    x0, y0 = int(round(at[0] - w / 2)), int(round(at[1] - h / 2))
    for j in range(h):
        for i in range(w):
            if g[j, i] != "." and 0 <= x0 + i < W and 0 <= y0 + j < H:
                a[y0 + j, x0 + i] = EYE if g[j, i] == "h" else GREY


# ------------------------------------------------------------------ what the rig says
def cut_face():
    """The face of idle0: its dark mask, slit and eyes (the helm's purple left out)."""
    src = np.array(Image.open(os.path.join(SRC, "knight_idle0.png")).convert("RGBA"))
    box = src[33:47, 50:63].copy()
    keep = np.zeros(box.shape[:2], bool)
    for c in (OL, EYE, GREY, (255, 255, 255, 255)):
        keep |= (box == np.array(c)).all(-1)
    box[~keep] = 0
    return box


FACE = cut_face()


def joints(pose):
    parts = rig.grounded(rig.pose_of(pose))
    by = {}
    for kind, m, size, name in parts:
        by.setdefault(name, []).append((m, size))
    J = {}
    hm, _ = by["helm"][0]
    J["helm"] = scr(hm[:3, 3]); J["helm_z"] = hm[2, 3]
    J["up"], _ = sdir(hm[:3, 1])                     # the top of the head
    J["face"], J["face_z"] = sdir(hm[:3, 0])        # where the face looks
    J["eyes"] = [(scr(m[:3, 3]), m[2, 3] - hm[2, 3]) for m, _ in by["eye"]]
    J["slit"] = scr(by["face"][1][0][:3, 3])
    tm, ts = by["torso"][0]
    J["torso"] = scr(tm[:3, 3]); J["torso_z"] = tm[2, 3]
    J["torso_axes"] = [(np.array([v[0], -v[1]]), ) for v in (tm[:3, 0] * ts[0], tm[:3, 1] * ts[1], tm[:3, 2] * ts[2])]
    J["torso_up"], _ = sdir(tm[:3, 1]); J["torso_front"], _ = sdir(tm[:3, 0])
    bm, _ = by["belt"][0]
    J["belt"] = scr(bm[:3, 3])
    for limb in ("arm_n", "arm_f", "leg_n", "leg_f"):
        segs = []
        for m, size in by[limb]:
            half = size[1] - size[0]
            c, ax = m[:3, 3], m[:3, 1]
            segs.append((scr(c + ax * half), scr(c - ax * half), m[2, 3]))
        J[limb] = segs
    J["hands"] = [(scr(m[:3, 3]), m[2, 3]) for m, _ in by["hand"]]
    J["boots"] = [(scr(m[:3, 3]), m[2, 3], sdir(m[:3, 0])[0]) for m, _ in by["boot"]]
    gm, _ = by["guard"][0]
    J["guard"] = scr(gm[:3, 3]); J["guard_z"] = gm[2, 3]
    return J


# ------------------------------------------------------------------ the knight's parts, pack style
def draw_helm(J):
    a = layer()
    c, up, side = J["helm"], J["up"], np.array([-J["up"][1], J["up"][0]])
    back = -J["face"] if np.linalg.norm(J["face"]) > 0.2 else -side
    inside = np.zeros((H, W), bool)
    for y in range(H):
        for x in range(W):
            v = np.array([x + 0.5, y + 0.5]) - c
            b, s = -(v @ up), v @ side             # b > 0 towards the top of the head (screen y is down)
            if b >= 0:
                ok = (s / 10.2) ** 2 + (b / 10.2) ** 2 <= 1
            else:
                ok = abs(s / 10.2) ** 2.8 + abs(b / 9.6) ** 2.8 <= 1    # squarer on the chin side
            inside[y, x] = ok
    # distance to the edge, for the light / shadow / rim bands
    dist = np.full((H, W), 9)
    for d in (3, 2, 1):
        sh = np.zeros_like(inside)
        for dx, dy in ((d, 0), (-d, 0), (0, d), (0, -d), (d - 1, d - 1), (1 - d, d - 1), (d - 1, 1 - d), (1 - d, 1 - d)):
            sh |= ~np.roll(np.roll(inside, dy, 0), dx, 1)
        dist[inside & sh] = d
    for y in range(H):
        for x in range(W):
            if not inside[y, x]:
                continue
            v = np.array([x + 0.5, y + 0.5]) - c
            n = np.array([v[0], -v[1]]) / (np.linalg.norm(v) + 1e-6)
            lit = n @ LIGHT2
            col = MID
            if dist[y, x] <= 2 and lit > 0.55:
                col = LT
            elif dist[y, x] <= 3 and lit < -0.45:
                col = DK
            # the hood's rim: on the back of the head, 2 px of red and an outline inside it
            if np.linalg.norm(back) > 0.1 and (v @ back) > 0.62 * np.linalg.norm(v) and dist[y, x] <= 3:
                col = (RED, RED_D, OL)[dist[y, x] - 1]
            a[y, x] = col
    # the face, only where it looks at us: the pack's own face (dark mask, T slit, eyes) cut from idle0,
    # turned by quarter turns with the head, centred where the rig's eyes are
    if J["face_z"] > 0.15:
        turn = int(round(np.degrees(np.arctan2(up[0], -up[1])) / 90)) % 4
        f = np.rot90(FACE, -turn)
        fc = sum(p for p, _ in J["eyes"]) / 2 + up * 2.5      # the mask's centre sits a bit under the eyes
        h, w = f.shape[:2]
        x0, y0 = int(round(fc[0] - w / 2)), int(round(fc[1] - h / 2))
        for jj in range(h):
            for ii in range(w):
                X, Y = x0 + ii, y0 + jj
                if f[jj, ii, 3] and 0 <= X < W and 0 <= Y < H and inside[Y, X] and dist[Y, X] >= 2:
                    a[Y, X] = f[jj, ii]
    return outline(a)


def draw_torso(J):
    a = layer()
    c = J["torso"]
    S = sum(np.outer(v[0], v[0]) for v in J["torso_axes"])
    Si = np.linalg.inv(S)
    up, front = J["torso_up"], J["torso_front"]
    belt = J["belt"]
    for y in range(H):
        for x in range(W):
            v = np.array([x + 0.5, y + 0.5]) - c
            if v @ Si @ v > 1:
                continue
            n = np.array([v[0], -v[1]]) @ LIGHT2
            col = MID if n > -1.5 else DK
            w = np.array([x + 0.5, y + 0.5]) - belt
            along = w @ np.array([-up[1], up[0]])
            if abs(w @ up) <= 0.6:
                col = GOLD if abs(along - (front @ np.array([-up[1], up[0]])) * 3.0) <= 1.0 else OL
            a[y, x] = col
    return outline(a)


def draw_limb(segs, col, hand=None):
    a = layer()
    for p, q, _ in segs:
        stub(a, p, q, 1.25, col)
    if hand is not None:
        disc(a, hand, 1.6, RED)
        a[int(hand[1]) + 1, int(hand[0])] = RED_D if a[int(hand[1]) + 1, int(hand[0]), 3] else a[int(hand[1]) + 1, int(hand[0])]
    return outline(a)


def draw_boot(p, d):
    a = layer()
    x, y = int(round(p[0] - 1)), int(round(p[1]))
    if abs(d[0]) >= abs(d[1]):
        cells = [(x, y), (x + 1, y)]
    else:
        cells = [(x, y), (x, y + 1)]
    for i, (u, v) in enumerate(cells):
        if 0 <= u < W and 0 <= v < H:
            a[v, u] = RED_D if i else RED
    return outline(a)


def cut_sword():
    src = np.array(Image.open(os.path.join(SRC, "knight_ult0.png")).convert("RGBA"))
    a = np.zeros_like(src)
    for y in range(45, 57):
        for x in range(21, 54):
            if src[y, x, 3] and (x <= 49 and 48 <= y <= 55 or 50 <= x <= 53):
                a[y, x] = src[y, x]
    return a, np.array([51.5, 51.0])   # guard centre in the frame


SWORD, SWORD_GUARD = cut_sword()


def draw_sword(J):
    a = layer()
    dx, dy = np.round(J["guard"] - SWORD_GUARD).astype(int)
    a[max(0, dy):H + min(0, dy), max(0, dx):W + min(0, dx)] = \
        SWORD[max(0, -dy):H - max(0, dy), max(0, -dx):W - max(0, dx)]
    return outline(a)


def knight(pose):
    J = joints(pose)
    pieces = [
        (J["helm_z"], draw_helm(J)),
        (J["torso_z"], draw_torso(J)),
        (J["guard_z"] - 3, draw_sword(J)),       # the blade lies behind the fist
    ]
    for limb, col, k in (("arm_n", MID, 0), ("arm_f", DK, 1)):
        hand, hz = J["hands"][k]
        pieces.append((max(z for _, _, z in J[limb] + [(0, 0, hz)]), draw_limb(J[limb], col, hand)))
    for limb, col, k in (("leg_n", MID, 0), ("leg_f", DK, 1)):
        pieces.append((max(z for _, _, z in J[limb]), draw_limb(J[limb], col)))
        p, z, d = J["boots"][k]
        pieces.append((z + 0.1, draw_boot(p, d)))
    img = Image.new("RGBA", (W, H))
    for _, a in sorted(pieces, key=lambda e: e[0]):
        img.alpha_composite(Image.fromarray(a, "RGBA"))
    return img


# ------------------------------------------------------------------ effects and output
def arcs(im, cx, cy, r, start, end):
    d = ImageDraw.Draw(im)
    for i in range(2):
        rr = r + i * 3
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start + i * 15, end - i * 10, fill=LT)


def dust(im, puffs):
    d = ImageDraw.Draw(im)
    for x, y, r in puffs:
        d.ellipse([x - r, y - r, x + r, y + r], fill=DUST)
        d.point((x - r + 1, y - r + 1), fill=DUST_L)


def with_fx(name, im):
    """The pack's swirl lines behind the turning body, dust where the feet push and land (drawn behind)."""
    fx = Image.new("RGBA", (W, H))
    if name == "push":
        dust(fx, [(40, 54, 1), (36, 53, 2)])
    if name in ("ball1", "ball2"):
        arcs(fx, 54, 44, 15, 140, 225)
    if name == "feet":
        dust(fx, [(66, 54, 1), (42, 53, 2)])
    fx.alpha_composite(im)
    p = fx.load()
    for y in range(FLOOR, H):
        for x in range(W):
            p[x, y] = (0, 0, 0, 0)
    return fx


ROLL = ["crouch", "push", "ball1", "ball2", "feet", "rise"]
MS = [90, 60, 55, 55, 60, 80]


def frames():
    keys = dict(rig.KEYS)
    return [with_fx(n, knight(keys[n])) for n in ROLL]


def write_preview(fr):
    idle = Image.open(os.path.join(SRC, "knight_idle0.png")).convert("RGBA")
    CW = W + 70
    seq = [(idle, 0, 400)] + [(f, round(54 * (i + 0.5) / len(fr)), MS[i]) for i, f in enumerate(fr)] + [(idle, 54, 500)]
    imgs, durs = [], []
    for f, dx, d in seq:
        c = Image.new("RGBA", (CW, H), (58, 66, 78, 255))
        ImageDraw.Draw(c).line([(0, FLOOR), (CW, FLOOR)], fill=(200, 170, 60, 255))
        c.alpha_composite(f, (dx, 0))
        imgs.append(c.resize((CW * 4, H * 4), Image.NEAREST).convert("P", palette=Image.ADAPTIVE))
        durs.append(d)
    imgs[0].save(os.path.join(PREV, "hero_roll.gif"), save_all=True, append_images=imgs[1:], duration=durs, loop=0)
    keys = dict(rig.KEYS)
    cw, ch = 56, 44
    strip = Image.new("RGBA", (cw * (len(fr) + 2), ch * 2), (58, 66, 78, 255))
    for i, f in enumerate([idle, knight({})] + fr):
        strip.alpha_composite(f.crop((26, 14, 26 + cw, 14 + ch)), (cw * i, 0))
        pose = {} if i < 2 else keys[ROLL[i - 2]]
        ref = rig.render(rig.grounded(rig.pose_of(pose)), W, H, FLOOR, 1).convert("RGBA")
        strip.alpha_composite(ref.crop((28, 14, 28 + cw, 14 + ch)), (cw * i, ch))
    strip.resize((strip.width * 6, strip.height * 6), Image.NEAREST).save(os.path.join(PREV, "hero_roll_strip.png"))


def main():
    fr = frames()
    for f in os.listdir(SRC):
        if f.startswith("knight_roll"):
            os.remove(os.path.join(SRC, f))
    for i, f in enumerate(fr):
        f.save(os.path.join(SRC, f"knight_roll{i}.png"))
    os.makedirs(PREV, exist_ok=True)
    write_preview(fr)
    print(len(fr), "frames, ms", MS, "total", sum(MS))


if __name__ == "__main__":
    main()
