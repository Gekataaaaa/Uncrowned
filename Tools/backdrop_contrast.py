# Run after redrawing backdrops or blocks; folders under 1.3 belong in ArtKit.CloseToBlocks.
# Backdrop vs block brightness per location, as the game draws them (ArtKit.Layer: BackdropTint, then /1.3).
import os, glob, numpy as np
from PIL import Image
BG = r"C:\Uncrowned\Assets\Resources\Art\Backgrounds"
W = np.array([0.2126, 0.7152, 0.0722])
def load(p): return np.array(Image.open(p).convert("RGBA")).astype(float) / 255
def lum_sprite(a):   # ArtKit.Luminance: every 3rd pixel, alpha >= 128
    f = a.reshape(-1, 4)[::3]; f = f[f[:, 3] >= 128 / 255]
    return float((f[:, :3] @ W).mean()) if len(f) else 0
def tint(a, target):
    l = lum_sprite(a)
    return 1.0 if l <= target else min(1, max(0.45, target / l))
rows = []
for d in sorted(glob.glob(BG + r"\*\*")) + sorted(glob.glob(BG + r"\*")):
    if not os.path.isdir(d) or not os.path.exists(os.path.join(d, "mass_body.png")): continue
    body = load(os.path.join(d, "mass_body.png")); bl = lum_sprite(body)
    layers = []
    for name, target in (("0_sky", .15), ("1_far", .12), ("1_back", .12), ("2_mid", .11)):
        p = os.path.join(d, name + ".png")
        if os.path.exists(p): layers.append((load(p), tint(load(p), target)))
    if not layers: continue
    # a boss arena (only 1_back) is laid by ArtKit.WorldLayer: tinted, but without the backdrop's /1.3
    div = 1.0 if not any(os.path.exists(os.path.join(d, n + ".png")) for n in ("0_sky", "1_far", "2_mid")) else 1.3
    h = 150; w = 320
    out = np.zeros((h, w, 3))
    for a, k in layers:
        a = a[-180:, :w] if a.shape[0] >= 180 else a[:, :w]   # the screen-high part from the bottom up
        a = a[:h]
        if a.shape[1] < w: a = np.tile(a, (1, -(-w // a.shape[1]), 1))[:, :w]
        al = a[..., 3:4]
        out = out * (1 - al) + a[..., :3] * k / div * al
    backl = float((out @ W).mean())
    rows.append((bl / max(backl, 1e-4), os.path.relpath(d, BG), round(backl, 3), round(bl, 3)))
for r in sorted(rows): print(f"{r[0]:5.2f}  {r[1]:40s} back={r[2]}  block={r[3]}")
