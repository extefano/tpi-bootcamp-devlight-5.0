"""Validador de SQL generado por la IA (segunda capa de defensa).

Usa un parser real (sqlglot, dialecto PostgreSQL), no búsqueda de palabras:
  1. Una sola sentencia y de tipo consulta (SELECT / WITH ... SELECT / UNION).
  2. Ningún nodo de escritura o administración en todo el árbol.
  3. Solo tablas y vistas de `gold` (más las CTE definidas en la propia consulta).
  4. Ninguna función de sistema peligrosa.
  5. Reglas de negocio del modelo (issues #2 y #3) para evitar SQL que corre
     pero responde mal.
  6. LIMIT obligatorio (se agrega o se recorta).

Los mensajes de error están pensados para devolverse a la IA y que corrija.
"""

from __future__ import annotations

import sqlglot
from sqlglot import exp
from sqlglot.errors import ParseError

TABLAS_GOLD = {
    "dim_fecha",
    "dim_estado_pedido",
    "dim_metodo_pago",
    "dim_cliente",
    "dim_vendedor",
    "dim_producto",
    "hecho_pedidos",
    "hecho_items_pedido",
    "vw_ventas_mensuales",
    "vw_ventas_por_categoria",
    "vw_desempeno_logistico",
    "vw_metodos_pago_resumen",
}

PREFIJOS_FUNCIONES_PROHIBIDAS = (
    "pg_",
    "lo_",
    "dblink",
    "current_setting",
    "set_config",
    "txid_",
    "query_to_xml",
    "table_to_xml",
    "database_to_xml",
    "inet_",
    "version",
    "copy",
)

# Nodos de escritura / administración (se resuelven por nombre para tolerar versiones).
_NOMBRES_NODOS_PROHIBIDOS = (
    "Insert",
    "Update",
    "Delete",
    "Merge",
    "Drop",
    "Create",
    "Alter",
    "AlterTable",
    "TruncateTable",
    "Command",
    "Copy",
    "Grant",
    "Set",
    "Transaction",
    "Commit",
    "Rollback",
    "Into",
    "LoadData",
    "Use",
)
NODOS_PROHIBIDOS = tuple(
    getattr(exp, n) for n in _NOMBRES_NODOS_PROHIBIDOS if hasattr(exp, n)
)

COLUMNAS_MONTO = {"valor_productos", "total_flete", "precio", "valor_flete", "valor_total_item"}
COLUMNAS_ENTREGA = {
    "dias_aprobacion",
    "dias_despacho_vendedor",
    "dias_transito_correo",
    "dias_entrega_total",
    "dias_demora",
    "es_entrega_tardia",
}
TABLAS_HECHOS = {"hecho_pedidos", "hecho_items_pedido"}


class ErrorValidacion(Exception):
    """La consulta no cumple las reglas; el mensaje se devuelve a la IA."""


def _nombre_funcion(f: exp.Func) -> str:
    if isinstance(f, exp.Anonymous):
        return str(f.name or f.this or "").lower()
    return f.sql_name().lower()


def _tablas_directas(select: exp.Select) -> set[str]:
    """Tablas que aparecen en el FROM/JOIN de este SELECT (sin entrar a subconsultas)."""
    nombres: set[str] = set()
    origenes = []
    frm = select.args.get("from")
    if frm is not None:
        origenes.append(frm.this)
    for join in select.args.get("joins") or []:
        origenes.append(join.this)
    for o in origenes:
        if isinstance(o, exp.Table):
            nombres.add(o.name.lower())
    return nombres


def _reglas_de_negocio(arbol: exp.Expression) -> None:
    columnas = {c.name.lower() for c in arbol.find_all(exp.Column)}
    tablas = {t.name.lower() for t in arbol.find_all(exp.Table)}

    for sel in arbol.find_all(exp.Select):
        if TABLAS_HECHOS <= _tablas_directas(sel):
            raise ErrorValidacion(
                "No unas gold.hecho_pedidos con gold.hecho_items_pedido en el mismo SELECT: "
                "tienen distinta granularidad y duplica montos. Usá una sola tabla de hechos "
                "(pedido: hecho_pedidos; producto/categoría/vendedor: hecho_items_pedido) o "
                "agregá cada una por separado en CTE distintas."
            )

    for avg in arbol.find_all(exp.Avg):
        if any(c.name.lower() == "ratio_flete" for c in avg.find_all(exp.Column)):
            raise ErrorValidacion(
                "No uses AVG(ratio_flete): el peso del flete agregado es "
                "SUM(valor_flete) / NULLIF(SUM(precio), 0)."
            )

    usa_hechos = bool(tablas & TABLAS_HECHOS)
    filtra_estado = bool(columnas & {"es_venta_valida", "es_entregado", "estado_pedido"})

    if usa_hechos and not filtra_estado:
        agrega_montos = any(
            c.name.lower() in COLUMNAS_MONTO
            for agg in arbol.find_all(exp.AggFunc)
            for c in agg.find_all(exp.Column)
        )
        if agrega_montos:
            raise ErrorValidacion(
                "Falta filtrar ventas válidas: uní gold.dim_estado_pedido y filtrá "
                "es_venta_valida = TRUE (o agrupá/filtrá por estado_pedido si la pregunta "
                "pide estados específicos)."
            )
        if columnas & COLUMNAS_ENTREGA:
            raise ErrorValidacion(
                "Las métricas de entrega (dias_*, es_entrega_tardia) solo tienen sentido en "
                "pedidos entregados: uní gold.dim_estado_pedido y filtrá es_entregado = TRUE."
            )


def _aplicar_limite(arbol: exp.Expression, max_filas: int) -> exp.Expression:
    if isinstance(arbol, exp.Select):
        limite = arbol.args.get("limit")
        if limite is None:
            return arbol.limit(max_filas)
        valor = limite.expression
        if isinstance(valor, exp.Literal) and valor.is_int and int(valor.this) <= max_filas:
            return arbol
        return arbol.limit(max_filas)
    # UNION / INTERSECT / EXCEPT: se envuelve en una subconsulta
    return exp.select("*").from_(arbol.subquery("resultado")).limit(max_filas)


def validar(sql: str, max_filas: int = 500) -> str:
    """Valida y normaliza el SQL. Devuelve el SQL final o lanza ErrorValidacion."""
    texto = (sql or "").strip().rstrip(";").strip()
    if not texto:
        raise ErrorValidacion("La consulta está vacía.")

    try:
        sentencias = [s for s in sqlglot.parse(texto, read="postgres") if s is not None]
    except ParseError as e:
        raise ErrorValidacion(f"SQL inválido para PostgreSQL: {str(e).splitlines()[0]}") from e

    if len(sentencias) != 1:
        raise ErrorValidacion("Enviá exactamente UNA sentencia SQL (sin ';' intermedios).")
    arbol = sentencias[0]

    if not isinstance(arbol, exp.Query):
        raise ErrorValidacion("Solo se permiten consultas de lectura (SELECT o WITH ... SELECT).")
    for nodo in NODOS_PROHIBIDOS:
        if arbol.find(nodo) is not None:
            raise ErrorValidacion(
                f"Operación no permitida ({nodo.__name__}). Solo lectura sobre gold."
            )
    for lock in arbol.find_all(exp.Lock):
        raise ErrorValidacion("No se permite FOR UPDATE / FOR SHARE.")

    nombres_cte = {cte.alias_or_name.lower() for cte in arbol.find_all(exp.CTE)}
    for tabla in arbol.find_all(exp.Table):
        nombre = tabla.name.lower()
        esquema = (tabla.db or "").lower()
        if not esquema and nombre in nombres_cte:
            continue
        if esquema != "gold" or nombre not in TABLAS_GOLD:
            mostrado = tabla.sql(dialect="postgres") or "(función como tabla)"
            raise ErrorValidacion(
                f"Tabla no permitida: {mostrado}. Usá solo tablas/vistas de gold, "
                "calificadas como gold.<tabla>."
            )

    for funcion in arbol.find_all(exp.Func):
        nombre = _nombre_funcion(funcion)
        if any(nombre.startswith(p) for p in PREFIJOS_FUNCIONES_PROHIBIDAS):
            raise ErrorValidacion(f"Función no permitida: {nombre}.")

    _reglas_de_negocio(arbol)
    return _aplicar_limite(arbol, max_filas).sql(dialect="postgres", pretty=True)
