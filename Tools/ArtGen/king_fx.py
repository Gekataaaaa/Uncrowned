"""
King Aurelian's Edict of the Eye effects, 1.5 times wider (2026-12-10, Balance.BossAoe): the floor eye and the
pillar of light, so they cover the hit of KingBoss.Edict (1.35 units each side of the eye).

Draws with the old king_anims.py helpers but writes only these six sprites: king_anims.py itself must not be run
again (it would overwrite the redrawn king's frames). The wave and the guard light keep their old sprites.
Writes Assets/Resources/Art/Bosses/KingAurelian/fx/ and Art/Bosses/KingAurelian/fx/, plus a x4 preview
Art/Previews/king_fx.png (old beside new).
Run:  python Tools/ArtGen/king_fx.py
"""
import os
from PIL import Image
import king_anims as ka
from world import OUT_DIR

S = 1.5
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))


def sprites():
    # The eye: rx 8 / 16 -> 12 / 24 px, ry = rx // 4; the canvas grows to hold it, the eye's centre row stays
    # where KingBoss.Edict puts the ground line (lift 6.5 px from the bottom).
    eye_w, eye_h, eye_floor = 53, 13, 5
    fx = {
        "floor_eye_0": ka.flat("eye", eye_w, eye_h, eye_floor, lambda s: ka.floor_eye(s, eye_w // 2, round(8 * S), 0.2)),
        "floor_eye_1": ka.flat("eye", eye_w, eye_h, eye_floor, lambda s: ka.floor_eye(s, eye_w // 2, round(16 * S), 1)),
    }
    # The pillar: half-widths 3, 9, 5, 2 -> 4, 14, 8, 3 px (the full one 29 px, about the 2.7-unit hit span).
    pw = 31
    for k, (w, core, a) in enumerate(((4, True, 1.0), (14, True, 1.0), (8, False, 0.7), (3, False, 0.4))):
        fx[f"pillar_{k}"] = ka.flat("pillar", pw, 180, 177, lambda s, w=w, core=core, a=a: ka.pillar(s, pw // 2, w, 0, core, a))
    return fx


def preview(new, old_dir, path):
    """Old (top) and new (bottom) side by side on a dark floor, x4."""
    names = list(new)
    cells = []
    for n in names:
        o = Image.open(os.path.join(old_dir, f"{n}.png")).convert("RGBA") if os.path.exists(os.path.join(old_dir, f"{n}.png")) else None
        cells.append((o, new[n]))
    cw = max(max(o.width if o else 0, m.width) for o, m in cells) + 6
    rh = max(max(o.height if o else 0, m.height) for o, m in cells) + 6
    img = Image.new("RGBA", (cw * len(cells), rh * 2), (42, 38, 56, 255))
    for i, (o, m) in enumerate(cells):
        for row, pic in enumerate((o, m)):
            if pic is None:
                continue
            x = i * cw + (cw - pic.width) // 2
            y = row * rh + rh - 3 - pic.height
            img.alpha_composite(pic, (x, y))
    img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(path)


def main():
    game = os.path.join(OUT_DIR, "Bosses", "KingAurelian", "fx")
    art = os.path.join(ROOT, "Art", "Bosses", "KingAurelian", "fx")
    imgs = {n: ka.to_img(a) for n, a in sprites().items()}
    preview(imgs, game, os.path.join(ROOT, "Art", "Previews", "king_fx.png"))   # before the old ones are replaced
    for folder in (game, art):
        os.makedirs(folder, exist_ok=True)
        for n, im in imgs.items():
            im.save(os.path.join(folder, f"{n}.png"))
            print(folder, n, im.size)


if __name__ == "__main__":
    main()
