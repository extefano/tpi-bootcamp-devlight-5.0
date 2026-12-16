# Análisis exploratorio — Olist (esquemas `ecommerce` y `marketing`)

Cifras obtenidas consultando la base en Supabase (223 MB). Compras entre 2016-09 y 2018-10.

## 1. Tablas y columnas

| Tabla | Filas | Grano (una fila es…) | Columnas | Nulos relevantes |
|---|---|---|---|---|
| `orders` | 99.441 | un pedido | `order_id` (PK), `customer_id` (FK), `order_status`, `order_purchase_timestamp`, `order_approved_at`, `order_delivered_carrier_date`, `order_delivered_customer_date`, `order_estimated_delivery_date` | aprobación 160, despacho 1.783, entrega 2.965 |
| `order_items` | 112.650 | una unidad dentro de un pedido | `order_id` + `order_item_id` (PK), `product_id`, `seller_id` (FK), `shipping_limit_date`, `price`, `freight_value` | ninguno |
| `order_payments` | 103.886 | un medio de pago de un pedido | `order_id` + `payment_sequential` (PK), `payment_type`, `payment_installments`, `payment_value` | ninguno |
| `order_reviews` | 100.000 | una reseña de un pedido | `review_id` + `order_id` (PK), `review_score`, `review_comment_title`, `review_comment_message`, `review_creation_date`, `review_answer_timestamp` | título 88 %, mensaje 58 % |
| `customers` | 99.441 | un cliente **por pedido** | `customer_id` (PK), `customer_unique_id`, `customer_zip_code_prefix`, `customer_city`, `customer_state` | ninguno |
| `products` | 32.951 | un producto | `product_id` (PK), `product_category_name`, `product_name_lenght`, `product_description_lenght`, `product_photos_qty`, `product_weight_g`, `product_length_cm`, `product_height_cm`, `product_width_cm` | categoría 610, medidas 2 |
| `sellers` | 3.095 | un vendedor | `seller_id` (PK), `seller_zip_code_prefix`, `seller_city`, `seller_state` | ninguno |
| `geolocation` | 1.000.163 | un punto de un prefijo postal (**sin PK**) | `geolocation_zip_code_prefix`, `geolocation_lat`, `geolocation_lng`, `geolocation_city`, `geolocation_state` | — |
| `product_category_name_translations` | 71 | una categoría | `product_category_name` (PK), `product_category_name_english` | ninguno |
| `marketing_qualified_leads` | 8.000 | un lead | `mql_id` (PK), `first_contact_date`, `landing_page_id`, `origin` | origen 60 |
| `closed_deals` | 842 | un lead convertido | `mql_id` (PK/FK), `seller_id`, `sdr_id`, `sr_id`, `won_date`, `business_segment`, `lead_type`, `lead_behaviour_profile`, `has_company`, `has_gtin`, `average_stock`, `business_type`, `declared_product_catalog_size`, `declared_monthly_revenue` | `has_company`, `has_gtin`, `average_stock`, tamaño de catálogo: más del 90 % |

`product_name_lenght` y `product_description_lenght` están escritas así en el origen.

## 2. Relaciones

```mermaid
erDiagram
  customers ||--|| orders : customer_id
  orders ||--o{ order_items : order_id
  orders ||--o{ order_payments : order_id
  orders ||--|{ order_reviews : order_id
  products ||--o{ order_items : product_id
  sellers ||--o{ order_items : seller_id
  product_category_name_translations |o--o{ products : "categoria (sin FK)"
  marketing_qualified_leads ||--o| closed_deals : mql_id
  closed_deals |o--o| sellers : "seller_id (sin FK)"
  geolocation }o..o{ customers : "zip (N a N)"
  geolocation }o..o{ sellers : "zip (N a N)"
```

## 3. A qué prestar atención

### Críticas (dan números mal sin dar error)

1. **Fan-out entre ítems, pagos y reseñas.** Las tres cuelgan de `orders` en relación 1 a N. Unir ítems con pagos da 16.566.544 en vez de 15.843.553 (precio + flete, todos los estados): **4,6 % inflado**. Agregar cada una a nivel pedido antes de unir, o dejarlas en tablas de hechos separadas.
2. **`customer_id` no es la persona.** Hay uno por pedido. Para recompra usar `customer_unique_id`: 96.096 personas, 2.997 con más de un pedido. De ellas, 250 usaron más de un código postal, así que la ubicación pertenece al pedido.
3. **`geolocation` multiplica filas.** 19.015 prefijos para un millón de filas. Reducir a una fila por prefijo (mediana de lat/lng, ciudad y estado más frecuentes) antes de unir. Además: 8.556 prefijos con más de un nombre de ciudad, 8 con más de un estado, 42 puntos fuera de Brasil. Quedan sin coincidencia 278 clientes y 7 vendedores (usar `LEFT JOIN`).
4. **Tipos de fecha mezclados.** `order_purchase_timestamp` es `timestamp` sin zona; las demás fechas de pedidos son `timestamptz`. Unificar (por ejemplo `col AT TIME ZONE 'UTC'` en las `timestamptz`) antes de calcular tiempos de entrega.

### Reglas de negocio a definir

5. **Estados.** delivered 96.478 · shipped 1.107 · canceled 625 · unavailable 609 · invoiced 314 · processing 301 · created 5 · approved 2. Definir qué cuenta como venta y escribirlo.
6. **Qué es "ingreso".** `price` (mercadería), `price + freight_value` (con flete) o `payment_value` (cobrado). En 249 pedidos pagos e ítems difieren en más de R$ 1.
7. **775 pedidos sin ítems** (603 unavailable, 164 canceled, 8 otros) y 1 sin pago. Un `INNER JOIN` los elimina.
8. **Reseñas duplicadas.** 555 pedidos tienen más de una y 802 `review_id` aparecen en varios pedidos. Regla sugerida: quedarse con la última por `review_answer_timestamp`.
9. **Multi-vendedor.** 1.278 pedidos tienen más de un vendedor, y la reseña y la entrega son del pedido, no del vendedor. Atribuirlas por vendedor es una aproximación.

### Calidad de datos

10. **Categorías:** 610 productos sin categoría y 13 con categoría sin traducción (`pc_gamer`, `portateis_cozinha_e_preparadores_de_alimentos`). Usar `COALESCE(inglés, portugués, 'sin_categoria')`.
11. **Fechas incoherentes:** 1.359 despachos anteriores a la aprobación, 23 entregas anteriores al despacho, 8 `delivered` sin fecha de entrega, 6 no `delivered` con fecha. `shipping_limit_date` llega hasta 2020.
12. **Meses incompletos:** 2016 casi vacío (329 pedidos) y 2018-09/10 con 20 pedidos. Excluirlos de las tendencias.
13. **Valores raros:** 9 pagos en 0 o menos, 3 con tipo `not_defined`, 2 con 0 cuotas, 4 productos con peso 0.
14. **Marketing:** solo 380 de los 842 vendedores captados existen en `sellers` (los 462 restantes no vendieron). Leads desde 2017-06 hasta 2018-05; cierres hasta 2018-11, después del último pedido.

## 4. Propuesta de modelo OLAP (esquema `olap`)

| Tabla de hechos | Grano | Medidas | Dimensiones |
|---|---|---|---|
| `fact_ventas` | ítem de pedido | precio, flete | fecha de compra, producto, vendedor, cliente, geografía, estado del pedido |
| `fact_pedidos` | pedido | total de ítems, total pagado, días de aprobación y de entrega, atraso, puntaje de reseña | fechas (compra, entrega, estimada), cliente, geografía, estado |
| `fact_pagos` | pago | valor, cuotas | fecha, tipo de pago |
| `fact_funnel` (opcional) | lead | convertido, días hasta el cierre | fecha de contacto y cierre, origen, segmento, vendedor |

Dimensiones: `dim_fecha`, `dim_cliente` (por `customer_unique_id`), `dim_producto` (categoría ya traducida), `dim_vendedor`, `dim_geografia` (una fila por prefijo postal).

Notas:

- No sumar medidas de pedido (total pagado, puntaje) desde `fact_ventas`.
- Contar pedidos con `COUNT(DISTINCT order_id)` en `fact_ventas`.
- El ticket medio y el porcentaje de atraso no son aditivos: calcularlos como cociente de sumas.
- Guardar importes como `numeric(12,2)`; en el origen son `double precision`.
- Agregar una fila "desconocido" en las dimensiones para no perder hechos.
- El plan Free tiene 500 MB y ya hay 223 MB (`geolocation` ocupa 74). No copiar `geolocation` cruda al esquema `olap`.

## 5. Preguntas para decidir con el equipo

1. ¿Qué estados cuentan como venta?
2. ¿Ingreso con o sin flete?
3. ¿El funnel de marketing entra en el alcance?
