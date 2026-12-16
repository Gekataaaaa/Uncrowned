"""
The game's window skin (ui_skin.py: the same frame, studs, insets, buttons, ribbon and divider, drawn by the same
code) in the colours of the Weeping Hollows (1-2), for the main menu: wet slate instead of the violet stone, teal
crystal instead of the gold trim, a deep teal ribbon instead of the crimson one. Faces are flat: no speckle.

  Assets/Resources/Art/UI/Hollows/
    panel_9s8, inset_9s4, button_9s7, button_hover_9s7, button_down_9s7, button_off_9s7, ribbon_9s10, divider,
    tile_frame_9s4 (the map card's picture), tile_face_9s7, tile_rim_9s7 (the pause menu's tiles)
    round_*, pill_*: round_hud.py's HUD pieces recoloured (the HUD uses this skin)
    slot_9s4, bar_back_9s3, gem, round_slot, tree_*: window pieces (the whole game uses this skin)
  Art/Previews/menu_skin.png

Run:  python Tools/ArtGen/menu_skin.py
"""
import os

from PIL import Image, ImageDraw
from pixel import hexc
import ui_skin as u

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
OUT = os.path.join(ROOT, "Assets", "Resources", "Art", "UI", "Hollows")

# hollows_scenes.py: SLATE #6e8890 #4a646e #2e424a, DARK #4a5e66 #33464e #203038, CRYS #a8f4f0 #4fc4c8 #22707c
PALETTE = dict(
    INK=hexc("#070d10"), OUTL=hexc("#1a262c"),
    STONE=hexc("#16242a"), STONE_HI=hexc("#203038"), STONE_LO=hexc("#0f191e"),
    GOLD=hexc("#a8f4f0"), GOLD_MID=hexc("#4fc4c8"), GOLD_LO=hexc("#22707c"),
    CRIM=hexc("#1d4c58"), CRIM_HI=hexc("#2e6e80"), CRIM_LO=hexc("#123540"),
)


# The game skin's violet darks and warm highlights that the scripts above write as literals -> Hollows tones.
SWAP = {"#0b0910": "#070d10", "#272833": "#1a262c", "#16121c": "#0f191e", "#0e0b12": "#0a1216",
        "#0e0a12": "#0a1216", "#17121f": "#0f191e", "#241c30": "#1a2a30", "#fff3b0": "#e6fffd",
        "#1b1524": "#16242a", "#2a2238": "#203038", "#130f1a": "#0f191e"}


def swap(im):
    table = {hexc(a)[:3]: hexc(b)[:3] for a, b in SWAP.items()}
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            c = px[x, y]
            if c[3] and c[:3] in table:
                px[x, y] = table[c[:3]] + (c[3],)
    return im


def flat_fill(im, x0, y0, x1, y1, base, hi, lo, seed=1):
    """The skin's stone without its speckle: one flat tone."""
    ImageDraw.Draw(im).rectangle([x0, y0, x1, y1], fill=base)


RIM = {"up": ("#a8f4f0", "#4fc4c8", "#22707c"), "hover": ("#e6fffd", "#a8f4f0", "#4fc4c8"),
       "down": ("#22707c", "#4fc4c8", "#a8f4f0"), "off": ("#5a6a70", "#3e4c52", "#2a3438")}
FACES = {"up": ("#2a4048", "#203238"), "hover": ("#36545e", "#2a424a"), "down": ("#172529", "#203238"), "off": ("#1e2629", "#171d20")}


def rounded(d, x0, y0, x1, y1, r, fill):
    d.rounded_rectangle([x0, y0, x1, y1], radius=r, fill=fill)


def rim(im, w, h, tones):
    """Ink edge and a rim lit from the top left, round at the ends."""
    d = ImageDraw.Draw(im)
    hi, mid, lo = (hexc(c) for c in tones)
    rounded(d, 0, 0, w - 1, h - 1, 7, u.INK)
    rounded(d, 1, 1, w - 2, h - 2, 6, lo)
    rounded(d, 1, 1, w - 3, h - 3, 6, hi)
    d.line([(w - 2, 6), (w - 2, h - 7)], fill=mid)
    for x, y in ((w - 3, 4), (w - 4, 3), (3, h - 4), (4, h - 3)):   # where light turns into shade
        d.point((x, y), fill=mid)


def button(state):
    """Every button that is not a circle: round ends, a crystal rim, a slate face lit at the top."""
    w, h = 24, 16
    im = u.img(w, h)
    rim(im, w, h, RIM[state])
    top, low = (hexc(c) for c in FACES[state])
    face = Image.new("L", (w, h), 0)
    ImageDraw.Draw(face).rounded_rectangle([2, 2, w - 3, h - 3], radius=5, fill=255)
    fill = Image.new("RGBA", (w, h), low)
    d = ImageDraw.Draw(fill)
    d.rectangle([0, 0, w, h // 2 - 1], fill=top)
    if state != "down":
        d.line([(0, 2), (w, 2)], fill=tuple(min(255, c + 30) for c in top[:3]) + (255,))
    im.paste(fill, (0, 0), face)
    return im


def tile_face():
    """The pause menu's tile in white and greys, for the code to tint: round corners, lit at the top."""
    w = h = 20
    im = u.img(w, h)
    d = ImageDraw.Draw(im)
    rounded(d, 0, 0, w - 1, h - 1, 7, hexc("#b4b4b4"))
    rounded(d, 1, 1, w - 2, h - 4, 6, hexc("#dcdcdc"))
    return im


def tile_rim():
    """Its rim, laid over the face: clear in the middle."""
    w = h = 20
    im = u.img(w, h)
    rim(im, w, h, RIM["up"])
    ImageDraw.Draw(im).rounded_rectangle([2, 2, w - 3, h - 3], radius=5, fill=(0, 0, 0, 0))
    return im


def main():
    for k, v in PALETTE.items():
        setattr(u, k, v)
    u.noise_fill = flat_fill
    os.makedirs(OUT, exist_ok=True)
    parts = {"panel_9s8": u.panel(), "inset_9s4": u.inset(), "ribbon_9s10": u.ribbon(), "divider": u.divider(),
             "button_9s7": button("up"), "button_hover_9s7": button("hover"),
             "button_down_9s7": button("down"), "button_off_9s7": button("off"),
             "tile_face_9s7": tile_face(), "tile_rim_9s7": tile_rim(),
             "tile_frame_9s4": u.tile_frame()}
    # The round HUD pieces (round_hud.py) in the same colours: the HUD wears this skin too.
    import round_hud as r
    for k, v in PALETTE.items():
        if hasattr(r, k):
            setattr(r, k, v)
    r.FACE = {"up": ("#2a4048", "#203238"), "hover": ("#36545e", "#2a424a"), "down": ("#172529", "#203238")}
    r.HOVER_RIM = "#e6fffd"
    r.WELL = "#0f191e"
    parts.update(r.pieces())
    # Item cells, small bars, the bullet gem, skill-tree nodes and effect cells: the windows wear this skin too.
    # Their own scripts keep a few dark violets of the game skin; SWAP turns those into slate.
    import status_icons, tree_nodes
    parts.update({"slot_9s4": u.slot(), "bar_back_9s3": u.bar_back(), "gem": u.gem(),
                  "round_slot": status_icons.round_slot(), "tree_minor": tree_nodes.minor(),
                  "tree_notable": tree_nodes.notable(), "tree_hex": tree_nodes.hex_frame(),
                  "tree_diamond": tree_nodes.diamond()})
    parts = {k: swap(im) for k, im in parts.items()}
    for name, im in parts.items():
        im.save(os.path.join(OUT, name + ".png"))
    sheet = Image.new("RGBA", (sum(im.width + 3 for im in parts.values()) + 4, 36), hexc("#24343a"))
    x = 2
    for im in parts.values():
        sheet.alpha_composite(im, (x, 2))
        x += im.width + 3
    p = os.path.join(ROOT, "Art", "Previews", "menu_skin.png")
    sheet.resize((sheet.width * 6, sheet.height * 6), Image.NEAREST).save(p)
    print("menu skin:", len(parts), "pieces ->", p)


if __name__ == "__main__":
    main()
