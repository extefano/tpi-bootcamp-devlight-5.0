"""Construye íconos "baldosa" con el mismo estilo que los íconos del diagrama.

- naranja -> servicios de AWS (glifo blanco oficial de AWS Architecture Icons, paquete npm `aws-icons`)
- oscuro  -> todo lo que está fuera de AWS (glifos de Simple Icons, CC0, o Lucide, ISC)

Uso (desde docs/arquitectura):
    python tools/construir_iconos.py                      # reconstruye la lista ICONOS de abajo
    python tools/construir_iconos.py <nombre> <fuente> <id> <naranja|oscuro>
      fuente: aws (ej. AmazonCloudWatch) | si (ej. github) | lucide (ej. users)

Salida: assets/<nombre>.png (320 px, fondo transparente) y assets/svg/<nombre>.svg (la baldosa vectorial).
"""
import re, sys, urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
SVG_OUT = OUT / "svg"; SVG_OUT.mkdir(parents=True, exist_ok=True)
CACHE = ROOT / ".tmp" / "iconos-fuente"; CACHE.mkdir(parents=True, exist_ok=True)

URLS = {
    "aws": "https://cdn.jsdelivr.net/npm/aws-icons@3.3.0/icons/architecture-service/{}.svg",
    "si": "https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/{}.svg",
    "lucide": "https://cdn.jsdelivr.net/npm/lucide-static@0.469.0/icons/{}.svg",
}
ICONOS = [  # (nombre de salida, fuente, id, estilo)
    ("aws-cloudwatch", "aws", "AmazonCloudWatch", "naranja"),
    ("usuarios", "lucide", "users", "oscuro"),
    ("developer", "lucide", "laptop", "oscuro"),
    ("caddy", "si", "caddy", "oscuro"),
    ("streamlit", "si", "streamlit", "oscuro"),
    ("github", "si", "github", "oscuro"),
    ("github-actions", "si", "githubactions", "oscuro"),
]
GRAD = {"naranja": ("#F7701A", "#E4540A"), "oscuro": ("#3A3A3A", "#1C1C1C")}


def fetch(kind, ident):
    p = CACHE / f"{kind}-{ident}.svg"
    if not p.exists():
        req = urllib.request.Request(URLS[kind].format(ident), headers={"User-Agent": "diagrama-arquitectura/1.0"})
        p.write_bytes(urllib.request.urlopen(req, timeout=30).read())
    return p.read_text(encoding="utf-8")


def glyph(kind, svg):
    inner = re.search(r"<svg[^>]*>(.*)</svg>", svg, re.S).group(1)
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
    if kind == "aws":  # quitar el cuadrado de color de fondo; el glifo ya es blanco
        inner = re.sub(r'<path fill="#[0-9a-fA-F]{6}" d="M0 0h64v64H0z"/>', "", inner)
        return f'<g transform="translate(5 5) scale(0.84375)">{inner}</g>'
    if kind == "si":
        return f'<g transform="translate(15 15) scale(1.4167)" fill="#FFFFFF">{inner}</g>'
    return (f'<g transform="translate(13 13) scale(1.5833)" fill="none" stroke="#FFFFFF" stroke-width="2" '
            f'stroke-linecap="round" stroke-linejoin="round">{inner}</g>')


def tile(kind, ident, estilo):
    a, b = GRAD[estilo]
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" width="320" height="320">'
            f'<defs><linearGradient id="g" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{a}"/>'
            f'<stop offset="1" stop-color="{b}"/></linearGradient></defs>'
            f'<rect width="64" height="64" rx="14.5" fill="url(#g)"/>{glyph(kind, fetch(kind, ident))}</svg>')


if __name__ == "__main__":
    items = [tuple(sys.argv[1:5])] if len(sys.argv) == 5 else ICONOS
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={"width": 320, "height": 320})
        for name, kind, ident, estilo in items:
            svg = tile(kind, ident, estilo)
            (SVG_OUT / f"{name}.svg").write_text(svg, encoding="utf-8")
            pg.set_content(f"<html><body style='margin:0;background:transparent'>{svg}</body></html>")
            pg.wait_for_timeout(100)
            pg.screenshot(path=str(OUT / f"{name}.png"), omit_background=True, clip={"x": 0, "y": 0, "width": 320, "height": 320})
            print("ok", name)
        b.close()
