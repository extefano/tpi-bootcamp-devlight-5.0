"""Compara dos SVG píxel a píxel (render a 2x) y genera un mapa de diferencias.

Uso (desde docs/arquitectura):
    python tools/comparar.py <a.svg> <b.svg> [nombre=cmp]

Salidas en .tmp/: <nombre>_a.png, <nombre>_b.png, <nombre>_diff.png (diferencias en rojo), <nombre>_lado.png
Útil para revisar qué cambió entre una versión y otra del diagrama
(ej.: `git show HEAD~1:docs/arquitectura/diagrama.svg > .tmp/anterior.svg`).
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageChops
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import render  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
out = ROOT / ".tmp"
a, b = sys.argv[1], sys.argv[2]
pre = sys.argv[3] if len(sys.argv) > 3 else "cmp"
pa, pb = out / f"{pre}_a.png", out / f"{pre}_b.png"
render(a, str(pa)); render(b, str(pb))
A = Image.open(pa).convert("RGB"); B = Image.open(pb).convert("RGB")
d = np.asarray(ImageChops.difference(A, B)).astype(int)
mx = d.max(axis=2)
mask = mx > 24
print(f"píxeles con diferencia perceptible: {mask.mean() * 100:.3f}%   diferencia media: {d.mean():.3f}")
base = np.asarray(A.convert("L")).astype(float) * 0.35 + 165
rgb = np.stack([base, base, base], axis=2)
rgb[mask] = [230, 20, 20]
Image.fromarray(rgb.clip(0, 255).astype("uint8")).save(out / f"{pre}_diff.png")
lado = Image.new("RGB", (A.width * 2, A.height), "white"); lado.paste(A, (0, 0)); lado.paste(B, (A.width, 0))
lado.save(out / f"{pre}_lado.png")
print("ok ->", out / f"{pre}_diff.png")
