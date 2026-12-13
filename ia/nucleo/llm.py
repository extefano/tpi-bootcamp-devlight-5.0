"""Cliente de Amazon Bedrock (Converse API) con salida estructurada vía herramienta obligatoria."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import boto3
from botocore.config import Config as BotoConfig
from botocore.exceptions import BotoCoreError, ClientError


class ErrorLLM(Exception):
    """Error controlado al invocar Amazon Bedrock (mensaje listo para el usuario)."""


_MENSAJES_BEDROCK: dict[str, str] = {
    "ThrottlingException": (
        "El servicio de IA está recibiendo muchas consultas en este momento. "
        "Esperá unos segundos y volvé a intentar."
    ),
    "ModelTimeoutException": (
        "La consulta tardó demasiado en procesarse. Probá con una pregunta más específica."
    ),
    "ServiceUnavailableException": (
        "El servicio de Amazon Bedrock no está disponible temporalmente. Intentá de nuevo en unos momentos."
    ),
    "AccessDeniedException": (
        "No hay permisos configurados para invocar el modelo de IA en este entorno."
    ),
}

HERRAMIENTA_RESPONDER: dict[str, Any] = {
    "toolSpec": {
        "name": "responder",
        "description": (
            "Única forma de responder. Devuelve una consulta SQL de solo lectura sobre gold, "
            "o pide una aclaración, o indica que la pregunta está fuera del alcance de los datos."
        ),
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "tipo": {"type": "string", "enum": ["consulta", "aclaracion", "fuera_de_alcance"]},
                    "sql": {"type": "string", "description": "Solo si tipo=consulta. Un único SELECT de PostgreSQL sobre gold."},
                    "explicacion": {"type": "string", "description": "Qué calcula la consulta, en una o dos oraciones."},
                    "supuestos": {"type": "array", "items": {"type": "string"}, "description": "Filtros, definición de métricas y período usados."},
                    "pregunta_aclaracion": {"type": "string", "description": "Solo si tipo=aclaracion."},
                    "motivo": {"type": "string", "description": "Solo si tipo=fuera_de_alcance."},
                },
                "required": ["tipo", "explicacion"],
            }
        },
    }
}

HERRAMIENTA_REDACTAR: dict[str, Any] = {
    "toolSpec": {
        "name": "redactar",
        "description": "Devuelve la respuesta en lenguaje natural y la sugerencia de gráfico.",
        "inputSchema": {
            "json": {
                "type": "object",
                "properties": {
                    "respuesta": {"type": "string", "description": "2 a 4 oraciones en español usando solo números de la tabla."},
                    "grafico": {
                        "type": "object",
                        "properties": {
                            "tipo": {"type": "string", "enum": ["barras", "lineas", "ninguno"]},
                            "x": {"type": "string", "description": "Columna del eje X (categoría o tiempo)."},
                            "y": {"type": "array", "items": {"type": "string"}, "description": "1 o 2 columnas numéricas."},
                        },
                        "required": ["tipo"],
                    },
                },
                "required": ["respuesta", "grafico"],
            }
        },
    }
}


@dataclass
class RespuestaLLM:
    contenido: list[dict[str, Any]]
    tool_use: dict[str, Any] | None
    tokens_in: int = 0
    tokens_out: int = 0
    stop_reason: str = ""
    extra: dict[str, Any] = field(default_factory=dict)


class ClienteLLM:
    def __init__(self, model_id: str, region: str) -> None:
        self.model_id = model_id
        self._cliente = boto3.client(
            "bedrock-runtime",
            region_name=region,
            config=BotoConfig(read_timeout=60, connect_timeout=10, retries={"max_attempts": 3, "mode": "adaptive"}),
        )

    def conversar(
        self,
        sistema: str,
        mensajes: list[dict[str, Any]],
        herramienta: dict[str, Any],
        max_tokens: int = 1500,
    ) -> RespuestaLLM:
        try:
            r = self._cliente.converse(
                modelId=self.model_id,
                system=[{"text": sistema}],
                messages=mensajes,
                toolConfig={"tools": [herramienta], "toolChoice": {"any": {}}},
                inferenceConfig={"temperature": 0, "maxTokens": max_tokens},
            )
        except ClientError as exc:
            codigo = (exc.response.get("Error") or {}).get("Code", "")
            msg = _MENSAJES_BEDROCK.get(
                codigo,
                "El servicio de IA devolvió un error inesperado. Intentá nuevamente en unos segundos.",
            )
            raise ErrorLLM(msg) from exc
        except BotoCoreError as exc:
            raise ErrorLLM(
                "No se pudo conectar con Amazon Bedrock. Intentá nuevamente en unos segundos."
            ) from exc

        stop_reason = str(r.get("stopReason") or "")
        contenido = r.get("output", {}).get("message", {}).get("content") or []
        tool_use = next((c["toolUse"] for c in contenido if "toolUse" in c), None)
        uso = r.get("usage", {})
        return RespuestaLLM(
            contenido,
            tool_use,
            uso.get("inputTokens", 0),
            uso.get("outputTokens", 0),
            stop_reason=stop_reason,
        )
