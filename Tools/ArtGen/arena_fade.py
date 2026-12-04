"""
The way into a boss arena: each arena's back layer (fixed in the world, one copy per screen from the arena's start)
began with a hard vertical edge over the zone's own backdrop. This writes 1_back_in.png next to every arena 1_back whose left edge is drawn:
the same picture fading in from nothing at its left edge to full at its right, laid just before the first copy
(PrototypeBootstrap.BuildBossArena), so the zone's backdrop dissolves into the arena's.

Writes Assets/Resources/Art/Backgrounds/<arena>/1_back_in.png
Run:  python Tools/ArtGen/arena_fade.py
"""
import glob
import os
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

for path in glob.glob(os.path.join(ROOT, "Assets", "Resources", "Art", "Backgrounds", "*", "1_back.png")):
    a = np.array(Image.open(path).convert("RGBA")).astype(float)
    out = os.path.join(os.path.dirname(path), "1_back_in.png")
    if (a[:, 0, 3] > 0).sum() < 20:                              # its left edge is open (a colonnade, a sky): no edge to hide,
        if os.path.exists(out):                                  # and a fade would only make its columns see-through
            os.remove(out)
            if os.path.exists(out + ".meta"):
                os.remove(out + ".meta")
        continue
    t = np.linspace(0, 1, a.shape[1])
    ramp = t * t * (3 - 2 * t)                                   # smoothstep: no visible start or end of the fade
    a[..., 3] *= ramp[None, :]
    Image.fromarray(a.astype(np.uint8)).save(out)
    print(os.path.basename(os.path.dirname(path)))
