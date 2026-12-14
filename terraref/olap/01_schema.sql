-- TERRA-REF · Capa OLAP (esquema estrella) sobre el OLTP `bety`.
-- Paso 1 de 3: esquema, dimensiones y tablas de hechos (solo DDL, sin datos).
-- Es re-ejecutable: no borra nada existente (todo es IF NOT EXISTS).
--
-- Convención de claves: las claves de las dimensiones reutilizan el id del OLTP
-- (son estables y la carga es completa); fecha_key usa el formato AAAAMMDD.
-- Espacio: el plan Free tiene 500 MB y bety ocupa ~323 MB. fact_medicion
-- (~755 mil filas) tiene pocos índices a propósito; revisar tamaño tras la carga.

create schema if not exists olap;

-- Seguridad por defecto: el esquema no queda accesible para los roles de la API.
revoke all on schema olap from anon, authenticated;

-- ───────────────────────── Dimensiones ─────────────────────────

create table if not exists olap.dim_fecha (
  fecha_key    integer  primary key,          -- AAAAMMDD
  fecha        date     not null unique,
  anio         smallint not null,
  mes          smallint not null,
  nombre_mes   text     not null,
  dia          smallint not null,
  semana_iso   smallint not null,
  dia_semana   smallint not null,             -- 1 = lunes … 7 = domingo
  temporada    text                           -- experimento vigente (null fuera de temporada)
);

create table if not exists olap.dim_variable (
  variable_key     integer primary key,
  nombre           text not null,
  etiqueta         text,
  unidades_origen  text,                      -- unidades en bety.variables
  unidades         text                       -- unidades tras estandarizar (K → °C)
);

create table if not exists olap.dim_metodo (
  metodo_key   integer primary key,
  nombre       text not null,
  descripcion  text,
  cita_autor   text,
  cita_anio    integer
);

create table if not exists olap.dim_tratamiento (
  tratamiento_key  integer primary key,
  nombre           text not null,
  definicion       text,
  es_control       boolean not null,
  experimento      text
);

create table if not exists olap.dim_cultivar (
  cultivar_key      integer primary key,
  nombre            text not null,
  especie           text,
  germplasm_pui     text,
  origen_latitud    numeric,
  origen_longitud   numeric,
  fecha_adquisicion date,
  bio_status_code   integer
);

create table if not exists olap.dim_parcela (
  parcela_key     integer primary key,
  nombre          text not null,
  rango           integer not null,           -- fila del campo
  columna         integer not null,
  subparcela      text,
  experimento     text,
  inicio_experimento date,                    -- base de dias_desde_inicio (no es la fecha de siembra)
  fin_experimento    date
);

create table if not exists olap.dim_estacion (
  estacion_key  integer primary key,
  codigo        text not null,
  nombre        text not null,
  latitud       numeric,
  longitud      numeric,
  fuente        text
);

-- ───────────────────────── Hechos ─────────────────────────

-- Grano: una medición de una variable, en una parcela, en una fecha, con un método.
-- Una fila por fila de bety.traits. Las unidades difieren entre variables:
-- nunca sumar `valor` entre variables distintas; filtrar siempre por variable (y método).
create table if not exists olap.fact_medicion (
  trait_id          bigint   primary key,      -- dimensión degenerada (id en bety.traits)
  fecha_key         integer  not null references olap.dim_fecha,
  parcela_key       integer  not null references olap.dim_parcela,
  cultivar_key      integer  not null references olap.dim_cultivar,
  variable_key      smallint not null references olap.dim_variable,
  metodo_key        smallint not null references olap.dim_metodo,
  tratamiento_key   smallint not null references olap.dim_tratamiento,
  valor             double precision not null, -- en las unidades de dim_variable.unidades
  tipo_metodo       text     not null,         -- 'sensor' | 'manual'
  dias_desde_inicio smallint                   -- fecha - inicio del experimento de la parcela
);

-- Grano: una estación, un día (bety.weather_daily).
create table if not exists olap.fact_clima_diario (
  estacion_key  smallint not null references olap.dim_estacion,
  fecha_key     integer  not null references olap.dim_fecha,
  tmax_c        real,
  tmin_c        real,
  tmean_c       real,
  rh_mean       real,
  vpd_kpa       real,
  solar_mj_m2   real,
  precip_mm     real,
  eto_mm        real,
  viento_ms     real,
  primary key (estacion_key, fecha_key)
);

-- Grano: una parcela, un día, un producto de sensor.
-- bety.sensor_files es una MUESTRA de 250 mil de 1,17 millones de archivos:
-- sirve para analizar cobertura de captura, no totales reales.
create table if not exists olap.fact_archivo_sensor (
  parcela_key   integer references olap.dim_parcela,   -- null = mosaico del campo completo
  fecha_key     integer not null references olap.dim_fecha,
  producto      text    not null,
  n_archivos    integer not null,
  bytes_total   bigint  not null,
  unique nulls not distinct (parcela_key, fecha_key, producto)
);

-- ───────────────────────── Índices ─────────────────────────
-- Pocos a propósito (ver nota de espacio arriba).
create index if not exists ix_fact_medicion_var_met_fecha on olap.fact_medicion (variable_key, metodo_key, fecha_key);
create index if not exists ix_fact_medicion_cultivar      on olap.fact_medicion (cultivar_key);
create index if not exists ix_fact_archivo_fecha          on olap.fact_archivo_sensor (fecha_key);

-- ───────────────────────── Seguridad ─────────────────────────
-- RLS activado sin políticas: la API pública no ve nada. Metabase y los scripts
-- conectan con el rol postgres (dueño de las tablas), que no se ve afectado.
alter table olap.dim_fecha           enable row level security;
alter table olap.dim_variable        enable row level security;
alter table olap.dim_metodo          enable row level security;
alter table olap.dim_tratamiento     enable row level security;
alter table olap.dim_cultivar        enable row level security;
alter table olap.dim_parcela         enable row level security;
alter table olap.dim_estacion        enable row level security;
alter table olap.fact_medicion       enable row level security;
alter table olap.fact_clima_diario   enable row level security;
alter table olap.fact_archivo_sensor enable row level security;
