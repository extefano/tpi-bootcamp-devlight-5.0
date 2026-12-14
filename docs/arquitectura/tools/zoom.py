"""Recorta la misma zona (coords del viewBox 768x576) de dos renders 2x y las muestra ampliadas:
original | nuevo | superposición (rojo = a, cian = b).

Uso: python tools/zoom.py <a.png> <b.png> x y w h <salida.png> [aumento=4]
"""
import sys
import numpy as np
from PIL import Image

a, b = Image.open(sys.argv[1]).convert("RGB"), Image.open(sys.argv[2]).convert("RGB")
x, y, w, h = (float(v) for v in sys.argv[3:7])
k = a.width / 768
box = tuple(int(round(v * k)) for v in (x, y, x + w, y + h))
z = int(sys.argv[8]) if len(sys.argv) > 8 else 4
size = ((box[2] - box[0]) * z // 2, (box[3] - box[1]) * z // 2)
ca, cb = a.crop(box).resize(size, Image.NEAREST), b.crop(box).resize(size, Image.NEAREST)
ga, gb = np.asarray(ca.convert("L")).astype(int), np.asarray(cb.convert("L")).astype(int)
ov = Image.fromarray(np.stack([ga, gb, gb], axis=2).astype("uint8"))
out = Image.new("RGB", (ca.width * 3 + 20, ca.height), "white")
out.paste(ca, (0, 0)); out.paste(cb, (ca.width + 10, 0)); out.paste(ov, (ca.width * 2 + 20, 0))
out.save(sys.argv[7])
