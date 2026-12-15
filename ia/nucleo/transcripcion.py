"""Cliente de Amazon Transcribe Streaming para convertir audio WAV a texto en español."""

from __future__ import annotations

import asyncio
import hashlib
import io
import wave
from array import array
from dataclasses import dataclass
from typing import Any

from amazon_transcribe.client import TranscribeStreamingClient
from amazon_transcribe.handlers import TranscriptResultStreamHandler
from amazon_transcribe.model import TranscriptEvent

_CHUNK_BYTES = 16 * 1024  # 16 KiB por evento (límite de AWS Transcribe: 32 KiB)
_MIN_SAMPLE_RATE = 8000
_MAX_SAMPLE_RATE = 48000

_MENSAJES_ERROR: dict[str, str] = {
    "AccessDeniedException": (
        "No hay permisos configurados para transcribir audio con Amazon Transcribe en este entorno."
    ),
    "UnrecognizedClientException": (
        "No hay credenciales válidas configuradas para invocar Amazon Transcribe."
    ),
    "NoCredentialsError": (
        "No hay credenciales de AWS disponibles para transcribir audio."
    ),
    "LimitExceededException": (
        "El servicio de transcripción está recibiendo muchas solicitudes. "
        "Esperá unos segundos y volvé a intentar."
    ),
    "ThrottlingException": (
        "El servicio de transcripción está recibiendo muchas solicitudes. "
        "Esperá unos segundos y volvé a intentar."
    ),
    "BadRequestException": (
        "No se pudo procesar el formato del audio grabado. Intentá grabar nuevamente."
    ),
    "ServiceUnavailableException": (
        "Amazon Transcribe no está disponible temporalmente. Intentá de nuevo en unos momentos."
    ),
}


class ErrorTranscripcion(Exception):
    """Error controlado al leer o transcribir audio (mensaje listo para el usuario)."""


@dataclass(frozen=True)
class AudioPCM:
    pcm_mono: bytes
    sample_rate: int
    duracion_s: float


def huella_audio(audio_bytes: bytes) -> str:
    """Devuelve un identificador estable del audio para evitar reprocesarlo en reruns."""
    return hashlib.sha256(audio_bytes).hexdigest()


def _a_mono_16bit(pcm: bytes, canales: int) -> bytes:
    """Convierte PCM signed 16-bit interleaved de N canales a mono promediando canales."""
    if canales <= 1:
        return pcm
    muestras = array("h")
    muestras.frombytes(pcm)
    total_frames = len(muestras) // canales
    mono = array("h", (sum(muestras[i * canales : (i + 1) * canales]) // canales for i in range(total_frames)))
    return mono.tobytes()


def extraer_pcm_wav(audio_bytes: bytes) -> AudioPCM:
    """Lee un WAV PCM 16-bit (como el que entrega st.audio_input) y lo normaliza a mono."""
    if not audio_bytes:
        raise ErrorTranscripcion("El audio grabado está vacío. Intentá grabar tu pregunta nuevamente.")

    try:
        with wave.open(io.BytesIO(audio_bytes), "rb") as wav:
            canales = wav.getnchannels()
            sampwidth = wav.getsampwidth()
            sample_rate = wav.getframerate()
            n_frames = wav.getnframes()
            pcm = wav.readframes(n_frames)
    except (wave.Error, EOFError) as exc:
        raise ErrorTranscripcion("El formato de audio no es un WAV válido. Intentá grabar nuevamente.") from exc

    if sampwidth != 2:
        raise ErrorTranscripcion("El audio debe estar en formato PCM de 16 bits.")
    if canales < 1:
        raise ErrorTranscripcion("El audio grabado no contiene canales válidos.")
    if not (_MIN_SAMPLE_RATE <= sample_rate <= _MAX_SAMPLE_RATE):
        raise ErrorTranscripcion(
            f"La frecuencia de muestreo del audio ({sample_rate} Hz) no es compatible con Amazon Transcribe."
        )
    if not pcm:
        raise ErrorTranscripcion("El audio grabado está vacío. Intentá grabar tu pregunta nuevamente.")

    pcm_mono = _a_mono_16bit(pcm, canales)
    duracion_s = len(pcm_mono) / (sample_rate * 2)
    return AudioPCM(pcm_mono=pcm_mono, sample_rate=sample_rate, duracion_s=duracion_s)


class _RecolectorTranscripcion(TranscriptResultStreamHandler):
    def __init__(self, output_stream: Any) -> None:
        super().__init__(output_stream)
        self.fragmentos: list[str] = []

    async def handle_transcript_event(self, transcript_event: TranscriptEvent) -> None:
        for resultado in transcript_event.transcript.results:
            if resultado.is_partial:
                continue
            if resultado.alternatives:
                texto = (resultado.alternatives[0].transcript or "").strip()
                if texto:
                    self.fragmentos.append(texto)


def _mensaje_error_aws(exc: Exception) -> str:
    nombre = type(exc).__name__
    if nombre in _MENSAJES_ERROR:
        return _MENSAJES_ERROR[nombre]
    detalle = str(exc)
    for clave, mensaje in _MENSAJES_ERROR.items():
        if clave in detalle:
            return mensaje
    return "No se pudo transcribir el audio en este momento. Intentá nuevamente en unos segundos."


class TranscriptorAudio:
    """Transcribe audios WAV usando Amazon Transcribe Streaming en la región configurada."""

    def __init__(self, region: str, idioma: str = "es-US", timeout_s: float = 45.0) -> None:
        self.region = region
        self.idioma = idioma
        self.timeout_s = timeout_s

    def _crear_cliente(self) -> TranscribeStreamingClient:
        return TranscribeStreamingClient(region=self.region)

    async def _transcribir_async(self, audio: AudioPCM) -> str:
        cliente = self._crear_cliente()
        stream = await cliente.start_stream_transcription(
            language_code=self.idioma,
            media_sample_rate_hz=audio.sample_rate,
            media_encoding="pcm",
        )

        async def _enviar_audio() -> None:
            for i in range(0, len(audio.pcm_mono), _CHUNK_BYTES):
                await stream.input_stream.send_audio_event(audio_chunk=audio.pcm_mono[i : i + _CHUNK_BYTES])
            await stream.input_stream.end_stream()

        recolector = _RecolectorTranscripcion(stream.output_stream)
        await asyncio.gather(_enviar_audio(), recolector.handle_events())
        return " ".join(recolector.fragmentos).strip()

    def transcribir(self, audio_bytes: bytes) -> str:
        """Convierte bytes WAV en una pregunta en texto plano."""
        audio = extraer_pcm_wav(audio_bytes)
        try:
            texto = asyncio.run(asyncio.wait_for(self._transcribir_async(audio), timeout=self.timeout_s))
        except asyncio.TimeoutError as exc:
            raise ErrorTranscripcion(
                "La transcripción tardó demasiado en responder. Intentá nuevamente."
            ) from exc
        except ErrorTranscripcion:
            raise
        except Exception as exc:
            raise ErrorTranscripcion(_mensaje_error_aws(exc)) from exc

        if not texto:
            raise ErrorTranscripcion(
                "No se detectó voz en el audio grabado. Hablá cerca del micrófono e intentá nuevamente."
            )
        return texto
