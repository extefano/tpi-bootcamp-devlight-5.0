# Contexto para Agentes — TP Final Bootcamp Devlight 5.0

Este documento resume el estado actual del repositorio, las decisiones tomadas y la configuración de la base de datos OLTP levantada en Supabase para que cualquier agente de programación del equipo pueda continuar sin repetir trabajo.

---

## 1. Proyecto en Supabase (Plan Free — límite 500 MB)

| Propuesta | `project_ref` | URL del proyecto | Esquema(s) | Estado | Tamaño en BD |
|---|---|---|---|---|---|
| **Brazilian E-Commerce by Olist** | `fmngvbdeynepyptvoboz` | `https://fmngvbdeynepyptvoboz.supabase.co` | `ecommerce` (9 tablas) + `marketing` (2 tablas) | **Cargada, verificada y con RLS habilitado** | **224 MB** |

> [!IMPORTANT]
> - Las tablas **NO** están en `public`. Para verlas en Supabase Dashboard (*Database → Tables* o *Table Editor*), cambiar el selector de esquema de `public` a `ecommerce` o `marketing`.
> - Todas las tablas tienen **Row Level Security (RLS)** habilitado sin políticas públicas para proteger el acceso vía Data API (`anon`/`authenticated`).

---

## 2. Detalle de la base cargada

### Brazilian E-Commerce by Olist (`fmngvbdeynepyptvoboz`, esquemas `ecommerce` y `marketing`)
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
   - Usar **`OLIST_DSN`** (Session Pooler, puerto `5432`) para scripts Python, `psql`, DBeaver y **Metabase**.
   - Usar **`OLIST_TRANSACTION_DSN`** (Transaction Pooler, puerto `6543`) para aplicaciones o conexiones cortas concurrentes.

2. **MCP de Supabase para agentes (Antigravity / Claude Code / Cursor / Codex):**
   Agregar en `~/.gemini/antigravity/mcp_config.json` (o `.mcp.json` equivalente del cliente):
   ```json
   {
     "mcpServers": {
       "supabase-olist": {
         "serverUrl": "https://mcp.supabase.com/mcp?project_ref=fmngvbdeynepyptvoboz&features=docs%2Caccount%2Cdatabase%2Cdebugging%2Cdevelopment%2Cfunctions%2Cbranching%2Cfeedback%2Cnotebooks"
       }
     }
   }
   ```
   *(Para entornos sin navegador/OAuth, usar `@supabase/mcp-server-supabase` por Stdio con `--project-ref=fmngvbdeynepyptvoboz` y `SUPABASE_ACCESS_TOKEN`.)*

3. **Agent Skills recomendadas:**
   ```bash
   npx skills add supabase/agent-skills
   ```
   Instala `supabase` y `supabase-postgres-best-practices`.

---

## 4. Próximos pasos del proyecto
- Traducir nombres de tablas y atributos de Olist al español (en planificación).
- Diseñar y materializar el modelo OLAP (esquema estrella / vistas materializadas) y conectar **Metabase** al Session Pooler (`5432`, `sslmode=require`).
