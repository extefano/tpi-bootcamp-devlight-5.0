"""Orquestación: pregunta -> IA propone SQL -> validador -> Postgres solo lectura -> redacción anclada.

Si el validador o Postgres rechazan la consulta, el error se devuelve a la IA para que
corrija (hasta `max_reintentos` veces). La IA nunca ejecuta nada por su cuenta.
"""

from __future__ import annotations

import json
import os
import time
from collections import OrderedDict
from dataclasses import asdict, dataclass, field, replace
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
import threading
from typing import Any

import psycopg

from .config import Config
from .db import ejecutar_select
from .llm import HERRAMIENTA_RESPONDER, ClienteLLM, ErrorLLM
from .redaccion import redactar
from .validador import ErrorValidacion, validar

MAX_TURNOS_MEMORIA = 3
CACHE_TTL_S = 86_400
CACHE_MAX_ENTRADAS = 128


@dataclass
class Resultado:
    tipo: str  # consulta | aclaracion | fuera_de_alcance | error
    pregunta: str
    explicacion: str = ""
    supuestos: list[str] = field(default_factory=list)
    sql: str | None = None
    columnas: list[str] = field(default_factory=list)
    filas: list[tuple[Any, ...]] = field(default_factory=list)
    truncado: bool = False
    respuesta: str = ""
    respuesta_validada: bool = True
    grafico: dict[str, Any] | None = None
    intentos: int = 0
    errores_intermedios: list[str] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0
    segundos: float = 0.0
    desde_cache: bool = False


class _CacheRespuestas:
    """Caché LRU en memoria con TTL para preguntas independientes repetidas."""

    def __init__(self, ttl_s: int = CACHE_TTL_S, max_entradas: int = CACHE_MAX_ENTRADAS) -> None:
        self._ttl_s = ttl_s
        self._max_entradas = max_entradas
        self._lock = threading.Lock()
        self._datos: OrderedDict[str, tuple[float, Resultado]] = OrderedDict()

    @staticmethod
    def _clave(pregunta: str) -> str:
        return " ".join(pregunta.strip().lower().split())

    def obtener(self, pregunta: str) -> Resultado | None:
        clave = self._clave(pregunta)
        ahora = time.monotonic()
        with self._lock:
            item = self._datos.get(clave)
            if item is None:
                return None
            expira, res = item
            if ahora > expira:
                del self._datos[clave]
                return None
            self._datos.move_to_end(clave)
            return replace(
                res,
                pregunta=pregunta,
                tokens_in=0,
                tokens_out=0,
                segundos=0.0,
                desde_cache=True,
            )

    def guardar(self, pregunta: str, res: Resultado) -> None:
        clave = self._clave(pregunta)
        expira = time.monotonic() + self._ttl_s
        with self._lock:
            self._datos[clave] = (expira, res)
            self._datos.move_to_end(clave)
            while len(self._datos) > self._max_entradas:
                self._datos.popitem(last=False)

    def limpiar(self) -> None:
        with self._lock:
            self._datos.clear()


_CACHE = _CacheRespuestas()


def obtener_cache(pregunta: str) -> Resultado | None:
    """Devuelve una respuesta cacheada (si existe y está vigente) para preguntas sin historial."""
    return _CACHE.obtener(pregunta)


def limpiar_cache() -> None:
    """Vacía la caché en memoria (útil en tests o tras recargar gold)."""
    _CACHE.limpiar()


@lru_cache(maxsize=1)
def contexto_sistema() -> str:
    return (Path(__file__).with_name("contexto_gold.md")).read_text(encoding="utf-8")


def _mensajes_historial(historial: list[Resultado]) -> list[dict[str, Any]]:
    """Convierte las últimas consultas exitosas en turnos previos (para repreguntas)."""
    mensajes: list[dict[str, Any]] = []
    for r in [h for h in historial if h.tipo == "consulta" and h.sql][-MAX_TURNOS_MEMORIA:]:
        mensajes.append({"role": "user", "content": [{"text": r.pregunta}]})
        mensajes.append(
            {
                "role": "assistant",
                "content": [
                    {
                        "text": f"Consulta usada:\n{r.sql}\nSupuestos: {'; '.join(r.supuestos)}\n"
                        f"Respuesta: {r.respuesta}"
                    }
                ],
            }
        )
    return mensajes


def categorias_repetidas(sql: str, columnas: list[str], filas: list[tuple[Any, ...]]) -> str | None:
    """Control semántico sobre el RESULTADO: en una consulta agregada, la combinación de
    columnas no numéricas (las 'categorías') no debería repetirse. Si se repite, casi
    siempre es un GROUP BY con una columna de más (ej. agrupar por día y mostrar el mes)."""
    if "group by" not in sql.lower() or len(filas) < 2:
        return None
    idx = [
        i
        for i, _ in enumerate(columnas)
        if not all(isinstance(f[i], (int, float)) and not isinstance(f[i], bool) for f in filas if f[i] is not None)
    ]
    if not idx:
        return None
    vistos: dict[tuple[Any, ...], int] = {}
    for f in filas:
        clave = tuple(f[i] for i in idx)
        vistos[clave] = vistos.get(clave, 0) + 1
    repetidas = [(k, n) for k, n in vistos.items() if n > 1]
    if not repetidas:
        return None
    ejemplo, n = repetidas[0]
    nombres = ", ".join(f"{columnas[i]}={v!r}" for i, v in zip(idx, ejemplo))
    return (
        f"El resultado tiene categorías repetidas ({nombres} aparece {n} veces): probablemente "
        "agrupaste por una columna que no mostrás (por ejemplo fecha_key o un id). Agrupá solo por "
        "las columnas que se muestran en el resultado."
    )


def _mensaje_error(exc: Exception) -> str:
    if isinstance(exc, psycopg.Error) and getattr(exc, "diag", None) is not None:
        partes = [exc.diag.message_primary or str(exc)]
        if exc.diag.message_hint:
            partes.append(f"HINT: {exc.diag.message_hint}")
        return "Error de PostgreSQL: " + " ".join(p for p in partes if p)
    return str(exc).strip().splitlines()[0][:400]


def responder(pregunta: str, historial: list[Resultado], cfg: Config, llm: ClienteLLM) -> Resultado:
    t0 = time.monotonic()
    if not historial:
        en_cache = _CACHE.obtener(pregunta)
        if en_cache is not None:
            en_cache.segundos = round(time.monotonic() - t0, 2)
            return en_cache

    res = Resultado(tipo="error", pregunta=pregunta)
    pregunta_envuelta = f"<pregunta_usuario>\n{pregunta}\n</pregunta_usuario>"
    mensajes = _mensajes_historial(historial) + [{"role": "user", "content": [{"text": pregunta_envuelta}]}]

    for intento in range(1, cfg.max_reintentos + 2):
        res.intentos = intento
        try:
            r = llm.conversar(contexto_sistema(), mensajes, HERRAMIENTA_RESPONDER)
        except ErrorLLM as exc:
            res.tipo = "error"
            res.respuesta = str(exc)
            res.errores_intermedios.append(str(exc))
            break
        res.tokens_in += r.tokens_in
        res.tokens_out += r.tokens_out

        if r.stop_reason == "guardrail_intervened":
            res.tipo = "fuera_de_alcance"
            res.respuesta = "La consulta fue bloqueada por las políticas de seguridad del asistente."
            break

        if r.tool_use is None:
            mensajes.append({"role": "assistant", "content": r.contenido})
            aviso = (
                "Tu respuesta se truncó por límite de tokens. Respondé de forma concisa usando la herramienta `responder`."
                if r.stop_reason == "max_tokens"
                else "Respondé usando la herramienta `responder`."
            )
            mensajes.append({"role": "user", "content": [{"text": aviso}]})
            continue

        entrada = r.tool_use.get("input") or {}
        tipo = entrada.get("tipo")
        res.explicacion = str(entrada.get("explicacion", ""))
        res.supuestos = [str(s) for s in (entrada.get("supuestos") or [])]

        if tipo == "aclaracion":
            res.tipo = "aclaracion"
            res.respuesta = str(entrada.get("pregunta_aclaracion") or res.explicacion)
            break
        if tipo != "consulta":
            res.tipo = "fuera_de_alcance"
            res.respuesta = str(entrada.get("motivo") or res.explicacion)
            break

        try:
            sql_final = validar(str(entrada.get("sql", "")), cfg.max_filas)
            columnas, filas, truncado = ejecutar_select(
                cfg.dsn_dw, sql_final, timeout_s=cfg.timeout_s, max_filas=cfg.max_filas
            )
            problema = categorias_repetidas(sql_final, columnas, filas)
            if problema:
                raise ErrorValidacion(problema)
        except (ErrorValidacion, psycopg.Error) as exc:
            msg = _mensaje_error(exc)
            res.errores_intermedios.append(msg)
            mensajes.append({"role": "assistant", "content": r.contenido})
            mensajes.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "toolResult": {
                                "toolUseId": r.tool_use["toolUseId"],
                                "status": "error",
                                "content": [{"text": f"La consulta fue rechazada. {msg} Corregila y respondé de nuevo con `responder`."}],
                            }
                        }
                    ],
                }
            )
            continue

        res.tipo = "consulta"
        res.sql, res.columnas, res.filas, res.truncado = sql_final, columnas, filas, truncado
        try:
            texto, grafico, tin, tout, ok = redactar(llm, pregunta, res.supuestos, columnas, filas, truncado)
        except ErrorLLM as exc:
            res.errores_intermedios.append(str(exc))
            texto, grafico, tin, tout, ok = (
                res.explicacion or f"Consulta ejecutada correctamente ({len(filas)} filas).",
                None,
                0,
                0,
                False,
            )
        res.respuesta, res.grafico, res.respuesta_validada = texto, grafico, ok
        res.tokens_in += tin
        res.tokens_out += tout
        if not historial:
            _CACHE.guardar(pregunta, res)
        break
    else:
        res.tipo = "error"
        res.respuesta = (
            "No pude armar una consulta válida para esa pregunta. Probá reformularla con más detalle "
            "(métrica, período o corte)."
        )

    res.segundos = round(time.monotonic() - t0, 2)
    return res


def registrar(res: Resultado, cfg: Config) -> None:
    """Bitácora JSONL de preguntas (sin datos personales) para auditoría y el informe."""
    try:
        Path(cfg.log_dir).mkdir(parents=True, exist_ok=True)
        fila = asdict(res)
        fila["filas"] = len(res.filas)
        fila["ts"] = datetime.now(timezone.utc).isoformat()
        with open(os.path.join(cfg.log_dir, "consultas.jsonl"), "a", encoding="utf-8") as fh:
            fh.write(json.dumps(fila, ensure_ascii=False, default=str) + "\n")
    except OSError:
        pass
