"""Redacción de la respuesta anclada a los datos (anti "slop").

La IA redacta usando SOLO números presentes en el resultado. Si menciona un número
que no está en la tabla, se le pide corregir una vez y, si insiste, se descarta su texto
y se usa un resumen determinista.
"""

from __future__ import annotations

import csv
import io
import re
from typing import Any

from .llm import HERRAMIENTA_REDACTAR, ClienteLLM

SISTEMA_REDACCION = """Sos un analista de datos que explica resultados de una consulta a personas de negocio.
Reglas:
- Respondé llamando a la herramienta `redactar`.
- 2 a 4 oraciones en español, claras y directas.
- Unidades: "R$" SOLO para montos (facturación, ventas, precio, flete, ticket). Días, porcentajes, puntajes y cantidades van sin R$ (ej. "2,85 días", "54,56 %", "4,16 puntos", "6.421 pedidos").
- Usá SOLO números que aparecen en la tabla. Podés redondearlos (0 a 2 decimales) y usar separador de miles. NO calcules números nuevos: ni sumas, ni diferencias, ni porcentajes, ni promedios propios.
- No inventes causas ni contexto que no esté en los datos. Si el resultado está vacío, decilo.
- Gráfico: elegí `x` (columna de categoría o de tiempo) e `y` (1 o 2 columnas numéricas) entre las columnas de la tabla. Usá 'lineas' si x es temporal (anio_mes, fecha, mes, anio), 'barras' si es categórica, y 'ninguno' si hay una sola fila o no aporta."""

_NUMERO = re.compile(r"(?<![\w])-?\d[\d.,]*\d|(?<![\w])-?\d")


def _candidatos(token: str) -> set[tuple[float, int]]:
    """Interpreta un número escrito (497.971 / 4,16 / 1,234.5) como (valor, decimales)."""
    token = token.strip(".,")
    out: set[tuple[float, int]] = set()
    for miles, decimal in ((".", ","), (",", ".")):
        t = token.replace(miles, "")
        if t.count(decimal) > 1:
            continue
        dec = len(t.split(decimal)[1]) if decimal in t else 0
        try:
            out.add((float(t.replace(decimal, ".")), dec))
        except ValueError:
            continue
    return out


def numeros_no_respaldados(texto: str, valores: list[float], ignorar: set[float]) -> list[str]:
    """Devuelve los números del texto que no coinciden con ningún valor de la tabla."""
    faltantes = []
    for token in _NUMERO.findall(texto):
        ok = False
        for num, dec in _candidatos(token):
            if num in ignorar or (dec == 0 and 0 <= num <= 12):
                ok = True
                break
            tolerancia = 0.5 * 10 ** (-dec) + 1e-9
            for v in valores:
                if abs(v - num) <= tolerancia or abs(v * 100 - num) <= tolerancia:
                    ok = True
                    break
            if ok:
                break
        if not ok:
            faltantes.append(token)
    return faltantes


def _valores_numericos(filas: list[tuple[Any, ...]]) -> list[float]:
    vals: list[float] = []
    for fila in filas:
        for v in fila:
            if isinstance(v, bool):
                continue
            if isinstance(v, (int, float)):
                vals.append(float(v))
            elif isinstance(v, str):
                try:
                    vals.append(float(v[:4]))  # años de fechas / anio_mes
                except ValueError:
                    pass
    return vals


def _a_csv(columnas: list[str], filas: list[tuple[Any, ...]], limite: int = 60) -> str:
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(columnas)
    for fila in filas[:limite]:
        w.writerow(fila)
    return buf.getvalue()


def _es_numerica(columnas: list[str], filas: list[tuple[Any, ...]], col: str) -> bool:
    i = columnas.index(col)
    valores = [f[i] for f in filas if f[i] is not None]
    return bool(valores) and all(isinstance(v, (int, float)) and not isinstance(v, bool) for v in valores)


def grafico_seguro(sugerido: dict[str, Any] | None, columnas: list[str], filas: list[tuple[Any, ...]]) -> dict[str, Any] | None:
    """Valida la sugerencia de gráfico; si no sirve, aplica una heurística."""
    if len(filas) < 2 or not columnas:
        return None
    numericas = [c for c in columnas if _es_numerica(columnas, filas, c)]
    categoricas = [c for c in columnas if c not in numericas]
    if sugerido and sugerido.get("tipo") in ("barras", "lineas"):
        x = sugerido.get("x")
        ys = [y for y in (sugerido.get("y") or []) if y in numericas and y != x][:2]
        if x in columnas and ys:
            return {"tipo": sugerido["tipo"], "x": x, "y": ys}
    if sugerido and sugerido.get("tipo") == "ninguno":
        return None
    if categoricas and numericas:
        x = categoricas[0]
        temporal = any(k in x for k in ("anio_mes", "fecha", "mes", "anio", "trimestre"))
        return {"tipo": "lineas" if temporal else "barras", "x": x, "y": numericas[:1]}
    return None


def resumen_determinista(columnas: list[str], filas: list[tuple[Any, ...]], truncado: bool) -> str:
    if not filas:
        return "La consulta no devolvió filas para esa pregunta."
    extra = " (se muestran las primeras filas)" if truncado else ""
    return f"La consulta devolvió {len(filas)} fila(s){extra}. El detalle está en la tabla y el gráfico de abajo."


def redactar(
    llm: ClienteLLM,
    pregunta: str,
    supuestos: list[str],
    columnas: list[str],
    filas: list[tuple[Any, ...]],
    truncado: bool,
) -> tuple[str, dict[str, Any] | None, int, int, bool]:
    """Devuelve (texto, grafico, tokens_in, tokens_out, texto_fue_validado)."""
    if not filas:
        return resumen_determinista(columnas, filas, truncado), None, 0, 0, True

    valores = _valores_numericos(filas) + [float(len(filas))]
    ignorar = {float(n) for t in _NUMERO.findall(pregunta) for n, _ in _candidatos(t)}
    ignorar |= {2016.0, 2017.0, 2018.0}

    contenido = (
        f"Pregunta: {pregunta}\n"
        f"Supuestos de la consulta: {'; '.join(supuestos) or 'ninguno'}\n"
        f"Filas totales: {len(filas)}{' (truncado)' if truncado else ''}\n"
        f"Tabla (CSV):\n{_a_csv(columnas, filas)}"
    )
    mensajes: list[dict[str, Any]] = [{"role": "user", "content": [{"text": contenido}]}]
    tin = tout = 0
    sugerido = None
    for _ in range(2):
        r = llm.conversar(SISTEMA_REDACCION, mensajes, HERRAMIENTA_REDACTAR, max_tokens=700)
        tin += r.tokens_in
        tout += r.tokens_out
        if not r.tool_use:
            break
        texto = str(r.tool_use["input"].get("respuesta", "")).strip()
        sugerido = r.tool_use["input"].get("grafico")
        faltantes = numeros_no_respaldados(texto, valores, ignorar)
        if texto and not faltantes:
            return texto, grafico_seguro(sugerido, columnas, filas), tin, tout, True
        mensajes.append({"role": "assistant", "content": r.contenido})
        mensajes.append(
            {
                "role": "user",
                "content": [
                    {
                        "toolResult": {
                            "toolUseId": r.tool_use["toolUseId"],
                            "status": "error",
                            "content": [
                                {
                                    "text": "Usaste números que no están en la tabla: "
                                    + ", ".join(faltantes)
                                    + ". Reescribí usando solo valores de la tabla, sin calcular nuevos."
                                }
                            ],
                        }
                    }
                ],
            }
        )
    return resumen_determinista(columnas, filas, truncado), grafico_seguro(sugerido, columnas, filas), tin, tout, False
