-- TERRA-REF · Capa OLAP. Paso 3 de 3: vistas listas para Metabase.
-- security_invoker: las vistas respetan los permisos de quien consulta.

-- Tabla ancha: una fila por parcela y día, con las variables principales como columnas.
-- Usa un solo método por variable para no mezclar escalas (altura: escáner 3D,
-- cobertura: imágenes RGB del escáner de campo).
create or replace view olap.v_parcela_dia with (security_invoker = true) as
select f.fecha_key,
       d.fecha,
       d.temporada,
       f.parcela_key,
       f.cultivar_key,
       f.tratamiento_key,
       min(f.dias_desde_inicio) as dias_desde_inicio,
       avg(f.valor) filter (where v.nombre = 'canopy_height' and m.nombre = '3D scanner to 98th quantile height')                      as altura_cm,
       avg(f.valor) filter (where v.nombre = 'canopy_cover'  and m.nombre = 'Green Canopy Cover Estimation from Field Scanner RGB images') as cobertura_pct,
       avg(f.valor) filter (where v.nombre = 'leaf_temperature') as temp_hoja_c,
       avg(f.valor) filter (where v.nombre = 'leaf_length')      as largo_hoja_mm,
       avg(f.valor) filter (where v.nombre = 'leaf_width')       as ancho_hoja_mm
from olap.fact_medicion f
join olap.dim_fecha    d on d.fecha_key    = f.fecha_key
join olap.dim_variable v on v.variable_key = f.variable_key
join olap.dim_metodo   m on m.metodo_key   = f.metodo_key
group by f.fecha_key, d.fecha, d.temporada, f.parcela_key, f.cultivar_key, f.tratamiento_key;

-- Ranking de cultivares por temporada (misma lógica que el gráfico graficos/ranking-cultivares):
-- percentil 95 por parcela y temporada, y promedio de esas parcelas por cultivar.
create or replace view olap.v_ranking_cultivar with (security_invoker = true) as
with por_parcela as (
  select d.anio, v.nombre as variable, f.cultivar_key, f.parcela_key,
         percentile_cont(0.95) within group (order by f.valor) as valor
  from olap.fact_medicion f
  join olap.dim_fecha    d on d.fecha_key    = f.fecha_key
  join olap.dim_variable v on v.variable_key = f.variable_key
  join olap.dim_metodo   m on m.metodo_key   = f.metodo_key
  where (v.nombre = 'canopy_height' and m.nombre = '3D scanner to 98th quantile height')
     or (v.nombre = 'canopy_cover'  and m.nombre = 'Green Canopy Cover Estimation from Field Scanner RGB images')
  group by d.anio, v.nombre, f.cultivar_key, f.parcela_key
)
select p.anio, p.variable, c.nombre as cultivar,
       round(avg(p.valor)::numeric, 1)                         as promedio,
       round(coalesce(stddev_samp(p.valor), 0)::numeric, 1)    as desvio,
       count(*)                                                as parcelas,
       rank() over (partition by p.anio, p.variable order by avg(p.valor) desc) as puesto
from por_parcela p
join olap.dim_cultivar c on c.cultivar_key = p.cultivar_key
group by p.anio, p.variable, c.nombre;

-- Clima con grados-día acumulados por temporada (base 10 °C, habitual en sorgo).
create or replace view olap.v_clima_gdd with (security_invoker = true) as
select e.codigo as estacion, d.fecha, d.temporada,
       c.tmax_c, c.tmin_c, c.tmean_c, c.precip_mm, c.solar_mj_m2, c.eto_mm,
       greatest(c.tmean_c - 10, 0) as gdd10,
       sum(greatest(c.tmean_c - 10, 0)) over (partition by c.estacion_key, d.temporada order by d.fecha) as gdd10_acum,
       sum(c.precip_mm)                 over (partition by c.estacion_key, d.temporada order by d.fecha) as lluvia_acum_mm
from olap.fact_clima_diario c
join olap.dim_fecha    d on d.fecha_key    = c.fecha_key
join olap.dim_estacion e on e.estacion_key = c.estacion_key
where d.temporada is not null;

-- Cobertura de captura de sensores por mes y producto (sobre la muestra cargada).
create or replace view olap.v_cobertura_sensor with (security_invoker = true) as
select d.anio, d.mes, a.producto,
       sum(a.n_archivos)                 as archivos,
       count(distinct a.parcela_key)     as parcelas,
       round(sum(a.bytes_total) / 1e9, 2) as gb
from olap.fact_archivo_sensor a
join olap.dim_fecha d on d.fecha_key = a.fecha_key
group by d.anio, d.mes, a.producto;
