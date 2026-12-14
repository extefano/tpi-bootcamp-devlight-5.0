# Contexto para Agentes — TP Final Bootcamp Devlight 5.0

Este documento resume el estado actual del repositorio, las decisiones tomadas y la configuración de la base de datos OLTP levantada en Supabase para que cualquier agente de programación del equipo pueda continuar sin repetir trabajo.

---

## 1. Proyecto en Supabase (PostgreSQL 17, Plan Free — límite 500 MB)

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
- **Conteos verificados (tablas y columnas en español):**
  - `ecommerce` (9 tablas): `clientes` (`99,441`), `geolocalizacion` (`1,000,163`), `items_pedido` (`112,650`), `pagos_pedido` (`103,886`), `resenas_pedido` (`100,000`), `pedidos` (`99,441`), `traduccion_categorias_producto` (`71`), `productos` (`32,951`), `vendedores` (`3,095`).
  - `marketing` (2 tablas): `leads_calificados` (`8,000`), `acuerdos_cerrados` (`842`).
- **Decisiones de integridad:**
  - PKs verificadas al 100 % sobre todas las tablas excepto `geolocalizacion` (sin PK única en crudo; indexada por `prefijo_codigo_postal`).
  - `productos.nombre_categoria` no tiene FK estricta hacia `traduccion_categorias_producto` porque 2 categorías (`pc_gamer`, `portatiles_cocina_y_procesadores_alimentos`) faltan en el CSV de traducción.
  - `acuerdos_cerrados.id_vendedor` no tiene FK estricta hacia `ecommerce.vendedores` porque 462 leads cerrados no registran ventas en `vendedores`.
  - Los prefijos postales (`prefijo_codigo_postal`) están como `VARCHAR(5)` para conservar ceros iniciales.

---

## 3. Cómo conectan los compañeros y sus agentes de programación

1. **Variables de entorno (`.env`):**
   - Copiar [`.env.example`](.env.example) a `.env` (ignorado por Git) y completar `<PASSWORD>`.
   - Usar **`OLIST_DSN`** (Session Pooler, puerto `5432`) para scripts Python, `psql` y DBeaver.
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

## 4. Estado actual del proyecto
- **Pipeline Medallion en producción:** AWS Lambda (Python 3.14) extrae las 9 tablas de `ecommerce` a S3; `scripts/orchestrator.py` corre en la EC2 vía AWS SSM y carga `bronze` → `silver` → `gold` en el Data Warehouse PostgreSQL 16 (Docker), con cuadratura de totales y aviso por Amazon SNS. EventBridge programa la ejecución diaria, que también puede lanzarse a demanda.
- **Modelo `gold`:** constelación de 2 tablas de hechos y 6 dimensiones (9 relaciones 1:N) + 4 vistas analíticas. Ver [olist/EDA_OLIST.md](olist/EDA_OLIST.md) y [olist/ANALITICA_Y_CONSULTAS_OLAP.md](olist/ANALITICA_Y_CONSULTAS_OLAP.md).
- **BI y portal:** Metabase lee `gold` desde el Data Warehouse (no desde Supabase). El portal Streamlit con asistente IA (Amazon Bedrock, Nova 2 Lite) se publica en https://dashboard-g10-olist.dev.ar detrás de Caddy (HTTPS).
- **Operación:** CI/CD con GitHub Actions (pytest + deploy por OIDC y SSM), monitoreo con Amazon CloudWatch y diagrama de arquitectura en [docs/arquitectura](docs/arquitectura/README.md).
