-- Genera las filas de data.js (proyecto Supabase TERRA-REF, esquema bety). Solo lectura.
with plot as (
  select case v.name when 'canopy_height' then 'h' else 'c' end vn,
         case when t.date < '2018-01-01' then 7 else 8 end y,
         t.cultivar_id, t.site_id,
         percentile_cont(0.95) within group (order by t.mean) val
  from bety.traits t
  join bety.variables v on v.id = t.variable_id
  where (v.name = 'canopy_height' and t.method_id = 14)
     or (v.name = 'canopy_cover'  and t.method_id = 2)
  group by 1, 2, 3, 4
),
agg as (
  select vn, y, cultivar_id,
         round(avg(val)::numeric, 1) m,
         round(coalesce(stddev_samp(val), 0)::numeric, 1) sd,
         count(*) n
  from plot
  where cultivar_id is not null
  group by 1, 2, 3
)
select c.name || '|' ||
       coalesce(max(m||','||sd||','||n) filter (where vn='h' and y=7), '') || '|' ||
       coalesce(max(m||','||sd||','||n) filter (where vn='h' and y=8), '') || '|' ||
       coalesce(max(m||','||sd||','||n) filter (where vn='c' and y=7), '') || '|' ||
       coalesce(max(m||','||sd||','||n) filter (where vn='c' and y=8), '') as linea
from agg
join bety.cultivars c on c.id = agg.cultivar_id
group by c.id, c.name
order by c.name;
