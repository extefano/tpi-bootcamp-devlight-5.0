from nucleo.tablero_movil import ANCHO_VIRTUAL_PX, aviso_girar_html, script_escalado


def test_aviso_escapa_url_y_abre_en_pestana_nueva():
    html = aviso_girar_html('/public/dashboard/abc"><script>')
    assert 'target="_blank"' in html and 'rel="noopener"' in html
    assert "<script>" not in html


def test_script_incluye_configuracion():
    js = script_escalado()
    assert str(ANCHO_VIRTUAL_PX) in js
    assert "/public/dashboard/" in js and "scale(" in js
