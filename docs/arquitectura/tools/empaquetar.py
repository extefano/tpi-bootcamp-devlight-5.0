"""Genera los entregables a partir de diagrama.svg (la fuente editable):

  export/diagrama.png                 PNG 4x (4096 x 3072)
  export/diagrama-autocontenido.svg   un solo archivo con PNG y fuentes embebidos (sirve en <img>, Docs, GitHub)
  arquitectura-olist-animada.html     se actualiza la capa base (#diagrama-base) con el diagrama actual

Las fuentes se recortan a los caracteres usados (fontTools + brotli -> WOFF2).
Uso (desde docs/arquitectura):  python tools/empaquetar.py [escala_png=4]
"""
import base64, io, re, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from render import render  # noqa: E402

svg = (ROOT / "diagrama.svg").read_text(encoding="utf-8")
chars = set(" ".join(re.findall(r"<tspan[^>]*>([^<]*)</tspan>", svg))) | set(" ")


def font_data(path: Path):
    try:
        from fontTools import subset
        from fontTools.ttLib import TTFont
        f = TTFont(str(path))
        opts = subset.Options(); opts.flavor = "woff2"; opts.layout_features = ["*"]
        s = subset.Subsetter(opts); s.populate(text="".join(chars)); s.subset(f)
        buf = io.BytesIO(); f.flavor = "woff2"; f.save(buf)
        return "font/woff2", "woff2", base64.b64encode(buf.getvalue()).decode()
    except Exception:
        return "font/ttf", "truetype", base64.b64encode(path.read_bytes()).decode()


def embed(text: str) -> str:
    def repl_font(m):
        mime, fmt, data = font_data(ROOT / m.group(1))
        return f"url(data:{mime};base64,{data}) format('{fmt}')"
    text = re.sub(r"url\('([^']+\.ttf)'\) format\('truetype'\)", repl_font, text)
    return re.sub(r'href="(assets/[^"]+\.png)"',
                  lambda m: 'href="data:image/png;base64,' + base64.b64encode((ROOT / m.group(1)).read_bytes()).decode() + '"', text)


(ROOT / "export").mkdir(exist_ok=True)
standalone = embed(svg)
(ROOT / "export" / "diagrama-autocontenido.svg").write_text(standalone, encoding="utf-8", newline="\n")
print("ok -> export/diagrama-autocontenido.svg")

# Capa base del HTML animado: mismo contenido, con los estilos acotados a #diagrama-base
html_path = ROOT / "arquitectura-olist-animada.html"
if html_path.exists():
    inner = re.search(r"<svg[^>]*>(.*)</svg>", standalone, re.S).group(1)
    inner = re.sub(r"<!--.*?-->", "", inner, flags=re.S)
    def scope(m):
        css = m.group(1)
        css = re.sub(r"(^|\n)(\s*)(text|\.[\w-]+(?:\.[\w-]+)*)(\s*\{)", lambda k: f"{k.group(1)}{k.group(2)}#diagrama-base {k.group(3)}{k.group(4)}", css)
        return f"<style>{css}</style>"
    inner = re.sub(r"<style>(.*?)</style>", scope, inner, flags=re.S)
    inner = " ".join(line.strip() for line in inner.splitlines() if line.strip())
    html = html_path.read_text(encoding="utf-8")
    new_layer = f'<g id="diagrama-base" font-family="Poppins, sans-serif">{inner}</g>'
    html, n = re.subn(r'<g id="diagrama-base"[^>]*>.*?</g><!-- /diagrama-base -->', lambda _: new_layer + "<!-- /diagrama-base -->", html, flags=re.S)
    if n == 1:
        html_path.write_text(html, encoding="utf-8", newline="\n")
        print("ok -> arquitectura-olist-animada.html (capa #diagrama-base actualizada)")
    else:
        print("aviso: no se encontró la capa #diagrama-base en el HTML; no se modificó")

scale = float(sys.argv[1]) if len(sys.argv) > 1 else 4
render(str(ROOT / "diagrama.svg"), str(ROOT / "export" / "diagrama.png"), scale)
print(f"ok -> export/diagrama.png ({int(1024 * scale)} x {int(768 * scale)})")

# Propuestas de rediseño (propuesta-*.svg): PNG para revisarlas en GitHub
for prop in sorted(ROOT.glob("propuesta-*.svg")):
    render(str(prop), str(ROOT / "export" / f"{prop.stem}.png"), 2)
    print(f"ok -> export/{prop.stem}.png")
