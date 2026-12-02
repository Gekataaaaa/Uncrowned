"""
The big world map (Darkrise-style): one tall picture of the whole climb, from the bottom of the Abyss to
the castle of Etheraion, that the player drags around with the mouse. Every zone is a strip of its own
level art (sky, far, mid, ground layers), stacked bottom to top; the road snakes along the strips and
carries all 100 locations (10 per zone, the 10th is the boss lair) plus the town. The road branches:
every zone follows one of the TEMPLATES below (a dead-end side path, a fork that merges again before
the boss, or two short spurs), with the branches running above the main road.

Exports:
  Assets/Resources/Art/WorldMap/Big/map.png     640x1080, drawn x4 in the game
  Assets/Resources/Art/WorldMap/Big/nodes.txt   the layout the game reads:
      node <zone> <index> <x> <y> <parents>   index 1..10 = location, 0 = the town;
                                      parents = ids "zone#index" joined by ",", "-" for none.
                                      A location opens once ANY of its parents is cleared.
      region <n> <y0> <y1>            vertical extent of a region (fog while locked)
  Art/Previews/big_map.png                       x2, with the nodes drawn on

Run:  python Tools/ArtGen/big_map.py
"""
import math
import os
from PIL import Image, ImageDraw
from pixel import hexc
from world import text, text_w, draw_node, glow, OUT, ROOT

ART = os.path.join(ROOT, "Assets", "Resources", "Art")
W, H = 640, 1080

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
TOWNS = {"town": None, "town2": "1-3", "town3": "1-5", "town4": "2-2"}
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
    out = Image.new("RGBA", (W, flat.height))
    out.paste(flat, (0, 0))
    out.paste(flat, (320, 0))
    # Darken a little so the road and nodes read on top, and fade the top edge into the strip above.
    px = out.load()
    for y in range(out.height):
        a = min(1.0, y / 26.0)
        for x in range(W):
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


def row_nodes(k, ground):
    """{index: ((x, y), parents)} for zone row k; rows alternate direction so the road snakes up."""
    out = {}
    for i, slot, up, parents in TEMPLATES[k % 3]:
        t = slot / 8
        x = X0 + t * (X1 - X0) if k % 2 == 0 else X1 - t * (X1 - X0)
        y = ground - 7 + 4 * math.sin(x / 47 + k * 1.7) - up
        out[i] = ((round(x), round(y)), parents)
    return out


def main():
    img = Image.new("RGBA", (W, H), hexc("#0e0b14"))
    d = ImageDraw.Draw(img)
    # Sky over the castle: dawn gold at the very top into dusk violet.
    for y in range(0, 200):
        t = y / 200
        c = tuple(int(a + (b - a) * t) for a, b in zip(hexc("#e9c98a")[:3], hexc("#2a2440")[:3]))
        d.line([(0, y), (W, y)], fill=c + (255,))
    glow(img, 320, 20, 120, hexc("#fff3b0"), 0.3, 5, sky=True)

    for zone, folder, ground, _ in reversed(ZONES):   # top strip first, lower strips overlap its bottom edge
        b = band(folder)
        img.alpha_composite(b, (0, ground - (GROUND_IN_LAYER - CROP_TOP)))

    lines, nodes, pos = [], [], {}
    for k, (zone, _, ground, label) in enumerate(ZONES):
        row = row_nodes(k, ground)
        for i in sorted(row):
            (x, y), parents = row[i]
            ids = [f"{zone}#{p}" for p in parents]
            if i == 1:   # the road comes in from the previous zone's lair, or from a town sitting between them
                prev = ZONES[k - 1][0] if k > 0 else None
                town = next((t for t, after in TOWNS.items() if after == prev), None)
                ids = [f"{town}#0"] if town else [f"{prev}#10"]
            nodes.append((zone, i, x, y, ids))
            pos[f"{zone}#{i}"] = (x, y)
            lines.append(f"node {zone} {i} {x} {y} {','.join(ids) or '-'}")
        # Zone label above the start of its row.
        x0 = row[1][0][0]
        lx = x0 - 4 if k % 2 == 0 else x0 - text_w(label) + 4
        lx = max(4, min(W - text_w(label) - 4, lx))
        text(img, lx, ground - 62, label, hexc("#eed878"), 1, OUT)
        for town, after in TOWNS.items():
            if after == zone and k + 1 < len(ZONES):   # on the road up to the next row, at the side the row ends
                side = X1 + 26 if k % 2 == 0 else X0 - 26
                t = (side, (ground + ZONES[k + 1][2]) // 2 - 6)
                pos[f"{town}#0"] = t
                lines.append(f"node {town} 0 {t[0]} {t[1]} {zone}#10")
    # Lastlight, where it all starts: left of the first location, open from the beginning.
    pos["town#0"] = (X0 - 30, ZONES[0][2] - 34)
    lines.append(f"node town 0 {pos['town#0'][0]} {pos['town#0'][1]} -")

    for n, (title, first, last) in enumerate(REGIONS):
        top = ZONES[last][2] - (GROUND_IN_LAYER - CROP_TOP) + 8
        y0 = 0 if n == len(REGIONS) - 1 else (ZONES[last][2] + ZONES[last + 1][2]) // 2 + 30
        y1 = H if n == 0 else (ZONES[first][2] + ZONES[first - 1][2]) // 2 + 30
        lines.append(f"region {n} {y0} {y1}")   # the game shows the region's name as a header, not the art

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
    prev = prev.resize((W * 2, H * 2), Image.NEAREST)
    p = os.path.join(ROOT, "Art", "Previews", "big_map.png")
    prev.save(p)
    print("big map:", len(nodes), "locations ->", p)


if __name__ == "__main__":
    main()
