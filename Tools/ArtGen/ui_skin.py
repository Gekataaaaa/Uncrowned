"""
The game's UI skin (dark-fantasy RPG frames in the knight's palette): 9-sliced pieces the game stretches
to any size. A file named <name>_9s<N>.png has an N px border on every side (PixelArtImporter reads it).
The game draws them at 4 screen units per art pixel (UiKit.UiPixel).

  Assets/Resources/Art/UI/
    panel_9s8          window: dark stone, bronze-gold trim, corner studs
    inset_9s4          recessed area inside a window (lists, text boxes)
    button_9s5, button_hover_9s5, button_down_9s5, button_off_9s5
    slot_9s4           item / skill cell; light rim so a tint gives it the quality colour
    bar_back_9s3       trough of a health / mana / xp bar
    bar_frame_9s3      gold frame drawn over a bar (clear inside)
    bar_fill           vertical shading for a bar's fill (white, tinted in game)
    ribbon_9s10        title banner (crimson cloth, gold edges, cut ends)
    nameplate_9s6      name tag over townsfolk: dark stone, gold rim, pointed ends
    divider            thin gold rule with a diamond in the middle
    gem                small diamond for bullets and the gold counter
    tile_face_9s4, tile_frame_9s4   pause-menu tile: tinted face + gold rim laid over it
    icon_play, icon_town, icon_door, icon_scroll   pause-menu tile icons
  Art/Previews/ui_skin.png

Run:  python Tools/ArtGen/ui_skin.py
"""
import os
from PIL import Image, ImageDraw
from pixel import hexc

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT_DIR = os.path.join(ROOT, "Assets", "Resources", "Art", "UI")

INK = hexc("#0b0910")
OUTL = hexc("#272833")
STONE = hexc("#1b1524")
STONE_HI = hexc("#2a2238")
STONE_LO = hexc("#130f1a")
GOLD = hexc("#eed878")
GOLD_MID = hexc("#c9a640")
GOLD_LO = hexc("#7a5a22")
CRIM = hexc("#6e1d33")
CRIM_HI = hexc("#a8324a")
CRIM_LO = hexc("#3e0e1d")
GLOW_V = hexc("#b46bff")


def img(w, h):
    return Image.new("RGBA", (w, h), (0, 0, 0, 0))


def noise_fill(im, x0, y0, x1, y1, base, hi, lo, seed=1):
    px = im.load()
    for y in range(y0, y1 + 1):
        for x in range(x0, x1 + 1):
            h = (x * 73856093 ^ y * 19349663 ^ seed * 83492791) & 0xff
            px[x, y] = hi if h < 14 else lo if h > 236 else base


def trim(im, x0, y0, x1, y1, hi, mid, lo):
    """Bevelled metal rim: light on the top-left, dark on the bottom-right."""
    d = ImageDraw.Draw(im)
    d.rectangle([x0, y0, x1, y1], outline=mid)
    d.line([(x0, y0), (x1, y0)], fill=hi)
    d.line([(x0, y0), (x0, y1)], fill=hi)
    d.line([(x0, y1), (x1, y1)], fill=lo)
    d.line([(x1, y0), (x1, y1)], fill=lo)


def stud(im, cx, cy):
    d = ImageDraw.Draw(im)
    d.polygon([(cx, cy - 2), (cx + 2, cy), (cx, cy + 2), (cx - 2, cy)], fill=GOLD_MID, outline=OUTL)
    d.point((cx - 1, cy - 1), fill=GOLD) if False else d.point((cx, cy - 1), fill=GOLD)


def panel():
    w = h = 32
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=INK)
    trim(im, 1, 1, w - 2, h - 2, GOLD, GOLD_MID, GOLD_LO)
    d.rectangle([2, 2, w - 3, h - 3], outline=OUTL)
    noise_fill(im, 3, 3, w - 4, h - 4, STONE, STONE_HI, STONE_LO)
    d.line([(3, 3), (w - 4, 3)], fill=STONE_HI)       # soft inner light at the top
    for cx, cy in ((3, 3), (w - 4, 3), (3, h - 4), (w - 4, h - 4)):
        stud(im, cx, cy)
    return im


def inset():
    w = h = 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=STONE_LO, outline=OUTL)
    d.line([(1, 1), (w - 2, 1)], fill=INK)
    d.line([(1, 1), (1, h - 2)], fill=INK)
    d.line([(1, h - 2), (w - 2, h - 2)], fill=STONE_HI)
    d.line([(w - 2, 1), (w - 2, h - 2)], fill=STONE_HI)
    return im


def button(state):
    w, h = 24, 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    rim = {"up": (GOLD, GOLD_MID, GOLD_LO), "hover": (hexc("#fff3b0"), GOLD, GOLD_MID),
           "down": (GOLD_LO, GOLD_MID, GOLD), "off": (hexc("#6a6478"), hexc("#4e4860"), hexc("#35303f"))}[state]
    face = {"up": (hexc("#3a2a44"), hexc("#2a1f33")), "hover": (hexc("#4d3858"), hexc("#382a44")),
            "down": (hexc("#22182b"), hexc("#2a1f33")), "off": (hexc("#26222c"), hexc("#1d1a22"))}[state]
    d.rectangle([0, 0, w - 1, h - 1], fill=INK)
    trim(im, 1, 1, w - 2, h - 2, *rim)
    for y in range(2, h - 2):           # vertical gradient face
        d.line([(2, y), (w - 3, y)], fill=face[0] if y < h // 2 else face[1])
    if state != "down":
        d.line([(2, 2), (w - 3, 2)], fill=tuple(min(255, c + 30) for c in face[0][:3]) + (255,))
    for cx in (2, w - 3):
        d.point((cx, 2), fill=rim[0])
    return im


def slot():
    w = h = 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    # Light grey rim: the game tints it with the item's quality colour.
    d.rectangle([0, 0, w - 1, h - 1], fill=INK)
    trim(im, 1, 1, w - 2, h - 2, hexc("#ffffff"), hexc("#c8c8d0"), hexc("#8a8a96"))
    d.rectangle([2, 2, w - 3, h - 3], fill=hexc("#16121c"))
    d.line([(3, 3), (w - 4, 3)], fill=hexc("#0e0b12"))
    d.line([(3, 3), (3, h - 4)], fill=hexc("#0e0b12"))
    return im


def bar_back():
    im = img(12, 8)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 11, 7], fill=hexc("#0e0a12"), outline=OUTL)
    d.line([(1, 1), (10, 1)], fill=INK)
    return im


def bar_frame():
    im = img(12, 8)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 11, 7], outline=INK)
    trim(im, 1, 1, 10, 6, GOLD, GOLD_MID, GOLD_LO)
    d.rectangle([2, 2, 9, 5], fill=(0, 0, 0, 0))
    return im


def bar_fill():
    im = img(4, 8)
    px = im.load()
    shades = [255, 245, 225, 205, 190, 175, 160, 140]
    for y in range(8):
        for x in range(4):
            v = shades[y]
            px[x, y] = (v, v, v, 255)
    return im


def ribbon():
    w, h = 48, 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    # Cut, folded ends on both sides; the middle stretches.
    d.polygon([(0, 3), (8, 3), (8, 14), (0, 14), (4, 8)], fill=CRIM_LO, outline=INK)
    d.polygon([(w - 1, 3), (w - 9, 3), (w - 9, 14), (w - 1, 14), (w - 5, 8)], fill=CRIM_LO, outline=INK)
    d.rectangle([6, 1, w - 7, h - 3], fill=CRIM, outline=INK)
    d.line([(7, 2), (w - 8, 2)], fill=GOLD)
    d.line([(7, h - 4), (w - 8, h - 4)], fill=GOLD_LO)
    d.line([(7, 3), (w - 8, 3)], fill=CRIM_HI)
    return im


def nameplate():
    """Name tag over a townsperson's head: a dark stone bar with pointed ends, a gold rim and a fine inner
    line, a gold stud on each tip. 9-sliced with a 6 px border, so only the straight middle stretches."""
    w, h = 32, 14
    im = img(w, h)
    d = ImageDraw.Draw(im)
    outer = [(0, 7), (5, 1), (w - 6, 1), (w - 1, 7), (w - 6, 12), (5, 12)]
    d.polygon(outer, fill=STONE, outline=INK)
    rim = [(1, 7), (5, 2), (w - 6, 2), (w - 2, 7), (w - 6, 11), (5, 11)]
    d.polygon(rim, outline=GOLD_MID)
    d.line([(5, 2), (w - 6, 2)], fill=GOLD)
    d.line([(5, 11), (w - 6, 11)], fill=GOLD_LO)
    d.line([(6, 3), (w - 7, 3)], fill=STONE_HI)
    d.line([(6, 10), (w - 7, 10)], fill=STONE_LO)
    for cx in (3, w - 4):
        d.polygon([(cx, 6), (cx + 1, 7), (cx, 8), (cx - 1, 7)], fill=GOLD)
    return im


def divider():
    w, h = 64, 5
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.line([(2, 2), (w - 3, 2)], fill=GOLD_LO)
    d.line([(8, 2), (w - 9, 2)], fill=GOLD_MID)
    c = w // 2
    d.polygon([(c, 0), (c + 2, 2), (c, 4), (c - 2, 2)], fill=GOLD, outline=OUTL)
    return im


def gem():
    im = img(7, 7)
    d = ImageDraw.Draw(im)
    d.polygon([(3, 0), (6, 3), (3, 6), (0, 3)], fill=GOLD_MID, outline=OUTL)
    d.point((3, 2), fill=GOLD)
    d.point((2, 3), fill=hexc("#fff3b0"))
    return im


def menu_icon(kind):
    """12x12 icons for the HUD menu buttons: bag, book (skills), map, crown (portrait badge)."""
    im = img(14, 14)
    d = ImageDraw.Draw(im)
    leather, leather_hi = hexc("#7a4a2c"), hexc("#9a6a42")
    if kind == "bag":
        d.ellipse([2, 4, 11, 13], fill=leather, outline=OUTL)
        d.rectangle([4, 2, 9, 5], fill=leather_hi, outline=OUTL)
        d.line([(4, 7), (9, 7)], fill=GOLD_MID)
        d.point((7, 9), fill=GOLD)
    elif kind == "book":
        d.rectangle([2, 2, 11, 12], fill=CRIM, outline=OUTL)
        d.line([(3, 3), (3, 11)], fill=CRIM_HI)
        d.rectangle([5, 4, 9, 7], fill=GOLD_MID)
        d.point((7, 5), fill=GOLD)
        d.line([(3, 12), (11, 12)], fill=hexc("#e3d6b8"))
    elif kind == "map":
        d.polygon([(1, 3), (5, 2), (9, 3), (13, 2), (13, 11), (9, 12), (5, 11), (1, 12)], fill=hexc("#d8c8a0"), outline=OUTL)
        d.line([(5, 2), (5, 11)], fill=hexc("#a8946a"))
        d.line([(9, 3), (9, 12)], fill=hexc("#a8946a"))
        d.line([(2, 9), (5, 6), (8, 8), (11, 4)], fill=CRIM_HI)
        d.point((11, 4), fill=CRIM)
    elif kind == "play":        # pause menu: resume
        for y in range(1, 14):              # row by row: PIL's polygon steps a thin triangle unevenly
            r = 4 + (6 - abs(y - 7))
            d.line([(3, y), (r, y)], fill=OUTL)
            if 1 < y < 13 and r - 1 >= 4:
                d.line([(4, y), (r - 1, y)], fill=GOLD_MID)
        d.line([(4, 3), (4, 11)], fill=GOLD)
        d.point((5, 5), fill=hexc("#fff3b0"))
    elif kind == "town":        # pause menu: back to town (a house with a lit window)
        d.polygon([(1, 7), (7, 1), (13, 7)], fill=CRIM, outline=OUTL)
        d.line([(4, 5), (7, 2)], fill=CRIM_HI)
        d.rectangle([2, 7, 12, 13], fill=hexc("#9a8a6a"), outline=OUTL)
        d.rectangle([4, 9, 6, 13], fill=hexc("#5a3a22"), outline=OUTL)
        d.rectangle([9, 9, 10, 10], fill=GOLD)
    elif kind == "door":        # pause menu: main menu (an open door, light spilling out)
        d.rectangle([3, 1, 11, 13], fill=hexc("#2a1f33"), outline=OUTL)
        d.rectangle([5, 3, 9, 13], fill=GOLD_MID)
        d.line([(5, 3), (9, 3)], fill=hexc("#fff3b0"))
        d.polygon([(9, 3), (12, 1), (12, 13), (9, 13)], fill=hexc("#7a4a2c"), outline=OUTL)
        d.point((10, 8), fill=GOLD)
    elif kind == "scroll":      # pause menu: journal
        d.rectangle([3, 2, 11, 12], fill=hexc("#d8c8a0"), outline=OUTL)
        d.rectangle([2, 1, 12, 3], fill=hexc("#a8946a"), outline=OUTL)
        d.rectangle([2, 11, 12, 13], fill=hexc("#a8946a"), outline=OUTL)
        for y in (5, 7, 9):
            d.line([(5, y), (9, y)], fill=hexc("#7a6a4a"))
        d.point((9, 9), fill=CRIM_HI)
    return im


def tile_face():
    """Pause-menu tile face: light grey, tinted in game with the tile's colour. A lit top row, a darker
    lower third, so a flat tint still reads as a raised plate. 9-sliced, 4 px border."""
    w = h = 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], fill=hexc("#c8c8d0"))
    d.line([(0, 0), (w - 1, 0)], fill=hexc("#ffffff"))
    d.line([(0, 1), (w - 1, 1)], fill=hexc("#e2e2ea"))
    d.rectangle([0, h - 4, w - 1, h - 1], fill=hexc("#a8a8b4"))
    d.line([(0, h - 1), (w - 1, h - 1)], fill=hexc("#8a8a96"))
    return im


def tile_frame():
    """Pause-menu tile rim drawn over the face: ink edge, bevelled gold trim, a dark inner line,
    clear in the middle. Same 4 px border as the face."""
    w = h = 16
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.rectangle([0, 0, w - 1, h - 1], outline=INK)
    trim(im, 1, 1, w - 2, h - 2, GOLD, GOLD_MID, GOLD_LO)
    d.rectangle([2, 2, w - 3, h - 3], outline=OUTL)
    for cx in (1, w - 2):
        for cy in (1, h - 2):
            d.point((cx, cy), fill=GOLD)
    return im


def icon14(kind):
    """14x14 icons: currencies, hero stats and small markers (lock, skull, chest, gear)."""
    im = img(14, 14)
    d = ImageDraw.Draw(im)
    red, red_hi = hexc("#c8303c"), hexc("#ff6a6a")
    blue, blue_hi = hexc("#2f6ad8"), hexc("#82d7f0")
    vio, vio_hi = GLOW_V, hexc("#f0dcff")
    steel, steel_lo = hexc("#b6bac6"), hexc("#6a6e7c")
    if kind == "gold":
        for ox, oy in ((1, 6), (5, 3), (7, 7)):
            d.ellipse([ox, oy, ox + 6, oy + 6], fill=GOLD_MID, outline=OUTL)
            d.point((ox + 2, oy + 2), fill=hexc("#fff3b0"))
    elif kind == "crystal":
        d.polygon([(7, 0), (11, 4), (10, 11), (7, 13), (4, 11), (3, 4)], fill=vio, outline=OUTL)
        d.line([(7, 1), (7, 12)], fill=hexc("#7a35c8"))
        d.line([(5, 4), (6, 8)], fill=vio_hi)
    elif kind == "xp":
        d.polygon([(7, 0), (9, 5), (13, 5), (10, 8), (11, 13), (7, 10), (3, 13), (4, 8), (1, 5), (5, 5)], fill=GOLD_MID, outline=OUTL)
        d.point((6, 5), fill=hexc("#fff3b0"))
    elif kind == "health":
        d.polygon([(7, 12), (1, 6), (1, 3), (3, 1), (5, 1), (7, 3), (9, 1), (11, 1), (13, 3), (13, 6)], fill=red, outline=OUTL)
        d.point((3, 3), fill=red_hi); d.point((4, 3), fill=red_hi)
    elif kind == "mana":
        d.polygon([(7, 0), (11, 7), (11, 10), (9, 13), (5, 13), (3, 10), (3, 7)], fill=blue, outline=OUTL)
        d.point((5, 8), fill=blue_hi); d.point((5, 9), fill=blue_hi)
    elif kind == "damage":
        d.line([(2, 12), (12, 2)], fill=steel, width=2)
        d.line([(3, 12), (12, 3)], fill=steel_lo)
        d.line([(2, 8), (6, 12)], fill=GOLD_MID, width=2)
        d.point((1, 13), fill=hexc("#7a4a2c"))
    elif kind == "armor":
        d.polygon([(2, 2), (12, 2), (12, 7), (7, 13), (2, 7)], fill=steel, outline=OUTL)
        d.line([(7, 3), (7, 11)], fill=steel_lo)
        d.line([(3, 3), (11, 3)], fill=hexc("#ffffff"))
    elif kind == "crit":
        d.polygon([(7, 0), (8, 5), (13, 4), (9, 7), (13, 10), (8, 9), (7, 13), (6, 9), (1, 10), (5, 7), (1, 4), (6, 5)], fill=hexc("#ff8a3a"), outline=OUTL)
        d.point((7, 7), fill=hexc("#fff3b0"))
    elif kind == "speed":
        d.polygon([(8, 0), (3, 7), (7, 7), (5, 13), (11, 5), (7, 5)], fill=hexc("#ffe066"), outline=OUTL)
    elif kind == "move":
        d.rectangle([3, 3, 6, 10], fill=hexc("#7a4a2c"), outline=OUTL)
        d.rectangle([3, 9, 10, 12], fill=hexc("#7a4a2c"), outline=OUTL)
        d.polygon([(7, 3), (13, 1), (11, 5), (13, 6), (8, 7)], fill=hexc("#e3d6b8"), outline=OUTL)
    elif kind == "lifesteal":
        d.polygon([(6, 1), (10, 7), (10, 10), (8, 12), (4, 12), (2, 10), (2, 7)], fill=hexc("#8a1020"), outline=OUTL)
        d.polygon([(9, 2), (13, 2), (11, 6)], fill=hexc("#e3d6b8"), outline=OUTL)
        d.point((4, 8), fill=red_hi)
    elif kind == "cooldown":
        d.polygon([(3, 1), (11, 1), (7, 7)], fill=hexc("#d8c8a0"), outline=OUTL)
        d.polygon([(7, 7), (11, 13), (3, 13)], fill=hexc("#d8c8a0"), outline=OUTL)
        d.polygon([(5, 2), (9, 2), (7, 5)], fill=GOLD_MID)
        d.polygon([(7, 10), (10, 12), (4, 12)], fill=GOLD_MID)
        d.line([(2, 0), (12, 0)], fill=hexc("#7a4a2c")); d.line([(2, 13), (12, 13)], fill=hexc("#7a4a2c"))
    elif kind == "goldfind":
        d.ellipse([1, 5, 9, 13], fill=GOLD_MID, outline=OUTL)
        d.point((4, 8), fill=hexc("#fff3b0"))
        d.rectangle([10, 1, 11, 6], fill=hexc("#7fe8c0")); d.rectangle([8, 3, 13, 4], fill=hexc("#7fe8c0"))
    elif kind == "magicfind":
        d.ellipse([1, 4, 12, 11], fill=hexc("#e3d6b8"), outline=OUTL)
        d.ellipse([4, 5, 9, 10], fill=vio)
        d.point((6, 7), fill=OUTL); d.point((5, 6), fill=vio_hi)
    elif kind == "regen":
        d.polygon([(7, 0), (11, 7), (11, 10), (9, 13), (5, 13), (3, 10), (3, 7)], fill=blue, outline=OUTL)
        d.rectangle([6, 6, 8, 11], fill=hexc("#ffffff")); d.rectangle([4, 8, 10, 9], fill=hexc("#ffffff"))
    elif kind == "lock":
        d.arc([3, 0, 10, 9], 180, 360, fill=steel, width=2)
        d.rectangle([2, 6, 11, 13], fill=GOLD_MID, outline=OUTL)
        d.rectangle([6, 8, 7, 11], fill=OUTL)
    elif kind == "skull":
        d.ellipse([2, 1, 12, 10], fill=hexc("#e3d6b8"), outline=OUTL)
        d.rectangle([4, 9, 10, 13], fill=hexc("#e3d6b8"), outline=OUTL)
        d.rectangle([4, 5, 5, 6], fill=OUTL); d.rectangle([8, 5, 9, 6], fill=OUTL)
        d.line([(6, 11), (6, 13)], fill=OUTL); d.line([(8, 11), (8, 13)], fill=OUTL)
    elif kind == "chest":
        d.rectangle([1, 5, 12, 12], fill=hexc("#7a4a2c"), outline=OUTL)
        d.rectangle([1, 2, 12, 6], fill=hexc("#9a6a42"), outline=OUTL)
        d.rectangle([6, 5, 7, 8], fill=GOLD)
    elif kind == "gear":
        for a in range(8):
            import math
            x = 7 + 5.5 * math.cos(a * math.pi / 4); y = 7 + 5.5 * math.sin(a * math.pi / 4)
            d.rectangle([x - 1, y - 1, x + 1, y + 1], fill=steel_lo)
        d.ellipse([2, 2, 12, 12], fill=steel, outline=OUTL)
        d.ellipse([5, 5, 9, 9], fill=OUTL)
    return im


ICON14 = ["gold", "crystal", "xp", "health", "mana", "damage", "armor", "crit", "speed", "move", "lifesteal",
          "cooldown", "goldfind", "magicfind", "regen", "lock", "skull", "chest", "gear"]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    parts = {
        "panel_9s8": panel(), "inset_9s4": inset(),
        "button_9s5": button("up"), "button_hover_9s5": button("hover"),
        "button_down_9s5": button("down"), "button_off_9s5": button("off"),
        "slot_9s4": slot(), "bar_back_9s3": bar_back(), "bar_frame_9s3": bar_frame(),
        "bar_fill": bar_fill(), "ribbon_9s10": ribbon(), "nameplate_9s6": nameplate(), "divider": divider(), "gem": gem(),
        "icon_bag": menu_icon("bag"), "icon_book": menu_icon("book"), "icon_map": menu_icon("map"),
        "icon_play": menu_icon("play"), "icon_town": menu_icon("town"), "icon_door": menu_icon("door"),
        "icon_scroll": menu_icon("scroll"), "tile_face_9s4": tile_face(), "tile_frame_9s4": tile_frame(),
    }
    for k in ICON14:
        parts["i_" + k] = icon14(k)
    for name, im in parts.items():
        im.save(os.path.join(OUT_DIR, name + ".png"))
    sheet = Image.new("RGBA", (sum(im.width + 3 for im in parts.values()) + 4, 40), hexc("#3a3a44"))
    x = 2
    for im in parts.values():
        sheet.alpha_composite(im, (x, 2))
        x += im.width + 3
    p = os.path.join(ROOT, "Art", "Previews", "ui_skin.png")
    sheet.resize((sheet.width * 4, sheet.height * 4), Image.NEAREST).save(p)
    print("ui skin:", len(parts), "pieces ->", p)


if __name__ == "__main__":
    main()
