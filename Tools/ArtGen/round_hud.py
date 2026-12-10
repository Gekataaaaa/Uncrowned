"""
Round HUD pieces (Darkrise-like round portrait, skill buttons and menu buttons, pill-shaped bars), in the UI
skin's palette. Only these files are written; the rest of the skin (ui_skin.py) is left alone.

  Assets/Resources/Art/UI/
    round_frame       48 px gold ring with studs: the portrait's frame (centre clear)
    round_ring        48 px bevelled ring, light grey (the game tints it: gold for the ultimate, quality...)
    round_well        48 px dark recessed disc behind an icon or the portrait
    round_disc        48 px white disc: mask for a round picture, radial cooldown sweep
    round_button      48 px bronze button face (normal), round_button_hover, round_button_down
    pill_9s7          dark pill (rounded ends) for bar troughs, key labels, the skill bar backdrop
    pill_frame_9s7    gold outline of the same pill, clear inside (drawn over a bar)
    pill_mask_9s7     white pill: mask that rounds a bar's fill
  Art/Previews/round_hud.png

Run:  python Tools/ArtGen/round_hud.py
"""
import os
from PIL import Image, ImageDraw
from pixel import hexc
from ui_skin import OUT_DIR, ROOT, INK, OUTL, STONE, STONE_HI, STONE_LO, GOLD, GOLD_MID, GOLD_LO, img

S = 48
# Colours not in ui_skin's named set; menu_skin.py swaps them (and the named ones) for the Hollows HUD.
FACE = {"up": ("#3a2a44", "#2a1f33"), "hover": ("#4d3858", "#382a44"), "down": ("#22182b", "#2a1f33")}
HOVER_RIM = "#fff3b0"
WELL = "#16121c"


def disc(d, r0, fill, outline=None, c=S / 2 - 0.5):
    d.ellipse([c - r0, c - r0, c + r0, c + r0], fill=fill, outline=outline)


def round_frame():
    im = img(S, S)
    d = ImageDraw.Draw(im)
    disc(d, 23.5, INK)
    disc(d, 22.5, GOLD_LO)
    disc(d, 21.5, GOLD_MID)
    d.arc([2, 2, 45, 45], 190, 320, fill=GOLD)              # light on the upper left
    d.arc([2, 2, 45, 45], 20, 150, fill=GOLD_LO)
    disc(d, 19.5, INK)
    disc(d, 18.5, (0, 0, 0, 0))                              # clear centre
    for x, y in ((23.5, 1.5), (23.5, 45.5), (1.5, 23.5), (45.5, 23.5)):   # four studs
        d.polygon([(x, y - 2), (x + 2, y), (x, y + 2), (x - 2, y)], fill=GOLD, outline=OUTL)
    return im


def round_ring():
    im = img(S, S)
    d = ImageDraw.Draw(im)
    disc(d, 23.5, INK)
    disc(d, 22.5, hexc("#8a8a96"))
    disc(d, 21.5, hexc("#d8d8e2"))
    d.arc([2, 2, 45, 45], 190, 320, fill=hexc("#ffffff"))
    d.arc([2, 2, 45, 45], 20, 150, fill=hexc("#8a8a96"))
    disc(d, 19.5, OUTL)
    disc(d, 18.5, (0, 0, 0, 0))
    return im


def round_well():
    im = img(S, S)
    d = ImageDraw.Draw(im)
    disc(d, 20.5, STONE_LO)
    disc(d, 19.5, hexc(WELL))
    d.arc([4, 4, 43, 43], 200, 330, fill=INK)                # inner shadow at the top
    d.arc([4, 4, 43, 43], 30, 150, fill=STONE_HI)
    return im


def round_disc():
    im = img(S, S)
    disc(ImageDraw.Draw(im), 20.5, (255, 255, 255, 255))
    return im


def round_button(state):
    im = img(S, S)
    d = ImageDraw.Draw(im)
    rim = {"up": (GOLD, GOLD_MID, GOLD_LO), "hover": (hexc(HOVER_RIM), GOLD, GOLD_MID), "down": (GOLD_LO, GOLD_MID, GOLD)}[state]
    face = tuple(hexc(c) for c in FACE[state])
    disc(d, 23.5, INK)
    disc(d, 22.5, rim[2])
    disc(d, 21.5, rim[1])
    d.arc([2, 2, 45, 45], 190, 320, fill=rim[0])
    disc(d, 19.5, OUTL)
    disc(d, 18.5, face[1])
    d.pieslice([5, 5, 42, 42], 180, 360, fill=face[0])       # lighter upper half
    if state != "down":
        d.arc([6, 6, 41, 41], 200, 340, fill=tuple(min(255, v + 34) for v in face[0][:3]) + (255,))
    return im


def pill(fill=None, outline=None, inner=None, w=32, h=16):
    im = img(w, h)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=7, fill=fill, outline=outline)
    if inner:
        d.rounded_rectangle([1, 1, w - 2, h - 2], radius=6, outline=inner)
    return im


def pieces():
    return {
        "round_frame": round_frame(), "round_ring": round_ring(), "round_well": round_well(), "round_disc": round_disc(),
        "round_button": round_button("up"), "round_button_hover": round_button("hover"), "round_button_down": round_button("down"),
        "pill_9s7": pill(fill=STONE_LO, outline=INK, inner=STONE),
        "pill_frame_9s7": pill(outline=INK, inner=GOLD_MID),
        "pill_mask_9s7": pill(fill=(255, 255, 255, 255)),
    }


def main():
    parts = pieces()
    for n, im in parts.items():
        im.save(os.path.join(OUT_DIR, n + ".png"))
    sheet = Image.new("RGBA", (len(parts) * 52 + 4, 54), hexc("#3a3a44"))
    for i, im in enumerate(parts.values()):
        sheet.alpha_composite(im, (2 + i * 52, 3))
    p = os.path.join(ROOT, "Art", "Previews", "round_hud.png")
    sheet.resize((sheet.width * 3, sheet.height * 3), Image.NEAREST).save(p)
    print("round hud:", len(parts), "->", p)


if __name__ == "__main__":
    main()
