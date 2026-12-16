-- TERRA-REF · Capa OLAP. Paso 2 de 3: carga completa desde bety.
-- Re-ejecutable: vacía las tablas olap.* y las vuelve a llenar en una transacción.
-- Ejecutar con el rol postgres, después de 01_schema.sql.

begin;

truncate olap.fact_archivo_sensor, olap.fact_clima_diario, olap.fact_medicion,
         olap.dim_estacion, olap.dim_parcela, olap.dim_cultivar,
         olap.dim_tratamiento, olap.dim_metodo, olap.dim_variable, olap.dim_fecha;

-- dim_fecha: calendario diario que cubre mediciones, clima y archivos de sensor.
insert into olap.dim_fecha
select to_char(d, 'YYYYMMDD')::int,
       d::date,
       extract(year from d)::smallint,
       extract(month from d)::smallint,
       (array['enero','febrero','marzo','abril','mayo','junio','julio','agosto',
              'septiembre','octubre','noviembre','diciembre'])[extract(month from d)::int],
       extract(day from d)::smallint,
       extract(week from d)::smallint,
       extract(isodow from d)::smallint,
       (select e.name from bety.experiments e where d::date between e.start_date and e.end_date limit 1)
from generate_series('2017-01-01'::date, '2025-12-31'::date, interval '1 day') d;

-- dim_variable: la temperatura de hoja viene en Kelvin y se estandariza a °C.
insert into olap.dim_variable
select id, name, label, units,
       case when units = 'K' then 'C' else units end
from bety.variables;

insert into olap.dim_metodo
select m.id, m.name, m.description, c.author, c.year
from bety.methods m
left join bety.citations c on c.id = m.citation_id;

insert into olap.dim_tratamiento
select t.id, t.name, t.definition, t.control, e.name
from bety.treatments t
left join bety.experiments e on e.id = t.experiment_id;

insert into olap.dim_cultivar
select c.id, c.name, s.scientificname, c.germplasm_pui,
       c.origin_latitude, c.origin_longitude, c.acquisition_date, c.bio_status_code
from bety.cultivars c
left join bety.species s on s.id = c.specie_id;

insert into olap.dim_parcela
select s.id, s.sitename, s.field_range, s.field_column, s.subplot,
       e.name, e.start_date, e.end_date
from bety.sites s
left join bety.experiments e on e.id = s.experiment_id;

insert into olap.dim_estacion
select id, code, name, latitude, longitude, source
from bety.weather_stations;

-- fact_medicion: una fila por fila de bety.traits.
insert into olap.fact_medicion
select t.id,
       to_char(t.date, 'YYYYMMDD')::int,
       t.site_id,
       t.cultivar_id,
       t.variable_id,
       t.method_id,
       t.treatment_id,
       case when v.units = 'K' then t.mean - 273.15 else t.mean end,
       t.method_type,
       (t.date - p.inicio_experimento)
from bety.traits t
join bety.variables v on v.id = t.variable_id
join olap.dim_parcela p on p.parcela_key = t.site_id;

insert into olap.fact_clima_diario
select station_id, to_char(date, 'YYYYMMDD')::int,
       tmax_c, tmin_c, tmean_c, rh_mean, vpd_kpa, solar_mj_m2, precip_mm, eto_mm, wind_ms
from bety.weather_daily;

insert into olap.fact_archivo_sensor
select site_id, to_char(date, 'YYYYMMDD')::int, product, count(*), coalesce(sum(size_bytes), 0)
from bety.sensor_files
where date is not null
group by site_id, date, product;

commit;

-- Estadísticas para el planificador y chequeo de tamaño (< 500 MB en total).
analyze olap.fact_medicion;
analyze olap.fact_archivo_sensor;
select pg_size_pretty(pg_database_size(current_database())) as tamano_base,
       pg_size_pretty(sum(pg_total_relation_size(c.oid))) as tamano_olap
from pg_class c
join pg_namespace n on n.oid = c.relnamespace
where n.nspname = 'olap' and c.relkind = 'r';
