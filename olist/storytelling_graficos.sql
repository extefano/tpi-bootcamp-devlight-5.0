-- Consultas para los 9 gráficos de storytelling.md
-- Metabase: New > SQL query > base del DW (esquema gold). Pegar una consulta por pregunta.

-- 1. Ventas y pedidos por mes (Visualización: Combo)
SELECT f.anio_mes,
       SUM(h.valor_productos) AS ventas,
       COUNT(*)               AS pedidos
FROM gold.hecho_pedidos h
JOIN gold.dim_fecha f         ON f.fecha_key = h.fecha_compra_key
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_venta_valida AND f.es_mes_completo AND f.anio >= 2017
GROUP BY f.anio_mes
ORDER BY f.anio_mes;

-- 2. Clientes nuevos vs. recurrentes (Barras, apiladas al 100%)
SELECT f.anio || '-T' || f.trimestre AS periodo,
       CASE WHEN h.es_primer_pedido THEN 'Nuevo' ELSE 'Recurrente' END AS tipo_cliente,
       COUNT(*) AS pedidos
FROM gold.hecho_pedidos h
JOIN gold.dim_fecha f         ON f.fecha_key = h.fecha_compra_key
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_venta_valida AND f.es_mes_completo
  AND f.fecha >= DATE '2017-01-01' AND f.fecha < DATE '2018-07-01'
GROUP BY 1, 2
ORDER BY 1, 2;

-- 3. Concentración de ventas por estado (Barras horizontales, "Row")
SELECT c.estado,
       SUM(h.valor_productos) AS ventas,
       ROUND(100 * SUM(h.valor_productos) / SUM(SUM(h.valor_productos)) OVER (), 1) AS pct_ventas
FROM gold.hecho_pedidos h
JOIN gold.dim_cliente c       ON c.cliente_key = h.cliente_key
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_venta_valida
GROUP BY c.estado
ORDER BY ventas DESC
LIMIT 10;

-- 4. Tasa real de recompra (Número)
SELECT ROUND(100.0 * COUNT(*) FILTER (WHERE es_cliente_recurrente) / COUNT(*), 2) AS pct_recompra
FROM gold.dim_cliente
WHERE elegible_recompra;

-- 5. Recompra según la primera entrega (Barras)
SELECT CASE WHEN primera_compra_fue_tardia THEN 'Tarde' ELSE 'A tiempo' END AS primera_entrega,
       ROUND(100.0 * COUNT(*) FILTER (WHERE es_cliente_recurrente) / COUNT(*), 2) AS pct_recompra,
       COUNT(*) AS clientes
FROM gold.dim_cliente
WHERE elegible_recompra AND primera_compra_fue_tardia IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- 6. Recompra con y sin cupón (Barras)
SELECT CASE WHEN uso_voucher_primera_compra THEN 'Con cupón' ELSE 'Sin cupón' END AS primera_compra,
       ROUND(100.0 * COUNT(*) FILTER (WHERE es_cliente_recurrente) / COUNT(*), 2) AS pct_recompra,
       COUNT(*) AS clientes
FROM gold.dim_cliente
WHERE elegible_recompra
GROUP BY 1
ORDER BY 1;

-- 7. Tiempo por etapa de entrega (Barras apiladas)
SELECT CASE
         WHEN GROUPING(h.es_entrega_tardia) = 1 THEN '1. Todas'
         WHEN h.es_entrega_tardia THEN '3. Tarde'
         ELSE '2. A tiempo'
       END AS entregas,
       ROUND(AVG(h.dias_aprobacion), 1)        AS aprobacion,
       ROUND(AVG(h.dias_despacho_vendedor), 1) AS despacho,
       ROUND(AVG(h.dias_transito_correo), 1)   AS transporte
FROM gold.hecho_pedidos h
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_entregado AND h.es_entrega_tardia IS NOT NULL
GROUP BY GROUPING SETS ((), (h.es_entrega_tardia))
ORDER BY 1;

-- 8. Reseñas negativas según días de atraso (Barras)
SELECT CASE
         WHEN h.dias_demora <= 0 THEN '1. A tiempo'
         WHEN h.dias_demora <= 3 THEN '2. 1 a 3 días'
         WHEN h.dias_demora <= 7 THEN '3. 4 a 7 días'
         ELSE '4. 8 días o más'
       END AS atraso,
       ROUND(100.0 * COUNT(*) FILTER (WHERE h.es_resena_negativa) / COUNT(*), 1) AS pct_negativas,
       COUNT(*) AS pedidos
FROM gold.hecho_pedidos h
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_entregado AND h.es_resena_negativa IS NOT NULL AND h.dias_demora IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- 9. Reseñas negativas: un vendedor vs. varios (Barras)
SELECT CASE WHEN h.es_multivendedor THEN 'Varios vendedores' ELSE 'Un vendedor' END AS tipo_pedido,
       ROUND(100.0 * COUNT(*) FILTER (WHERE h.es_resena_negativa) / COUNT(*), 1) AS pct_negativas,
       COUNT(*) AS pedidos
FROM gold.hecho_pedidos h
JOIN gold.dim_estado_pedido e ON e.estado_pedido_key = h.estado_pedido_key
WHERE e.es_entregado AND h.es_resena_negativa IS NOT NULL
GROUP BY 1
ORDER BY 1;

-- Apoyo A. Categorías con más recompra (Filas)
SELECT categoria_primera_compra AS categoria,
       ROUND(100.0 * COUNT(*) FILTER (WHERE es_cliente_recurrente) / COUNT(*), 2) AS pct_recompra
FROM gold.dim_cliente
WHERE elegible_recompra AND categoria_primera_compra <> 'sin_categoria'
GROUP BY 1
HAVING COUNT(*) >= 1000
ORDER BY pct_recompra DESC
LIMIT 5;

-- Apoyo B. Recompra por región (Filas)
SELECT region,
       ROUND(100.0 * COUNT(*) FILTER (WHERE es_cliente_recurrente) / COUNT(*), 2) AS pct_recompra
FROM gold.dim_cliente
WHERE elegible_recompra
GROUP BY 1
ORDER BY pct_recompra DESC;
