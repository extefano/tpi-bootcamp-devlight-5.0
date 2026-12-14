"""Vista responsive del tablero de Metabase embebido en celulares (issue #39).

No modifica los gráficos de Metabase: en pantallas angostas el portal escala el iframe
(ancho virtual de escritorio reducido para encajar) y avisa que en horizontal se ve mejor.
"""

from __future__ import annotations

import json
from html import escape

# Ancho virtual con el que Metabase dibuja el tablero cuando la pantalla es angosta.
ANCHO_VIRTUAL_PX = 840
# Por debajo de este ancho de ventana se aplica el escalado.
ANCHO_MAXIMO_MOVIL_PX = 700
ALTO_TABLERO_PX = 1500


def aviso_girar_html(url_pantalla_completa: str) -> str:
    """Aviso visible solo en celular en vertical (el CSS está en nucleo/estilos.py)."""
    href = escape(url_pantalla_completa, quote=True)
    return (
        '<div class="olist-aviso-girar">'
        '<strong>Para ver mejor los gráficos, girá el celular.</strong> '
        f'<a href="{href}" target="_blank" rel="noopener">Abrir tablero a pantalla completa</a>'
        "</div>"
    )


def script_escalado(ancho_virtual: int = ANCHO_VIRTUAL_PX, ancho_max: int = ANCHO_MAXIMO_MOVIL_PX,
                    alto: int = ALTO_TABLERO_PX) -> str:
    """JS (para components.html) que escala el iframe del tablero en el documento padre."""
    cfg = json.dumps({"ancho": ancho_virtual, "max": ancho_max, "alto": alto})
    return f"""
    <script>
    (function() {{
        var cfg = {cfg};
        var P = window.parent;
        function aplicar() {{
            try {{
                var doc = P.document;
                var f = doc.querySelector('iframe[src*="/public/dashboard/"]');
                if (!f) return;
                var cont = f.parentElement;
                var disp = P.innerWidth;
                if (disp < cfg.max) {{
                    var disponible = cont.clientWidth || disp;
                    var s = Math.min(1, disponible / cfg.ancho);
                    f.style.width = cfg.ancho + 'px';
                    f.style.maxWidth = 'none';
                    f.style.height = cfg.alto + 'px';
                    f.style.transformOrigin = '0 0';
                    f.style.transform = 'scale(' + s + ')';
                    cont.style.height = Math.ceil(cfg.alto * s) + 'px';
                    cont.style.overflow = 'hidden';
                }} else {{
                    f.style.width = ''; f.style.maxWidth = ''; f.style.height = '';
                    f.style.transformOrigin = ''; f.style.transform = '';
                    cont.style.height = ''; cont.style.overflow = '';
                }}
            }} catch (e) {{}}
        }}
        aplicar();
        P.addEventListener('resize', aplicar);
        P.addEventListener('orientationchange', aplicar);
        try {{
            new MutationObserver(aplicar).observe(P.document.body, {{childList: true, subtree: true}});
        }} catch (e) {{}}
    }})();
    </script>
    """
