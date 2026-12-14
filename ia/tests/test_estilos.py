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
    METABASE_EMBED_STYLE_ID,
    PALETA,
    aplicar_tema,
    cargar_logo_data_uri,
    colores_para_series,
    construir_css,
    construir_css_metabase_embed,
    construir_script_tema_metabase,
    inyectar_tema_metabase_embed,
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


def test_css_metabase_embed_llaves_balanceadas_tokens_y_selectores_v065():
    css = construir_css_metabase_embed()
    assert not css.startswith("<style>")
    assert css.count("{") == css.count("}")
    assert css.count("{") >= 10
    # No debe importar fuentes externas que violarían font-src 'self' data: de Metabase
    assert "fonts.googleapis.com" not in css
    for selector in (
        "--mb-color-bg-dashboard",
        "--mb-color-core-brand",
        "--mantine-color-brand-0",
        '[data-testid="dashcard"]',
        '[role="tab"][aria-selected="true"]',
        'footer[data-testid="embedding-footer"]',
    ):
        assert selector in css
    for token in ("canvas", "superficie", "borde", "texto_principal", "primario"):
        assert PALETA[token] in css


def test_script_tema_metabase_respeta_csp_nonce_y_se_inyecta_en_iframe_oculto(monkeypatch):
    html = construir_script_tema_metabase()
    assert html.strip().startswith("<script>")
    assert html.strip().endswith("</script>")
    assert METABASE_EMBED_STYLE_ID in html
    assert 'iframe[src*="/public/dashboard/"]' in html
    assert "styles[i].nonce" in html
    assert "rootStyle.setProperty" in html

    mock_html = MagicMock()
    monkeypatch.setattr(estilos.components, "html", mock_html)
    inyectar_tema_metabase_embed()
    mock_html.assert_called_once_with(html, height=0, width=0)
