"""
Brightness of the terrain mass against the backdrop it stands in front of, per location folder.
Measures the backdrop as the game shows it (ArtKit.Backdrop: layers composited, each dimmed by BackdropTint and
1.3 darker) and the mass art (mass_body, mass_cap, road_top) with the depth shading of TerrainMass.

Run:  python Tools/ArtGen/mass_light.py   -> a table
"""
import glob
import os

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
BG = os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds")
LAYERS = [("0_sky", 0.15), ("1_far", 0.12), ("1_back", 0.12), ("2_mid", 0.11)]
W = np.array([0.2126, 0.7152, 0.0722])


def lum(a):
    return (a[..., :3] / 255.0) @ W


def tint(img):
    a = np.asarray(img).astype(float)
    m = a[..., 3] >= 128
    L = lum(a[m][::3]).mean() if m.any() else 0
    f = 1.0
    if L > 0 and None is None:
        pass
    return a, L


def backdrop(folder):
    """The backdrop as shown: (H, W, 3) floats 0..255, the first screen width of each layer."""
    out = None
    for name, target in LAYERS:
        p = os.path.join(folder, name + ".png")
        if not os.path.exists(p): continue
        a = np.asarray(Image.open(p).convert("RGBA")).astype(float)
        m = a[..., 3] >= 128
        L = lum(a[m]).mean() if m.any() else 0
        t = np.ones(3)
        if L > target:
            f = min(1, max(0.45, target / L))
            t = np.array([f, f, min(1, f * 1.08)])
        t = t / 1.3
        a = a[:180, :320] if a.shape[1] >= 320 else a
        if a.shape[1] < 320: a = np.tile(a, (1, 320 // a.shape[1] + 1, 1))[:, :320]
        rgb = a[..., :3] * t
        al = a[..., 3:4] / 255.0
        if out is None: out = np.zeros((a.shape[0], 320, 3))
        h = min(out.shape[0], a.shape[0])
        out[:h] = out[:h] * (1 - al[:h]) + rgb[:h] * al[:h]
    return out


def stats(folder):
    b = backdrop(folder)
    if b is None: return None
    band = b[60:150]   # what stands behind the play band, above the ground line
    body = np.asarray(Image.open(os.path.join(folder, "mass_body.png")).convert("RGBA")).astype(float)
    cap = np.asarray(Image.open(os.path.join(folder, "mass_cap.png")).convert("RGBA")).astype(float)
    road = np.asarray(Image.open(os.path.join(folder, "road_top.png")).convert("RGBA")).astype(float)
    cm = cap[..., 3] > 0
    return dict(back=lum(band).mean(), back_hi=np.percentile(lum(band), 95),
                road=lum(road).mean(), cap=lum(cap[cm]).mean(),
                face=lum(body[:30]).mean() * (1 - 0.2) * 0.85,   # body near the top, after TerrainMass's first shade
                back_rgb=band.reshape(-1, 3).mean(0))


def folders():
    for z in sorted(glob.glob(os.path.join(BG, "*"))):
        for d in [z] + sorted(p for p in glob.glob(os.path.join(z, "*")) if os.path.isdir(p)):
            if os.path.exists(os.path.join(d, "mass_body.png")): yield d


if __name__ == "__main__":
    print(f"{'folder':34} {'back':>5} {'b95':>5} {'face':>5} {'cap':>5} {'road':>5}  face/back road/back")
    for d in folders():
        s = stats(d)
        if not s: continue
        print(f"{os.path.relpath(d, BG):34} {s['back']:5.3f} {s['back_hi']:5.3f} {s['face']:5.3f} {s['cap']:5.3f} {s['road']:5.3f}  {s['face']/max(1e-3,s['back']):6.2f} {s['road']/max(1e-3,s['back']):6.2f}")
