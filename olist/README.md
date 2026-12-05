# Brazilian E-Commerce by Olist (Supabase `fmngvbdeynepyptvoboz`)

Carga completa de la base OLTP de Olist en el proyecto Supabase `fmngvbdeynepyptvoboz`, a partir del repositorio público [`mara/mara-olist-ecommerce-data`](https://github.com/mara/mara-olist-ecommerce-data).

## Estructura cargada

- **Esquema `ecommerce` (9 tablas principales de la propuesta):**
  - `customers` (99.441 filas) — PK `(customer_id)`
  - `geolocation` (1.000.163 filas) — sin PK única en crudo; indexada por `geolocation_zip_code_prefix`
  - `product_category_name_translations` (71 filas) — PK `(product_category_name)`
  - `products` (32.951 filas) — PK `(product_id)`
  - `sellers` (3.095 filas) — PK `(seller_id)`
  - `orders` (99.441 filas) — PK `(order_id)`, FK → `customers`
  - `order_items` (112.650 filas) — PK `(order_id, order_item_id)`, FKs → `orders`, `products`, `sellers`
  - `order_payments` (103.886 filas) — PK `(order_id, payment_sequential)`, FK → `orders`
  - `order_reviews` (100.000 filas) — PK `(review_id, order_id)`, FK → `orders`
- **Esquema `marketing` (2 tablas adicionales del funnel de Olist):**
  - `marketing_qualified_leads` (8.000 filas) — PK `(mql_id)`
  - `closed_deals` (842 filas) — PK `(mql_id)`, FK → `marketing_qualified_leads`

> [!NOTE]
> Se preservan los datos crudos sin alterar:
> - `products.product_category_name` contiene 2 categorías (`pc_gamer` y `portateis_cozinha_e_preparadores_de_alimentos`) ausentes en `product_category_name_translation.csv`, por lo que esa relación no lleva FK estricta.
> - `closed_deals.seller_id` incluye 462 leads cerrados sin ventas registradas en `ecommerce.sellers`, por lo que tampoco lleva FK estricta.
> - Los prefijos postales (`*_zip_code_prefix`) se almacenan como `VARCHAR(5)` para no perder ceros iniciales.

## Cómo ejecutar la carga

```powershell
# Activar el entorno virtual del repositorio
.\.venv\Scripts\Activate.ps1

# Cargar usando la connection string (Session Pooler, puerto 5432) de Supabase
python olist\load_olist_supabase.py --dsn "postgresql://postgres.fmngvbdeynepyptvoboz:<PASSWORD>@<HOST>:5432/postgres?sslmode=require"
```

También podés definir la variable de entorno `OLIST_DSN` en lugar de pasar `--dsn`.

## Conexión desde Metabase / SQL

- En Metabase, conectar usando los datos del **Session Pooler** de Supabase (`port 5432`, `sslmode=require`).
- Referenciar las tablas con su esquema (`ecommerce.orders`, `ecommerce.order_items`, etc.) o incluir `ecommerce, marketing` en los esquemas sincronizados de Metabase.
