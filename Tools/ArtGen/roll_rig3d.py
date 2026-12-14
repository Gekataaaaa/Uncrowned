"""Low-poly 3D stand-in of the hero, used as a reference for drawing the 2D roll (which parts show, where the
limbs are). Not game art.

Proportions measured on the pack's knight (knight_idle0, 1 unit = 1 game pixel, feet on y = 0):
  helm   a dome 20 wide, 20 tall, centre 19 up; the face plate (T slit, two eyes) looks forward-right (3/4 view)
  torso  short, 7 tall (rows 46-52), 16 wide, under the helm's rim; belt with a gold buckle
  arms   stubs out of the helm's lower sides at chest height (~row 45), red gauntlets
  legs   stubs 3 tall, red boots
  sword  greatsword ~31 long, 4 wide, red grip and guard, held in the near hand
Each part has its own flat colour so the renders show what is seen in every frame.

Roll, by the gymnastics forward roll: crouch with hands to the floor, chin to the chest, the back of the head and
the shoulders meet the floor (not the crown), round back, knees to the chest, arms round the shins, roll over the
back onto the feet, hands push the floor, rise with the torso forward.

Run:  python Tools/ArtGen/roll_rig3d.py
Writes Art/Previews/roll_rig3d.gif (x4, colour-coded parts) and Art/Previews/roll_rig3d_sheet.png.
"""
import math
import os

import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
PREV = os.path.join(ROOT, "Art", "Previews")

COL = {
    "helm": (128, 120, 190), "face": (40, 40, 55), "eye": (245, 245, 245), "plume": (220, 70, 70),
    "torso": (90, 140, 200), "belt": (235, 210, 110),
    "arm_n": (90, 200, 110), "arm_f": (40, 110, 60), "hand": (230, 80, 80),
    "leg_n": (240, 160, 60), "leg_f": (150, 95, 40), "boot": (200, 60, 60),
    "blade": (205, 215, 235), "guard": (210, 50, 50),
}
YAW = 45  # the pack draws him 3/4: body turned this much from the side towards us
HEAD_YAW = 38  # and the head turned a bit more, so the face plate sits right of the helm's middle


# ------------------------------------------------------------------ math
def rx(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[1, 0, 0, 0], [0, c, -s, 0], [0, s, c, 0], [0, 0, 0, 1]])


def ry(d):
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[c, 0, s, 0], [0, 1, 0, 0], [-s, 0, c, 0], [0, 0, 0, 1]])


def rz(d):
    """Positive = counter-clockwise on screen (y up). A forward roll to the right is negative."""
    a = math.radians(d); c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0, 0], [s, c, 0, 0], [0, 0, 1, 0], [0, 0, 0, 1]])


def tr(x, y, z=0):
    m = np.eye(4); m[:3, 3] = (x, y, z); return m


# ------------------------------------------------------------------ shapes, ray-cast per pixel
# A shape is (kind, matrix to world, size, colour); kind "ell" (radii) or "box" (full sizes), centred on its origin.
def ellipsoid(r):
    return ("ell", np.array(r, float))


def box(sx, sy, sz):
    return ("box", np.array([sx, sy, sz], float) / 2)


def capsule(length, r):
    """A limb hanging down (-y) from the joint."""
    return ("ell", np.array([r, length / 2 + r, r], float)), (0, -length / 2, 0)


# ------------------------------------------------------------------ the rig
def build(pose):
    """pose: dict of angles (degrees) and root position. Returns list of (kind, matrix, size, colour)."""
    out = []

    def add(m, shape, col, offset=(0, 0, 0)):
        if isinstance(shape[0], tuple):       # capsule: (shape, its own offset)
            shape, off = shape
            offset = tuple(a + b for a, b in zip(offset, off))
        kind, size = shape
        out.append((kind, m @ tr(*offset), size, col))

    # pelvis: the roll turns him about his own hip-to-hip axis, then the whole figure is turned 3/4 to us
    root = tr(pose["x"], pose["y"]) @ ry(-YAW) @ rz(pose["roll"])
    torso = root @ rz(-pose["lean"])
    add(torso, ellipsoid((6, 3.8, 7)), "torso", (0, 3, 0))
    add(torso, ellipsoid((6.15, 0.8, 7.15)), "belt", (0, 1.4, 0))
    # helm: 20 wide, 19-20 tall, bottom at the chest (row 46 of idle0 = 10 up), centre ~19.5 up
    neck = torso @ tr(0, 6.5) @ rz(-pose["nod"]) @ ry(-HEAD_YAW)
    add(neck, ellipsoid((10, 10, 10)), "helm", (0, 9, 0))
    # (the hood's red rim is painted by hero_roll.py along the helm's back edge, as the pack draws it)
    add(neck, ellipsoid((2.0, 4.0, 6.2)), "face", (8.4, 9.8, 0))         # dark mask round the eyes
    add(neck, ellipsoid((2.0, 5.0, 1.6)), "face", (9.0, 4.8, 0))         # the slit running down from it
    for z in (-3.2, 3.2):
        add(neck, ellipsoid((1.9, 2.1, 2.1)), "eye", (9.0, 10.4, z))
    for side, key, col in ((1, "arm_n", "arm_n"), (-1, "arm_f", "arm_f")):
        sh = torso @ tr(1, 6.5, side * 8.2) @ rz(pose[key + "_sh"])
        add(sh, capsule(2.6, 1.6), col)
        el = sh @ tr(0, -2.6) @ rz(pose[key + "_el"])
        add(el, capsule(2.4, 1.5), col)
        add(el, ellipsoid((1.8, 1.8, 1.8)), "hand", (0, -3.4, 0))
        if side == 1:   # the sword in the near hand: grip in the fist, guard above it, blade along "sword"
            # "twist" turns the sword about the forearm: 90 = blade across the body, along the roll's axis
            # the sword is set in the world from the fist: "sword" = screen angle the blade points to
            # (0 right, 90 up, 180 left), "sword_back" = how far it leans away from us (behind the body)
            fist = (el @ tr(0, -3.4))[:3, 3]
            hand = tr(*fist) @ rz(pose["sword"] - 90) @ rx(-pose.get("sword_back", 0))
            add(hand, box(1.6, 5, 1.6), "guard", (0, -1.5, 0))
            add(hand, box(1.6, 1.4, 7), "guard", (0, 1.6, 0))
            for i, (wid, ln) in enumerate(((4.6, 9), (3.6, 8), (2.6, 7), (1.6, 5))):   # a wedge, wide at the guard
                add(hand, box(wid, ln, 1), "blade", (0, 2.3 + sum(l for _, l in ((4.6, 9), (3.6, 8), (2.6, 7), (1.6, 5))[:i]) + ln / 2, 0))
    for side, key, col in ((1, "leg_n", "leg_n"), (-1, "leg_f", "leg_f")):
        hip = root @ tr(0, 1, side * 3.6) @ rz(pose[key + "_hip"])
        add(hip, capsule(1.8, 2.0), col)
        knee = hip @ tr(0, -1.8) @ rz(pose[key + "_knee"])
        add(knee, capsule(1.4, 1.8), col)
        add(knee, box(4, 2, 3), "boot", (0.8, -2.4, 0))
    return out


def lowest(parts, skip=("blade",)):
    """Lowest world y of the body (the blade may go under the floor: it is checked by eye)."""
    low = np.inf
    for kind, m, size, col in parts:
        if col in skip:
            continue
        reach = np.sqrt(((m[1, :3] * size) ** 2).sum()) if kind == "ell" else (np.abs(m[1, :3]) * size).sum()
        low = min(low, m[1, 3] - reach)
    return low


def grounded(p):
    parts = build(p)
    p = dict(p); p["y"] -= lowest(parts)
    return build(p)


def raster(parts, w=96, h=64, floor=56, scale=1, cx=None):
    """Orthographic, looking down -z (z towards us). Every pixel centre casts a ray; nearest hit wins.
    Returns (part index per pixel or -1, depth t, world normal), each shaped (h*scale, w*scale)."""
    cx = w / 2 if cx is None else cx
    ys, xs = np.mgrid[0:h * scale, 0:w * scale]
    wx = (xs + 0.5) / scale - cx
    wy = floor - (ys + 0.5) / scale
    O = np.stack([wx, wy, np.full_like(wx, 100.0)], -1).reshape(-1, 3)
    D = np.array([0, 0, -1.0])
    best = np.full(len(O), np.inf)
    ids = np.full(len(O), -1)
    nrm = np.zeros((len(O), 3))
    for k, (kind, m, size, col) in enumerate(parts):
        inv = np.linalg.inv(m)
        o = O @ inv[:3, :3].T + inv[:3, 3]
        d = inv[:3, :3] @ D
        if kind == "ell":
            oo, dd = o / size, d / size
            a = dd @ dd; b = 2 * (oo @ dd); c = (oo * oo).sum(1) - 1
            disc = b * b - 4 * a * c
            hit = disc >= 0
            t = np.where(hit, (-b - np.sqrt(np.maximum(disc, 0))) / (2 * a), np.inf)
            p = o + t[:, None] * d
            n_local = p / size ** 2
        else:
            with np.errstate(divide="ignore", invalid="ignore"):
                t1 = (-size - o) / d; t2 = (size - o) / d
            tmin = np.nanmax(np.minimum(t1, t2), 1); tmax = np.nanmin(np.maximum(t1, t2), 1)
            hit = (tmax >= tmin) & (tmax > 0)
            t = np.where(hit, tmin, np.inf)
            p = o + t[:, None] * d
            q = np.abs(p / size)
            ax = np.argmax(q, 1)
            n_local = np.zeros_like(p); n_local[np.arange(len(p)), ax] = np.sign(p[np.arange(len(p)), ax])
        n = n_local @ inv[:3, :3]                      # normals go back with the inverse transpose
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
        closer = hit & (t < best)
        best[closer] = t[closer]
        ids[closer] = k
        nrm[closer] = n[closer]
    shape = (h * scale, w * scale)
    return ids.reshape(shape), best.reshape(shape), nrm.reshape(shape + (3,))


def render(parts, w=96, h=64, floor=56, scale=1):
    """Colour-coded preview of the rig."""
    ids, _, nrm = raster(parts, w, h, floor, scale)
    light = np.array([-0.5, 0.6, 0.62]); light /= np.linalg.norm(light)
    img = np.zeros(ids.shape + (3,)); img[:] = (58, 66, 78)
    for k, (_, _, _, col) in enumerate(parts):
        sel = ids == k
        img[sel] = np.array(COL[col]) * (0.5 + 0.5 * np.clip(nrm[sel] @ light, -1, 1))[:, None]
    im = Image.fromarray(img.clip(0, 255).astype(np.uint8))
    ImageDraw.Draw(im).line([(0, floor * scale), (w * scale, floor * scale)], fill=(200, 170, 60))
    return im


# ------------------------------------------------------------------ the roll
STAND = dict(x=0, y=4, roll=0, lean=0, nod=0, arm_n_sh=110, arm_n_el=0, arm_f_sh=-10, arm_f_el=10, sword=160,
             sword_back=45,
             leg_n_hip=0, leg_n_knee=0, leg_f_hip=0, leg_f_knee=0)
KEYS = [
    ("stand", {}),
    # crouch: hips down, torso forward, chin down, hands reach for the floor ahead, sword flat back along the arm
    ("crouch", dict(y=2.2, lean=25, nod=20, arm_n_sh=70, arm_n_el=20, arm_f_sh=60, arm_f_el=20, sword=185, sword_back=30,
                    leg_n_hip=50, leg_n_knee=-90, leg_f_hip=50, leg_f_knee=-90)),
    # hands on the floor, legs push: hips up and back, head tucked, about to go over
    ("push", dict(x=3, y=6, roll=-55, lean=20, nod=45, arm_n_sh=70, arm_n_el=10, arm_f_sh=70, arm_f_el=10,
                  sword=180, sword_back=30, leg_n_hip=-20, leg_n_knee=-10, leg_f_hip=-5, leg_f_knee=-30)),
    # on the back of the neck and the shoulders: tight ball, knees to the chest, arms round the shins
    ("ball1", dict(x=6, y=12, roll=-150, lean=30, nod=50, arm_n_sh=110, arm_n_el=60, arm_f_sh=110, arm_f_el=60,
                   sword=180, sword_back=30, leg_n_hip=110, leg_n_knee=-130, leg_f_hip=110, leg_f_knee=-130)),
    # rolling over the round back
    ("ball2", dict(x=9, y=11, roll=-235, lean=30, nod=50, arm_n_sh=110, arm_n_el=60, arm_f_sh=110, arm_f_el=60,
                   sword=180, sword_back=30, leg_n_hip=110, leg_n_knee=-130, leg_f_hip=110, leg_f_knee=-130)),
    # coming onto the feet: hips over the heels, hands pushing past the shoulders
    ("feet", dict(x=12, y=5, roll=-320, lean=30, nod=35, arm_n_sh=80, arm_n_el=40, arm_f_sh=80, arm_f_el=40,
                  sword=180, sword_back=30, leg_n_hip=90, leg_n_knee=-120, leg_f_hip=90, leg_f_knee=-120)),
    # rising, torso still forward
    ("rise", dict(x=14, y=3, roll=-360, lean=20, nod=10, arm_n_sh=50, arm_n_el=40, arm_f_sh=30, arm_f_el=20,
                  sword=170, sword_back=35, leg_n_hip=40, leg_n_knee=-70, leg_f_hip=40, leg_f_knee=-70)),
    ("end", dict(x=14)),
]


def pose_of(k):
    p = dict(STAND); p.update(k); return p


def main():
    os.makedirs(PREV, exist_ok=True)
    big, small = [], []
    for name, k in KEYS:
        p = pose_of(k)
        p["x"] = 0
        parts = grounded(p)
        big.append((name, render(parts, scale=4)))
        small.append(render(parts, scale=1))
    sheet = Image.new("RGB", (big[0][1].width * 4, big[0][1].height * 2), (30, 30, 36))
    for i, (name, im) in enumerate(big):
        sheet.paste(im, ((i % 4) * im.width, (i // 4) * im.height))
        ImageDraw.Draw(sheet).text(((i % 4) * im.width + 6, (i // 4) * im.height + 4), name, fill=(255, 255, 0))
    sheet.save(os.path.join(PREV, "roll_rig3d_sheet.png"))
    frames = [im.convert("P", palette=Image.ADAPTIVE) for _, im in big]
    frames[0].save(os.path.join(PREV, "roll_rig3d.gif"), save_all=True, append_images=frames[1:],
                   duration=[400, 200, 150, 150, 150, 150, 200, 500], loop=0)
    px = Image.new("RGB", (96 * len(small), 64))
    for i, im in enumerate(small):
        px.paste(im, (96 * i, 0))
    px.resize((px.width * 3, px.height * 3), Image.NEAREST).save(os.path.join(PREV, "roll_rig3d_pixel.png"))


if __name__ == "__main__":
    main()
