"""Descarga un ícono de internet a assets/<nombre>.png (PNG con transparencia, recortado al contenido).

- PNG/JPG/WebP: se guarda como PNG.
- SVG: se renderiza con Chromium a <tamaño> px y se guarda como PNG; el .svg original queda en assets/svg/.

Uso (desde docs/arquitectura):
    python tools/descargar_icono.py <url> <nombre> [tamaño_px=512] [color_css]
    (color: para SVG monocromos que usan currentColor, ej. "#FF4B4B")
"""
import io, sys, urllib.request
from pathlib import Path
from PIL import Image
from playwright.sync_api import sync_playwright

ASSETS = Path(__file__).resolve().parent.parent / "assets"
url, name = sys.argv[1], sys.argv[2]
size = int(sys.argv[3]) if len(sys.argv) > 3 else 512
color = sys.argv[4] if len(sys.argv) > 4 else None

req = urllib.request.Request(url, headers={"User-Agent": "diagrama-arquitectura/1.0"})
data = urllib.request.urlopen(req, timeout=30).read()
is_svg = url.lower().split("?")[0].endswith(".svg") or data.lstrip()[:5] in (b"<svg ", b"<?xml")

if is_svg:
    (ASSETS / "svg").mkdir(exist_ok=True)
    (ASSETS / "svg" / f"{name}.svg").write_bytes(data)
    style = f"color:{color};fill:{color};" if color else ""
    html = (f"<!doctype html><html><body style='margin:0;background:transparent'>"
            f"<div style='width:{size}px;height:{size}px;{style}'>{data.decode('utf-8', 'replace')}</div>"
            f"<style>svg{{width:100%;height:100%;display:block}}</style></body></html>")
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": size, "height": size})
        pg.set_content(html); pg.wait_for_timeout(200)
        png = pg.screenshot(omit_background=True); b.close()
    im = Image.open(io.BytesIO(png)).convert("RGBA")
else:
    im = Image.open(io.BytesIO(data)).convert("RGBA")
bbox = im.getchannel("A").getbbox()
if bbox:
    im = im.crop(bbox)
im.save(ASSETS / f"{name}.png", optimize=True)
print(f"ok -> assets/{name}.png {im.size}" + (" (+ assets/svg/ original)" if is_svg else ""))
