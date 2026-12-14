"""Identidad visual centralizada del Portal Olist Analytics.

Paleta, tipografía (Poppins) y motivos gráficos extraídos de la presentación
final del Grupo 10 (Presentacion_Olist_Grupo10_Devlights_AWS.pptx).
"""

from __future__ import annotations

import base64
from functools import lru_cache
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
    iframe[src*="/public/dashboard/"],
    div[data-testid="stIFrame"] iframe {{
        background-color: var(--olist-surface);
        border: 1px solid var(--olist-border) !important;
        border-radius: 16px;
        box-shadow: 0 8px 26px rgba(42, 26, 18, 0.06);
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
