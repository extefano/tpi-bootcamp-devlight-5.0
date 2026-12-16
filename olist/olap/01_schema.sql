-- Olist · Capa OLAP (esquema estrella) sobre los OLTP `ecommerce` y `marketing`.
-- Paso 1 de 3: esquema, dimensiones y tablas de hechos (solo DDL, sin datos).
-- Re-ejecutable: no borra nada (todo es IF NOT EXISTS).
--
-- Claves: las dimensiones usan claves enteras propias (los ids del OLTP son textos
-- de 32 caracteres); fecha_key usa el formato AAAAMMDD.
-- Importes en reales (BRL).

create schema if not exists olap;
revoke all on schema olap from anon, authenticated;

-- ───────────────────────── Dimensiones ─────────────────────────

create table if not exists olap.dim_fecha (
  fecha_key     integer  primary key,
  fecha         date     not null unique,
  anio          smallint not null,
  trimestre     smallint not null,
  mes           smallint not null,
  anio_mes      text     not null,          -- 'AAAA-MM'
  dia           smallint not null,
  dia_semana    smallint not null,          -- 1 = lunes … 7 = domingo
  mes_completo  boolean  not null           -- 2017-01 a 2018-08: usar en tendencias
);

-- Una fila por prefijo postal. La clave 0 es "desconocido".
create table if not exists olap.dim_geografia (
  geografia_key integer primary key,
  zip_prefix    text unique,
  ciudad        text,
  estado        text,
  latitud       double precision,
  longitud      double precision
);

-- Una fila por persona (customer_unique_id), no por customer_id.
create table if not exists olap.dim_cliente (
  cliente_key              integer primary key,
  customer_unique_id       text not null unique,
  fecha_primera_compra_key integer references olap.dim_fecha,  -- null = sin ventas válidas
  cant_ventas              integer not null,
  es_recurrente            boolean not null
);

create table if not exists olap.dim_producto (
  producto_key  integer primary key,
  product_id    text not null unique,
  categoria     text not null,              -- inglés; si falta, portugués o 'sin_categoria'
  categoria_pt  text,
  peso_g        integer,
  volumen_cm3   integer,
  cant_fotos    integer
);

create table if not exists olap.dim_vendedor (
  vendedor_key          integer primary key,
  seller_id             text not null unique,
  geografia_key         integer not null references olap.dim_geografia,
  ciudad                text,
  estado                text,
  captado_por_marketing boolean not null
);

-- ───────────────────────── Hechos ─────────────────────────
-- es_venta = el pedido no está 'canceled' ni 'unavailable'.

-- Grano: un ítem (una unidad) de un pedido.
create table if not exists olap.fact_ventas (
  order_id              text     not null,
  order_item_id         smallint not null,
  fecha_compra_key      integer  not null references olap.dim_fecha,
  producto_key          integer  not null references olap.dim_producto,
  vendedor_key          integer  not null references olap.dim_vendedor,
  cliente_key           integer  not null references olap.dim_cliente,
  geografia_cliente_key integer  not null references olap.dim_geografia,
  estado_pedido         text     not null,
  es_venta              boolean  not null,
  precio                numeric(12,2) not null,
  flete                 numeric(12,2) not null,
  primary key (order_id, order_item_id)
);

-- Grano: un pedido. Incluye los pedidos sin ítems.
create table if not exists olap.fact_pedidos (
  order_id              text    primary key,
  fecha_compra_key      integer not null references olap.dim_fecha,
  fecha_entrega_key     integer references olap.dim_fecha,
  fecha_estimada_key    integer references olap.dim_fecha,
  cliente_key           integer not null references olap.dim_cliente,
  geografia_cliente_key integer not null references olap.dim_geografia,
  estado_pedido         text    not null,
  es_venta              boolean not null,
  cant_items            smallint not null,
  cant_vendedores       smallint not null,
  total_precio          numeric(12,2) not null,
  total_flete           numeric(12,2) not null,
  total_pagado          numeric(12,2),      -- null = sin registro de pago
  dias_aprobacion       numeric(8,2),
  dias_entrega          numeric(8,2),       -- compra → entrega al cliente
  dias_atraso           integer,            -- entrega - estimada; negativo = anticipada
  entrega_tarde         boolean,
  fechas_incoherentes   boolean not null,   -- despacho < aprobación o entrega < despacho
  review_score          smallint            -- última reseña del pedido
);

-- Grano: un medio de pago de un pedido.
create table if not exists olap.fact_pagos (
  order_id          text     not null,
  payment_sequential smallint not null,
  fecha_compra_key  integer  not null references olap.dim_fecha,
  cliente_key       integer  not null references olap.dim_cliente,
  tipo_pago         text     not null,
  es_venta          boolean  not null,
  cuotas            smallint,
  valor             numeric(12,2) not null,
  primary key (order_id, payment_sequential)
);

-- Grano: un lead calificado (embudo de captación de vendedores).
create table if not exists olap.fact_funnel (
  mql_id             text    primary key,
  fecha_contacto_key integer references olap.dim_fecha,
  fecha_cierre_key   integer references olap.dim_fecha,
  origen             text    not null,
  landing_page_id    text,
  convertido         boolean not null,
  segmento           text,
  tipo_lead          text,
  tipo_negocio       text,
  vendedor_key       integer references olap.dim_vendedor,  -- null = no figura en sellers
  dias_hasta_cierre  integer
);

-- ───────────────────────── Índices ─────────────────────────
create index if not exists ix_fact_ventas_fecha    on olap.fact_ventas (fecha_compra_key);
create index if not exists ix_fact_ventas_producto on olap.fact_ventas (producto_key);
create index if not exists ix_fact_ventas_vendedor on olap.fact_ventas (vendedor_key);
create index if not exists ix_fact_pedidos_fecha   on olap.fact_pedidos (fecha_compra_key);
create index if not exists ix_fact_pagos_fecha     on olap.fact_pagos (fecha_compra_key);

-- ───────────────────────── Seguridad ─────────────────────────
-- RLS sin políticas: la API pública no ve nada. Metabase conecta como postgres.
alter table olap.dim_fecha     enable row level security;
alter table olap.dim_geografia enable row level security;
alter table olap.dim_cliente   enable row level security;
alter table olap.dim_producto  enable row level security;
alter table olap.dim_vendedor  enable row level security;
alter table olap.fact_ventas   enable row level security;
alter table olap.fact_pedidos  enable row level security;
alter table olap.fact_pagos    enable row level security;
alter table olap.fact_funnel   enable row level security;
