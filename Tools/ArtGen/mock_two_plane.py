"""
Mockup only (nothing in the game uses it): the town road as it is (a flat line under the feet) next to a
"two-plane" road, where the top of the road is seen as a band going back, houses and townsfolk stand on its far
edge, the hero walks on its near edge, and the face of the ground darkens downward.

Writes Art/Previews/mock_two_plane.png (x3).
Run:  python Tools/ArtGen/mock_two_plane.py [town folder, default Towns/Lowgate]
"""
import os
import sys
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ART = os.path.join(ROOT, "Assets", "Resources", "Art")
W, H, GROUND = 320, 180, 150


def load(rel):
    return Image.open(os.path.join(ART, rel + ".png")).convert("RGBA")


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c[:3]) + (255,)


def put_feet(img, spr, x, feet_y):
    """Bottom-centre of the sprite's opaque box on (x, feet_y)."""
    box = spr.getbbox()
    s = spr.crop(box)
    img.alpha_composite(s, (int(x - s.width / 2), int(feet_y - s.height + 1)))


def scene(folder, two_plane):
    img = Image.new("RGBA", (W, H), (10, 8, 16, 255))
    for n in ("0_sky", "1_far", "2_mid"):
        p = os.path.join(ART, folder, n + ".png")
        if os.path.exists(p):
            img.alpha_composite(Image.open(p).convert("RGBA"))
    tile = load(folder + "/ground_tile")
    px = tile.load()
    lip = px[4, 0]
    band = 12 if two_plane else 0
    back = GROUND - band                        # far edge of the road: houses and townsfolk stand here

    house = load(folder + "/house_small")
    put_feet(img, house, 70, back)
    merchant = load("Town/Objects/npc_merchant")
    elder = load("Town/Objects/npc_sister") if os.path.exists(os.path.join(ART, "Town/Objects/npc_sister.png")) else load("Town/Objects/npc_elder")

    # The ground's face (the tile), darkening downward in the two-plane version.
    for x in range(0, W, tile.width):
        img.alpha_composite(tile, (x, GROUND))
    if two_plane:
        ip = img.load()
        for y in range(GROUND, H):
            k = 1.0 - 0.55 * (y - GROUND) / (H - GROUND)
            for x in range(W):
                ip[x, y] = shade(ip[x, y], k)
        # The road's top seen going back: rows of stones, narrower and darker toward the far edge.
        d = ImageDraw.Draw(img)
        y = back
        rows = [2, 3, 3, 4]
        for i, rh in enumerate(rows):
            k = 0.55 + 0.45 * i / (len(rows) - 1)
            c = shade(lip, k)
            d.rectangle([0, y, W, y + rh - 1], fill=c)
            step = 6 + i * 3
            off = (i * 5) % step
            for jx in range(off, W, step):
                d.line([(jx, y), (jx, y + rh - 1)], fill=shade(c, 0.7))
            d.line([(0, y + rh - 1), (W, y + rh - 1)], fill=shade(c, 0.8))
            y += rh
        d.line([(0, back - 1), (W, back - 1)], fill=shade(lip, 0.35))   # the far kerb
        d.line([(0, GROUND), (W, GROUND)], fill=shade(lip, 1.2))         # the near edge catches light

    put_feet(img, merchant, 120, back + (3 if two_plane else 0))
    put_feet(img, elder, 230, back + (2 if two_plane else 0))
    hero = load("Hero/knight_angry_idle0")
    put_feet(img, hero, 165, GROUND - (2 if two_plane else 0))
    # Shadows under the feet: ellipses on the road.
    d = ImageDraw.Draw(img, "RGBA")
    for x, fy, w in ((165, GROUND - (2 if two_plane else 0), 9), (120, back + (3 if two_plane else 0), 7), (230, back + (2 if two_plane else 0), 6)):
        d.ellipse([x - w, fy - 1, x + w, fy + 1], fill=(0, 0, 0, 70))
    if two_plane:   # one near-camera silhouette, as in the game now
        fg = load(folder + "/fg_0")
        img.alpha_composite(fg, (250, H - fg.height + 4))
    return img


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else "Towns/Lowgate"
    a, b = scene(folder, False), scene(folder, True)
    out = Image.new("RGBA", (W, H * 2 + 6), (0, 0, 0, 255))
    out.alpha_composite(a, (0, 0))
    out.alpha_composite(b, (0, H + 6))
    out = out.resize((out.width * 3, out.height * 3), Image.NEAREST)
    path = os.path.join(ROOT, "Art", "Previews", "mock_two_plane.png")
    out.save(path)
    print(path)


if __name__ == "__main__":
    main()
