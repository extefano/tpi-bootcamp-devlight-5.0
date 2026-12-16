# TERRA-REF · Capa OLAP (esquema `olap`)

Esquema en estrella sobre el OLTP `bety` (proyecto Supabase `wzdfsiwstyoqqppbksct`).

```
dim_fecha ─┐
dim_parcela ─┤
dim_cultivar ─┼── fact_medicion          (grano: medición · parcela · fecha · método)
dim_variable ─┤
dim_metodo ─┤
dim_tratamiento ─┘
dim_fecha + dim_estacion ── fact_clima_diario     (grano: estación · día)
dim_fecha + dim_parcela  ── fact_archivo_sensor   (grano: parcela · día · producto)
```

## Orden de ejecución
1. [01_schema.sql](01_schema.sql): esquema, dimensiones, hechos, índices y RLS. No carga datos.
2. [02_carga.sql](02_carga.sql): carga completa en una transacción (re-ejecutable) y chequeo de tamaño.
3. [03_vistas.sql](03_vistas.sql): `v_parcela_dia` (tabla ancha), `v_ranking_cultivar`, `v_clima_gdd`, `v_cobertura_sensor`.

## Reglas a respetar al analizar
- `fact_medicion.valor` mezcla unidades: filtrar siempre por variable (y método). `leaf_temperature` ya está en °C.
- Altura: método «3D scanner to 98th quantile height». Cobertura: «Green Canopy Cover Estimation from Field Scanner RGB images».
- `fact_archivo_sensor` es una muestra (250 mil de 1,17 millones de archivos): sirve para cobertura, no para totales. Los mosaicos de campo completo tienen `parcela_key` nulo.
- Tamaño: `bety` ocupa ~323 MB y el plan Free permite 500 MB. Revisar el resultado final de `02_carga.sql`; si queda justo, quitar el índice `ix_fact_medicion_cultivar`.
- En 2017 hubo estrés hídrico en agosto (tratamientos 1 y 2) y en 2018 no (tratamiento 3): comparar temporadas con cuidado.
- Metabase: conectar con el Session Pooler (5432) usando el rol `postgres`; las tablas `olap` tienen RLS sin políticas, por lo que la API pública no las ve.
