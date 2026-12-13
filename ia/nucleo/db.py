"""Acceso a PostgreSQL siempre en transacciones de SOLO LECTURA con tiempo límite.

Esta es la capa de defensa más fuerte: aunque el validador fallara, el rol `ia_ro`
(ver infra/docker/sql/10_rol_ia_ro.sql) y la transacción READ ONLY impiden escribir.
"""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from typing import Any

import psycopg


def _normalizar(valor: Any) -> Any:
    if isinstance(valor, Decimal):
        return float(valor)
    if isinstance(valor, (dt.date, dt.datetime)):
        return valor.isoformat()
    return valor


def ejecutar_select(
    dsn: str, sql: str, *, timeout_s: int, max_filas: int
) -> tuple[list[str], list[tuple[Any, ...]], bool]:
    """Ejecuta un SELECT ya validado. Devuelve (columnas, filas, truncado)."""
    with psycopg.connect(dsn, autocommit=False, connect_timeout=5) as conn:
        conn.read_only = True
        with conn.cursor() as cur:
            cur.execute("SELECT set_config('statement_timeout', %s, true)", (f"{timeout_s}s",))
            cur.execute(sql)  # sin parámetros: psycopg no interpreta '%' del SQL
            if cur.description is None:
                conn.rollback()
                return [], [], False
            columnas = [d.name for d in cur.description]
            filas = cur.fetchmany(max_filas + 1)
        conn.rollback()
    truncado = len(filas) > max_filas
    filas = [tuple(_normalizar(v) for v in fila) for fila in filas[:max_filas]]
    return columnas, filas, truncado


def tableros_publicos(dsn_metabase: str) -> list[dict[str, Any]]:
    """Lista los dashboards de Metabase que tienen enlace público (solo lectura)."""
    sql = (
        # Esquema explícito: el rol ia_ro tiene search_path = gold
        "SELECT id, name, description, public_uuid FROM public.report_dashboard "
        "WHERE public_uuid IS NOT NULL AND archived = false ORDER BY name"
    )
    with psycopg.connect(dsn_metabase, autocommit=True, connect_timeout=5) as conn:
        conn.read_only = True
        rows = conn.execute(sql).fetchall()
    return [
        {"id": r[0], "nombre": r[1], "descripcion": r[2] or "", "uuid": str(r[3])}
        for r in rows
    ]
