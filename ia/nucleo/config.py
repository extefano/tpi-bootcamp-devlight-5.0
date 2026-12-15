"""Configuración del asistente leída de variables de entorno."""

from __future__ import annotations

import os
from dataclasses import dataclass
from urllib.parse import quote


@dataclass(frozen=True)
class Config:
    dsn_dw: str
    dsn_metabase: str
    model_id: str
    region: str
    max_filas: int
    timeout_s: int
    max_reintentos: int
    preguntas_por_minuto: int
    tope_diario: int
    log_dir: str
    transcribe_idioma: str = "es-US"


def _dsn(db: str) -> str:
    user = os.environ.get("IA_DB_USER", "ia_ro")
    password = quote(os.environ.get("IA_DB_PASSWORD", ""), safe="")
    host = os.environ.get("IA_DB_HOST", "postgres-dw")
    port = os.environ.get("IA_DB_PORT", "5432")
    return f"postgresql://{user}:{password}@{host}:{port}/{db}?application_name=asistente_ia"


def cargar() -> Config:
    return Config(
        dsn_dw=_dsn(os.environ.get("IA_DB_NAME", "olist_dw")),
        dsn_metabase=_dsn(os.environ.get("IA_METABASE_DB_NAME", "metabase_app")),
        model_id=os.environ.get("BEDROCK_MODEL_ID", "us.amazon.nova-2-lite-v1:0"),
        region=os.environ.get("AWS_DEFAULT_REGION", "us-east-2"),
        max_filas=int(os.environ.get("IA_MAX_FILAS", "500")),
        timeout_s=int(os.environ.get("IA_TIMEOUT_S", "15")),
        max_reintentos=int(os.environ.get("IA_MAX_REINTENTOS", "2")),
        preguntas_por_minuto=int(os.environ.get("IA_PREGUNTAS_POR_MINUTO", "6")),
        tope_diario=int(os.environ.get("IA_TOPE_DIARIO", "400")),
        log_dir=os.environ.get("IA_LOG_DIR", "/app/logs"),
        transcribe_idioma=os.environ.get("IA_TRANSCRIBE_IDIOMA", "es-US"),
    )
