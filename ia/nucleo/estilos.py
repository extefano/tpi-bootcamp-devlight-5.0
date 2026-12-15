"""Identidad visual centralizada del Portal Olist Analytics.

Paleta, tipografía (Poppins) y motivos gráficos extraídos de la presentación
final del Grupo 10 (Presentacion_Olist_Grupo10_Devlights_AWS.pptx).
"""

from __future__ import annotations

import base64
from functools import lru_cache
from html import escape
from pathlib import Path
from urllib.parse import quote

import streamlit as st

ASSETS_DIR = Path(__file__).resolve().parent.parent / "assets"

PALETA: dict[str, str] = {
    # Superficies y bordes
    "canvas": "#FBF6F1",
    "superficie": "#FFFFFF",
    "superficie_suave": "#F4E7DA",
    "borde": "#E6CAB1",
    "arena": "#C9996D",
    "ocre": "#E1A16A",
    "coral": "#FFAD87",
    # Tipografía
    "texto_principal": "#2A1A12",
    "texto_cuerpo": "#5D4B41",
    "texto_suave": "#7A685D",
    "texto_contraste": "#231F20",
    # Acentos semánticos (Slide 8 del PPT)
    "primario": "#ED5700",
    "primario_oscuro": "#B84200",
    "primario_tint": "#FFE5DE",
    "ia": "#8E448F",
    "ia_oscuro": "#6E3270",
    "ia_tint": "#F4E8F5",
    "ia_borde": "#D7B5D8",
    "exito": "#156441",
    "exito_tint": "#E6F4EC",
    "error": "#9E2A2B",
    "error_tint": "#FDE8E8",
}

# Orden cromático para gráficos del Asistente IA (st.line_chart / st.bar_chart)
COLORES_GRAFICO: tuple[str, ...] = (
    PALETA["primario"],  # #ED5700 — serie principal / volumen
    PALETA["exito"],     # #156441 — serie secundaria / positivo
    PALETA["ia"],        # #8E448F — tercera serie / insights
    PALETA["arena"],     # #C9996D — cuarta serie / base neutra
    PALETA["error"],     # #9E2A2B — alerta / negativo
    PALETA["texto_principal"],  # #2A1A12 — referencia / tendencia
)

ETAPAS_PENSANDO_IA: tuple[str, ...] = (
    "Analizando tu pregunta de negocio…",
    "Escribiendo SQL de solo lectura sobre gold…",
    "Validando reglas de negocio y seguridad…",
    "Consultando datos y redactando hallazgos…",
)

_SVG_ARCOS_LOGIN = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" preserveAspectRatio="xMaxYMid slice">'
    "<style>"
    "@keyframes olistOrbit{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}"
    "@keyframes olistOrbitRev{from{transform:rotate(360deg)}to{transform:rotate(0deg)}}"
    "@keyframes olistBreathe{0%,100%{transform:scale(1);opacity:1}50%{transform:scale(1.024);opacity:.93}}"
    ".orb-outer{transform-origin:1920px 610px;animation:olistOrbit 120s linear infinite}"
    ".orb-inner{transform-origin:1950px 635px;animation:olistOrbitRev 150s linear infinite}"
    ".arc-1{transform-origin:1920px 610px;animation:olistBreathe 14s ease-in-out infinite}"
    ".arc-2{transform-origin:1950px 635px;animation:olistBreathe 18s ease-in-out infinite -4s}"
    ".arc-3{transform-origin:1975px 665px;animation:olistBreathe 22s ease-in-out infinite -9s}"
    ".arc-4{transform-origin:2010px 705px;animation:olistBreathe 16s ease-in-out infinite -6s}"
    "@media(prefers-reduced-motion:reduce){circle{animation:none!important}}"
    "</style>"
    '<circle class="arc-1" cx="1920" cy="610" r="1080" fill="#FFE5DE" fill-opacity="0.72"/>'
    '<circle class="orb-outer" cx="1920" cy="610" r="1048" fill="none" stroke="#156441" stroke-width="3" '
    'stroke-dasharray="2 22" stroke-linecap="round" stroke-opacity="0.48"/>'
    '<circle class="arc-2" cx="1950" cy="635" r="875" fill="#FFAD87" fill-opacity="0.58"/>'
    '<circle class="orb-inner" cx="1950" cy="635" r="780" fill="none" stroke="#ED5700" stroke-width="2" '
    'stroke-dasharray="3 28" stroke-linecap="round" stroke-opacity="0.22"/>'
    '<circle class="arc-3" cx="1975" cy="665" r="675" fill="#E1A16A" fill-opacity="0.52"/>'
    '<circle class="arc-4" cx="2010" cy="705" r="500" fill="#C9996D" fill-opacity="0.46"/>'
    "</svg>"
)

_SVG_ARCOS_APP = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" preserveAspectRatio="xMaxYMin meet">'
    "<style>"
    "@keyframes olistAppOrbit{from{transform:rotate(0deg)}to{transform:rotate(360deg)}}"
    "@keyframes olistAppBreathe{0%,100%{transform:scale(1)}50%{transform:scale(1.032)}}"
    ".a-orb{transform-origin:600px 0px;animation:olistAppOrbit 140s linear infinite}"
    ".a-1{transform-origin:600px 0px;animation:olistAppBreathe 18s ease-in-out infinite}"
    ".a-2{transform-origin:600px 0px;animation:olistAppBreathe 22s ease-in-out infinite -6s}"
    "@media(prefers-reduced-motion:reduce){circle{animation:none!important}}"
    "</style>"
    '<circle class="a-1" cx="600" cy="0" r="420" fill="#FFE5DE" fill-opacity="0.68"/>'
    '<circle class="a-orb" cx="600" cy="0" r="365" fill="none" stroke="#156441" stroke-width="2" '
    'stroke-dasharray="2 18" stroke-linecap="round" stroke-opacity="0.24"/>'
    '<circle class="a-2" cx="600" cy="0" r="305" fill="#FFAD87" fill-opacity="0.55"/>'
    '<circle cx="600" cy="0" r="195" fill="#E1A16A" fill-opacity="0.50"/>'
    '<circle cx="600" cy="0" r="95" fill="#C9996D" fill-opacity="0.40"/>'
    "</svg>"
)


def _svg_data_uri(svg: str) -> str:
    return f"data:image/svg+xml,{quote(svg)}"


@lru_cache(maxsize=8)
def cargar_logo_data_uri(nombre_archivo: str) -> str | None:
    """Devuelve un data URI base64 para un PNG en ia/assets/, o None si no existe o es inválido."""
    if not nombre_archivo or "/" in nombre_archivo or "\\" in nombre_archivo:
        return None
    base = ASSETS_DIR.resolve()
    ruta = (base / nombre_archivo).resolve()
    if ruta.parent != base or ruta.suffix.lower() != ".png" or not ruta.is_file():
        return None
    codificado = base64.b64encode(ruta.read_bytes()).decode("ascii")
    return f"data:image/png;base64,{codificado}"


def colores_para_series(cantidad: int) -> list[str]:
    """Devuelve una lista de colores de la paleta del PPT con longitud exacta para N series."""
    total = max(1, int(cantidad))
    return [COLORES_GRAFICO[i % len(COLORES_GRAFICO)] for i in range(total)]


def html_pensando_ia(etapas: tuple[str, ...] | list[str] | None = None) -> str:
    """Genera el indicador animado AI Thinking Shimmer (estilo Vercel AI / Linear) en HTML/CSS puro."""
    pasos = [str(p).strip() for p in (etapas or ETAPAS_PENSANDO_IA) if str(p).strip()]
    if not pasos:
        pasos = list(ETAPAS_PENSANDO_IA)

    if len(pasos) == 1:
        etapas_html = f'<span class="olist-ai-stage olist-ai-stage--single">{escape(pasos[0])}</span>'
    else:
        etapas_html = "".join(
            f'<span class="olist-ai-stage olist-ai-stage--{idx + 1}">{escape(texto)}</span>'
            for idx, texto in enumerate(pasos[:4])
        )

    return (
        '<div class="olist-ai-thinking" role="status" aria-live="polite">'
        '<div class="olist-ai-thinking-head">'
        '<span class="olist-ai-orb" aria-hidden="true"></span>'
        f'<div class="olist-ai-stages">{etapas_html}</div>'
        "</div>"
        '<div class="olist-ai-skeleton" aria-hidden="true">'
        '<span class="olist-ai-skel-line olist-ai-skel-line--lg"></span>'
        '<span class="olist-ai-skel-line olist-ai-skel-line--md"></span>'
        '<span class="olist-ai-skel-line olist-ai-skel-line--sm"></span>'
        "</div>"
        "</div>"
    )


def construir_css(modo: str = "app") -> str:
    """Construye la hoja de estilos completa del portal (modo='app' o modo='login')."""
    p = PALETA
    if modo == "login":
        bg_arcos = (
            f'background-image: url("{_svg_data_uri(_SVG_ARCOS_LOGIN)}");'
            "background-repeat: no-repeat;"
            "background-position: right center;"
            "background-size: cover;"
            "background-attachment: fixed;"
        )
        header_css = """
        header[data-testid="stHeader"] {
            background: transparent !important;
            backdrop-filter: none !important;
            -webkit-backdrop-filter: none !important;
            border-bottom: none !important;
        }
        """
    else:
        bg_arcos = (
            f'background-image: url("{_svg_data_uri(_SVG_ARCOS_APP)}");'
            "background-repeat: no-repeat;"
            "background-position: top right;"
            "background-size: 320px 320px;"
            "background-attachment: fixed;"
        )
        header_css = """
        header[data-testid="stHeader"] {
            background: rgba(251, 246, 241, 0.90) !important;
            backdrop-filter: blur(12px) saturate(130%);
            -webkit-backdrop-filter: blur(12px) saturate(130%);
            border-bottom: 1px solid var(--olist-border);
            transition: background-color var(--olist-dur-base) var(--olist-ease-expo),
                        box-shadow var(--olist-dur-base) var(--olist-ease-expo);
        }
        """

    return f"""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&display=swap');

    :root {{
        --olist-canvas: {p["canvas"]};
        --olist-surface: {p["superficie"]};
        --olist-surface-soft: {p["superficie_suave"]};
        --olist-border: {p["borde"]};
        --olist-sand: {p["arena"]};
        --olist-text: {p["texto_principal"]};
        --olist-body: {p["texto_cuerpo"]};
        --olist-muted: {p["texto_suave"]};
        --olist-primary: {p["primario"]};
        --olist-primary-dark: {p["primario_oscuro"]};
        --olist-primary-tint: {p["primario_tint"]};
        --olist-ia: {p["ia"]};
        --olist-ia-tint: {p["ia_tint"]};
        --olist-ia-border: {p["ia_borde"]};
        --olist-success: {p["exito"]};
        --olist-success-tint: {p["exito_tint"]};
        --olist-error: {p["error"]};
        --olist-error-tint: {p["error_tint"]};
        /* Sistema de movimiento Enterprise Craft (curvas expo-out y micro-spring) */
        --olist-ease-expo: cubic-bezier(0.22, 1, 0.36, 1);
        --olist-ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
        --olist-ease-smooth: cubic-bezier(0.4, 0, 0.2, 1);
        --olist-dur-fast: 160ms;
        --olist-dur-base: 260ms;
        --olist-dur-enter: 420ms;
    }}

    /* Keyframes GPU-composited (transform, opacity, filter, background-position) */
    @keyframes olistBlurFadeUp {{
        0% {{
            opacity: 0;
            transform: translateY(10px) scale(0.985);
            filter: blur(4px);
        }}
        100% {{
            opacity: 1;
            transform: translateY(0) scale(1);
            filter: blur(0);
        }}
    }}

    @keyframes olistCardEnter {{
        0% {{
            opacity: 0;
            transform: translateY(14px) scale(0.972);
            filter: blur(5px);
        }}
        100% {{
            opacity: 1;
            transform: translateY(0) scale(1);
            filter: blur(0);
        }}
    }}

    @keyframes olistDividerDraw {{
        0% {{
            transform: scaleX(0);
            opacity: 0.35;
        }}
        100% {{
            transform: scaleX(1);
            opacity: 1;
        }}
    }}

    @keyframes olistSheenSweep {{
        0% {{
            transform: translateX(-140%) skewX(-22deg);
        }}
        100% {{
            transform: translateX(260%) skewX(-22deg);
        }}
    }}

    @keyframes olistShimmer {{
        0% {{
            background-position: 200% 0;
        }}
        100% {{
            background-position: -200% 0;
        }}
    }}

    @keyframes olistTextShimmer {{
        0% {{
            background-position: 180% 50%;
        }}
        100% {{
            background-position: -80% 50%;
        }}
    }}

    @keyframes olistBorderBeam {{
        0% {{
            background-position: 0% 50%;
        }}
        100% {{
            background-position: 200% 50%;
        }}
    }}

    @keyframes olistOrbSpin {{
        0% {{
            transform: rotate(0deg);
        }}
        100% {{
            transform: rotate(360deg);
        }}
    }}

    @keyframes olistOrbPulse {{
        0%, 100% {{
            box-shadow: 0 0 0 0 rgba(142, 68, 143, 0.32), 0 0 12px rgba(237, 87, 0, 0.22);
        }}
        50% {{
            box-shadow: 0 0 0 6px rgba(142, 68, 143, 0), 0 0 18px rgba(142, 68, 143, 0.36);
        }}
    }}

    @keyframes olistStageSlot {{
        0%, 2% {{
            opacity: 0;
            transform: translateY(7px);
            filter: blur(3px);
        }}
        6%, 22% {{
            opacity: 1;
            transform: translateY(0);
            filter: blur(0);
        }}
        26%, 100% {{
            opacity: 0;
            transform: translateY(-7px);
            filter: blur(3px);
        }}
    }}

    @keyframes olistPillPop {{
        0% {{
            opacity: 0;
            transform: translateY(4px) scale(0.94);
        }}
        100% {{
            opacity: 1;
            transform: translateY(0) scale(1);
        }}
    }}

    @keyframes olistShake {{
        0%, 100% {{
            transform: translateX(0);
        }}
        20% {{
            transform: translateX(-6px);
        }}
        40% {{
            transform: translateX(5px);
        }}
        60% {{
            transform: translateX(-3px);
        }}
        80% {{
            transform: translateX(2px);
        }}
    }}

    /* Tipografía global Poppins (preservando íconos Material Symbols de Streamlit) */
    html, body, .stApp, .stMarkdown, .stText, .stCaption,
    button, input, textarea, select, label {{
        font-family: 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }}

    /* Fondo crema cálido + motivo de arcos concéntricos vivos */
    .stApp {{
        background-color: var(--olist-canvas);
        color: var(--olist-text);
        {bg_arcos}
    }}

    .stApp h1, .stApp h2, .stApp h3, .stApp h4 {{
        color: var(--olist-text);
        font-weight: 700;
        letter-spacing: -0.015em;
    }}

    .stApp p, .stApp li {{
        color: var(--olist-body);
    }}

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] p {{
        color: var(--olist-muted) !important;
    }}

    /* Header superior y navegación por pestañas (position="top") */
    {header_css}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"] {{
        position: relative;
        color: var(--olist-body);
        font-weight: 500;
        border-radius: 999px;
        transition: background-color var(--olist-dur-fast) var(--olist-ease-expo),
                    color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"]:hover {{
        background-color: var(--olist-primary-tint);
        color: var(--olist-primary-dark);
        transform: translateY(-1px);
    }}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"]:active {{
        transform: scale(0.97);
    }}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"][aria-current="page"] {{
        color: var(--olist-primary-dark);
        font-weight: 600;
        background-color: var(--olist-primary-tint);
        box-shadow: inset 0 0 0 1px rgba(237, 87, 0, 0.22), 0 2px 8px rgba(237, 87, 0, 0.12);
    }}

    /* Barra lateral de sesión */
    section[data-testid="stSidebar"] {{
        background-color: var(--olist-surface-soft) !important;
        border-right: 1px solid var(--olist-border);
    }}

    section[data-testid="stSidebar"] * {{
        color: var(--olist-text);
    }}

    /* Botones primarios (Naranja #ED5700 + destello Stripe sheen + feedback táctil) */
    button[data-testid="stBaseButton-primary"],
    button[data-testid="stBaseButton-primaryFormSubmit"] {{
        position: relative;
        overflow: hidden;
        background: linear-gradient(135deg, var(--olist-primary) 0%, #F46B1A 100%) !important;
        border: 1px solid var(--olist-primary) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        box-shadow: 0 3px 10px rgba(237, 87, 0, 0.22), inset 0 1px 0 rgba(255, 255, 255, 0.24);
        transition: background var(--olist-dur-fast) var(--olist-ease-expo),
                    border-color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    button[data-testid="stBaseButton-primary"]::after,
    button[data-testid="stBaseButton-primaryFormSubmit"]::after {{
        content: "";
        position: absolute;
        inset: 0;
        width: 45%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.34), transparent);
        transform: translateX(-160%) skewX(-22deg);
        pointer-events: none;
    }}

    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
        background: linear-gradient(135deg, var(--olist-primary-dark) 0%, var(--olist-primary) 100%) !important;
        border-color: var(--olist-primary-dark) !important;
        transform: translateY(-1.5px);
        box-shadow: 0 8px 20px rgba(184, 66, 0, 0.30), inset 0 1px 0 rgba(255, 255, 255, 0.28);
    }}

    button[data-testid="stBaseButton-primary"]:hover::after,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover::after {{
        animation: olistSheenSweep 680ms var(--olist-ease-expo);
    }}

    button[data-testid="stBaseButton-primary"]:active,
    button[data-testid="stBaseButton-primaryFormSubmit"]:active {{
        transform: translateY(0) scale(0.972);
        box-shadow: 0 2px 6px rgba(184, 66, 0, 0.22);
    }}

    button[data-testid="stBaseButton-primary"] p,
    button[data-testid="stBaseButton-primaryFormSubmit"] p,
    button[data-testid="stBaseButton-primary"] span,
    button[data-testid="stBaseButton-primaryFormSubmit"] span {{
        color: #FFFFFF !important;
    }}

    /* Botones secundarios y link buttons */
    button[data-testid="stBaseButton-secondary"],
    a[data-testid="stBaseLinkButton-secondary"] {{
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border) !important;
        color: var(--olist-text) !important;
        font-weight: 500 !important;
        border-radius: 10px !important;
        box-shadow: 0 1px 3px rgba(42, 26, 18, 0.04);
        transition: border-color var(--olist-dur-fast) var(--olist-ease-expo),
                    background-color var(--olist-dur-fast) var(--olist-ease-expo),
                    color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    button[data-testid="stBaseButton-secondary"]:hover,
    a[data-testid="stBaseLinkButton-secondary"]:hover {{
        background-color: var(--olist-primary-tint) !important;
        border-color: var(--olist-primary) !important;
        color: var(--olist-primary-dark) !important;
        transform: translateY(-1.5px);
        box-shadow: 0 5px 14px rgba(237, 87, 0, 0.13);
    }}

    button[data-testid="stBaseButton-secondary"]:active,
    a[data-testid="stBaseLinkButton-secondary"]:active {{
        transform: translateY(0) scale(0.972);
        box-shadow: 0 1px 4px rgba(42, 26, 18, 0.06);
    }}

    /* Segmented control (selector de tableros en Dashboards) */
    [data-testid="stButtonGroup"] button {{
        border-radius: 999px !important;
        font-weight: 500 !important;
        border-color: var(--olist-border) !important;
        background-color: var(--olist-surface) !important;
        color: var(--olist-body) !important;
        transition: background-color var(--olist-dur-base) var(--olist-ease-expo),
                    border-color var(--olist-dur-base) var(--olist-ease-expo),
                    color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stButtonGroup"] button:hover {{
        border-color: var(--olist-primary) !important;
        color: var(--olist-primary-dark) !important;
        transform: translateY(-1px);
        box-shadow: 0 3px 10px rgba(237, 87, 0, 0.12);
    }}

    [data-testid="stButtonGroup"] button:active {{
        transform: scale(0.968);
    }}

    [data-testid="stButtonGroup"] button[aria-pressed="true"],
    [data-testid="stButtonGroup"] button[kind="pillsActive"],
    [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
        background-color: var(--olist-primary) !important;
        border-color: var(--olist-primary) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        box-shadow: 0 4px 14px rgba(237, 87, 0, 0.28);
    }}

    [data-testid="stButtonGroup"] button[aria-pressed="true"] p,
    [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] p {{
        color: #FFFFFF !important;
    }}

    /* Inputs y formularios */
    [data-testid="stTextInput"] > div,
    [data-testid="stTextInput"] > div > div {{
        background-color: var(--olist-surface) !important;
        border-color: var(--olist-border) !important;
        border-radius: 10px !important;
        transition: border-color var(--olist-dur-fast) var(--olist-ease-expo),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stTextInput"] input {{
        background-color: var(--olist-surface) !important;
        color: var(--olist-text) !important;
    }}

    [data-testid="stTextInput"] button {{
        background-color: transparent !important;
        border: none !important;
        color: var(--olist-muted) !important;
        transition: color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring);
    }}

    [data-testid="stTextInput"] button:hover {{
        color: var(--olist-primary) !important;
        transform: scale(1.06);
    }}

    [data-testid="stTextInput"] > div > div:focus-within {{
        border-color: var(--olist-primary) !important;
        box-shadow: 0 0 0 3.5px rgba(237, 87, 0, 0.16) !important;
    }}

    [data-testid="stForm"] {{
        background-color: rgba(255, 255, 255, 0.96) !important;
        backdrop-filter: blur(10px);
        -webkit-backdrop-filter: blur(10px);
        border: 1px solid var(--olist-border) !important;
        border-top: 4px solid var(--olist-primary) !important;
        border-radius: 16px !important;
        padding: 1.45rem 1.6rem 1.35rem 1.6rem !important;
        box-shadow: 0 18px 42px rgba(42, 26, 18, 0.09), 0 2px 8px rgba(42, 26, 18, 0.04);
        animation: olistCardEnter 460ms var(--olist-ease-expo) 150ms both;
        transition: box-shadow var(--olist-dur-base) var(--olist-ease-expo),
                    border-color var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stForm"]:focus-within {{
        box-shadow: 0 22px 48px rgba(42, 26, 18, 0.12), 0 0 0 1px rgba(237, 87, 0, 0.16);
    }}

    /* Micro-sacudida (denied action shake) cuando fallan las credenciales en el login */
    [data-testid="stForm"] [data-testid="stAlert"] {{
        animation: olistShake 380ms var(--olist-ease-expo) both;
    }}

    /* Marco tipo slide + skeleton shimmer cálido para el iframe embebido de Metabase */
    div[data-testid="stIFrame"]:has(iframe[src*="/public/dashboard/"]) {{
        border-radius: 16px;
        overflow: hidden;
        background: linear-gradient(
            110deg,
            var(--olist-surface-soft) 10%,
            var(--olist-canvas) 24%,
            var(--olist-surface) 32%,
            var(--olist-surface-soft) 46%
        );
        background-size: 220% 100%;
        animation: olistCardEnter 420ms var(--olist-ease-expo) 80ms both,
                   olistShimmer 1.9s var(--olist-ease-smooth) infinite;
        box-shadow: 0 10px 30px rgba(42, 26, 18, 0.07);
        transition: box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    div[data-testid="stIFrame"]:has(iframe[src*="/public/dashboard/"]):hover {{
        box-shadow: 0 14px 36px rgba(42, 26, 18, 0.10);
    }}

    iframe[src*="/public/dashboard/"] {{
        background-color: transparent;
        border: 1px solid var(--olist-border) !important;
        border-radius: 16px;
        display: block;
    }}

    /* Aviso de girar el celular (issue #39): solo en celular en vertical */
    .olist-aviso-girar {{
        display: none;
        background-color: var(--olist-primary-tint);
        border: 1px solid var(--olist-border);
        border-left: 4px solid var(--olist-primary);
        border-radius: 10px;
        padding: 0.6rem 0.8rem;
        margin-bottom: 0.6rem;
        font-size: 0.85rem;
        color: var(--olist-text, #2A1A12);
        animation: olistBlurFadeUp 320ms var(--olist-ease-expo) both;
    }}

    .olist-aviso-girar a {{
        display: inline-block;
        margin-top: 0.3rem;
        color: var(--olist-primary-dark);
        font-weight: 600;
    }}

    @media (max-width: 700px) and (orientation: portrait) {{
        .olist-aviso-girar {{ display: block; }}
    }}

    /* Encabezados editoriales de sección (kicker + título con entrada blur-fade) */
    .olist-kicker {{
        display: inline-flex;
        align-items: center;
        gap: 0.4rem;
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        padding: 0.25rem 0.7rem;
        border-radius: 999px;
        margin-bottom: 0.4rem;
        animation: olistBlurFadeUp 340ms var(--olist-ease-expo) both;
    }}

    .olist-kicker--bi {{
        background-color: var(--olist-primary-tint);
        color: var(--olist-primary-dark);
        border: 1px solid rgba(237, 87, 0, 0.25);
    }}

    .olist-kicker--ia {{
        background-color: var(--olist-ia-tint);
        color: var(--olist-ia);
        border: 1px solid var(--olist-ia-border);
    }}

    .olist-kicker--prod {{
        background-color: var(--olist-success-tint);
        color: var(--olist-success);
        border: 1px solid rgba(21, 100, 65, 0.25);
    }}

    .olist-section-title {{
        margin: 0 0 0.2rem 0;
        font-size: 1.6rem;
        font-weight: 700;
        color: var(--olist-text);
        line-height: 1.2;
        animation: olistBlurFadeUp 380ms var(--olist-ease-expo) 55ms both;
    }}

    .olist-section-sub {{
        margin: 0 0 0.75rem 0;
        font-size: 0.92rem;
        color: var(--olist-body);
        animation: olistBlurFadeUp 400ms var(--olist-ease-expo) 105ms both;
    }}

    .olist-divider {{
        position: relative;
        overflow: hidden;
        height: 3px;
        width: 100%;
        background: linear-gradient(90deg, var(--olist-primary) 0%, var(--olist-sand) 45%, var(--olist-border) 100%);
        border-radius: 999px;
        margin: 0.45rem 0 1rem 0;
        transform-origin: left center;
        animation: olistDividerDraw 520ms var(--olist-ease-expo) 90ms both;
    }}

    .olist-divider::after {{
        content: "";
        position: absolute;
        inset: 0;
        width: 30%;
        background: linear-gradient(90deg, transparent, rgba(255, 255, 255, 0.75), transparent);
        transform: translateX(-140%);
        animation: olistSheenSweep 1.1s var(--olist-ease-expo) 360ms 1 both;
    }}

    .olist-divider--ia {{
        background: linear-gradient(90deg, var(--olist-ia) 0%, var(--olist-ia-border) 55%, var(--olist-border) 100%);
    }}

    /* Pills semánticas de metadatos en respuestas del Asistente IA (micro-stagger) */
    .olist-meta-row {{
        display: flex;
        flex-wrap: wrap;
        align-items: center;
        gap: 0.4rem;
        margin: 0.4rem 0 0.75rem 0;
    }}

    .olist-pill {{
        display: inline-flex;
        align-items: center;
        gap: 0.3rem;
        font-size: 0.75rem;
        font-weight: 600;
        padding: 0.2rem 0.6rem;
        border-radius: 999px;
        line-height: 1.3;
        animation: olistPillPop 280ms var(--olist-ease-spring) both;
        transition: transform var(--olist-dur-fast) var(--olist-ease-spring);
    }}

    .olist-pill:hover {{
        transform: translateY(-1px);
    }}

    .olist-pill:nth-child(1) {{ animation-delay: 40ms; }}
    .olist-pill:nth-child(2) {{ animation-delay: 85ms; }}
    .olist-pill:nth-child(3) {{ animation-delay: 130ms; }}
    .olist-pill:nth-child(4) {{ animation-delay: 175ms; }}
    .olist-pill:nth-child(5) {{ animation-delay: 220ms; }}
    .olist-pill:nth-child(6) {{ animation-delay: 265ms; }}

    .olist-pill--ok {{
        background-color: var(--olist-success-tint);
        color: var(--olist-success);
        border: 1px solid rgba(21, 100, 65, 0.22);
    }}

    .olist-pill--ia {{
        background-color: var(--olist-ia-tint);
        color: var(--olist-ia);
        border: 1px solid var(--olist-ia-border);
    }}

    .olist-pill--neutral {{
        background-color: var(--olist-surface-soft);
        color: var(--olist-body);
        border: 1px solid var(--olist-border);
    }}

    .olist-pill--warn {{
        background-color: var(--olist-primary-tint);
        color: var(--olist-primary-dark);
        border: 1px solid rgba(237, 87, 0, 0.25);
    }}

    /* Indicador AI Thinking Shimmer (border beam + orbe ciruela/naranja + texto shimmer + skeleton) */
    .olist-ai-thinking {{
        position: relative;
        overflow: hidden;
        background: linear-gradient(180deg, #FFFFFF 0%, #FDF9F6 100%);
        border: 1px solid var(--olist-ia-border);
        border-radius: 14px;
        padding: 1rem 1.15rem 1.05rem 1.15rem;
        box-shadow: 0 8px 24px rgba(142, 68, 143, 0.08), 0 2px 6px rgba(42, 26, 18, 0.04);
        animation: olistBlurFadeUp 260ms var(--olist-ease-expo) both;
    }}

    .olist-ai-thinking::before {{
        content: "";
        position: absolute;
        top: 0;
        left: 0;
        right: 0;
        height: 3px;
        background: linear-gradient(
            90deg,
            var(--olist-ia) 0%,
            var(--olist-primary) 35%,
            #FFAD87 55%,
            var(--olist-ia) 100%
        );
        background-size: 200% 100%;
        animation: olistBorderBeam 2.1s linear infinite;
    }}

    .olist-ai-thinking-head {{
        display: flex;
        align-items: center;
        gap: 0.7rem;
        margin-bottom: 0.78rem;
    }}

    .olist-ai-orb {{
        position: relative;
        flex: 0 0 20px;
        width: 20px;
        height: 20px;
        border-radius: 50%;
        background: conic-gradient(
            from 0deg,
            var(--olist-ia),
            var(--olist-primary),
            #FFAD87,
            var(--olist-ia)
        );
        animation: olistOrbSpin 1.8s linear infinite, olistOrbPulse 2.2s ease-in-out infinite;
    }}

    .olist-ai-orb::after {{
        content: "";
        position: absolute;
        inset: 4px;
        border-radius: 50%;
        background: var(--olist-surface);
    }}

    .olist-ai-stages {{
        position: relative;
        flex: 1 1 auto;
        min-height: 1.45rem;
        overflow: hidden;
    }}

    .olist-ai-stage {{
        position: absolute;
        inset: 0;
        display: flex;
        align-items: center;
        font-size: 0.9rem;
        font-weight: 600;
        background: linear-gradient(
            100deg,
            var(--olist-body) 22%,
            var(--olist-ia) 45%,
            var(--olist-primary) 54%,
            var(--olist-body) 78%
        );
        background-size: 240% 100%;
        -webkit-background-clip: text;
        background-clip: text;
        color: transparent;
        opacity: 0;
    }}

    .olist-ai-stage--single {{
        position: relative;
        opacity: 1;
        animation: olistTextShimmer 2.3s linear infinite;
    }}

    .olist-ai-stage--1 {{
        animation: olistStageSlot 12s var(--olist-ease-expo) 0s infinite,
                   olistTextShimmer 2.3s linear infinite;
    }}

    .olist-ai-stage--2 {{
        animation: olistStageSlot 12s var(--olist-ease-expo) 3s infinite,
                   olistTextShimmer 2.3s linear infinite;
    }}

    .olist-ai-stage--3 {{
        animation: olistStageSlot 12s var(--olist-ease-expo) 6s infinite,
                   olistTextShimmer 2.3s linear infinite;
    }}

    .olist-ai-stage--4 {{
        animation: olistStageSlot 12s var(--olist-ease-expo) 9s infinite,
                   olistTextShimmer 2.3s linear infinite;
    }}

    .olist-ai-skeleton {{
        display: flex;
        flex-direction: column;
        gap: 0.45rem;
    }}

    .olist-ai-skel-line {{
        display: block;
        height: 9px;
        border-radius: 999px;
        background: linear-gradient(
            110deg,
            var(--olist-surface-soft) 10%,
            var(--olist-ia-tint) 28%,
            var(--olist-surface-soft) 46%
        );
        background-size: 220% 100%;
        animation: olistShimmer 1.65s var(--olist-ease-smooth) infinite;
    }}

    .olist-ai-skel-line--lg {{ width: 92%; }}
    .olist-ai-skel-line--md {{ width: 70%; animation-delay: 140ms; }}
    .olist-ai-skel-line--sm {{ width: 44%; animation-delay: 280ms; }}

    /* Chat del Asistente IA */
    [data-testid="stChatMessage"] {{
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 3px 12px rgba(42, 26, 18, 0.04);
        animation: olistBlurFadeUp 280ms var(--olist-ease-expo) both;
        transition: box-shadow var(--olist-dur-base) var(--olist-ease-expo),
                    border-color var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stChatMessage"]:hover {{
        box-shadow: 0 6px 20px rgba(42, 26, 18, 0.07);
    }}

    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {{
        background-color: var(--olist-surface-soft) !important;
        border-color: var(--olist-border);
    }}

    [data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarAssistant"]) {{
        border-left: 4px solid var(--olist-ia);
    }}

    [data-testid="stChatMessageAvatarUser"] {{
        background-color: var(--olist-primary) !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 8px rgba(237, 87, 0, 0.25);
    }}

    [data-testid="stChatMessageAvatarAssistant"] {{
        background-color: var(--olist-ia) !important;
        color: #FFFFFF !important;
        box-shadow: 0 2px 8px rgba(142, 68, 143, 0.28);
    }}

    /* Contenedor inferior del chat_input (dock cálido destacado) */
    [data-testid="stBottom"] {{
        background-color: transparent !important;
    }}

    [data-testid="stBottomBlockContainer"] {{
        background: linear-gradient(
            180deg,
            rgba(251, 246, 241, 0) 0%,
            rgba(244, 231, 218, 0.92) 24%,
            rgba(244, 231, 218, 0.98) 100%
        ) !important;
        border-top: 1px solid rgba(201, 153, 109, 0.35);
        padding-top: 0.95rem !important;
        padding-bottom: 1.15rem !important;
    }}

    [data-testid="stChatInput"] {{
        background-color: var(--olist-surface) !important;
        border: 2px solid var(--olist-ia) !important;
        border-radius: 16px !important;
        padding: 0.25rem 0.4rem !important;
        box-shadow: 0 10px 28px rgba(42, 26, 18, 0.12), 0 0 0 3px rgba(142, 68, 143, 0.08);
        transition: border-color var(--olist-dur-base) var(--olist-ease-expo),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-expo);
    }}

    [data-testid="stChatInput"]:hover {{
        box-shadow: 0 12px 30px rgba(42, 26, 18, 0.15), 0 0 0 4px rgba(142, 68, 143, 0.14);
    }}

    [data-testid="stChatInput"] div {{
        border: none !important;
        box-shadow: none !important;
    }}

    [data-testid="stChatInput"] > div {{
        background-color: var(--olist-surface) !important;
        align-items: center !important;
    }}

    [data-testid="stChatInput"] textarea {{
        background-color: var(--olist-surface) !important;
        border: none !important;
        color: var(--olist-text) !important;
        font-size: 0.96rem !important;
        font-weight: 500;
        padding-right: 4.5rem !important;
    }}

    [data-testid="stChatInput"] textarea::placeholder {{
        color: var(--olist-body) !important;
        opacity: 0.78 !important;
        font-weight: 500;
    }}

    [data-testid="stChatInput"]:focus-within {{
        border-color: var(--olist-primary) !important;
        box-shadow: 0 0 0 4px rgba(237, 87, 0, 0.18), 0 12px 32px rgba(42, 26, 18, 0.16);
        transform: translateY(-1px);
    }}

    [data-testid="stChatInputSubmitButton"] {{
        background-color: var(--olist-primary) !important;
        color: #FFFFFF !important;
        border-radius: 11px !important;
        width: 38px !important;
        height: 38px !important;
        margin: 0 2px !important;
        align-self: center !important;
        box-shadow: 0 3px 10px rgba(237, 87, 0, 0.30);
        transition: transform var(--olist-dur-fast) var(--olist-ease-spring),
                    background-color var(--olist-dur-fast) var(--olist-ease-expo),
                    box-shadow var(--olist-dur-fast) var(--olist-ease-expo),
                    opacity var(--olist-dur-fast) var(--olist-ease-expo);
    }}

    [data-testid="stChatInputSubmitButton"]:disabled {{
        background-color: var(--olist-primary) !important;
        color: #FFFFFF !important;
        opacity: 0.84 !important;
    }}

    [data-testid="stChatInputSubmitButton"] svg {{
        fill: #FFFFFF !important;
        color: #FFFFFF !important;
    }}

    [data-testid="stChatInputSubmitButton"]:hover:not(:disabled) {{
        background-color: var(--olist-primary-dark) !important;
        color: #FFFFFF !important;
        box-shadow: 0 5px 14px rgba(184, 66, 0, 0.36);
        transform: scale(1.06);
    }}

    [data-testid="stChatInputSubmitButton"]:active {{
        transform: scale(0.92);
    }}

    /* Tarjetas de preguntas sugeridas (entrada en cascada + hover magnético ciruela) */
    .stApp .olist-sugeridas-titulo {{
        color: var(--olist-ia) !important;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 0.35rem 0 0.55rem 0;
        animation: olistBlurFadeUp 340ms var(--olist-ease-expo) 90ms both;
    }}

    div[class*="st-key-sug_"] {{
        animation: olistBlurFadeUp 360ms var(--olist-ease-expo) both;
    }}

    div[class*="st-key-sug_0"] {{ animation-delay: 80ms; }}
    div[class*="st-key-sug_1"] {{ animation-delay: 125ms; }}
    div[class*="st-key-sug_2"] {{ animation-delay: 170ms; }}
    div[class*="st-key-sug_3"] {{ animation-delay: 215ms; }}
    div[class*="st-key-sug_4"] {{ animation-delay: 260ms; }}
    div[class*="st-key-sug_5"] {{ animation-delay: 305ms; }}

    div[class*="st-key-sug_"] button {{
        position: relative;
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border) !important;
        border-left: 3.5px solid var(--olist-ia) !important;
        color: var(--olist-text) !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.72rem 2.1rem 0.72rem 0.92rem !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 8px rgba(42, 26, 18, 0.04);
        transition: background-color var(--olist-dur-fast) var(--olist-ease-expo),
                    border-color var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    div[class*="st-key-sug_"] button::after {{
        content: "→";
        position: absolute;
        right: 0.85rem;
        top: 50%;
        transform: translateY(-50%) translateX(-4px);
        color: var(--olist-ia);
        font-weight: 600;
        opacity: 0;
        transition: opacity var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-base) var(--olist-ease-spring);
        pointer-events: none;
    }}

    div[class*="st-key-sug_"] button:hover {{
        background: linear-gradient(135deg, #FFFFFF 0%, var(--olist-ia-tint) 100%) !important;
        border-color: var(--olist-ia) !important;
        color: var(--olist-text) !important;
        transform: translateY(-2px);
        box-shadow: 0 10px 22px rgba(142, 68, 143, 0.14), 0 2px 6px rgba(42, 26, 18, 0.04);
    }}

    div[class*="st-key-sug_"] button:hover::after {{
        opacity: 1;
        transform: translateY(-50%) translateX(0);
    }}

    div[class*="st-key-sug_"] button:active {{
        transform: translateY(0) scale(0.98);
        box-shadow: 0 2px 8px rgba(142, 68, 143, 0.10);
    }}

    /* Expanders, tablas, gráficos y bloques de código */
    [data-testid="stExpander"] {{
        background-color: var(--olist-surface);
        border: 1px solid var(--olist-border) !important;
        border-radius: 12px !important;
        transition: border-color var(--olist-dur-fast) var(--olist-ease-expo),
                    box-shadow var(--olist-dur-base) var(--olist-ease-expo);
    }}

    [data-testid="stExpander"]:hover {{
        border-color: var(--olist-sand) !important;
        box-shadow: 0 4px 14px rgba(42, 26, 18, 0.06);
    }}

    [data-testid="stDataFrame"],
    [data-testid="stVegaLiteChart"] {{
        border: 1px solid var(--olist-border);
        border-radius: 12px;
        overflow: hidden;
        animation: olistBlurFadeUp 340ms var(--olist-ease-expo) 90ms both;
    }}

    /* Dock inferior fijo para la barra custom estilo WhatsApp (texto + micrófono) */
    [data-testid="stMainBlockContainer"]:has(iframe[title*="barra_chat_olist"]),
    [data-testid="stMainBlockContainer"]:has(iframe[src*="barra_chat_olist"]) {{
        padding-bottom: 6.5rem !important;
    }}

    div[data-testid="stElementContainer"]:has(iframe[title*="barra_chat_olist"]),
    div[data-testid="stElementContainer"]:has(iframe[src*="barra_chat_olist"]) {{
        position: fixed !important;
        bottom: 0 !important;
        left: 0 !important;
        right: 0 !important;
        z-index: 99 !important;
        width: 100% !important;
        margin: 0 !important;
        padding: 0.4rem clamp(1rem, 4vw, 5rem) 0.55rem clamp(1rem, 4vw, 5rem) !important;
        background: linear-gradient(
            180deg,
            rgba(251, 246, 241, 0) 0%,
            rgba(244, 231, 218, 0.92) 24%,
            rgba(244, 231, 218, 0.98) 100%
        ) !important;
        border-top: 1px solid rgba(201, 153, 109, 0.35);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
    }}

    div[data-testid="stElementContainer"]:has(iframe[title*="barra_chat_olist"]) iframe,
    div[data-testid="stElementContainer"]:has(iframe[src*="barra_chat_olist"]) iframe {{
        width: 100% !important;
        border: none !important;
        background-color: transparent !important;
    }}

    /* Alertas semánticas */
    [data-testid="stAlert"] {{
        border-radius: 12px !important;
        animation: olistBlurFadeUp 260ms var(--olist-ease-expo) both;
    }}

    /* Login editorial (estilo portada PPT con entrada coreografiada) */
    .portal-login-header {{
        text-align: center;
        margin-top: 0.9rem;
        margin-bottom: 1.15rem;
    }}

    .portal-login-badge {{
        display: inline-block;
        background-color: rgba(255, 255, 255, 0.92);
        backdrop-filter: blur(8px);
        -webkit-backdrop-filter: blur(8px);
        border: 1px solid var(--olist-border);
        color: var(--olist-primary-dark);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        padding: 0.32rem 0.9rem;
        border-radius: 999px;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 10px rgba(42, 26, 18, 0.06);
        animation: olistBlurFadeUp 380ms var(--olist-ease-expo) 0ms both;
    }}

    .portal-login-header h1 {{
        margin: 0 0 0.3rem 0;
        font-size: 2.2rem;
        font-weight: 700;
        color: var(--olist-text);
        line-height: 1.15;
        animation: olistBlurFadeUp 420ms var(--olist-ease-expo) 65ms both;
    }}

    .portal-login-header h1 span {{
        color: var(--olist-primary);
    }}

    .portal-login-header p {{
        color: var(--olist-body);
        font-size: 0.95rem;
        margin: 0;
        animation: olistBlurFadeUp 420ms var(--olist-ease-expo) 120ms both;
    }}

    .portal-login-footer {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1.15rem;
        margin-top: 1.1rem;
        padding-top: 0.85rem;
        border-top: 1px solid var(--olist-border);
        animation: olistBlurFadeUp 420ms var(--olist-ease-expo) 250ms both;
    }}

    .portal-login-footer img {{
        height: 24px;
        width: auto;
        opacity: 0.86;
        object-fit: contain;
        transition: opacity var(--olist-dur-fast) var(--olist-ease-expo),
                    transform var(--olist-dur-fast) var(--olist-ease-spring);
    }}

    .portal-login-footer img:hover {{
        opacity: 1;
        transform: translateY(-1.5px);
    }}

    .portal-login-footer-sep {{
        width: 1px;
        height: 18px;
        background-color: var(--olist-border);
    }}

    /* Accesibilidad: respeta preferencia de reducción de movimiento del sistema */
    @media (prefers-reduced-motion: reduce) {{
        *, *::before, *::after {{
            animation-duration: 0.01ms !important;
            animation-iteration-count: 1 !important;
            transition-duration: 0.01ms !important;
            scroll-behavior: auto !important;
        }}
        .olist-ai-stage--1 {{
            opacity: 1 !important;
            transform: none !important;
            filter: none !important;
            color: var(--olist-ia) !important;
            background: none !important;
        }}
        .olist-ai-stage--2,
        .olist-ai-stage--3,
        .olist-ai-stage--4 {{
            display: none !important;
        }}
        div[data-testid="stIFrame"]:has(iframe[src*="/public/dashboard/"]) {{
            animation: none !important;
            background: var(--olist-surface) !important;
        }}
    }}
    </style>
    """


def aplicar_tema(modo: str = "app") -> None:
    """Inyecta el CSS del tema del PPT en la vista actual de Streamlit."""
    st.markdown(construir_css(modo=modo), unsafe_allow_html=True)
