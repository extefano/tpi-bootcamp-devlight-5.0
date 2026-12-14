"""Tests de identidad visual, paleta y recursos gráficos del portal."""

from nucleo.estilos import (
    COLORES_GRAFICO,
    PALETA,
    cargar_logo_data_uri,
    colores_para_series,
    construir_css,
)


def test_paleta_contiene_tokens_principales_del_ppt():
    assert PALETA["canvas"] == "#FBF6F1"
    assert PALETA["superficie"] == "#FFFFFF"
    assert PALETA["borde"] == "#E6CAB1"
    assert PALETA["texto_principal"] == "#2A1A12"
    assert PALETA["primario"] == "#ED5700"
    assert PALETA["ia"] == "#8E448F"
    assert PALETA["exito"] == "#156441"
    assert PALETA["error"] == "#9E2A2B"


def test_colores_para_series_devuelve_longitud_exacta():
    assert colores_para_series(0) == [COLORES_GRAFICO[0]]
    assert colores_para_series(1) == [COLORES_GRAFICO[0]]
    assert colores_para_series(3) == list(COLORES_GRAFICO[:3])

    muchos = colores_para_series(len(COLORES_GRAFICO) + 2)
    assert len(muchos) == len(COLORES_GRAFICO) + 2
    assert muchos[0] == COLORES_GRAFICO[0]
    assert muchos[len(COLORES_GRAFICO)] == COLORES_GRAFICO[0]


def test_cargar_logos_assets_devlights_y_aws():
    devlights = cargar_logo_data_uri("devlights.png")
    aws = cargar_logo_data_uri("aws.png")
    inexistente = cargar_logo_data_uri("no_existe.png")

    assert devlights is not None and devlights.startswith("data:image/png;base64,")
    assert aws is not None and aws.startswith("data:image/png;base64,")
    assert inexistente is None


def test_construir_css_incluye_poppins_colores_y_arcos_por_modo():
    css_app = construir_css("app")
    css_login = construir_css("login")

    for css in (css_app, css_login):
        assert "Poppins" in css
        assert "#FBF6F1" in css
        assert "#ED5700" in css
        assert "#8E448F" in css
        assert "#156441" in css
        assert "data:image/svg+xml," in css

    assert "background-position: right center;" in css_login
    assert "background-position: top right;" in css_app
