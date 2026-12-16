-- Olist · Capa OLAP. Paso 2 de 3: carga completa.
-- Re-ejecutable: vacía olap.* y la vuelve a llenar en una transacción.
-- Si algún control final falla, no se guarda nada.
-- Fechas: las columnas timestamptz se pasan a hora "UTC" sin zona para que sean
-- comparables con order_purchase_timestamp, que no tiene zona.

begin;

truncate olap.fact_funnel, olap.fact_pagos, olap.fact_pedidos, olap.fact_ventas,
         olap.dim_vendedor, olap.dim_producto, olap.dim_cliente,
         olap.dim_geografia, olap.dim_fecha;

insert into olap.dim_fecha
select to_char(d, 'YYYYMMDD')::int, d::date,
       extract(year from d), extract(quarter from d), extract(month from d),
       to_char(d, 'YYYY-MM'), extract(day from d), extract(isodow from d),
       d::date between date '2017-01-01' and date '2018-08-31'
from generate_series(timestamp '2016-01-01', timestamp '2020-12-31', interval '1 day') d;

-- dim_geografia: mediana de coordenadas (solo puntos dentro de Brasil) y
-- ciudad/estado más frecuentes. Los prefijos sin geolocalización toman la
-- ciudad y el estado declarados por clientes o vendedores.
insert into olap.dim_geografia values (0, null, 'desconocido', null, null, null);

with geo as (
  select geolocation_zip_code_prefix as zip,
         mode() within group (order by geolocation_city)  as ciudad,
         mode() within group (order by geolocation_state) as estado,
         percentile_cont(0.5) within group (order by geolocation_lat)
           filter (where geolocation_lat between -34 and 6 and geolocation_lng between -74 and -34) as lat,
         percentile_cont(0.5) within group (order by geolocation_lng)
           filter (where geolocation_lat between -34 and 6 and geolocation_lng between -74 and -34) as lng
  from ecommerce.geolocation
  where geolocation_zip_code_prefix is not null
  group by 1
),
declarados as (
  select zip, mode() within group (order by ciudad) as ciudad,
         mode() within group (order by estado) as estado
  from (select customer_zip_code_prefix as zip, customer_city as ciudad, customer_state as estado
        from ecommerce.customers
        union all
        select seller_zip_code_prefix, seller_city, seller_state from ecommerce.sellers) x
  where zip is not null
  group by 1
)
insert into olap.dim_geografia
select row_number() over (order by zip), zip,
       coalesce(g.ciudad, d.ciudad), coalesce(g.estado, d.estado), g.lat, g.lng
from geo g
full join declarados d using (zip);

insert into olap.dim_cliente
select row_number() over (order by c.customer_unique_id),
       c.customer_unique_id,
       to_char(min(o.order_purchase_timestamp)
         filter (where o.order_status not in ('canceled','unavailable')), 'YYYYMMDD')::int,
       count(o.order_id) filter (where o.order_status not in ('canceled','unavailable')),
       count(o.order_id) filter (where o.order_status not in ('canceled','unavailable')) > 1
from ecommerce.customers c
left join ecommerce.orders o using (customer_id)
group by c.customer_unique_id;

insert into olap.dim_producto
select row_number() over (order by p.product_id), p.product_id,
       coalesce(t.product_category_name_english, p.product_category_name, 'sin_categoria'),
       p.product_category_name, p.product_weight_g,
       p.product_length_cm * p.product_height_cm * p.product_width_cm,
       p.product_photos_qty
from ecommerce.products p
left join ecommerce.product_category_name_translations t using (product_category_name);

insert into olap.dim_vendedor
select row_number() over (order by s.seller_id), s.seller_id,
       coalesce(g.geografia_key, 0), s.seller_city, s.seller_state,
       exists (select 1 from marketing.closed_deals d where d.seller_id = s.seller_id)
from ecommerce.sellers s
left join olap.dim_geografia g on g.zip_prefix = s.seller_zip_code_prefix;

insert into olap.fact_ventas
select i.order_id, i.order_item_id,
       to_char(o.order_purchase_timestamp, 'YYYYMMDD')::int,
       p.producto_key, v.vendedor_key, cl.cliente_key, coalesce(g.geografia_key, 0),
       o.order_status, o.order_status not in ('canceled','unavailable'),
       i.price::numeric(12,2), i.freight_value::numeric(12,2)
from ecommerce.order_items i
join ecommerce.orders o     using (order_id)
join ecommerce.customers c  using (customer_id)
join olap.dim_cliente cl    using (customer_unique_id)
join olap.dim_producto p    on p.product_id = i.product_id
join olap.dim_vendedor v    on v.seller_id = i.seller_id
left join olap.dim_geografia g on g.zip_prefix = c.customer_zip_code_prefix;

-- Ítems, pagos y reseñas se agregan por pedido ANTES de unirlos (evita duplicar).
with items as (
  select order_id, count(*) as n, count(distinct seller_id) as vendedores,
         sum(price::numeric(12,2)) as precio, sum(freight_value::numeric(12,2)) as flete
  from ecommerce.order_items group by 1
),
pagos as (
  select order_id, sum(payment_value::numeric(12,2)) as pagado
  from ecommerce.order_payments group by 1
),
resenas as (
  select distinct on (order_id) order_id, review_score
  from ecommerce.order_reviews
  order by order_id, review_answer_timestamp desc, review_id
),
pedidos as (
  select order_id, customer_id, order_status,
         order_purchase_timestamp                         as compra,
         order_approved_at             at time zone 'UTC' as aprobado,
         order_delivered_carrier_date  at time zone 'UTC' as despacho,
         order_delivered_customer_date at time zone 'UTC' as entrega,
         order_estimated_delivery_date at time zone 'UTC' as estimada
  from ecommerce.orders
)
insert into olap.fact_pedidos
select o.order_id,
       to_char(o.compra, 'YYYYMMDD')::int,
       to_char(o.entrega, 'YYYYMMDD')::int,
       to_char(o.estimada, 'YYYYMMDD')::int,
       cl.cliente_key, coalesce(g.geografia_key, 0),
       o.order_status, o.order_status not in ('canceled','unavailable'),
       coalesce(i.n, 0), coalesce(i.vendedores, 0),
       coalesce(i.precio, 0), coalesce(i.flete, 0), p.pagado,
       extract(epoch from o.aprobado - o.compra) / 86400,
       extract(epoch from o.entrega - o.compra) / 86400,
       o.entrega::date - o.estimada::date,
       o.entrega::date > o.estimada::date,
       coalesce(o.despacho < o.aprobado, false) or coalesce(o.entrega < o.despacho, false),
       r.review_score
from pedidos o
join ecommerce.customers c using (customer_id)
join olap.dim_cliente cl   using (customer_unique_id)
left join olap.dim_geografia g on g.zip_prefix = c.customer_zip_code_prefix
left join items i   on i.order_id = o.order_id
left join pagos p   on p.order_id = o.order_id
left join resenas r on r.order_id = o.order_id;

insert into olap.fact_pagos
select p.order_id, p.payment_sequential, f.fecha_compra_key, f.cliente_key,
       coalesce(p.payment_type, 'not_defined'), f.es_venta,
       p.payment_installments, p.payment_value::numeric(12,2)
from ecommerce.order_payments p
join olap.fact_pedidos f using (order_id);

insert into olap.fact_funnel
select m.mql_id,
       to_char(m.first_contact_date, 'YYYYMMDD')::int,
       to_char(d.won_date at time zone 'UTC', 'YYYYMMDD')::int,
       coalesce(nullif(m.origin, ''), 'unknown'), m.landing_page_id,
       d.mql_id is not null,
       d.business_segment, d.lead_type, d.business_type,
       v.vendedor_key,
       (d.won_date at time zone 'UTC')::date - m.first_contact_date
from marketing.marketing_qualified_leads m
left join marketing.closed_deals d using (mql_id)
left join olap.dim_vendedor v on v.seller_id = d.seller_id;

-- Controles: los hechos deben coincidir con el origen.
do $$
begin
  if (select count(*) from olap.fact_ventas) <> (select count(*) from ecommerce.order_items) then
    raise exception 'fact_ventas no coincide con order_items';
  end if;
  if (select count(*) from olap.fact_pedidos) <> (select count(*) from ecommerce.orders) then
    raise exception 'fact_pedidos no coincide con orders';
  end if;
  if (select count(*) from olap.fact_pagos) <> (select count(*) from ecommerce.order_payments) then
    raise exception 'fact_pagos no coincide con order_payments';
  end if;
  if (select count(*) from olap.fact_funnel) <> (select count(*) from marketing.marketing_qualified_leads) then
    raise exception 'fact_funnel no coincide con marketing_qualified_leads';
  end if;
  if (select sum(precio + flete) from olap.fact_ventas)
     <> (select sum(total_precio + total_flete) from olap.fact_pedidos) then
    raise exception 'los importes de fact_ventas y fact_pedidos difieren';
  end if;
end $$;

commit;
