"""
The big world map (Darkrise-style): one tall picture of the whole climb, from the bottom of the Abyss to
the castle of Etheraion, that the player drags around with the mouse. Every zone is a strip of its own
level art (sky, far, mid, ground layers), stacked bottom to top; the road winds up the strips, each row starting near the lair or town below it, and
carries all 100 locations (10 per zone, the 10th is the boss lair) plus the town. The road branches:
every zone follows one of the TEMPLATES below (a dead-end side path, a fork that merges again before
the boss, or two short spurs), with the branches running above the main road.

Exports:
  Assets/Resources/Art/WorldMap/Big/map.png     1280x1080: the road in the left 640, plain zone art
                                                to the right of it under the location panel
  Assets/Resources/Art/WorldMap/Big/nodes.txt   the layout the game reads:
      node <zone> <index> <x> <y> <parents>   index 1..10 = location, 0 = the town;
                                      parents = ids "zone#index" joined by ",", "-" for none.
                                      A location opens once ANY of its parents is cleared.
      region <n> <y0> <y1>            vertical extent of a region (the header shows its name)
      zone <id> <y0> <y1>             vertical strip of a zone (dimmed while locked)
  Art/Previews/big_map.png                       x2, with the nodes drawn on

Run:  python Tools/ArtGen/big_map.py
"""
import math
import os
import random
from PIL import Image, ImageDraw
from pixel import hexc
from world import text, text_w, draw_node, glow, OUT, ROOT

ART = os.path.join(ROOT, "Assets", "Resources", "Art")
W, H = 640, 1080
# The picture runs on past the road to the right: plain zone art for the location panel to sit on.
ART_W = 1280

# Zone -> (backdrop folder, ground line on the map, label). Bottom of the map first.
ZONES = [
    ("1-1", "1-1_PitOfExiles", 1040, "1-1 THE PIT OF EXILES"),
    ("1-2", "1-2_WeepingHollows", 945, "1-2 WEEPING HOLLOWS"),
    ("1-3", "1-3_ChasmOfEchoes", 850, "1-3 CHASM OF ECHOES"),
    ("1-4", "1-4_JailersDescent", 730, "1-4 THE JAILER'S DESCENT"),
    ("1-5", "1-5_HallOfEyes", 635, "1-5 THRONE OF THE EYELESS"),
    ("2-1", "2-1_AshenWilds", 535, "2-1 THE ASHEN WILDS"),
    ("2-2", "2-2_ShatteredMarch", 440, "2-2 SHATTERED MARCH"),
    ("3-1", "3-1_GildedGate", 340, "3-1 THE GILDED GATE"),
    ("3-2", "3-2_CathedralOfTheEye", 245, "3-2 CATHEDRAL OF THE EYE"),
    ("etheraion", "3-3_RoyalHalls", 150, "3-3 THRONE OF ETHERAION"),
]
REGIONS = [  # (title, first zone row, last zone row) by index into ZONES
    ("I. THE UPPER ABYSS", 0, 2),
    ("II. THE DEEP ABYSS", 3, 4),
    ("III. THE ASHEN BORDER", 5, 6),
    ("IV. ETHERAION", 7, 9),
]
# Towns: Lastlight at the start (None), the others on the road after the lair of a zone.
# Towns: Lastlight at the start (None); the others stand off the road between two levels of the zone of
# their biome, and open once the level before them is cleared.
TOWNS = {"town": None, "town2": "1-4", "town3": "2-1", "town4": "3-1"}
# Where the towns used to sit, between rows: the road still bends there as it did, so the approved layout of
# the rows stays the same (see main).
OLD_TOWN_GAPS = ("1-3", "1-5", "2-2")
# Each town tries its own side of the road first (above, beside, below), so the three differ.
TOWN_PREFER = {"town2": "down", "town3": "side", "town4": "up"}
CROP_TOP, GROUND_IN_LAYER = 80, 150      # layers are 320x180 with the ground line 30 px above the bottom
X0, X1 = 56, 584                         # where a row of nodes runs


def band(folder):
    """The zone's level art flattened and cut to the part around the ground, tiled to the map width."""
    flat = Image.new("RGBA", (320, 180), (0, 0, 0, 0))
    for name in ("0_sky", "1_far", "1_back", "2_mid", "3_ground"):
        p = os.path.join(ART, "Backgrounds", folder, name + ".png")
        if os.path.exists(p):
            flat.alpha_composite(Image.open(p).convert("RGBA"))
    flat = flat.crop((0, CROP_TOP, 320, 180))
    out = Image.new("RGBA", (ART_W, flat.height))
    for x in range(0, ART_W, 320):
        out.paste(flat, (x, 0))
    # Darken a little so the road and nodes read on top, and fade the top edge into the strip above.
    px = out.load()
    for y in range(out.height):
        a = min(1.0, y / 26.0)
        for x in range(ART_W):
            r, g, b, _ = px[x, y]
            px[x, y] = (int(r * 0.78), int(g * 0.78), int(b * 0.82), int(255 * a))
    return out


# (index, slot 0..8 along the row, height above the road, parents). 10 = boss lair.
SIDE = [(1, 0, 0, [ ]), (2, 1.1, 0, [1]), (3, 2.2, 0, [2]), (4, 3.3, 0, [3]), (5, 4.4, 0, [4]), (6, 5.5, 0, [5]),
        (7, 6.7, 0, [6]), (8, 3.0, 38, [3]), (9, 4.3, 46, [8]), (10, 8, 0, [7])]
FORK = [(1, 0, 0, [ ]), (2, 1, 0, [1]), (3, 2, 0, [2]), (4, 3, 34, [3]), (5, 4.2, 44, [4]), (6, 5.4, 34, [5]),
        (7, 3.4, 0, [3]), (8, 4.9, 0, [7]), (9, 6.6, 0, [6, 8]), (10, 8, 0, [9])]
SPURS = [(1, 0, 0, [ ]), (2, 1.15, 0, [1]), (3, 2.3, 0, [2]), (4, 2.9, 40, [3]), (5, 3.6, 0, [3]), (6, 4.8, 0, [5]),
         (7, 6, 0, [6]), (8, 6.6, 40, [7]), (9, 7.1, 0, [7]), (10, 8, 0, [9])]
TEMPLATES = [SIDE, FORK, SPURS]


SEED = 11          # the scatter below is random but fixed: the same map on every run
MIN_SPAN = 330     # a row's road is at least this long
MIN_GAP = 30       # no two stops closer than this (map pixels), or the row is drawn again (also when two roads cross)


def row_ends(k, anchor_x, rng):
    """Where row k starts and where its lair sits. Rows alternate direction; each starts somewhere around
    the place the road came up from and ends wherever it likes on the far side."""
    lo, hi = X0 - 24, X1 + 24
    start = rng.uniform(64, 130) if anchor_x is None else anchor_x + rng.uniform(-80, 80)
    if k % 2 == 0:   # left to right
        start = max(lo, min(hi - MIN_SPAN, start))
        end = rng.uniform(start + MIN_SPAN, hi)
    else:
        start = max(lo + MIN_SPAN, min(hi, start))
        end = rng.uniform(lo, start - MIN_SPAN)
    return start, end


def try_row(k, ground, start, end, rng):
    steps = [rng.uniform(0.35, 1.65) for _ in range(8)]
    knots = [0.0]
    for st in steps:
        knots.append(knots[-1] + st)
    knots = [v / knots[-1] for v in knots]

    def warp(slot):
        i = min(7, int(slot))
        return knots[i] + (knots[i + 1] - knots[i]) * (slot - i)

    out = {}
    lift = rng.uniform(0, 12)   # the road wanders up and down as a walk, not a fixed wave
    for i, slot, up, parents in sorted(TEMPLATES[k % 3], key=lambda r: r[1]):
        x = start + warp(slot) * (end - start)
        if up:   # a side path: higher or lower, and pulled along the road either way
            x += rng.uniform(-30, 30)
            y = min(ground - 30, ground - 8 - lift * 0.5 - min(60, up * rng.uniform(0.6, 1.45)))   # clear of the road
        elif i == 10:
            y = ground - 7 - rng.uniform(0, 3)   # the lair stands on the floor
        else:
            x += rng.uniform(-8, 8)
            lift = max(0, min(26, lift + rng.uniform(-11, 11)))
            y = ground - 5 - lift
        out[i] = ((round(x), round(max(ground - 66, y))), parents)
    return out


def crosses(p1, p2, q1, q2):
    """True if segment p1-p2 cuts segment q1-q2 (shared ends do not count)."""
    if {p1, p2} & {q1, q2}:
        return False
    def side(a, b, c):
        return (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    return side(p1, p2, q1) * side(p1, p2, q2) < 0 and side(q1, q2, p1) * side(q1, q2, p2) < 0


def row_ok(out):
    pts = [p for p, _ in out.values()]
    if any(math.dist(a, b) < MIN_GAP for n, a in enumerate(pts) for b in pts[n + 1:]):
        return False
    roads = [(out[par][0], p) for p, parents in out.values() for par in parents]
    return not any(crosses(*r1, *r2) for n, r1 in enumerate(roads) for r2 in roads[n + 1:])


def row_nodes(k, ground, start, end, rng):
    """{index: ((x, y), parents)} for zone row k. The template keeps the order and the branches; the gaps
    along the road, the heights and the side paths are scattered so no two rows look alike."""
    for _ in range(200):
        out = try_row(k, ground, start, end, rng)
        if row_ok(out):
            return out
    raise SystemExit(f"row {k}: no layout without crowded stops or crossing roads")


def seg_dist(p, a, b):
    """Distance from point p to segment a-b."""
    ax, ay, bx, by = *a, *b
    L = (bx - ax) ** 2 + (by - ay) ** 2
    t = 0 if L == 0 else max(0, min(1, ((p[0] - ax) * (bx - ax) + (p[1] - ay) * (by - ay)) / L))
    return math.dist(p, (ax + (bx - ax) * t, ay + (by - ay) * t))


# Which way a town may stand off its level, as angle ranges in degrees (y grows down).
TOWN_SIDES = {"up": (-150, -30), "side": (-25, 25), "down": (35, 145)}


def place_town(row, ground, label_box, side, rng):
    """A town off one level of the row (not the first, not the lair), on the given side of it: above, beside
    or below the road, down to the floor. It keeps clear of the other stops, the zone label and the roads,
    and its own road cuts none of them. Returns ((x, y), index of the level it opens after)."""
    pts = [p for p, _ in row.values()]
    roads = [(row[par][0], p) for p, parents in row.values() for par in parents]
    levels = [i for i in row if i not in (1, 10)]
    lx0, ly0, lx1, ly1 = label_box
    for _ in range(3000):
        a = rng.choice(levels)
        base = row[a][0]
        lo, hi = TOWN_SIDES[side]
        ang = math.radians(rng.uniform(lo, hi) + (180 if side == "side" and rng.random() < 0.5 else 0))
        d = rng.uniform(26, 44)
        t = (round(base[0] + math.cos(ang) * d), round(base[1] + math.sin(ang) * d))
        if not (ground - 66 <= t[1] <= ground + 4 and X0 - 30 <= t[0] <= X1 + 30):
            continue
        if any(math.dist(t, p) < 30 for p in pts if p != base):
            continue
        if lx0 - 10 <= t[0] <= lx1 + 10 and ly0 - 9 <= t[1] <= ly1 + 9:   # the icon over the zone's name
            continue
        if any(crosses(base, t, *r) for r in roads) or any(seg_dist(p, base, t) < 10 for p in pts if p != base):
            continue
        if any(seg_dist(t, *r) < 14 for r in roads):   # not sitting on another road
            continue
        return t, a
    return None


def main():
    img = Image.new("RGBA", (ART_W, H), hexc("#0e0b14"))
    d = ImageDraw.Draw(img)
    # Sky over the castle: dawn gold at the very top into dusk violet.
    for y in range(0, 200):
        t = y / 200
        c = tuple(int(a + (b - a) * t) for a, b in zip(hexc("#e9c98a")[:3], hexc("#2a2440")[:3]))
        d.line([(0, y), (ART_W, y)], fill=c + (255,))
    glow(img, 320, 20, 120, hexc("#fff3b0"), 0.3, 5, sky=True)

    for zone, folder, ground, _ in reversed(ZONES):   # top strip first, lower strips overlap its bottom edge
        b = band(folder)
        img.alpha_composite(b, (0, ground - (GROUND_IN_LAYER - CROP_TOP)))

    rng = random.Random(SEED)
    lines, nodes, pos = [], [], {}
    anchor = None   # x of the lair or town the road comes up from
    for k, (zone, _, ground, label) in enumerate(ZONES):
        start, end = row_ends(k, anchor, rng)
        row = row_nodes(k, ground, start, end, rng)
        anchor = row[10][0][0]
        for i in sorted(row):
            (x, y), parents = row[i]
            ids = [f"{zone}#{p}" for p in parents]
            if i == 1:   # the road comes in from the previous zone's lair, or from Lastlight at the very start
                ids = [f"{ZONES[k - 1][0]}#10"] if k > 0 else ["town#0"]
            nodes.append((zone, i, x, y, ids))
            pos[f"{zone}#{i}"] = (x, y)
            lines.append(f"node {zone} {i} {x} {y} {','.join(ids) or '-'}")
        # Zone label on the floor under the start of its row: the same height for every zone.
        x0 = row[1][0][0]
        lx = x0 + 8 if end > start else x0 - text_w(label) - 8   # clear of the road coming up from the row below
        lx = max(4, min(W - text_w(label) - 4, lx))
        # a dark plate under it, so it reads on any floor (the cathedral's checkerboard)
        plate = Image.new("RGBA", (text_w(label) + 6, 10), (12, 9, 18, 190))
        img.alpha_composite(plate, (lx - 3, ground + 7))
        text(img, lx, ground + 9, label, hexc("#eed878"), 1, OUT)
        for town, inside in TOWNS.items():
            if inside == zone:   # its own random stream, so placing it moves none of the rows
                trng = random.Random(SEED * 31 + k)
                sides = list(TOWN_SIDES)
                first_side = TOWN_PREFER.get(town)
                sides.sort(key=lambda sd: (sd != first_side, trng.random()))
                box = (lx - 3, ground + 7, lx + text_w(label) + 3, ground + 17)
                for sd in sides:
                    placed = place_town(row, ground, box, sd, trng)
                    if placed:
                        break
                else:
                    raise SystemExit(f"no place for {town}")
                t, after = placed
                pos[f"{town}#0"] = t
                lines.append(f"node {town} 0 {t[0]} {t[1]} {zone}#{after}")
        if zone in OLD_TOWN_GAPS and k + 1 < len(ZONES):
            # the road bends where a town used to stand between the rows (same draws as then)
            bx = row[10][0][0]
            tx = bx + (rng.uniform(-95, 35) if k % 2 == 0 else rng.uniform(-35, 95))
            rng.uniform(-14, 14)
            anchor = round(max(X0 - 32, min(X1 + 32, tx)))
    # Lastlight, where it all starts: left of the first location, open from the beginning.
    first = pos["1-1#1"]
    pos["town#0"] = (first[0] - 34, first[1] - 30)
    lines.append(f"node town 0 {pos['town#0'][0]} {pos['town#0'][1]} -")

    for n, (title, first, last) in enumerate(REGIONS):
        top = ZONES[last][2] - (GROUND_IN_LAYER - CROP_TOP) + 8
        y0 = 0 if n == len(REGIONS) - 1 else (ZONES[last][2] + ZONES[last + 1][2]) // 2 + 30
        y1 = H if n == 0 else (ZONES[first][2] + ZONES[first - 1][2]) // 2 + 30
        lines.append(f"region {n} {y0} {y1}")   # the game shows the region's name as a header, not the art
    # Each zone's strip, so the game can dim the zones not open yet: from a little above its row (its own
    # side paths, not the floor and label of the zone above) down to where the zone below begins.
    for k, (zone, _, ground, _) in enumerate(ZONES):
        y0 = 0 if k == len(ZONES) - 1 else ground - 72
        y1 = H if k == 0 else ZONES[k - 1][2] - 72
        lines.append(f"zone {zone} {y0} {y1}")

    out_dir = os.path.join(ART, "WorldMap", "Big")
    os.makedirs(out_dir, exist_ok=True)
    img.save(os.path.join(out_dir, "map.png"))
    with open(os.path.join(out_dir, "nodes.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")

    prev = img.copy()
    pd = ImageDraw.Draw(prev)
    for z, i, x, y, ids in nodes:
        for p in ids:
            px, py = pos[p]
            n = max(1, int(math.hypot(x - px, y - py) / 4))
            for s_ in range(1, n):
                pd.point((px + (x - px) * s_ / n, py + (y - py) * s_ / n), fill=hexc("#eed878"))
    for z, i, x, y, ids in nodes:
        draw_node(prev, x, y, "boss" if i == 10 else "stage", 1)
    for t in TOWNS:
        draw_node(prev, *pos[f"{t}#0"], "town", 1)
    prev = prev.resize((ART_W * 2, H * 2), Image.NEAREST)
    p = os.path.join(ROOT, "Art", "Previews", "big_map.png")
    prev.save(p)
    print("big map:", len(nodes), "locations ->", p)


if __name__ == "__main__":
    main()
