# Contexto para Agentes — TP Final Bootcamp Devlight 5.0

Este documento resume el estado actual del repositorio, las decisiones tomadas y la configuración de las dos bases de datos OLTP ya levantadas en Supabase para que cualquier agente de programación del equipo pueda continuar sin repetir trabajo.

---

## 1. Mapa de proyectos en Supabase (Plan Free — límite 500 MB c/u)

| Propuesta | `project_ref` | URL del proyecto | Esquema(s) | Estado | Tamaño en BD |
|---|---|---|---|---|---|
| **TERRA-REF** (agricultura de precisión) | `wzdfsiwstyoqqppbksct` | `https://wzdfsiwstyoqqppbksct.supabase.co` | `bety` (13 tablas) | **Cargada y verificada** | **323 MB** |
| **Brazilian E-Commerce by Olist** | `fmngvbdeynepyptvoboz` | `https://fmngvbdeynepyptvoboz.supabase.co` | `ecommerce` (9 tablas) + `marketing` (2 tablas) | **Cargada y verificada** | **224 MB** |

> [!IMPORTANT]
> - Las tablas **NO** están en `public`. Para verlas en Supabase Dashboard (*Database → Tables* o *Table Editor*), cambiar el selector de esquema de `public` a `bety` (TERRA-REF) o `ecommerce` / `marketing` (Olist).
> - Si en un entorno local aparece el `project_ref` `ehpmhdjswfmilbnwvqve`, pertenece a otro proyecto ajeno al TP y **no debe modificarse**.

---

## 2. Detalle de cada base cargada

### A. TERRA-REF (`wzdfsiwstyoqqppbksct`, esquema `bety`)
- **Origen:** volcado reconstruido desde publicación abierta Dryad (`10.5061/dryad.4b8gtht99`), clima AZMET e inventario Globus (`ncsa#terra-public`), documentado en [propuestas/TERRA-REF_guia_rapida.docx.md](propuestas/TERRA-REF_guia_rapida.docx.md) y [terraref/README.md](terraref/README.md).
- **Script reproducible:** [terraref/load_terraref_supabase.py](terraref/load_terraref_supabase.py) (streaming puro en Python con `psycopg`, sin requerir binarios `psql`/`pg_restore`).
- **Estrategia aplicada para entrar en Free Tier (< 500 MB):**
  1. Se restauró `terraref_lite.sql.gz` completo (12 tablas base sin recorte: `traits` = `754,653` filas, `sites` = `3,094`, `weather_envlog` = `8,945`, `weather_daily` = `2,556`, `cultivars` = `353`, `variables` = `77`, `methods` = `32`, `citations` = `8`, `treatments` = `3`, `experiments` = `2`, `weather_stations` = `2`, `species` = `1`).
  2. Se cargó una **muestra determinística de `250,000` filas** en `bety.sensor_files` (el full tiene `1,170,394` y pesa ~950 MB en total) priorizando el 100 % de `rgb_fullfield` 2017–2018 (`1,759`), las fechas destacadas de la guía (`2017-08-07..10`, `2018-05-03`, `2018-05-19`, `2018-06-15`, `2018-07-07`) y muestreo balanceado por `zlib.crc32(globus_path)` entre `rgb_geotiff_plots` (`178,155`), `ir_geotiff_plots` (`37,955`) y `laser3d_las_plots` (`32,131`), filtrado estrictamente a parcelas existentes en `bety.sites`.
- **Notas para análisis / futura capa Silver-OLAP:**
  - Todas las filas de `bety.traits` tienen `checked = 0`.
  - `leaf_temperature` está en Kelvin.
  - Falta clima 2019–2020 en `weather_daily`.
  - Para consultas sin prefijo `bety.`, ejecutar `ALTER ROLE CURRENT_USER SET search_path = bety, public;`.

### B. Brazilian E-Commerce by Olist (`fmngvbdeynepyptvoboz`, esquemas `ecommerce` y `marketing`)
- **Origen:** [`mara/mara-olist-ecommerce-data`](https://github.com/mara/mara-olist-ecommerce-data), documentado en [propuestas/Devlights Propuestas.md](propuestas/Devlights%20Propuestas.md) y [olist/README.md](olist/README.md).
- **DDL y carga:** [olist/01_schema.sql](olist/01_schema.sql), [olist/02_constraints_and_indexes.sql](olist/02_constraints_and_indexes.sql) y [olist/load_olist_supabase.py](olist/load_olist_supabase.py).
- **Conteos verificados:**
  - `ecommerce` (9 tablas): `customers` (`99,441`), `geolocation` (`1,000,163`), `order_items` (`112,650`), `order_payments` (`103,886`), `order_reviews` (`100,000`), `orders` (`99,441`), `product_category_name_translations` (`71`), `products` (`32,951`), `sellers` (`3,095`).
  - `marketing` (2 tablas): `marketing_qualified_leads` (`8,000`), `closed_deals` (`842`).
- **Decisiones de integridad:**
  - PKs verificadas al 100 % sobre todas las tablas excepto `geolocation` (sin PK única en crudo; indexada por `geolocation_zip_code_prefix`).
  - `products.product_category_name` no tiene FK estricta hacia `product_category_name_translations` porque 2 categorías (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`) faltan en el CSV de traducción.
  - `closed_deals.seller_id` no tiene FK estricta hacia `ecommerce.sellers` porque 462 leads cerrados no registran ventas en `sellers`.
  - Los prefijos postales (`*_zip_code_prefix`) están como `VARCHAR(5)` para conservar ceros iniciales.

---

## 3. Cómo conectan los compañeros y sus agentes de programación

1. **Variables de entorno (`.env`):**
   - Copiar [`.env.example`](.env.example) a `.env` (ignorado por Git) y completar `<PASSWORD>`.
   - Usar **`*_DSN`** (Session Pooler, puerto `5432`) para scripts Python, `psql`, DBeaver y **Metabase**.
   - Usar **`*_TRANSACTION_DSN`** (Transaction Pooler, puerto `6543`) para aplicaciones o conexiones cortas concurrentes.

2. **MCP de Supabase para agentes (Antigravity / Claude Code / Cursor / Codex):**
   Agregar en `~/.gemini/antigravity/mcp_config.json` (o `.mcp.json` equivalente del cliente) y autenticar por OAuth 2.1 al reiniciar:
   ```json
   {
     "mcpServers": {
       "supabase-terraref": {
         "serverUrl": "https://mcp.supabase.com/mcp?project_ref=wzdfsiwstyoqqppbksct&features=docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cfeedback%2Cnotebooks"
       },
       "supabase-olist": {
         "serverUrl": "https://mcp.supabase.com/mcp?project_ref=fmngvbdeynepyptvoboz&features=docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cfeedback%2Cnotebooks"
       }
     }
   }
   ```
   *(Para entornos sin navegador/OAuth, se puede usar `SUPABASE_ACCESS_TOKEN` en el header `Authorization: Bearer <PAT>`.)*

3. **Agent Skills recomendadas:**
   ```bash
   npx skills add supabase/agent-skills
   ```
   Instala `supabase` y `supabase-postgres-best-practices`.

---

## 4. Próximos pasos pendientes del proyecto
- Elegir entre el equipo cuál de las dos bases (TERRA-REF u Olist) queda como base definitiva del TP Final.
- Diseñar y materializar el modelo OLAP (esquema estrella / vistas materializadas) y conectar **Metabase** al Session Pooler (`5432`, `sslmode=require`).
