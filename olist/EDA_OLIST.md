# Análisis Exploratorio de Datos (EDA) — Olist E-Commerce (OLTP → OLAP)

**Base de origen:** Supabase `fmngvbdeynepyptvoboz` (`ecommerce` + `marketing`, **224 MB** totales)
**Alcance OLAP:** Núcleo en esquema `ecommerce` (9 tablas) + anexo informativo de `marketing` (2 tablas).
**Arquitectura destino:** Esquema `olap` en PostgreSQL (Constelación de 3 hechos con Dimensiones Conformadas y Surrogate Keys enteras estilo Kimball), portable entre Supabase y una instancia PostgreSQL dedicada.

---

## 1. Inventario y volumen OLTP (conteos exactos)

| Esquema | Tabla | Filas exactas | Tamaño en BD | Rol en OLTP |
|---|---|---:|---:|---|
| `ecommerce` | `geolocation` | 1,000,163 | 75 MB | Coordenadas por prefijo postal (sin PK) |
| `ecommerce` | `order_items` | 112,650 | 28 MB | Ítems vendidos (resuelve N:N pedidos ↔ productos/vendedores) |
| `ecommerce` | `orders` | 99,441 | 28 MB | Cabecera y timestamps logísticos de cada pedido |
| `ecommerce` | `order_reviews` | 100,000 | 29 MB | Encuestas de satisfacción (N:M con pedidos) |
| `ecommerce` | `customers` | 99,441 | 24 MB | Cliente por pedido (`customer_id` vs `customer_unique_id`) |
| `ecommerce` | `order_payments` | 103,886 | 21 MB | Pagos por pedido y cuotas (1:N con pedidos) |
| `ecommerce` | `products` | 32,951 | 5.7 MB | Catálogo de productos y dimensiones físicas |
| `ecommerce` | `sellers` | 3,095 | 584 kB | Catálogo de vendedores |
| `ecommerce` | `product_category_name_translations` | 71 | 32 kB | Traducción portugués → inglés de categorías |
| `marketing` | `marketing_qualified_leads` | 8,000 | 1.4 MB | Leads B2B de vendedores (anexo) |
| `marketing` | `closed_deals` | 842 | 496 kB | Contratos cerrados de vendedores (anexo) |

---

## 2. Cobertura temporal y estacionalidad

- **Rango de compras (`order_purchase_timestamp`):** `2016-09-04` a `2018-10-17`.
- **Colas incompletas (tener en cuenta en gráficos mensuales de Metabase):**
  - Inicio: `2016-09` (4 pedidos), `2016-10` (324), `2016-11` (0), `2016-12` (1).
  - Cierre: `2018-09` (16 pedidos, 0 entregados), `2018-10` (4 pedidos, 0 entregados).
  - **Ventana operativa completa:** `2017-01` a `2018-08` (20 meses continuos).
- **Pico histórico:** **Noviembre 2017 (Black Friday)** con `7,544` pedidos (`7,289` entregados).

---

## 3. Líneas base financieras y operativas (para reconciliación OLTP ↔ OLAP)

### Pedidos (`ecommerce.orders`)
- Total de pedidos: **`99,441`**
  - `delivered`: `96,478` (97.02%) | `shipped`: `1,107` | `canceled`: `625` | `unavailable`: `609` | `invoiced`: `314` | `processing`: `301` | `created`: `5` | `approved`: `2`.
- **Logística (sobre `delivered` con fecha de entrega):**
  - Tiempo promedio de entrega: **12.56 días** (mediana **10.22 días**).
  - Margen respecto al estimado: llegan en promedio **11.18 días antes** de `order_estimated_delivery_date`.
  - **Entregas tardías (`delivered > estimated`):** **`7,826` pedidos** (**8.11%**).

### Ítems y GMV (`ecommerce.order_items`)
- Total de ítems: **`112,650`** en **`98,666`** pedidos (`775` pedidos sin ítems).
- **GMV productos (`SUM(price)`):** **R\$ 13,591,643.70** (min R\$ 0.85, prom R\$ 120.65, max R\$ 6,735.00).
- **Flete total (`SUM(freight_value)`):** **R\$ 2,251,909.54** (min R\$ 0.00, prom R\$ 19.99, max R\$ 409.68; `383` ítems con flete gratis).
- **Total ítems + flete:** **R\$ 15,843,553.24**.

### Pagos (`ecommerce.order_payments`)
- Total de registros: **`103,886`** en **`99,440`** pedidos (`1` pedido sin registro de pago; `2,961` pedidos multipago).
- **Total pagado (`SUM(payment_value)`):** **R\$ 16,008,872.12**.
- **Distribución por medio de pago:**
  - `credit_card`: `76,795` pagos (`76,505` pedidos) — **R\$ 12,542,084.19** (78.34%, promedio `3.51` cuotas, máx `24`).
  - `boleto`: `19,784` pagos — **R\$ 2,869,361.27** (17.92%).
  - `voucher`: `5,775` pagos (`3,866` pedidos) — **R\$ 379,436.87** (2.37%).
  - `debit_card`: `1,529` pagos — **R\$ 217,989.79** (1.36%).
  - `not_defined`: `3` pagos — R\$ 0.00.

### Satisfacción (`ecommerce.order_reviews`)
- `100,000` reseñas cubriendo los `99,441` pedidos (`57.42%` 5★, `19.20%` 4★, `8.29%` 3★, `3.24%` 2★, `11.86%` 1★).
- **Hallazgo central (Logística ↔ Satisfacción):**
  - Entregas a tiempo (`88,644` pedidos): puntaje promedio **4.28 ★**.
  - Entregas tardías (`7,826` pedidos): puntaje promedio **2.55 ★** (caída de **-1.73 estrellas**).

### Clientes, Productos y Geografía
- **Clientes:** `96,096` clientes reales (`customer_unique_id`). Tasa de recompra: **3.12%** (`2,997` clientes con >1 pedido; máximo 17 pedidos). `250` clientes compraron desde más de 1 prefijo postal y `39` desde más de 1 estado.
- **Top 5 categorías por GMV:** `health_beauty` (R\$ 1.26M), `watches_gifts` (R\$ 1.21M), `bed_bath_table` (R\$ 1.04M), `sports_leisure` (R\$ 988k), `computers_accessories` (R\$ 912k).
- **Concentración geográfica:** São Paulo (`SP`) concentra el **42.0%** de los pedidos (`41,746`) y el **59.7%** de los vendedores (`1,849`).

---

## 4. Anomalías detectadas y reglas de limpieza aplicadas al OLAP

| # | Tabla OLTP | Anomalía verificada | Impacto si no se limpia | Regla aplicada en `olap` |
|---|---|---|---|---|
| 1 | `geolocation` | `1,000,163` filas para `19,015` prefijos postales; **42** filas tienen coordenadas fuera de Brasil (`lat` fuera de `[-34, 5.5]` o `lng` fuera de `[-74, -34]`). | Producto cartesiano al cruzar por `zip_code_prefix` y pines en Europa/océano en mapas. | Deduplicar a 1 fila por `zip_code_prefix` usando mediana (`PERCENTILE_CONT(0.5)`) filtrando coordenadas dentro de Brasil. |
| 2 | `customers` / `sellers` vs `geolocation` | **`157` prefijos de clientes** y **`7` de vendedores** no existen en `geolocation`. | FKs rotas o pérdida de registros con `INNER JOIN`. | Construir `dim_geography` con la unión de `geolocation ∪ customers ∪ sellers` (dejando `lat/lng = NULL` en los 164 faltantes). |
| 3 | `order_items` vs `order_payments` vs `order_reviews` | `2,961` pedidos multipago, `555` pedidos con >1 reseña, `802` `review_id` compartidos entre pedidos, `775` pedidos sin ítems. | *Fan Trap*: duplicación de GMV/pagos y pérdida de tasa de cancelación en 1 sola tabla de hechos. | **Constelación de 3 hechos:** `fact_order_items`, `fact_orders` (con reseña y pago total agregados) y `fact_payments`. |
| 4 | `orders` | `8` pedidos `delivered` sin `order_delivered_customer_date`; `1,359` con `carrier_date < approved_at`; `23` con `delivered_customer_date < carrier_date`. | Tiempos negativos o `NULL` en KPIs de entrega. | Conservar todos los pedidos con banderas (`is_delivered`, `is_canceled`, `is_late_delivery`) y guardar `delivery_days` / `delay_days` como `NULL` si falta fecha o hay inversión inválida. |
| 5 | `products` | `610` productos sin categoría ni `photos_qty`; `13` productos con 2 categorías sin traducción (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`); typos `lenght` en 2 columnas; `2` pesos nulos y `4` con peso 0. | Categorías `NULL` en rankings y nombres de columnas con typos. | Corregir nombres (`product_name_length`, `product_description_length`), asignar `'unknown'` a nulos y traducción manual a las 2 categorías faltantes. |
| 6 | `order_payments` | `9` filas con `payment_value = 0`, `2` con `payment_installments = 0`, `3` con `payment_type = 'not_defined'`, `260` órdenes con diferencia > R\$ 0.05 entre pagos e ítems (diff neta R\$ 2,870.39). | Discrepancias sin explicar si se compara `SUM(payment_value)` con `SUM(price + freight)`. | Documentar ambos KPIs por separado (`GMV + Flete` en `fact_order_items` vs `Monto Pagado` en `fact_payments`) y conservar los registros sin borrarlos. |
| 7 | `customers` | `customer_id` es 1:1 con pedido (`99,441`); el cliente real es `customer_unique_id` (`96,096`). | Imposibilidad de medir recompra y LTV. | `dim_customer` a grano `customer_unique_id` + `customer_geo_key` en las tablas de hechos para preservar la dirección exacta de cada pedido. |

---

## 5. Arquitectura OLAP definitiva (Constelación de Hechos en `gold`)

```mermaid
erDiagram
    dim_metodo_pago ||--o{ hecho_pedidos : "metodo_pago_key"
    dim_estado_pedido ||--o{ hecho_pedidos : "estado_pedido_key"
    dim_estado_pedido ||--o{ hecho_items_pedido : "estado_pedido_key"
    dim_fecha ||--o{ hecho_pedidos : "fecha_compra_key"
    dim_fecha ||--o{ hecho_items_pedido : "fecha_compra_key"
    dim_cliente ||--o{ hecho_pedidos : "cliente_key"
    dim_cliente ||--o{ hecho_items_pedido : "cliente_key"
    dim_vendedor ||--o{ hecho_items_pedido : "vendedor_key"
    dim_producto ||--o{ hecho_items_pedido : "producto_key"
```

- **Dimensiones compartidas (3):** `dim_fecha` (`es_mes_completo`: ene 2017 – jul 2018), `dim_estado_pedido` (`es_venta_valida`, `es_entregado`), `dim_cliente` (grano `id_cliente_unico`, `region`, atributos de primera compra y `elegible_recompra` <= mar 2018).
- **Dimensiones específicas (3):** `dim_metodo_pago` (incluye fila `0 = Sin pago`), `dim_vendedor` (`estado`, `region`), `dim_producto` (`categoria`, `peso_g`).
- **Tablas de hechos (2):** `hecho_pedidos` (`99,441` filas, grano pedido) y `hecho_items_pedido` (`112,650` filas, grano ítem), sin métricas duplicadas de pedido en ítems (**8 tablas · 9 relaciones 1:N**).
- **Implementación ETL en Python:** [step2_clean_silver.py](../scripts/etl/step2_clean_silver.py) y [step3_transform_gold.py](../scripts/etl/step3_transform_gold.py).

---

## 6. Anexo — Esquema `marketing` (embudo B2B de vendedores)

El esquema `marketing` registra la captación B2B de comercios/vendedores (no compradores finales):
- **`marketing_qualified_leads`:** `8,000` leads (`2017-06-14` a `2018-05-31`). Principales canales: `organic_search` (`2,296`), `paid_search` (`1,586`), `social` (`1,350`), `unknown` (`1,099`), `direct_traffic` (`499`), `email` (`493`).
- **`closed_deals`:** `842` contratos cerrados (`2017-12-05` a `2018-11-14`; tasa de conversión MQL → Deal: **10.53%**). Principales rubros: `home_decor` (`105`), `health_beauty` (`93`), `car_accessories` (`77`), `household_utilities` (`71`).
- **Cruce con `ecommerce`:** solo **`380` de los `842` deals** (45.1%) registran ventas en `ecommerce.sellers` (`4,512` pedidos, `5,044` ítems, **R\$ 676,851.48** de GMV = **4.98%** del GMV total). Por su baja cobertura sobre el volumen transaccional, queda fuera del núcleo OLAP inicial y se conserva en `marketing` para análisis anexos de adquisición de sellers.
