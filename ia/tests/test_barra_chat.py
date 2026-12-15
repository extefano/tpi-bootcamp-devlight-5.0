"""Tests unitarios de la barra de chat estilo WhatsApp (texto + Web Speech API)."""

from __future__ import annotations

import base64
from pathlib import Path

from nucleo.barra_chat import EventoBarraChat, decodificar_evento_barra


def test_decodificar_evento_barra_texto_y_audio():
    ev_txt = decodificar_evento_barra({"id": "e1", "tipo": "texto", "texto": "  ¿qué categorías facturan más?  "})
    assert ev_txt == EventoBarraChat(evento_id="e1", tipo="texto", texto="¿qué categorías facturan más?")

    b64 = base64.b64encode(b"RIFFdemo").decode("ascii")
    ev_aud = decodificar_evento_barra({"id": "e2", "tipo": "audio", "audio_b64": b64})
    assert ev_aud == EventoBarraChat(evento_id="e2", tipo="audio", audio_bytes=b"RIFFdemo")


def test_decodificar_evento_barra_rechaza_invalidos():
    assert decodificar_evento_barra(None) is None
    assert decodificar_evento_barra("texto") is None
    assert decodificar_evento_barra({"id": "", "tipo": "texto", "texto": "hola"}) is None
    assert decodificar_evento_barra({"id": "e3", "tipo": "texto", "texto": "   "}) is None
    assert decodificar_evento_barra({"id": "e4", "tipo": "otro"}) is None
    assert decodificar_evento_barra({"id": "e5", "tipo": "audio", "audio_b64": "no-es-base64!!!"}) is None
    assert decodificar_evento_barra({"id": "e6", "tipo": "audio", "audio_b64": ""}) is None


def test_frontend_barra_chat_usa_web_speech_y_protocolo_streamlit():
    frontend_html = Path(__file__).resolve().parent.parent / "nucleo" / "barra_chat" / "frontend" / "index.html"
    assert frontend_html.is_file()
    html = frontend_html.read_text(encoding="utf-8")
    assert "SpeechRecognition" in html
    assert "webkitSpeechRecognition" in html
    assert "streamlit:componentReady" in html
    assert "streamlit:setComponentValue" in html
    assert "es-AR" in html
