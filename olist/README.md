# Brazilian E-Commerce by Olist (Supabase `fmngvbdeynepyptvoboz`)

Carga completa de la base OLTP de Olist en español en el proyecto Supabase `fmngvbdeynepyptvoboz`, a partir del repositorio público [`mara/mara-olist-ecommerce-data`](https://github.com/mara/mara-olist-ecommerce-data).

## Estructura cargada (en español)

- **Esquema `ecommerce` (9 tablas principales):**
  - `clientes` (99.441 filas) — PK `(id_cliente)`
  - `geolocalizacion` (1.000.163 filas) — sin PK única en crudo; indexada por `prefijo_codigo_postal`
  - `traduccion_categorias_producto` (71 filas) — PK `(nombre_categoria_portugues)`, incluye `nombre_categoria` en español
  - `productos` (32.951 filas) — PK `(id_producto)`
  - `vendedores` (3.095 filas) — PK `(id_vendedor)`
  - `pedidos` (99.441 filas) — PK `(id_pedido)`, FK → `clientes`
  - `items_pedido` (112.650 filas) — PK `(id_pedido, id_item_pedido)`, FKs → `pedidos`, `productos`, `vendedores`
  - `pagos_pedido` (103.886 filas) — PK `(id_pedido, secuencia_pago)`, FK → `pedidos`
  - `resenas_pedido` (100.000 filas) — PK `(id_resena, id_pedido)`, FK → `pedidos`
- **Esquema `marketing` (2 tablas del funnel de Olist):**
  - `leads_calificados` (8.000 filas) — PK `(id_mql)`
  - `acuerdos_cerrados` (842 filas) — PK `(id_mql)`, FK → `leads_calificados`

> [!NOTE]
> - Todas las tablas tienen **Row Level Security (RLS)** habilitado.
> - `productos.nombre_categoria` contiene 2 categorías (`pc_gamer` y `portatiles_cocina_y_procesadores_alimentos`) ausentes en `product_category_name_translation.csv`, por lo que esa relación no lleva FK estricta.
> - `acuerdos_cerrados.id_vendedor` incluye 462 leads cerrados sin ventas registradas en `ecommerce.vendedores`, por lo que tampoco lleva FK estricta.
> - Los prefijos postales (`prefijo_codigo_postal`) se almacenan como `VARCHAR(5)` para no perder ceros iniciales.

## Cómo ejecutar la carga

```powershell
# Activar el entorno virtual del repositorio
.\.venv\Scripts\Activate.ps1

# Cargar usando la connection string (Session Pooler, puerto 5432) de Supabase
python olist\load_olist_supabase.py --dsn "postgresql://postgres.fmngvbdeynepyptvoboz:<PASSWORD>@<HOST>:5432/postgres?sslmode=require"
```

También podés definir la variable de entorno `OLIST_DSN` en lugar de pasar `--dsn`.

## Conexión a la base

- **Extracción y consultas puntuales:** Supabase (PostgreSQL 17) se accede por el **Session Pooler** (`port 5432`, `sslmode=require`). La AWS Lambda del pipeline usa un rol de solo lectura (`sql/00_supabase_readonly_role.sql`).
- **Análisis y dashboards:** Metabase no se conecta a Supabase; lee el esquema `gold` del Data Warehouse PostgreSQL 16 en la EC2, que el pipeline Medallion carga desde estas tablas. Ver [EDA_OLIST.md](EDA_OLIST.md) y [ANALITICA_Y_CONSULTAS_OLAP.md](ANALITICA_Y_CONSULTAS_OLAP.md).
- Para consultas directas, referenciar las tablas con su esquema (`ecommerce.pedidos`, `ecommerce.items_pedido`, etc.).
