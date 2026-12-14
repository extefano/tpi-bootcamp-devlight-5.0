"""Tests de módulos de infraestructura: Limitador, Config, DB solo lectura y ClienteLLM."""

from __future__ import annotations

import datetime as dt
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import UUID

import pytest
from botocore.exceptions import BotoCoreError, ClientError

from nucleo import config as mod_config
from nucleo import db as mod_db
from nucleo import limites as mod_limites
from nucleo import llm as mod_llm


# --- Limitador (nucleo/limites.py) ---


def test_limitador_por_minuto_aisla_sesiones_y_expira_ventana(monkeypatch):
    reloj = {"t": 1000.0}
    monkeypatch.setattr(mod_limites.time, "monotonic", lambda: reloj["t"])
    lim = mod_limites.Limitador(por_minuto=2, tope_diario=10)

    assert lim.permitir("s1") == (True, "")
    assert lim.permitir("s1") == (True, "")
    ok, msg = lim.permitir("s1")
    assert ok is False and "Máximo 2 preguntas por minuto" in msg

    # Otra sesión no debe verse bloqueada por s1
    assert lim.permitir("s2") == (True, "")

    # Tras superar los 60 segundos, s1 vuelve a tener cupo
    reloj["t"] = 1061.0
    assert lim.permitir("s1") == (True, "")


def test_limitador_tope_diario_y_reinicio_al_cambiar_de_dia(monkeypatch):
    hoy = {"d": dt.date(2026, 12, 14)}

    class FakeDate(dt.date):
        @classmethod
        def today(cls):
            return hoy["d"]

    monkeypatch.setattr(mod_limites, "date", FakeDate)
    lim = mod_limites.Limitador(por_minuto=10, tope_diario=2)

    assert lim.permitir("s1")[0] is True
    assert lim.permitir("s2")[0] is True
    ok, msg = lim.permitir("s3")
    assert ok is False and "tope diario" in msg

    # Al cambiar de día el contador global se reinicia
    hoy["d"] = dt.date(2026, 12, 15)
    assert lim.permitir("s3") == (True, "")


# --- Config (nucleo/config.py) ---


def test_config_cargar_defaults_y_escapado_de_clave_en_dsn(monkeypatch):
    for var in (
        "IA_DB_USER",
        "IA_DB_PASSWORD",
        "IA_DB_HOST",
        "IA_DB_PORT",
        "IA_DB_NAME",
        "IA_METABASE_DB_NAME",
        "BEDROCK_MODEL_ID",
        "AWS_DEFAULT_REGION",
        "IA_MAX_FILAS",
        "IA_TIMEOUT_S",
        "IA_MAX_REINTENTOS",
        "IA_PREGUNTAS_POR_MINUTO",
        "IA_TOPE_DIARIO",
        "IA_LOG_DIR",
    ):
        monkeypatch.delenv(var, raising=False)

    monkeypatch.setenv("IA_DB_PASSWORD", "p@ss:w/rd#100%")
    cfg = mod_config.cargar()

    assert cfg.dsn_dw == "postgresql://ia_ro:p%40ss%3Aw%2Frd%23100%25@postgres-dw:5432/olist_dw?application_name=asistente_ia"
    assert cfg.dsn_metabase.endswith("/metabase_app?application_name=asistente_ia")
    assert cfg.max_filas == 500
    assert cfg.timeout_s == 15
    assert cfg.max_reintentos == 2
    assert cfg.preguntas_por_minuto == 6
    assert cfg.tope_diario == 400


# --- DB solo lectura (nucleo/db.py) ---


def test_db_normalizar_tipos_postgres():
    assert mod_db._normalizar(Decimal("123.45")) == 123.45
    assert isinstance(mod_db._normalizar(Decimal("123.45")), float)
    assert mod_db._normalizar(dt.date(2018, 7, 1)) == "2018-07-01"
    assert mod_db._normalizar(dt.datetime(2018, 7, 1, 14, 30)) == "2018-07-01T14:30:00"
    assert mod_db._normalizar("SP") == "SP"
    assert mod_db._normalizar(None) is None


def test_ejecutar_select_usa_read_only_timeout_rollback_y_detecta_truncado(monkeypatch):
    class FakeCursor:
        def __init__(self, desc, rows):
            self.description = desc
            self._rows = rows
            self.executed = []

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, sql, params=None):
            self.executed.append((sql, params))

        def fetchmany(self, n):
            return self._rows[:n]

    class FakeConn:
        def __init__(self, cursor):
            self._cursor = cursor
            self.read_only = False
            self.rollbacks = 0

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def cursor(self):
            return self._cursor

        def rollback(self):
            self.rollbacks += 1

    # Caso truncado (3 filas devueltas con max_filas=2)
    cur = FakeCursor(
        [SimpleNamespace(name="fecha"), SimpleNamespace(name="monto")],
        [
            (dt.date(2018, 1, 1), Decimal("10.50")),
            (dt.date(2018, 2, 1), Decimal("20.00")),
            (dt.date(2018, 3, 1), Decimal("30.00")),
        ],
    )
    conn = FakeConn(cur)
    monkeypatch.setattr(mod_db.psycopg, "connect", lambda *a, **kw: conn)

    cols, filas, truncado = mod_db.ejecutar_select("dsn", "SELECT 1", timeout_s=15, max_filas=2)
    assert conn.read_only is True
    assert conn.rollbacks == 1
    assert cur.executed[0] == ("SELECT set_config('statement_timeout', %s, true)", ("15s",))
    assert cols == ["fecha", "monto"]
    assert filas == [("2018-01-01", 10.5), ("2018-02-01", 20.0)]
    assert truncado is True

    # Caso sin description (sentencia sin filas)
    cur_vacio = FakeCursor(None, [])
    conn_vacio = FakeConn(cur_vacio)
    monkeypatch.setattr(mod_db.psycopg, "connect", lambda *a, **kw: conn_vacio)
    assert mod_db.ejecutar_select("dsn", "SELECT 1", timeout_s=10, max_filas=5) == ([], [], False)
    assert conn_vacio.rollbacks == 1


def test_tableros_publicos_usa_read_only_y_normaliza_campos(monkeypatch):
    uid = UUID("12345678-1234-5678-1234-567812345678")

    class FakeConn:
        def __init__(self):
            self.read_only = False

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

        def execute(self, sql):
            assert "public.report_dashboard" in sql
            return SimpleNamespace(
                fetchall=lambda: [(1, "Ventas", None, uid), (2, "Logística", "Tiempos", "abc-def")]
            )

    conn = FakeConn()
    monkeypatch.setattr(mod_db.psycopg, "connect", lambda *a, **kw: conn)
    tableros = mod_db.tableros_publicos("dsn_mb")
    assert conn.read_only is True
    assert tableros == [
        {"id": 1, "nombre": "Ventas", "descripcion": "", "uuid": str(uid)},
        {"id": 2, "nombre": "Logística", "descripcion": "Tiempos", "uuid": "abc-def"},
    ]


# --- ClienteLLM (nucleo/llm.py) ---


def test_cliente_llm_parsea_respuesta_y_traduce_errores_bedrock(monkeypatch):
    fake_boto = MagicMock()
    monkeypatch.setattr(mod_llm.boto3, "client", lambda *a, **kw: fake_boto)
    cli = mod_llm.ClienteLLM("nova-test", "us-east-2")

    # Respuesta exitosa con toolUse
    fake_boto.converse.return_value = {
        "stopReason": "tool_use",
        "output": {
            "message": {
                "content": [
                    {"text": "pensando"},
                    {"toolUse": {"toolUseId": "u1", "name": "responder", "input": {"tipo": "consulta"}}},
                ]
            }
        },
        "usage": {"inputTokens": 123, "outputTokens": 45},
    }
    resp = cli.conversar("sys", [{"role": "user", "content": [{"text": "hola"}]}], mod_llm.HERRAMIENTA_RESPONDER)
    assert resp.stop_reason == "tool_use"
    assert resp.tool_use["toolUseId"] == "u1"
    assert (resp.tokens_in, resp.tokens_out) == (123, 45)

    # Errores conocidos de Bedrock -> mensajes amigables específicos
    for codigo, fragmento in (
        ("ThrottlingException", "muchas consultas"),
        ("ModelTimeoutException", "tardó demasiado"),
        ("ServiceUnavailableException", "no está disponible"),
        ("AccessDeniedException", "permisos"),
        ("UnknownWeirdError", "error inesperado"),
    ):
        fake_boto.converse.side_effect = ClientError({"Error": {"Code": codigo, "Message": "raw"}}, "Converse")
        with pytest.raises(mod_llm.ErrorLLM, match=fragmento):
            cli.conversar("sys", [], mod_llm.HERRAMIENTA_RESPONDER)

    # Error de red / SDK (BotoCoreError)
    fake_boto.converse.side_effect = BotoCoreError()
    with pytest.raises(mod_llm.ErrorLLM, match="No se pudo conectar"):
        cli.conversar("sys", [], mod_llm.HERRAMIENTA_RESPONDER)
