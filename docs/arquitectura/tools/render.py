"""Renderiza un SVG o HTML a PNG con Chromium headless (Playwright).

Uso (desde docs/arquitectura):
    python tools/render.py diagrama.svg .tmp/preview.png [escala=2]

El SVG se abre como documento (así carga fuentes e imágenes de assets/) a 1024x768 * escala.
"""
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def render(src: str, out: str, scale: float = 2.0, width: int = 1024, height: int = 768) -> None:
    src_path = Path(src).resolve()
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=scale)
        page.goto(src_path.as_uri())
        page.wait_for_load_state("networkidle")
        page.evaluate("document.fonts ? document.fonts.ready.then(() => true) : true")
        page.wait_for_timeout(400)
        if src_path.suffix.lower() == ".svg":
            page.screenshot(path=out, clip={"x": 0, "y": 0, "width": width, "height": height})
        else:
            page.screenshot(path=out, full_page=True)
        browser.close()


if __name__ == "__main__":
    render(sys.argv[1], sys.argv[2], float(sys.argv[3]) if len(sys.argv) > 3 else 2.0)
    print("ok ->", sys.argv[2])
