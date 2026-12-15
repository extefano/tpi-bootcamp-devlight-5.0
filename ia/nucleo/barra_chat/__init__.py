"""Componente custom de barra de chat estilo WhatsApp (texto + micrófono híbrido)."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import streamlit.components.v1 as components

_FRONTEND_DIR = Path(__file__).resolve().parent / "frontend"
_componente_barra = components.declare_component("barra_chat_olist", path=str(_FRONTEND_DIR))


@dataclass(frozen=True)
class EventoBarraChat:
    """Evento normalizado devuelto por la barra de chat (texto o audio WAV)."""

    evento_id: str
    tipo: str  # "texto" | "audio"
    texto: str = ""
    audio_bytes: bytes = b""


def decodificar_evento_barra(valor: Any) -> EventoBarraChat | None:
    """Valida y decodifica el diccionario devuelto por el componente JS."""
    if not isinstance(valor, dict):
        return None

    evento_id = str(valor.get("id") or "").strip()
    tipo = str(valor.get("tipo") or "").strip()
    if not evento_id or tipo not in ("texto", "audio"):
        return None

    if tipo == "texto":
        texto = str(valor.get("texto") or "").strip()
        if not texto:
            return None
        return EventoBarraChat(evento_id=evento_id, tipo="texto", texto=texto)

    audio_b64 = valor.get("audio_b64")
    if not isinstance(audio_b64, str) or not audio_b64.strip():
        return None
    try:
        audio_bytes = base64.b64decode(audio_b64, validate=True)
    except (binascii.Error, ValueError):
        return None
    if not audio_bytes:
        return None
    return EventoBarraChat(evento_id=evento_id, tipo="audio", audio_bytes=audio_bytes)


def barra_chat(
    placeholder: str,
    *,
    max_chars: int = 400,
    lang: str = "es-AR",
    disabled: bool = False,
    key: str = "barra_chat_olist",
) -> EventoBarraChat | None:
    """Renderiza la barra inferior fija estilo WhatsApp y devuelve el último evento."""
    raw = _componente_barra(
        placeholder=placeholder,
        max_chars=max_chars,
        lang=lang,
        disabled=disabled,
        key=key,
        default=None,
    )
    return decodificar_evento_barra(raw)
