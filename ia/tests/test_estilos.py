"""Tests exhaustivos de identidad visual, sincronización con config.toml y recursos gráficos."""

from __future__ import annotations

import base64
import re
import tomllib
from pathlib import Path
from unittest.mock import MagicMock

import pytest

from nucleo import estilos
from nucleo.estilos import (
    ASSETS_DIR,
    COLORES_GRAFICO,
    PALETA,
    aplicar_tema,
    cargar_logo_data_uri,
    colores_para_series,
    construir_css,
)

HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
CONFIG_TOML = Path(__file__).resolve().parent.parent / ".streamlit" / "config.toml"


def test_todos_los_colores_de_paleta_y_graficos_son_hex_validos():
    assert len(PALETA) >= 15
    for clave, valor in PALETA.items():
        assert HEX_RE.match(valor), f"Token inválido {clave}={valor!r}"
    assert len(COLORES_GRAFICO) >= 4
    assert len(set(COLORES_GRAFICO)) == len(COLORES_GRAFICO), "Colores de gráfico duplicados"
    for c in COLORES_GRAFICO:
        assert HEX_RE.match(c), f"Color de gráfico inválido: {c!r}"


def test_config_toml_valido_y_sincronizado_con_paleta():
    datos = tomllib.loads(CONFIG_TOML.read_text(encoding="utf-8"))
    tema = datos["theme"]
    sidebar = tema["sidebar"]

    assert tema["base"] == "light"
    assert tema["primaryColor"].upper() == PALETA["primario"]
    assert tema["backgroundColor"].upper() == PALETA["canvas"]
    assert tema["secondaryBackgroundColor"].upper() == PALETA["superficie_suave"]
    assert tema["textColor"].upper() == PALETA["texto_principal"]
    assert tema["linkColor"].upper() == PALETA["primario_oscuro"]
    assert tema["borderColor"].upper() == PALETA["borde"]
    assert "Poppins" in tema["font"]
    assert "Poppins" in tema["headingFont"]

    assert sidebar["backgroundColor"].upper() == PALETA["superficie_suave"]
    assert sidebar["secondaryBackgroundColor"].upper() == PALETA["superficie"]
    assert sidebar["borderColor"].upper() == PALETA["borde"]
    assert sidebar["textColor"].upper() == PALETA["texto_principal"]


@pytest.mark.parametrize(
    ("cantidad", "esperado"),
    [
        (-5, [COLORES_GRAFICO[0]]),
        (0, [COLORES_GRAFICO[0]]),
        (1, [COLORES_GRAFICO[0]]),
        (2, list(COLORES_GRAFICO[:2])),
        (len(COLORES_GRAFICO), list(COLORES_GRAFICO)),
        (len(COLORES_GRAFICO) + 2, [*COLORES_GRAFICO, COLORES_GRAFICO[0], COLORES_GRAFICO[1]]),
    ],
)
def test_colores_para_series_casos_borde_y_ciclo(cantidad, esperado):
    resultado = colores_para_series(cantidad)
    assert isinstance(resultado, list)
    assert resultado == esperado


@pytest.mark.parametrize("nombre", ["devlights.png", "aws.png"])
def test_cargar_logo_decodifica_png_real(nombre):
    uri = cargar_logo_data_uri(nombre)
    assert uri is not None
    prefijo = "data:image/png;base64,"
    assert uri.startswith(prefijo)
    crudo = base64.b64decode(uri[len(prefijo) :])
    assert crudo.startswith(PNG_MAGIC), f"{nombre} no tiene firma binaria PNG válida"
    assert crudo == (ASSETS_DIR / nombre).read_bytes()


@pytest.mark.parametrize(
    "entrada",
    ["", "no_existe.png", ".", "..", "../app.py", "../.streamlit/config.toml", "sub/devlights.png", "..\\app.py"],
)
def test_cargar_logo_rechaza_rutas_invalidas_y_traversal(entrada):
    assert cargar_logo_data_uri(entrada) is None


@pytest.mark.parametrize("modo", ["app", "login", "desconocido"])
def test_construir_css_estructura_valida_y_llaves_balanceadas(modo):
    css = construir_css(modo)
    assert css.strip().startswith("<style>")
    assert css.strip().endswith("</style>")
    # Verifica balance de llaves para evitar f-strings rotos que invaliden la hoja CSS
    assert css.count("{") == css.count("}")
    assert css.count("{") > 20
    assert "Poppins" in css
    assert "data:image/svg+xml," in css
    for token_clave in ("canvas", "superficie", "borde", "primario", "ia", "exito", "error"):
        assert PALETA[token_clave] in css


def test_construir_css_diferencia_encabezado_y_arcos_entre_login_y_app():
    css_login = construir_css("login")
    css_app = construir_css("app")

    assert "background: transparent !important;" in css_login
    assert "border-bottom: none !important;" in css_login
    assert "background-position: right center;" in css_login

    assert "background: rgba(251, 246, 241, 0.90) !important;" in css_app
    assert "background-position: top right;" in css_app
    assert "background: transparent !important;" not in css_app


def test_aplicar_tema_inyecta_css_con_unsafe_allow_html(monkeypatch):
    mock_md = MagicMock()
    monkeypatch.setattr(estilos.st, "markdown", mock_md)

    aplicar_tema("login")

    mock_md.assert_called_once()
    args, kwargs = mock_md.call_args
    assert args[0] == construir_css("login")
    assert kwargs == {"unsafe_allow_html": True}


def test_chat_input_tiene_contraste_y_cta_solido():
    css = construir_css("app")
    assert "border: 2px solid var(--olist-ia) !important;" in css
    assert '[data-testid="stChatInput"] textarea::placeholder' in css
    assert '[data-testid="stChatInputSubmitButton"]' in css
    assert "background-color: var(--olist-primary) !important;" in css
    assert '[data-testid="stChatInputSubmitButton"] svg' in css


@pytest.mark.parametrize("modo", ["app", "login"])
def test_construir_css_incluye_sistema_de_animaciones_y_reduced_motion(modo):
    from urllib.parse import unquote

    css = construir_css(modo)
    for token_motion in ("--olist-ease-expo", "--olist-ease-spring", "--olist-dur-fast"):
        assert token_motion in css

    for kf in (
        "@keyframes olistBlurFadeUp",
        "@keyframes olistCardEnter",
        "@keyframes olistDividerDraw",
        "@keyframes olistSheenSweep",
        "@keyframes olistShimmer",
        "@keyframes olistTextShimmer",
        "@keyframes olistBorderBeam",
        "@keyframes olistOrbSpin",
        "@keyframes olistOrbPulse",
        "@keyframes olistStageSlot",
        "@keyframes olistPillPop",
        "@keyframes olistShake",
    ):
        assert kf in css, f"Falta keyframe {kf}"

    assert "@media (prefers-reduced-motion: reduce)" in css
    # Verifica que el SVG embebido también incluye animación orbital/respiración y reduced-motion
    svg_decodificado = unquote(css)
    assert "prefers-reduced-motion:reduce" in svg_decodificado


def test_html_pensando_ia_etapas_por_defecto_y_estructura():
    html_out = estilos.html_pensando_ia()
    assert 'class="olist-ai-thinking"' in html_out
    assert 'role="status"' in html_out
    assert 'class="olist-ai-orb"' in html_out
    assert 'class="olist-ai-skeleton"' in html_out
    for idx, texto in enumerate(estilos.ETAPAS_PENSANDO_IA, start=1):
        assert f"olist-ai-stage--{idx}" in html_out
        assert texto in html_out


def test_html_pensando_ia_etapa_unica_fallback_y_escape_xss():
    html_unica = estilos.html_pensando_ia(("Recuperando <script>alert(1)</script> desde caché",))
    assert "olist-ai-stage--single" in html_unica
    assert "<script>" not in html_unica
    assert "&lt;script&gt;alert(1)&lt;/script&gt;" in html_unica

    html_vacia = estilos.html_pensando_ia(["", "   "])
    assert estilos.ETAPAS_PENSANDO_IA[0] in html_vacia

    html_muchas = estilos.html_pensando_ia(["P1", "P2", "P3", "P4", "P5"])
    assert "P4" in html_muchas
    assert "P5" not in html_muchas
