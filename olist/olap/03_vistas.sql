-- Olist · Capa OLAP. Paso 3 de 3: vistas listas para Metabase.
-- "ingreso" es el precio de los ítems; el flete va aparte.

create or replace view olap.v_ventas_mensuales with (security_invoker = true) as
select d.anio_mes,
       count(distinct f.order_id)                                  as pedidos,
       count(*)                                                    as unidades,
       sum(f.precio)                                               as ingreso,
       sum(f.flete)                                                as flete,
       round(sum(f.precio) / count(distinct f.order_id), 2)        as ticket_medio
from olap.fact_ventas f
join olap.dim_fecha d on d.fecha_key = f.fecha_compra_key
where f.es_venta and d.mes_completo
group by d.anio_mes;

create or replace view olap.v_ventas_categoria with (security_invoker = true) as
select p.categoria,
       count(distinct f.order_id) as pedidos,
       count(*)                   as unidades,
       sum(f.precio)              as ingreso,
       sum(f.flete)               as flete
from olap.fact_ventas f
join olap.dim_producto p using (producto_key)
where f.es_venta
group by p.categoria;

create or replace view olap.v_entregas_estado with (security_invoker = true) as
select g.estado,
       count(*)                                                     as entregados,
       round(avg(f.dias_entrega), 1)                                as dias_entrega_prom,
       round(100.0 * count(*) filter (where f.entrega_tarde) / count(*), 1) as pct_tarde,
       round(avg(f.review_score), 2)                                as review_prom
from olap.fact_pedidos f
join olap.dim_geografia g on g.geografia_key = f.geografia_cliente_key
where f.estado_pedido = 'delivered' and f.dias_entrega is not null
group by g.estado;

create or replace view olap.v_funnel_origen with (security_invoker = true) as
select origen,
       count(*)                                  as leads,
       count(*) filter (where convertido)        as convertidos,
       round(100.0 * count(*) filter (where convertido) / count(*), 1) as pct_conversion,
       count(vendedor_key)                       as vendedores_en_sellers,
       round(avg(dias_hasta_cierre), 1)          as dias_hasta_cierre_prom
from olap.fact_funnel
group by origen;
