"""Genera los íconos de la PWA (isotipo de barras sobre fondo azul) en infra/docker/caddy/pwa/pwa-icons/."""
from pathlib import Path

from PIL import Image, ImageDraw

DESTINO = Path(__file__).resolve().parent.parent / "infra/docker/caddy/pwa/pwa-icons"
AZUL, BLANCO, ACENTO = "#ED5700", "#FFFFFF", "#2A1A12"  # paleta del sitio (ver docs/paleta-estetica-olist.md)


def icono(tam: int, margen: float, redondeo: float) -> Image.Image:
    img = Image.new("RGBA", (tam, tam), AZUL)
    d = ImageDraw.Draw(img)
    m = tam * margen
    area = tam - 2 * m
    ancho = area / 5
    for i, alto in enumerate((0.45, 0.7, 1.0)):
        x0 = m + i * ancho * 2
        d.rounded_rectangle(
            [x0, m + area * (1 - alto), x0 + ancho, m + area],
            radius=ancho * 0.2, fill=ACENTO if i == 2 else BLANCO,
        )
    if redondeo:
        mask = Image.new("L", (tam, tam), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, tam, tam], radius=tam * redondeo, fill=255)
        img.putalpha(mask)
    return img


if __name__ == "__main__":
    DESTINO.mkdir(parents=True, exist_ok=True)
    icono(192, 0.22, 0.2).save(DESTINO / "icon-192.png")
    icono(512, 0.22, 0.2).save(DESTINO / "icon-512.png")
    icono(512, 0.30, 0).save(DESTINO / "icon-maskable-512.png")  # zona segura maskable
    icono(180, 0.22, 0).save(DESTINO / "apple-touch-icon.png")  # iOS aplica sus propias esquinas
