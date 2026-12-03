"""
Item icons for the inventory and for drops on the ground: 16x16, lit from the top-left like everything else.
Every gear slot has 8 kinds of item (ItemCatalog.cs, in the same order) and each kind comes in three
materials by item level (0 iron for low levels, 1 ashen steel, 2 royal gold):

  Assets/Resources/Art/Items/<slot>_<kind>_<material>.png    slot = weapon, helmet, armor, gloves, boots, ring, amulet
  Assets/Resources/Art/Items/<weapon|armor>_<kind>_<material>_<1|2>.png   two more looks (Item.IconPath picks one)
  Art/Previews/item_looks.png                                 kinds by threes: the first look and the two more
  Art/Previews/item_icons.png                                 every icon x5 (rows: slot x material, columns: kind)

Run:  python Tools/ArtGen/item_icons.py
"""
import os
from PIL import Image, ImageDraw
from pixel import Canvas, hexc
import lighting

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = hexc("#272833")
CLEAR = (0, 0, 0, 0)

# (metal, metal shade, accent, gem)
TIERS = [
    (hexc("#9a9cab"), hexc("#5d5f6e"), hexc("#7a4a2c"), hexc("#b46bff")),   # iron, leather, abyss crystal
    (hexc("#6f6a7c"), hexc("#3e3a4a"), hexc("#ff8a3a"), hexc("#ff6a3a")),   # ashen steel, embers
    (hexc("#eed878"), hexc("#b38f2e"), hexc("#4472bc"), hexc("#ff2b4e")),   # royal gold, azure, the red eye
]
BONE = hexc("#e3d6b8")


def weapon(c, v, m, sh, ac, gem):
    # Rusted Blade, Exile's Greatsword, Bone Cleaver, Echo Falchion, Ashen Flamberge,
    # Warden's Executioner, March Zweihander, Royal Claymore - all drawn on the diagonal.
    if v == 2:      # cleaver: wide, square tip
        c.poly([(4, 10), (11, 3), (14, 5), (14, 7), (6, 13)], BONE if v == 2 else m)
        c.line([(5, 12), (13, 5)], sh)
    elif v == 3:    # falchion: curved
        c.poly([(4, 11), (9, 5), (13, 2), (12, 6), (6, 12)], m)
        c.line([(5, 11), (12, 4)], sh)
    elif v == 4:    # flamberge: wavy edge
        for i in range(9):
            x, y = 4 + i, 11 - i
            c.px(x, y, m); c.px(x + 1, y, m)
            c.px(x + (i % 2), y - 1, sh)
        c.px(13, 2, m)
    elif v == 5:    # executioner: broad, flat end
        c.poly([(4, 10), (10, 4), (13, 4), (13, 7), (7, 13)], m)
        c.line([(6, 11), (12, 5)], sh)
        c.rect(12, 4, 13, 5, OUT)
    else:
        width = {0: 1, 1: 2, 6: 2, 7: 2}[v]
        length = {0: 11, 1: 12, 6: 13, 7: 13}[v]
        c.line([(3, 12), (3 + length - 2, 14 - length)], m, width)
        c.line([(4, 12), (3 + length - 2, 15 - length)], sh)
        c.px(3 + length - 1, 13 - length, m)
        if v == 7:
            c.px(8, 7, gem)
    guard = {0: 2, 1: 2, 2: 2, 3: 2, 4: 3, 5: 2, 6: 4, 7: 4}[v]
    c.line([(4 - guard // 2, 10 - guard // 2), (5 + guard // 2, 13 + guard // 2 - 1)], ac, 2)
    c.line([(1, 14), (3, 12)], sh, 2)
    c.px(1, 15, gem if v >= 4 else ac)


def helmet(c, v, m, sh, ac, gem):
    # Hood, Iron Cap, Bone Mask, Visored Helm, Horned Helm, Warden's Greathelm, Crested Helm, Crowned Helm
    if v == 0:      # hood: cloth, dark face
        c.poly([(8, 1), (14, 9), (13, 14), (2, 14), (1, 9)], sh)
        c.ell(5, 6, 10, 12, OUT)
        c.px(6, 9, gem); c.px(9, 9, gem)
        return
    if v == 2:      # bone mask
        c.ell(3, 2, 12, 14, BONE)
        c.rect(5, 6, 6, 8, OUT); c.rect(9, 6, 10, 8, OUT)
        c.rect(6, 11, 9, 12, OUT)
        c.px(7, 4, gem)
        return
    c.ell(3, 3, 12, 13, m)
    c.rect(3, 8, 12, 13, m)
    if v == 1:
        c.rect(3, 11, 12, 13, ac)
    elif v in (3, 5, 7):
        c.rect(5, 8, 10, 9, OUT)                                  # visor slit
        if v == 5:
            c.rect(2, 4, 13, 13, m); c.rect(4, 8, 11, 9, OUT); c.rect(7, 10, 8, 13, OUT)
    if v == 4:      # horns
        c.poly([(3, 5), (0, 1), (1, 6)], BONE); c.poly([(12, 5), (15, 1), (14, 6)], BONE)
        c.rect(5, 8, 10, 9, OUT)
    if v == 6:      # crest
        c.rect(6, 0, 9, 5, ac)
        c.rect(5, 8, 10, 9, OUT)
    if v == 7:      # crown on top
        for x in (4, 7, 10):
            c.poly([(x, 4), (x + 2, 4), (x + 1, 0)], TIERS[2][0])
        c.px(7, 6, gem)
    c.rect(3, 12, 12, 13, sh)


def armor(c, v, m, sh, ac, gem):
    # Tunic, Leather Jerkin, Chain Shirt, Scale Hauberk, Ashen Mail, Bastion Breastplate, Banner Coat, Gilded Plate
    body = ac if v in (0, 1) else m
    c.rect(4, 3, 11, 13, body)
    c.rect(6, 3, 9, 4, OUT)                       # neck
    if v >= 4:                                   # pauldrons
        c.rect(1, 2, 4, 7, sh); c.rect(11, 2, 14, 7, sh)
    else:
        c.rect(2, 3, 4, 8, body); c.rect(11, 3, 13, 8, body)
    if v == 2 or v == 4:                         # chain: dithered
        for y in range(5, 13):
            for x in range(4, 12):
                if (x + y) % 2 == 0:
                    c.px(x, y, sh)
    if v == 3:                                   # scales
        for y in range(5, 13, 2):
            for x in range(4 + (y // 2) % 2, 12, 2):
                c.px(x, y, sh)
    if v == 5:
        c.line([(7, 4), (7, 12)], sh); c.rect(5, 6, 10, 7, sh)
    if v == 6:                                   # banner tabard with the Eye
        c.rect(6, 5, 9, 14, ac); c.px(7, 8, gem); c.px(8, 8, gem)
    if v == 7:
        c.rect(4, 11, 11, 12, ac); c.px(7, 7, gem); c.px(8, 7, gem)
        c.rect(2, 8, 3, 14, ac); c.rect(12, 8, 13, 14, ac)   # cape
    if v in (0, 1):
        c.rect(4, 11, 11, 11, sh)


def gloves(c, v, m, sh, ac, gem):
    # Wraps, Leather Gloves, Iron Gauntlets, Spiked Gauntlets, Claw Grips, Ember Bracers, Chain Gloves, Gilded Gauntlets
    col = ac if v in (0, 1) else m
    c.rect(4, 5, 11, 11, col)
    fingers = 3 if v == 4 else 4
    for i in range(fingers):
        x = 4 + i * 2 + (1 if v == 4 else 0)
        top = 1 if v == 4 else 2
        c.rect(x, top, x + 1, 5, BONE if v == 4 and False else col)
        if v == 4:
            c.px(x, top - 1, BONE)
    c.rect(11, 6, 13, 9, col)
    cuff = {0: sh, 1: sh, 2: sh, 3: sh, 4: ac, 5: ac, 6: sh, 7: ac}[v]
    c.rect(3 if v == 5 else 4, 11, 12 if v == 5 else 11, 14 if v == 5 else 13, cuff)
    if v == 0:
        for y in (6, 8, 10):
            c.line([(4, y), (11, y)], sh)
    if v == 3:
        for x in (5, 8, 11):
            c.px(x, 4, BONE); c.px(x, 3, BONE)
    if v == 6:
        for y in range(6, 11):
            for x in range(4, 11):
                if (x + y) % 2 == 0:
                    c.px(x, y, sh)
    if v in (5, 7):
        c.px(7, 12, gem)


def boots(c, v, m, sh, ac, gem):
    # Wraps, Leather Boots, Bone Greaves, Spiked Boots, Ash-Walkers, March Greaves, Fur-lined, Royal Sabatons
    col = ac if v in (0, 1, 4, 6) else m
    top = 4 if v in (0, 4) else 1
    c.rect(5, top, 9, 11, col)
    c.rect(5, 10, 13, 13, col)
    c.rect(5, 13, 13, 13, sh)
    if v == 0:
        for y in range(top + 1, 11, 2):
            c.line([(5, y), (9, y)], sh)
    if v == 2:
        c.rect(5, 2, 9, 8, BONE); c.line([(7, 2), (7, 8)], sh)
    if v == 3:
        c.px(10, 9, BONE); c.px(12, 9, BONE); c.px(4, 6, BONE)
    if v == 4:
        c.px(11, 9, hexc("#ff8a3a")); c.px(6, 5, hexc("#ff8a3a"))
    if v == 5:
        c.rect(5, 6, 9, 7, sh)
    if v == 6:
        c.rect(4, 1, 10, 4, BONE)
    if v == 7:
        c.rect(5, 1, 9, 2, ac); c.px(7, 6, gem)
        c.poly([(9, 3), (13, 1), (12, 4)], m)    # winged
    if v == 1:
        c.rect(5, 1, 9, 2, sh)


def ring(c, v, m, sh, ac, gem):
    # Bone Ring, Iron Band, Crystal Ring, Twin Band, Skull Ring, Ember Band, Coil of Thorns, Eye Signet
    col = BONE if v in (0, 4) else m
    c.ell(3, 5, 12, 14, col)
    c.ell(5, 7, 10, 12, CLEAR)
    if v == 1:
        c.ell(4, 6, 11, 13, sh); c.ell(5, 7, 10, 12, CLEAR)
    if v == 2:
        c.poly([(7, 0), (10, 4), (7, 7), (4, 4)], gem)
    if v == 3:
        c.ell(6, 4, 15, 13, sh); c.ell(8, 6, 13, 11, CLEAR)
    if v == 4:
        c.ell(5, 1, 10, 6, BONE); c.px(6, 3, OUT); c.px(9, 3, OUT)
    if v == 5:
        c.rect(6, 2, 9, 6, ac); c.px(7, 3, hexc("#fff3b0"))
    if v == 6:
        for x, y in ((3, 7), (12, 7), (5, 13), (10, 13), (7, 4)):
            c.px(x, y, sh)
    if v == 7:
        c.rect(5, 1, 10, 6, m); c.ell(6, 2, 9, 5, BONE); c.px(7, 3, gem); c.px(8, 3, gem)
    if v == 0:
        c.rect(6, 3, 9, 6, sh)


def amulet(c, v, m, sh, ac, gem):
    # Crystal Shard, Bone Talisman, Wolf Fang, Weeping Locket, Ashen Talisman, Crescent Pendant, Sigil of the March, Eye of the Law
    c.line([(3, 0), (7, 7)], sh)
    c.line([(12, 0), (8, 7)], sh)
    if v == 0:
        c.poly([(7, 6), (10, 10), (7, 15), (5, 10)], gem)
    elif v == 1:
        c.ell(4, 7, 11, 14, BONE); c.px(7, 10, OUT); c.px(8, 11, OUT)
    elif v == 2:
        c.poly([(5, 7), (10, 7), (8, 15)], BONE)
    elif v == 3:
        c.ell(4, 7, 11, 14, m); c.ell(6, 9, 9, 12, gem); c.px(7, 13, hexc("#9fe0e8"))
    elif v == 4:
        c.rect(4, 7, 11, 14, sh); c.rect(6, 9, 9, 12, ac)
    elif v == 5:
        c.ell(3, 6, 12, 15, m); c.ell(6, 5, 14, 13, CLEAR); c.px(5, 10, gem)
    elif v == 6:
        c.rect(6, 6, 9, 15, m); c.rect(3, 9, 12, 11, m); c.px(7, 10, gem)
    else:
        c.poly([(7, 7), (12, 11), (7, 15), (2, 11)], m)
        c.ell(5, 9, 10, 13, BONE); c.ell(6, 10, 9, 12, gem)


# ---------------------------------------------------------------- more looks of the same kinds (Item.IconPath picks one)
# A blade along the diagonal: (distance from the guard, half width) pairs; the upper-left half is lit, the other shaded.
BLADES = {   # kind: (look 1, look 2)
    0: ([(0, 1), (6, 1.4), (10, 1), (12, 0)], [(0, 1.6), (4, 1), (7, 1.6), (9, 0.4)]),                       # rusted: short sword, snapped
    1: ([(0, 1.2), (3, 2), (9, 1.6), (12.5, 0)], [(0, 1.8), (8, 1.8), (10, 2.6), (12.5, 0)]),                # greatsword: leaf, spear point
    2: ([(0, 1), (2, 3), (9, 3.4), (10, 0.6)], [(0, 2), (4, 1.4), (6, 3.4), (9, 2.4), (11, 0)]),             # cleaver: slab, hooked
    3: ([(0, 0.8), (5, 1.2), (9, 2.6), (12, 0)], [(0, 1.4), (4, 2.2), (8, 1.4), (12.5, 0)]),                 # falchion: scimitar, sabre
    4: ([(0, 1.2), (2, 2.2), (4, 1.2), (6, 2.2), (8, 1.2), (10, 2), (12.5, 0)], [(0, 2.4), (3, 1), (6, 2.2), (8.5, 1), (12.5, 0)]),   # flamberge: waves
    5: ([(0, 1.6), (7, 2.2), (10, 3.2), (11, 2)], [(0, 2.6), (9, 2.6), (11, 2.6), (11.5, 0)]),               # executioner: axe-nosed, square
    6: ([(0, 1), (1.5, 2.2), (3, 1), (12.5, 1), (13.2, 0)], [(0, 1.5), (3, 1.5), (3.5, 2.4), (11, 0.8), (13, 0)]),   # zweihander: parry lugs
    7: ([(0, 2.2), (4, 1.4), (10, 1.8), (13, 0)], [(0, 1.4), (6, 2.2), (9, 1.2), (13, 0)]),                  # claymore
}


def weapon_look(c, v, look, m, sh, ac, gem):
    if v == 2:
        m = BONE
    prof = BLADES[v][look - 1]
    at = lambda t, off: (4 + t * 0.78 + off * 0.75, 11 - t * 0.78 + off * 0.75)
    curve = (lambda t: -0.06 * (t - 6) ** 2 + 1.5) if v == 3 else (lambda t: 0)
    spine = [at(t, curve(t)) for t, _ in prof]
    c.poly([at(t, curve(t) - w) for t, w in prof] + spine[::-1], m)
    c.poly([at(t, curve(t) + w) for t, w in prof] + spine[::-1], sh)
    c.line(spine, m)
    for i, t in enumerate(range(2, 9)):                       # fuller, runes, or a nick
        if look == 2 and v in (1, 6, 7) and i % 2 == 0:
            c.px(*at(t, 0), gem if v == 7 else sh)
        if look == 1 and v in (5, 7):
            c.px(*at(t, 0), sh)
    if v == 0:
        c.px(*at(6, 0.8), CLEAR); c.px(*at(3, 0.2), ac)       # rust and a bite out of the edge
    g = {0: 2, 1: 3, 2: 2, 3: 2, 4: 3, 5: 3, 6: 4, 7: 4}[v]
    if look == 1:                                             # swept guard: arms bent toward the blade
        c.line([at(0.5, -g), at(-0.6, 0), at(0.5, g)], ac, 2)
    else:                                                     # short bar with a knob at each end
        c.line([at(-0.4, -g + 1), at(-0.4, g - 1)], ac)
        for k in (-g + 1, g - 1):
            x, y = at(-0.4, k); c.rect(int(x), int(y), int(x) + 1, int(y) + 1, ac)
    c.line([(1, 14), (3, 12)], sh if look == 1 else ac, 2)
    c.px(2, 13, m if look == 1 else sh)                       # the grip's wrap
    c.rect(0, 14, 1, 15, gem if v >= 4 else m)


def armor_look(c, v, look, m, sh, ac, gem):
    soft = v in (0, 1)
    body = ac if soft else m
    if look == 1:      # long: skirts below the belt, collar standing up
        c.poly([(4, 3), (11, 3), (10, 9), (12, 14), (3, 14), (5, 9)], body)
        c.rect(5, 9, 10, 9, sh if soft else ac)
        c.rect(5, 2, 5, 4, body); c.rect(10, 2, 10, 4, body); c.rect(6, 3, 9, 4, OUT)
        c.px(7, 11, sh); c.px(7, 12, sh); c.px(8, 13, sh)
    else:              # cropped cuirass with a pointed waist and crossed straps
        c.poly([(3, 3), (12, 3), (12, 9), (8, 14), (7, 14), (3, 9)], body)
        c.rect(6, 3, 9, 3, OUT); c.px(7, 4, OUT); c.px(8, 4, OUT)
        c.line([(4, 5), (10, 11)], sh); c.line([(11, 5), (5, 11)], sh)
    if v >= 4:         # pauldrons: round, or spiked
        if look == 1:
            c.ell(0, 2, 4, 6, sh); c.ell(11, 2, 15, 6, sh)
        else:
            c.poly([(4, 3), (0, 1), (1, 6), (4, 7)], sh); c.poly([(11, 3), (15, 1), (14, 6), (11, 7)], sh)
    elif soft:
        c.rect(1, 3, 3, 10 if look == 1 else 6, body); c.rect(12, 3, 14, 10 if look == 1 else 6, body)
        c.px(2, 10 if look == 1 else 6, sh); c.px(13, 10 if look == 1 else 6, sh)
    else:
        c.rect(2, 3, 3, 7, sh); c.rect(12, 3, 13, 7, sh)
    if v in (2, 4):    # chain
        for y in range(5, 13):
            for x in range(4 + y % 2, 12, 2):
                if c.img.getpixel((x, y)) == body:
                    c.px(x, y, sh)
    if v == 3:         # scales
        for y in range(5, 14, 2):
            for x in range(4 + (y // 2) % 2, 12, 2):
                if c.img.getpixel((x, y)) == body:
                    c.px(x, y, sh)
    if v == 5:         # ribs of the breastplate
        for y in (6, 8, 10):
            c.line([(5, y), (7, y + 1)], sh); c.line([(10, y), (8, y + 1)], sh)
    if v == 6:         # the banner, worn as a sash or a half tabard
        if look == 1:
            c.poly([(4, 4), (6, 4), (12, 12), (10, 13)], ac)
        else:
            c.rect(6, 5, 11, 10, ac); c.px(8, 7, gem); c.px(9, 7, gem)
    if v == 7:
        c.rect(7, 6, 8, 7, gem)
        c.line([(4, 5), (7, 9), (8, 9), (11, 5)], ac)
        if look == 1:
            c.rect(2, 8, 3, 14, ac); c.rect(12, 8, 13, 14, ac)


LOOKS = {"weapon": weapon_look, "armor": armor_look}   # two more looks each: <slot>_<kind>_<material>_<1|2>.png


SLOTS = [("weapon", weapon), ("helmet", helmet), ("armor", armor), ("gloves", gloves),
         ("boots", boots), ("ring", ring), ("amulet", amulet)]


def icon(fn, kind, tier, look=0):
    c = Canvas(16, 16)
    if look:
        fn(c, kind, look, *TIERS[tier])
    else:
        fn(c, kind, *TIERS[tier])
    c.img = lighting.shaded(c.img)
    c.d = ImageDraw.Draw(c.img)
    c.outline(OUT)
    return c.img


def main():
    out = os.path.join(ROOT, "Assets", "Resources", "Art", "Items")
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):   # drop the old one-per-slot icons
        if f.count("_") == 1 and f.endswith(".png"):
            os.remove(os.path.join(out, f))
            meta = os.path.join(out, f + ".meta")
            if os.path.exists(meta):
                os.remove(meta)
    rows = len(SLOTS) * 3
    sheet = Image.new("RGBA", (8 * 20, rows * 20), hexc("#0e0b14"))
    for si, (name, fn) in enumerate(SLOTS):
        for t in range(3):
            for k in range(8):
                img = icon(fn, k, t)
                img.save(os.path.join(out, f"{name}_{k}_{t}.png"))
                sheet.alpha_composite(img, (k * 20 + 2, (si * 3 + t) * 20 + 2))
    more = Image.new("RGBA", (8 * 20 * 3, len(LOOKS) * 3 * 20), hexc("#0e0b14"))
    for si, (name, fn) in enumerate(LOOKS.items()):
        for t in range(3):
            for k in range(8):
                for look in (0, 1, 2):
                    img = icon(fn, k, t, look) if look else icon(dict(SLOTS)[name], k, t)
                    if look:
                        img.save(os.path.join(out, f"{name}_{k}_{t}_{look}.png"))
                    more.alpha_composite(img, ((k * 3 + look) * 20 + 2, (si * 3 + t) * 20 + 2))
    more.resize((more.width * 4, more.height * 4), Image.NEAREST).save(os.path.join(ROOT, "Art", "Previews", "item_looks.png"))
    p = os.path.join(ROOT, "Art", "Previews", "item_icons.png")
    sheet.resize((sheet.width * 5, sheet.height * 5), Image.NEAREST).save(p)
    print("item icons:", len(SLOTS) * 8 * 3, "->", p)


if __name__ == "__main__":
    main()
