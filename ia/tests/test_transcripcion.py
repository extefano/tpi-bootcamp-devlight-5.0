"""Tests unitarios de transcripción de audio con Amazon Transcribe Streaming."""

from __future__ import annotations

import asyncio
import io
import wave
from array import array
from types import SimpleNamespace

import pytest

from nucleo import config as mod_config
from nucleo.transcripcion import (
    ErrorTranscripcion,
    TranscriptorAudio,
    extraer_pcm_wav,
    huella_audio,
)


def _generar_wav(
    muestras: list[int],
    *,
    canales: int = 1,
    sampwidth: int = 2,
    sample_rate: int = 16000,
) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wav:
        wav.setnchannels(canales)
        wav.setsampwidth(sampwidth)
        wav.setframerate(sample_rate)
        if sampwidth == 2:
            wav.writeframes(array("h", muestras).tobytes())
        else:
            wav.writeframes(bytes(muestras))
    return buf.getvalue()


def test_huella_audio_es_determinista():
    assert huella_audio(b"abc") == huella_audio(b"abc")
    assert huella_audio(b"abc") != huella_audio(b"abd")


def test_extraer_pcm_wav_mono_y_estereo_a_mono():
    wav_mono = _generar_wav([100, -100, 200, -200], canales=1, sample_rate=16000)
    audio = extraer_pcm_wav(wav_mono)
    assert audio.sample_rate == 16000
    assert len(audio.pcm_mono) == 8
    assert audio.duracion_s == pytest.approx(4 / 16000)

    # Estéreo: (100, 300) -> 200 y (-400, -200) -> -300
    wav_estereo = _generar_wav([100, 300, -400, -200], canales=2, sample_rate=48000)
    audio_mono = extraer_pcm_wav(wav_estereo)
    muestras_mono = array("h")
    muestras_mono.frombytes(audio_mono.pcm_mono)
    assert list(muestras_mono) == [200, -300]
    assert audio_mono.sample_rate == 48000


def test_extraer_pcm_wav_rechaza_entradas_invalidas():
    with pytest.raises(ErrorTranscripcion, match="vacío"):
        extraer_pcm_wav(b"")

    with pytest.raises(ErrorTranscripcion, match="WAV válido"):
        extraer_pcm_wav(b"no-es-un-wav")

    wav_8bit = _generar_wav([10, 20, 30], sampwidth=1, sample_rate=16000)
    with pytest.raises(ErrorTranscripcion, match="16 bits"):
        extraer_pcm_wav(wav_8bit)

    wav_rate_invalido = _generar_wav([10, 20], sample_rate=4000)
    with pytest.raises(ErrorTranscripcion, match="frecuencia de muestreo"):
        extraer_pcm_wav(wav_rate_invalido)

    wav_sin_frames = _generar_wav([], sample_rate=16000)
    with pytest.raises(ErrorTranscripcion, match="vacío"):
        extraer_pcm_wav(wav_sin_frames)


class _FakeInputStream:
    def __init__(self) -> None:
        self.chunks: list[bytes] = []
        self.ended = False

    async def send_audio_event(self, audio_chunk: bytes) -> None:
        self.chunks.append(audio_chunk)

    async def end_stream(self) -> None:
        self.ended = True


class _FakeOutputStream:
    def __init__(self, eventos: list[object]) -> None:
        self._eventos = eventos

    def __aiter__(self):
        async def _gen():
            for ev in self._eventos:
                yield ev

        return _gen()


def _evento_transcripcion(resultados: list[tuple[bool, str]]) -> object:
    from amazon_transcribe.model import TranscriptEvent

    items = [
        SimpleNamespace(
            is_partial=parcial,
            alternatives=[SimpleNamespace(transcript=texto)] if texto is not None else [],
        )
        for parcial, texto in resultados
    ]
    return TranscriptEvent(transcript=SimpleNamespace(results=items))


def test_transcriptor_combina_resultados_finales_e_ignora_parciales(monkeypatch):
    input_stream = _FakeInputStream()
    eventos = [
        _evento_transcripcion([(True, "qué diez cate")]),
        _evento_transcripcion([(False, "¿Qué 10 categorías")]),
        _evento_transcripcion([(False, "facturan más?")]),
    ]
    llamadas: list[dict] = []

    class FakeClient:
        async def start_stream_transcription(self, **kwargs):
            llamadas.append(kwargs)
            return SimpleNamespace(
                input_stream=input_stream,
                output_stream=_FakeOutputStream(eventos),
            )

    transcriptor = TranscriptorAudio(region="us-east-2", idioma="es-US")
    monkeypatch.setattr(transcriptor, "_crear_cliente", lambda: FakeClient())

    # Audio > 16 KiB para verificar fragmentación en varios chunks
    wav_bytes = _generar_wav([1000] * 12000, sample_rate=16000)
    texto = transcriptor.transcribir(wav_bytes)

    assert texto == "¿Qué 10 categorías facturan más?"
    assert llamadas == [
        {"language_code": "es-US", "media_sample_rate_hz": 16000, "media_encoding": "pcm"}
    ]
    assert input_stream.ended is True
    assert len(input_stream.chunks) == 2
    assert b"".join(input_stream.chunks) == extraer_pcm_wav(wav_bytes).pcm_mono


def test_transcriptor_error_si_no_hay_voz(monkeypatch):
    class FakeClient:
        async def start_stream_transcription(self, **kwargs):
            return SimpleNamespace(
                input_stream=_FakeInputStream(),
                output_stream=_FakeOutputStream([_evento_transcripcion([(False, "   ")])]),
            )

    transcriptor = TranscriptorAudio(region="us-east-2")
    monkeypatch.setattr(transcriptor, "_crear_cliente", lambda: FakeClient())

    wav_bytes = _generar_wav([0] * 1000, sample_rate=16000)
    with pytest.raises(ErrorTranscripcion, match="No se detectó voz"):
        transcriptor.transcribir(wav_bytes)


def test_transcriptor_mapea_errores_aws_y_timeout(monkeypatch):
    class AccessDeniedException(Exception):
        pass

    class FakeClientDenied:
        async def start_stream_transcription(self, **kwargs):
            raise AccessDeniedException("User is not authorized")

    transcriptor = TranscriptorAudio(region="us-east-2")
    monkeypatch.setattr(transcriptor, "_crear_cliente", lambda: FakeClientDenied())

    wav_bytes = _generar_wav([100] * 500, sample_rate=16000)
    with pytest.raises(ErrorTranscripcion, match="No hay permisos configurados"):
        transcriptor.transcribir(wav_bytes)

    class FakeClientSlow:
        async def start_stream_transcription(self, **kwargs):
            await asyncio.sleep(0.2)
            return SimpleNamespace(
                input_stream=_FakeInputStream(),
                output_stream=_FakeOutputStream([]),
            )

    transcriptor_rapido = TranscriptorAudio(region="us-east-2", timeout_s=0.01)
    monkeypatch.setattr(transcriptor_rapido, "_crear_cliente", lambda: FakeClientSlow())
    with pytest.raises(ErrorTranscripcion, match="tardó demasiado"):
        transcriptor_rapido.transcribir(wav_bytes)


def test_config_carga_idioma_transcribe(monkeypatch):
    monkeypatch.delenv("IA_TRANSCRIBE_IDIOMA", raising=False)
    assert mod_config.cargar().transcribe_idioma == "es-US"

    monkeypatch.setenv("IA_TRANSCRIBE_IDIOMA", "es-ES")
    assert mod_config.cargar().transcribe_idioma == "es-ES"


def test_decodificar_evento_barra_texto_audio_e_invalidos():
    import base64
    from pathlib import Path
    from nucleo.barra_chat import EventoBarraChat, decodificar_evento_barra

    ev_txt = decodificar_evento_barra({"id": "e1", "tipo": "texto", "texto": "  hola olist  "})
    assert ev_txt == EventoBarraChat(evento_id="e1", tipo="texto", texto="hola olist")

    wav_bytes = _generar_wav([100, -100, 200], sample_rate=16000)
    b64 = base64.b64encode(wav_bytes).decode("ascii")
    ev_aud = decodificar_evento_barra({"id": "e2", "tipo": "audio", "audio_b64": b64})
    assert ev_aud == EventoBarraChat(evento_id="e2", tipo="audio", audio_bytes=wav_bytes)

    assert decodificar_evento_barra(None) is None
    assert decodificar_evento_barra({"id": "", "tipo": "texto", "texto": "hola"}) is None
    assert decodificar_evento_barra({"id": "e3", "tipo": "texto", "texto": "   "}) is None
    assert decodificar_evento_barra({"id": "e4", "tipo": "otro"}) is None
    assert decodificar_evento_barra({"id": "e5", "tipo": "audio", "audio_b64": "no-es-base64!!!"}) is None
    assert decodificar_evento_barra({"id": "e6", "tipo": "audio", "audio_b64": ""}) is None

    frontend_html = Path(__file__).resolve().parent.parent / "nucleo" / "barra_chat" / "frontend" / "index.html"
    assert frontend_html.is_file()
    html = frontend_html.read_text(encoding="utf-8")
    assert "streamlit:componentReady" in html
    assert "streamlit:setComponentValue" in html

