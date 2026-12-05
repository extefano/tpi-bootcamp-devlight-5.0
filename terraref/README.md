# TERRA-REF (Supabase `wzdfsiwstyoqqppbksct`)

Carga de la base OLTP **TERRA-REF** (esquema `bety`, 13 tablas) en el proyecto Supabase `wzdfsiwstyoqqppbksct`, adaptada al límite de **500 MB** del plan Free de Supabase.

## Qué se carga y criterio de recorte documentado

1. **Base `terraref_lite` completa (~120 MB en PostgreSQL, 12 tablas sin recortar):**
   - `traits`: **754.653** filas (mediciones fenotípicas completas de 2017 y 2018)
   - `sites`: **3.094** parcelas
   - `cultivars`: **353** variedades de sorgo
   - `weather_daily`: **2.556** días (2017, 2018 y 2021–2025)
   - `weather_envlog`, `weather_stations`, `variables`, `methods`, `citations`, `treatments`, `experiments`, `species` completas.
2. **Muestra determinística y balanceada de `bety.sensor_files` (250.000 filas por defecto):**
   - La tabla completa en `terraref_full.dump` contiene 1.170.394 referencias (~830 MB adicionales con índices, total ~950 MB), lo cual excede el límite de 500 MB del plan Free.
   - Para conservar enlaces reales a imágenes en Globus (`https_url`) manteniéndonos cómodamente por debajo de 500 MB (~300–350 MB estimados en disco con índices), `load_terraref_supabase.py` construye un subconjunto reproducible a partir de `data/raw/dryad/sensor_data_catalogs.zip`:
     1. **100 % de los mosaicos completos (`rgb_fullfield`) de 2017 y 2018** (`site_id IS NULL`).
     2. **100 % de las fechas destacadas de la guía rápida** (`2017-08-07` a `2017-08-10` por el experimento de sequía, y `2018-05-03`, `2018-05-19`, `2018-06-15`, `2018-07-07` por la secuencia de crecimiento) cuyas parcelas existan en `bety.sites`.
     3. **Muestreo determinístico balanceado por hash (`zlib.crc32(globus_path)`)** entre los cuatro productos por parcela (`ir_geotiff_plots`, `laser3d_las_plots`, `rgb_geotiff_plots`, `rgb_mask`) filtrados estrictamente a parcelas presentes en `bety.sites` (`site_id IS NOT NULL`) hasta completar `250.000` filas.

> [!NOTE]
> Si en el futuro el proyecto pasa a plan Pro (8 GB), se puede cargar el inventario completo restaurando únicamente `sensor_files` desde `terraref_full.dump` o ejecutando `load_terraref_supabase.py --sensor-limit 2000000`.

## Cómo ejecutar la carga

```powershell
# Activar el entorno virtual del repositorio
.\.venv\Scripts\Activate.ps1

# Cargar lite + 250.000 filas muestreadas de sensor_files
python terraref\load_terraref_supabase.py --dsn "postgresql://postgres.wzdfsiwstyoqqppbksct:<PASSWORD>@<HOST>:5432/postgres?sslmode=require"
```

Parámetros opcionales:
- `--terraref-dir`: ruta a la carpeta descomprimida de `terraref_proyecto` (por defecto `C:\Users\zappa\Documents\terraref_proyecto\terraref_proyecto`).
- `--sensor-limit`: tope de filas para `bety.sensor_files` (`0` para cargar solo `terraref_lite`, por defecto `250000`).

## Conexión desde Metabase / SQL

- En Metabase, conectar usando los datos del **Session Pooler** de Supabase (`port 5432`, `sslmode=require`).
- Todas las tablas viven en el esquema **`bety`** (`bety.traits`, `bety.sites`, `bety.sensor_files`, etc.).
- Para evitar escribir `bety.` en consultas manuales, podés ejecutar una sola vez:
  ```sql
  ALTER ROLE CURRENT_USER SET search_path = bety, public;
  ```
