# Planteo Analítico y Consultas OLAP — Marketplace Olist (`gold`)

Documento actualizado al **modelo OLAP definitivo** (`8 tablas · 9 relaciones 1:N`) cargado por el pipeline Python ([orchestrator.py](../scripts/orchestrator.py) → `step1_load_bronze.py` → `step2_clean_silver.py` → `step3_transform_gold.py`) sobre el esquema `gold` del PostgreSQL DW en Docker/EC2, listo para **Metabase**.

---

## 1. Modelo Dimensional Definitivo (`schema: gold`)

Constelación de **2 tablas de hechos** y **6 dimensiones** (3 compartidas + 3 específicas), sin duplicar métricas de pedido en la tabla de ítems:

- **Hechos (2):**
  - `gold.hecho_pedidos` (`99,441` filas · grano pedido): `valor_productos`, `total_flete`, `max_cuotas`, `uso_voucher`, `puntaje_resena_promedio`, `es_resena_negativa`, `dias_aprobacion`, `dias_despacho_vendedor`, `dias_transito_correo`, `dias_entrega_total`, `dias_demora`, `es_entrega_tardia`, `es_multivendedor`, `es_primer_pedido`.
  - `gold.hecho_items_pedido` (`112,650` filas · grano ítem): `precio`, `valor_flete`, `valor_total_item`, `ratio_flete`, `despacho_en_termino`.
- **Dimensiones compartidas (3):**
  - `gold.dim_fecha` (`es_mes_completo`: ene 2017 – jul 2018).
  - `gold.dim_estado_pedido` (filtro oficial GMV: `es_venta_valida = TRUE`, más `es_entregado`).
  - `gold.dim_cliente` (grano `id_cliente_unico`, `estado`, `region`, `primera_compra_fecha`, `elegible_recompra` <= mar 2018, `es_cliente_recurrente`, atributos de primera compra).
- **Dimensiones específicas (3):**
  - `gold.dim_metodo_pago` (incluye fila `0 = Sin pago`, `metodo_pago`, `rango_cuotas`).
  - `gold.dim_vendedor` (`estado`, `region`).
  - `gold.dim_producto` (`categoria`, `peso_g`).

---

## 2. Consultas SQL de referencia para Metabase (`schema: gold`)

### Nivel 1 — Ventas y Diagnóstico Comercial

#### a) Evolución mensual de GMV, ticket promedio y ratio de flete (meses completos)
```sql
SELECT
    df.anio_mes,
    COUNT(*)                                                                 AS total_pedidos,
    SUM(hp.valor_productos)                                                  AS valor_productos,
    SUM(hp.total_flete)                                                      AS total_flete,
    SUM(hp.valor_productos + hp.total_flete)                                 AS gmv_total,
    ROUND(SUM(hp.valor_productos + hp.total_flete) / NULLIF(COUNT(*), 0), 2) AS ticket_promedio,
    ROUND(SUM(hp.total_flete) / NULLIF(SUM(hp.valor_productos), 0), 4)       AS ratio_flete_global
FROM gold.hecho_pedidos hp
JOIN gold.dim_fecha df          ON df.fecha_key = hp.fecha_compra_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
  AND df.es_mes_completo = TRUE
GROUP BY df.anio_mes
ORDER BY df.anio_mes;
```

#### b) Top 10 categorías por GMV y cumplimiento de despacho
```sql
SELECT
    dp.categoria,
    COUNT(*)                                                    AS items_vendidos,
    COUNT(DISTINCT hi.id_pedido)                                AS pedidos_distintos,
    SUM(hi.precio)                                              AS valor_productos,
    SUM(hi.valor_flete)                                         AS valor_flete,
    SUM(hi.valor_total_item)                                    AS gmv_total,
    ROUND(SUM(hi.valor_flete) / NULLIF(SUM(hi.precio), 0), 4)   AS ratio_flete_global,
    ROUND(
        100.0 * SUM(CASE WHEN hi.despacho_en_termino THEN 1 ELSE 0 END)
        / NULLIF(COUNT(hi.despacho_en_termino), 0),
        2
    ) AS pct_despacho_en_termino
FROM gold.hecho_items_pedido hi
JOIN gold.dim_producto dp       ON dp.producto_key = hi.producto_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dp.categoria
ORDER BY gmv_total DESC
LIMIT 10;
```

#### c) Top 10 vendedores por GMV y región
```sql
SELECT
    dv.id_vendedor,
    dv.region,
    dv.estado,
    COUNT(*)                     AS cantidad_items,
    COUNT(DISTINCT hi.id_pedido) AS pedidos_distintos,
    SUM(hi.valor_total_item)     AS gmv_total
FROM gold.hecho_items_pedido hi
JOIN gold.dim_vendedor dv       ON dv.vendedor_key = hi.vendedor_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hi.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dv.id_vendedor, dv.region, dv.estado
ORDER BY gmv_total DESC
LIMIT 10;
```

---

### Nivel 2 — Logística y Satisfacción del Cliente

#### d) Impacto de entregas tardías sobre puntaje de reseña y tiempos por región
```sql
SELECT
    dc.region,
    hp.es_entrega_tardia,
    COUNT(*)                                  AS cantidad_pedidos,
    ROUND(AVG(hp.dias_aprobacion), 2)         AS dias_aprobacion_prom,
    ROUND(AVG(hp.dias_despacho_vendedor), 2)  AS dias_despacho_prom,
    ROUND(AVG(hp.dias_transito_correo), 2)    AS dias_transito_prom,
    ROUND(AVG(hp.dias_entrega_total), 2)      AS dias_entrega_total_prom,
    ROUND(AVG(hp.dias_demora), 2)             AS dias_demora_prom,
    ROUND(AVG(hp.puntaje_resena_promedio), 2) AS puntaje_promedio,
    ROUND(
        100.0 * SUM(CASE WHEN hp.es_resena_negativa THEN 1 ELSE 0 END)
        / NULLIF(COUNT(hp.es_resena_negativa), 0),
        2
    ) AS pct_resena_negativa
FROM gold.hecho_pedidos hp
JOIN gold.dim_cliente dc        ON dc.cliente_key = hp.cliente_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_entregado = TRUE
  AND hp.es_entrega_tardia IS NOT NULL
GROUP BY dc.region, hp.es_entrega_tardia
ORDER BY dc.region, hp.es_entrega_tardia;
```

---

### Nivel 3 — Retención, Cohortes y Medios de Pago

#### e) Tasa de recompra en clientes elegibles (primera compra <= mar 2018) según experiencia inicial
```sql
SELECT
    dc.primera_compra_fue_tardia,
    COUNT(*)                                                            AS clientes_elegibles,
    SUM(CASE WHEN dc.es_cliente_recurrente THEN 1 ELSE 0 END)           AS clientes_recurrentes,
    ROUND(
        100.0 * SUM(CASE WHEN dc.es_cliente_recurrente THEN 1 ELSE 0 END)
        / NULLIF(COUNT(*), 0),
        2
    ) AS tasa_recompra_pct,
    ROUND(AVG(dc.puntaje_primera_review), 2)                            AS puntaje_primera_review_prom
FROM gold.dim_cliente dc
WHERE dc.elegible_recompra = TRUE
GROUP BY dc.primera_compra_fue_tardia
ORDER BY dc.primera_compra_fue_tardia;
```

#### f) Distribución de ventas por método de pago y rango de cuotas
```sql
SELECT
    dmp.metodo_pago,
    dmp.rango_cuotas,
    COUNT(*)                                        AS total_pedidos,
    SUM(hp.valor_productos + hp.total_flete)        AS gmv_total,
    ROUND(AVG(hp.max_cuotas), 2)                    AS max_cuotas_promedio,
    SUM(CASE WHEN hp.uso_voucher THEN 1 ELSE 0 END) AS pedidos_con_voucher
FROM gold.hecho_pedidos hp
JOIN gold.dim_metodo_pago dmp   ON dmp.metodo_pago_key = hp.metodo_pago_key
JOIN gold.dim_estado_pedido dep ON dep.estado_pedido_key = hp.estado_pedido_key
WHERE dep.es_venta_valida = TRUE
GROUP BY dmp.metodo_pago, dmp.rango_cuotas
ORDER BY gmv_total DESC;
```
