"""Identidad visual centralizada del Portal Olist Analytics.

Paleta, tipografía (Poppins) y motivos gráficos extraídos de la presentación
final del Grupo 10 (Presentacion_Olist_Grupo10_Devlights_AWS.pptx).
"""

from __future__ import annotations

import base64
import json
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import streamlit as st
import streamlit.components.v1 as components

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

_SVG_ARCOS_LOGIN = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1920 1080" preserveAspectRatio="xMaxYMid slice">'
    '<circle cx="1920" cy="610" r="1080" fill="#FFE5DE" fill-opacity="0.72"/>'
    '<circle cx="1920" cy="610" r="1048" fill="none" stroke="#156441" stroke-width="3" '
    'stroke-dasharray="2 22" stroke-linecap="round" stroke-opacity="0.45"/>'
    '<circle cx="1950" cy="635" r="875" fill="#FFAD87" fill-opacity="0.58"/>'
    '<circle cx="1975" cy="665" r="675" fill="#E1A16A" fill-opacity="0.52"/>'
    '<circle cx="2010" cy="705" r="500" fill="#C9996D" fill-opacity="0.46"/>'
    "</svg>"
)

_SVG_ARCOS_APP = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 600" preserveAspectRatio="xMaxYMin meet">'
    '<circle cx="600" cy="0" r="420" fill="#FFE5DE" fill-opacity="0.68"/>'
    '<circle cx="600" cy="0" r="305" fill="#FFAD87" fill-opacity="0.55"/>'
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
            backdrop-filter: blur(10px);
            -webkit-backdrop-filter: blur(10px);
            border-bottom: 1px solid var(--olist-border);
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
    }}

    /* Tipografía global Poppins (preservando íconos Material Symbols de Streamlit) */
    html, body, .stApp, .stMarkdown, .stText, .stCaption,
    button, input, textarea, select, label {{
        font-family: 'Poppins', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    }}

    /* Fondo crema cálido + motivo de arcos concéntricos */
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
        color: var(--olist-body);
        font-weight: 500;
        border-radius: 999px;
        transition: background-color 0.15s ease, color 0.15s ease;
    }}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"]:hover {{
        background-color: var(--olist-primary-tint);
        color: var(--olist-primary-dark);
    }}

    [data-testid="stHeader"] a[data-testid="stTopNavLink"][aria-current="page"] {{
        color: var(--olist-primary-dark);
        font-weight: 600;
        background-color: var(--olist-primary-tint);
    }}

    /* Barra lateral de sesión */
    section[data-testid="stSidebar"] {{
        background-color: var(--olist-surface-soft) !important;
        border-right: 1px solid var(--olist-border);
    }}

    section[data-testid="stSidebar"] * {{
        color: var(--olist-text);
    }}

    /* Botones primarios (Naranja #ED5700) */
    button[data-testid="stBaseButton-primary"],
    button[data-testid="stBaseButton-primaryFormSubmit"] {{
        background-color: var(--olist-primary) !important;
        border: 1px solid var(--olist-primary) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
        border-radius: 10px !important;
        box-shadow: 0 3px 10px rgba(237, 87, 0, 0.22);
        transition: background-color 0.15s ease, transform 0.12s ease, box-shadow 0.15s ease;
    }}

    button[data-testid="stBaseButton-primary"]:hover,
    button[data-testid="stBaseButton-primaryFormSubmit"]:hover {{
        background-color: var(--olist-primary-dark) !important;
        border-color: var(--olist-primary-dark) !important;
        box-shadow: 0 5px 14px rgba(184, 66, 0, 0.28);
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
        transition: border-color 0.15s ease, background-color 0.15s ease, color 0.15s ease;
    }}

    button[data-testid="stBaseButton-secondary"]:hover,
    a[data-testid="stBaseLinkButton-secondary"]:hover {{
        background-color: var(--olist-primary-tint) !important;
        border-color: var(--olist-primary) !important;
        color: var(--olist-primary-dark) !important;
    }}

    /* Segmented control (selector de tableros en Dashboards) */
    [data-testid="stButtonGroup"] button {{
        border-radius: 999px !important;
        font-weight: 500 !important;
        border-color: var(--olist-border) !important;
        background-color: var(--olist-surface) !important;
        color: var(--olist-body) !important;
    }}

    [data-testid="stButtonGroup"] button[aria-pressed="true"],
    [data-testid="stButtonGroup"] button[kind="pillsActive"],
    [data-testid="stButtonGroup"] button[kind="segmented_controlActive"] {{
        background-color: var(--olist-primary) !important;
        border-color: var(--olist-primary) !important;
        color: #FFFFFF !important;
        font-weight: 600 !important;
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
    }}

    [data-testid="stTextInput"] input {{
        background-color: var(--olist-surface) !important;
        color: var(--olist-text) !important;
    }}

    [data-testid="stTextInput"] button {{
        background-color: transparent !important;
        border: none !important;
        color: var(--olist-muted) !important;
    }}

    [data-testid="stTextInput"] > div > div:focus-within {{
        border-color: var(--olist-primary) !important;
        box-shadow: 0 0 0 3px rgba(237, 87, 0, 0.16) !important;
    }}

    [data-testid="stForm"] {{
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border) !important;
        border-top: 4px solid var(--olist-primary) !important;
        border-radius: 16px !important;
        padding: 1.45rem 1.6rem 1.35rem 1.6rem !important;
        box-shadow: 0 14px 36px rgba(42, 26, 18, 0.08);
    }}

    /* Marco tipo slide para el iframe embebido de Metabase */
    iframe[src*="/public/dashboard/"] {{
        background-color: var(--olist-canvas);
        border: 1px solid var(--olist-border) !important;
        border-radius: 16px;
        box-shadow: 0 8px 26px rgba(42, 26, 18, 0.06);
    }}

    iframe[height="0"] {{
        border: none !important;
        box-shadow: none !important;
        background-color: transparent !important;
    }}

    /* Encabezados editoriales de sección (kicker + título) */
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
    }}

    .olist-section-sub {{
        margin: 0 0 0.75rem 0;
        font-size: 0.92rem;
        color: var(--olist-body);
    }}

    .olist-divider {{
        height: 3px;
        width: 100%;
        background: linear-gradient(90deg, var(--olist-primary) 0%, var(--olist-sand) 45%, var(--olist-border) 100%);
        border-radius: 999px;
        margin: 0.45rem 0 1rem 0;
    }}

    .olist-divider--ia {{
        background: linear-gradient(90deg, var(--olist-ia) 0%, var(--olist-ia-border) 55%, var(--olist-border) 100%);
    }}

    /* Pills semánticas de metadatos en respuestas del Asistente IA */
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
    }}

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

    /* Chat del Asistente IA */
    [data-testid="stChatMessage"] {{
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border);
        border-radius: 14px;
        padding: 1rem 1.15rem;
        margin-bottom: 0.75rem;
        box-shadow: 0 3px 12px rgba(42, 26, 18, 0.04);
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
    }}

    [data-testid="stChatMessageAvatarAssistant"] {{
        background-color: var(--olist-ia) !important;
        color: #FFFFFF !important;
    }}

    /* Contenedor inferior del chat_input */
    [data-testid="stBottomBlockContainer"] {{
        background: linear-gradient(180deg, rgba(251, 246, 241, 0) 0%, var(--olist-canvas) 28%) !important;
    }}

    [data-testid="stChatInput"] {{
        background-color: var(--olist-surface) !important;
        border: 1.5px solid var(--olist-border) !important;
        border-radius: 14px !important;
        box-shadow: 0 4px 16px rgba(42, 26, 18, 0.06);
    }}

    [data-testid="stChatInput"] > div,
    [data-testid="stChatInput"] textarea {{
        background-color: var(--olist-surface) !important;
        border: none !important;
        color: var(--olist-text) !important;
    }}

    [data-testid="stChatInput"]:focus-within {{
        border-color: var(--olist-ia) !important;
        box-shadow: 0 0 0 3px rgba(142, 68, 143, 0.14);
    }}

    [data-testid="stChatInputSubmitButton"] {{
        color: var(--olist-primary) !important;
    }}

    /* Tarjetas de preguntas sugeridas (acento ciruela IA) */
    .stApp .olist-sugeridas-titulo {{
        color: var(--olist-ia) !important;
        font-size: 0.82rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.06em;
        margin: 0.35rem 0 0.55rem 0;
    }}

    div[class*="st-key-sug_"] button {{
        background-color: var(--olist-surface) !important;
        border: 1px solid var(--olist-border) !important;
        border-left: 3px solid var(--olist-ia) !important;
        color: var(--olist-text) !important;
        text-align: left !important;
        justify-content: flex-start !important;
        padding: 0.7rem 0.9rem !important;
        border-radius: 12px !important;
        box-shadow: 0 2px 8px rgba(42, 26, 18, 0.04);
    }}

    div[class*="st-key-sug_"] button:hover {{
        background-color: var(--olist-ia-tint) !important;
        border-color: var(--olist-ia) !important;
        color: var(--olist-text) !important;
    }}

    /* Expanders, tablas y bloques de código */
    [data-testid="stExpander"] {{
        background-color: var(--olist-surface);
        border: 1px solid var(--olist-border) !important;
        border-radius: 12px !important;
    }}

    [data-testid="stDataFrame"] {{
        border: 1px solid var(--olist-border);
        border-radius: 12px;
        overflow: hidden;
    }}

    /* Alertas semánticas */
    [data-testid="stAlert"] {{
        border-radius: 12px !important;
    }}

    /* Login editorial (estilo portada PPT) */
    .portal-login-header {{
        text-align: center;
        margin-top: 0.9rem;
        margin-bottom: 1.15rem;
    }}

    .portal-login-badge {{
        display: inline-block;
        background-color: var(--olist-surface);
        border: 1px solid var(--olist-border);
        color: var(--olist-primary-dark);
        font-size: 0.72rem;
        font-weight: 700;
        letter-spacing: 0.09em;
        text-transform: uppercase;
        padding: 0.32rem 0.9rem;
        border-radius: 999px;
        margin-bottom: 0.75rem;
        box-shadow: 0 2px 8px rgba(42, 26, 18, 0.05);
    }}

    .portal-login-header h1 {{
        margin: 0 0 0.3rem 0;
        font-size: 2.2rem;
        font-weight: 700;
        color: var(--olist-text);
        line-height: 1.15;
    }}

    .portal-login-header h1 span {{
        color: var(--olist-primary);
    }}

    .portal-login-header p {{
        color: var(--olist-body);
        font-size: 0.95rem;
        margin: 0;
    }}

    .portal-login-footer {{
        display: flex;
        align-items: center;
        justify-content: center;
        gap: 1.15rem;
        margin-top: 1.1rem;
        padding-top: 0.85rem;
        border-top: 1px solid var(--olist-border);
    }}

    .portal-login-footer img {{
        height: 24px;
        width: auto;
        opacity: 0.88;
        object-fit: contain;
    }}

    .portal-login-footer-sep {{
        width: 1px;
        height: 18px;
        background-color: var(--olist-border);
    }}
    </style>
    """


def aplicar_tema(modo: str = "app") -> None:
    """Inyecta el CSS del tema del PPT en la vista actual de Streamlit."""
    st.markdown(construir_css(modo=modo), unsafe_allow_html=True)


METABASE_EMBED_STYLE_ID = "olist-metabase-theme"


def construir_css_metabase_embed() -> str:
    """CSS de la paleta del PPT para inyectar en el iframe same-origin de Metabase v0.65+."""
    p = PALETA
    return f"""
:root,
html,
html[data-metabase-theme="light"] {{
    --mb-default-font-family: 'Poppins', 'Lato', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    --mb-color-bg-dashboard: {p["canvas"]};
    --mb-color-bg-dashboard-card: {p["superficie"]};
    --mb-color-border: {p["borde"]};
    --mb-color-border-neutral: {p["borde"]};
    --mb-color-text-primary: {p["texto_principal"]};
    --mb-color-text-secondary: {p["texto_cuerpo"]};
    --mb-color-text-tertiary: {p["texto_suave"]};
    --mb-color-core-brand: {p["primario"]};
    --mb-color-core-brand-hover: {p["primario_oscuro"]};
    --mb-color-cartesian-grid-line: {p["borde"]};
    --mb-color-logo-text: {p["texto_suave"]};
    --mantine-color-background-primary-0: {p["superficie"]};
    --mantine-color-background-secondary-0: {p["canvas"]};
    --mantine-color-background-tertiary-0: {p["superficie_suave"]};
    --mantine-color-background-brand-0: {p["primario_tint"]};
    --mantine-color-text-primary-0: {p["texto_principal"]};
    --mantine-color-text-secondary-0: {p["texto_cuerpo"]};
    --mantine-color-text-secondary-opaque-0: {p["texto_cuerpo"]};
    --mantine-color-text-tertiary-0: {p["texto_suave"]};
    --mantine-color-text-hover-0: {p["primario_oscuro"]};
    --mantine-color-border-0: {p["borde"]};
    --mantine-color-border-neutral-0: {p["borde"]};
    --mantine-color-border-brand-0: {p["primario_tint"]};
    --mantine-color-border-highlight-0: {p["primario"]};
    --mantine-color-brand-0: {p["primario"]};
    --mantine-color-core-brand-0: {p["primario"]};
    --mantine-color-brand-hover-0: {p["primario_oscuro"]};
    --mantine-color-core-brand-hover-0: {p["primario_oscuro"]};
    --mantine-color-icon-primary-0: {p["texto_principal"]};
    --mantine-color-icon-secondary-0: {p["texto_cuerpo"]};
    --mantine-color-icon-brand-0: {p["primario"]};
}}

html,
body,
body.mb-wrapper,
[data-testid="embed-frame"],
[data-testid="embed-frame-header"] {{
    background-color: {p["canvas"]} !important;
    color: {p["texto_principal"]} !important;
    font-family: 'Poppins', 'Lato', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif !important;
}}

[data-testid="embed-frame-header"] {{
    border-bottom: 1px solid {p["borde"]} !important;
}}

[data-testid="embed-frame-header"] [role="heading"],
[data-testid="dashcard"] h1,
[data-testid="dashcard"] h2,
[data-testid="dashcard"] h3,
[data-testid="legend-caption-title"],
[data-testid="scalar-value"] {{
    color: {p["texto_principal"]} !important;
}}

[data-testid="dashcard"] p,
.text-card-markdown p,
[data-testid="legend-label"] {{
    color: {p["texto_cuerpo"]} !important;
}}

[data-testid="dashcard"] {{
    background-color: {p["superficie"]} !important;
    border: 1px solid {p["borde"]} !important;
    border-radius: 14px !important;
    box-shadow: 0 4px 16px rgba(42, 26, 18, 0.05) !important;
}}

[role="tablist"] [role="tab"] {{
    color: {p["texto_cuerpo"]} !important;
    font-weight: 600 !important;
    border-radius: 10px 10px 0 0 !important;
    transition: background-color 0.15s ease, color 0.15s ease;
}}

[role="tablist"] [role="tab"]:hover {{
    color: {p["primario_oscuro"]} !important;
    background-color: {p["primario_tint"]} !important;
}}

[role="tablist"] [role="tab"][aria-selected="true"] {{
    color: {p["primario"]} !important;
    border-bottom-color: {p["primario"]} !important;
}}

[role="tablist"] [role="tab"][aria-selected="true"]::after {{
    border-color: {p["primario"]} !important;
}}

[data-testid="export-as-pdf-button"] {{
    color: {p["texto_cuerpo"]} !important;
    border-radius: 10px !important;
}}

[data-testid="export-as-pdf-button"]:hover {{
    background-color: {p["primario_tint"]} !important;
    color: {p["primario_oscuro"]} !important;
}}

footer[data-testid="embedding-footer"] {{
    background-color: {p["canvas"]} !important;
    border-top: 1px solid {p["borde"]} !important;
    color: {p["texto_suave"]} !important;
}}

footer[data-testid="embedding-footer"] a,
footer[data-testid="embedding-footer"] button {{
    color: {p["texto_cuerpo"]} !important;
}}

footer[data-testid="embedding-footer"] a:hover,
footer[data-testid="embedding-footer"] button:hover {{
    color: {p["primario"]} !important;
}}
""".strip()


def construir_script_tema_metabase() -> str:
    """Devuelve el bloque HTML/JS que inyecta el tema PPT en el iframe same-origin de Metabase.

    Respeta la política CSP de Metabase (`style-src 'self' 'nonce-...'`) reutilizando el nonce
    de los `<style>` ya presentes en el iframe y aplicando overrides CSSOM como respaldo.
    """
    p = PALETA
    css_json = json.dumps(construir_css_metabase_embed())
    vars_cssom = json.dumps(
        {
            "--mb-color-bg-dashboard": p["canvas"],
            "--mb-color-bg-dashboard-card": p["superficie"],
            "--mb-color-border": p["borde"],
            "--mb-color-border-neutral": p["borde"],
            "--mb-color-text-primary": p["texto_principal"],
            "--mb-color-text-secondary": p["texto_cuerpo"],
            "--mb-color-text-tertiary": p["texto_suave"],
            "--mb-color-core-brand": p["primario"],
            "--mb-color-core-brand-hover": p["primario_oscuro"],
            "--mb-color-cartesian-grid-line": p["borde"],
            "--mantine-color-brand-0": p["primario"],
            "--mantine-color-core-brand-0": p["primario"],
            "--mantine-color-border-0": p["borde"],
            "--mantine-color-text-primary-0": p["texto_principal"],
        }
    )
    style_id = json.dumps(METABASE_EMBED_STYLE_ID)

    return f"""
    <script>
    (function() {{
        var CSS = {css_json};
        var VARS = {vars_cssom};
        var STYLE_ID = {style_id};

        function aplicarEnDoc(doc) {{
            if (!doc || !doc.head || !doc.documentElement) return false;
            try {{
                var rootStyle = doc.documentElement.style;
                for (var k in VARS) {{
                    if (Object.prototype.hasOwnProperty.call(VARS, k)) {{
                        rootStyle.setProperty(k, VARS[k]);
                    }}
                }}
                var nonce = "";
                var styles = doc.querySelectorAll("style");
                for (var i = 0; i < styles.length; i++) {{
                    var n = styles[i].nonce || styles[i].getAttribute("nonce");
                    if (n) {{
                        nonce = n;
                        break;
                    }}
                }}
                var tag = doc.getElementById(STYLE_ID);
                if (!tag) {{
                    tag = doc.createElement("style");
                    tag.id = STYLE_ID;
                    if (nonce) tag.nonce = nonce;
                    tag.textContent = CSS;
                    doc.head.appendChild(tag);
                }} else if (doc.head.lastElementChild !== tag) {{
                    doc.head.appendChild(tag);
                }}
                return true;
            }} catch (e) {{
                return false;
            }}
        }}

        function conectarIframe(iframe) {{
            if (!iframe) return;
            var intentar = function() {{
                try {{
                    var doc = iframe.contentDocument;
                    if (doc && doc.head) aplicarEnDoc(doc);
                }} catch (e) {{}}
            }};
            if (!iframe.dataset.olistThemeBound) {{
                iframe.dataset.olistThemeBound = "1";
                iframe.addEventListener("load", function() {{
                    intentar();
                    setTimeout(intentar, 400);
                    setTimeout(intentar, 1200);
                    setTimeout(intentar, 2500);
                }});
            }}
            intentar();
        }}

        function buscar() {{
            try {{
                var iframes = window.parent.document.querySelectorAll('iframe[src*="/public/dashboard/"]');
                for (var i = 0; i < iframes.length; i++) {{
                    conectarIframe(iframes[i]);
                }}
                return iframes.length > 0;
            }} catch (e) {{
                return false;
            }}
        }}

        buscar();
        var intentos = 0;
        var timer = setInterval(function() {{
            buscar();
            intentos += 1;
            if (intentos >= 25) clearInterval(timer);
        }}, 500);
    }})();
    </script>
    """


def inyectar_tema_metabase_embed() -> None:
    """Inyecta el tema cálido del PPT sobre el iframe de Metabase en la pestaña Dashboards."""
    components.html(construir_script_tema_metabase(), height=0, width=0)
