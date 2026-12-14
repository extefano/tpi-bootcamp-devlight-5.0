# Análisis Exploratorio de Datos (EDA) — Olist E-Commerce (OLTP → OLAP)

**Base de origen:** Supabase `fmngvbdeynepyptvoboz` (`ecommerce` + `marketing`, **224 MB** totales), PostgreSQL 17.
**Alcance OLAP:** Núcleo en esquema `ecommerce` (9 tablas) + anexo informativo de `marketing` (2 tablas).
**Arquitectura destino:** esquema `gold` del Data Warehouse PostgreSQL 16 (Docker en EC2): **constelación de 2 tablas de hechos y 6 dimensiones (9 relaciones 1:N)** con claves sustitutas enteras estilo Kimball, cargada por el pipeline Medallion en Python (`bronze` → `silver` → `gold`).

---

## 1. Inventario y volumen OLTP (conteos exactos)

| Esquema | Tabla | Filas exactas | Tamaño en BD | Rol en OLTP |
|---|---|---:|---:|---|
| `ecommerce` | `geolocalizacion` | 1,000,163 | 75 MB | Coordenadas por prefijo postal (sin PK) |
| `ecommerce` | `items_pedido` | 112,650 | 28 MB | Ítems vendidos (resuelve N:N pedidos ↔ productos/vendedores) |
| `ecommerce` | `pedidos` | 99,441 | 28 MB | Cabecera y fechas logísticas de cada pedido |
| `ecommerce` | `resenas_pedido` | 100,000 | 29 MB | Encuestas de satisfacción (N:M con pedidos) |
| `ecommerce` | `clientes` | 99,441 | 24 MB | Cliente por pedido (`id_cliente` vs `id_cliente_unico`) |
| `ecommerce` | `pagos_pedido` | 103,886 | 21 MB | Pagos por pedido y cuotas (1:N con pedidos) |
| `ecommerce` | `productos` | 32,951 | 5.7 MB | Catálogo de productos y dimensiones físicas |
| `ecommerce` | `vendedores` | 3,095 | 584 kB | Catálogo de vendedores |
| `ecommerce` | `traduccion_categorias_producto` | 71 | 32 kB | Nombres de categoría en portugués, inglés y español |
| `marketing` | `leads_calificados` | 8,000 | 1.4 MB | Leads B2B de vendedores (anexo) |
| `marketing` | `acuerdos_cerrados` | 842 | 496 kB | Contratos cerrados de vendedores (anexo) |

---

## 2. Cobertura temporal y estacionalidad

- **Rango de compras (`fecha_compra`):** `2016-09-04` a `2018-10-17`.
- **Colas incompletas (tener en cuenta en gráficos mensuales de Metabase):**
  - Inicio: `2016-09` (4 pedidos), `2016-10` (324), `2016-11` (0), `2016-12` (1).
  - Cierre: `2018-09` (16 pedidos, 0 entregados), `2018-10` (4 pedidos, 0 entregados).
  - **Ventana operativa completa:** `2017-01` a `2018-08` (20 meses continuos). En `gold`, `dim_fecha.es_mes_completo` marca enero 2017 – julio 2018 para las tendencias del dashboard.
- **Pico histórico:** **Noviembre 2017 (Black Friday)** con `7,544` pedidos (`7,289` entregados).

---

## 3. Líneas base financieras y operativas (para reconciliación OLTP ↔ OLAP)

### Pedidos (`ecommerce.pedidos`)
- Total de pedidos: **`99,441`**
  - `entregado`: `96,478` (97.02%) | `enviado`: `1,107` | `cancelado`: `625` | `no_disponible`: `609` | `facturado`: `314` | `en_proceso`: `301` | `creado`: `5` | `aprobado`: `2`.
- **Logística (sobre `entregado` con fecha de entrega):**
  - Tiempo promedio de entrega: **12.56 días** (mediana **10.22 días**).
  - Margen respecto al estimado: llegan en promedio **11.18 días antes** de `fecha_entrega_estimada`.
  - **Entregas tardías (`fecha_entrega_cliente > fecha_entrega_estimada`):** **`7,826` pedidos** (**8.11%**).

### Ítems y GMV (`ecommerce.items_pedido`)
- Total de ítems: **`112,650`** en **`98,666`** pedidos (`775` pedidos sin ítems).
- **GMV productos (`SUM(precio)`):** **R\$ 13,591,643.70** (min R\$ 0.85, prom R\$ 120.65, max R\$ 6,735.00).
- **Flete total (`SUM(valor_flete)`):** **R\$ 2,251,909.54** (min R\$ 0.00, prom R\$ 19.99, max R\$ 409.68; `383` ítems con flete gratis).
- **Total ítems + flete:** **R\$ 15,843,553.24** (mismo total que verifica la cuadratura del pipeline en `gold`).

### Pagos (`ecommerce.pagos_pedido`)
- Total de registros: **`103,886`** en **`99,440`** pedidos (`1` pedido sin registro de pago; `2,961` pedidos multipago).
- **Total pagado (`SUM(valor_pago)`):** **R\$ 16,008,872.12**.
- **Distribución por medio de pago (`tipo_pago`):**
  - `tarjeta_credito`: `76,795` pagos (`76,505` pedidos) — **R\$ 12,542,084.19** (78.34%, promedio `3.51` cuotas, máx `24`).
  - `boleto_bancario`: `19,784` pagos — **R\$ 2,869,361.27** (17.92%).
  - `cupon`: `5,775` pagos (`3,866` pedidos) — **R\$ 379,436.87** (2.37%).
  - `tarjeta_debito`: `1,529` pagos — **R\$ 217,989.79** (1.36%).
  - `no_definido`: `3` pagos — R\$ 0.00.

### Satisfacción (`ecommerce.resenas_pedido`)
- `100,000` reseñas cubriendo los `99,441` pedidos (`57.42%` 5★, `19.20%` 4★, `8.29%` 3★, `3.24%` 2★, `11.86%` 1★).
- **Hallazgo central (Logística ↔ Satisfacción):**
  - Entregas a tiempo (`88,644` pedidos): puntaje promedio **4.28 ★**.
  - Entregas tardías (`7,826` pedidos): puntaje promedio **2.55 ★** (caída de **-1.73 estrellas**).

### Clientes, Productos y Geografía
- **Clientes:** `96,096` clientes reales (`id_cliente_unico`). Tasa de recompra sobre todos los clientes: **3.12%** (`2,997` clientes con >1 pedido; máximo 17 pedidos). El dashboard mide la recompra sobre la cohorte madura (primera compra hasta marzo 2018): **3.91%**. `250` clientes compraron desde más de 1 prefijo postal y `39` desde más de 1 estado.
- **Top 5 categorías por GMV:** `salud_y_belleza` (R\$ 1.26M), `relojes_y_regalos` (R\$ 1.21M), `cama_mesa_y_bano` (R\$ 1.04M), `deportes_y_ocio` (R\$ 988k), `informatica_y_accesorios` (R\$ 912k).
- **Concentración geográfica:** São Paulo (`SP`) concentra el **42.0%** de los pedidos (`41,746`) y el **59.7%** de los vendedores (`1,849`).

---

## 4. Anomalías detectadas y reglas de limpieza aplicadas

| # | Tabla OLTP | Anomalía verificada | Impacto si no se limpia | Regla aplicada en `silver` / `gold` |
|---|---|---|---|---|
| 1 | `geolocalizacion` | `1,000,163` filas para `19,015` prefijos postales; **42** filas tienen coordenadas fuera de Brasil (`latitud` fuera de `[-34, 5.5]` o `longitud` fuera de `[-74, -34]`). | Producto cartesiano al cruzar por `prefijo_codigo_postal` y pines en Europa/océano en mapas. | `silver.geolocalizacion_limpia`: un punto por `prefijo_codigo_postal` (mediana de latitud y longitud) usando solo coordenadas dentro de Brasil. |
| 2 | `clientes` / `vendedores` vs `geolocalizacion` | **`157` prefijos de clientes** y **`7` de vendedores** no existen en `geolocalizacion`. | FKs rotas o pérdida de registros con `INNER JOIN`. | Estado y región se toman del propio cliente o vendedor (`dim_cliente.region`, `dim_vendedor.region`), así ningún registro se pierde por prefijos sin coordenadas. |
| 3 | `items_pedido` vs `pagos_pedido` vs `resenas_pedido` | `2,961` pedidos multipago, `555` pedidos con >1 reseña, `802` `id_resena` compartidos entre pedidos, `775` pedidos sin ítems. | *Fan Trap*: duplicación de GMV/pagos y pérdida de tasa de cancelación en 1 sola tabla de hechos. | **Constelación de 2 hechos:** `hecho_items_pedido` (grano ítem) y `hecho_pedidos` (grano pedido, con reseña promedio y pagos resumidos: `metodo_pago_key`, `max_cuotas` y `uso_voucher`). |
| 4 | `pedidos` | `8` pedidos `entregado` sin `fecha_entrega_cliente`; `1,359` con `fecha_entrega_transportista < fecha_aprobacion`; `23` con `fecha_entrega_cliente < fecha_entrega_transportista`. | Tiempos negativos o `NULL` en KPIs de entrega. | Se conservan todos los pedidos con banderas (`dim_estado_pedido.es_entregado`, `es_venta_valida`, `hecho_pedidos.es_entrega_tardia`) y los tiempos por etapa (`dias_aprobacion`, `dias_despacho_vendedor`, `dias_transito_correo`, `dias_entrega_total`, `dias_demora`) quedan en `NULL` si falta una fecha o el orden es inválido. |
| 5 | `productos` | `610` productos sin categoría ni `cantidad_fotos`; `13` productos con 2 categorías sin traducción (`pc_gamer`, `portatiles_cocina_y_procesadores_alimentos`); `2` pesos nulos y `4` con peso 0. | Categorías `NULL` en rankings. | Categorías vacías → `sin_categoria`, traducción manual de las 2 categorías faltantes y nombres de columna corregidos desde la carga (`longitud_nombre`, `longitud_descripcion`). |
| 6 | `pagos_pedido` | `9` filas con `valor_pago = 0`, `2` con `cuotas_pago = 0`, `3` con `tipo_pago = 'no_definido'`, `260` pedidos con diferencia > R\$ 0.05 entre pagos e ítems (diferencia neta R\$ 2,870.39). | Discrepancias sin explicar si se compara `SUM(valor_pago)` con `SUM(precio + valor_flete)`. | La venta oficial es **productos + flete** (`valor_productos` + `total_flete` en `hecho_pedidos`, `valor_total_item` en `hecho_items_pedido`); los registros de pago se conservan sin borrar y se resumen por pedido. |
| 7 | `clientes` | `id_cliente` es 1:1 con pedido (`99,441`); el cliente real es `id_cliente_unico` (`96,096`). | Imposibilidad de medir recompra y LTV. | `dim_cliente` a grano `id_cliente_unico`, con atributos de primera compra (`primera_compra_fecha`, `primera_compra_fue_tardia`, `puntaje_primera_review`) y `elegible_recompra` para la cohorte madura. |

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
- **Dimensiones específicas (3):** `dim_metodo_pago` (medio de pago y rango de cuotas; incluye fila `0 = Sin pago`), `dim_vendedor` (`estado`, `region`), `dim_producto` (`categoria`, `peso_g`).
- **Tablas de hechos (2):** `hecho_pedidos` (`99,441` filas, grano pedido) y `hecho_items_pedido` (`112,650` filas, grano ítem), sin métricas duplicadas de pedido en ítems (**8 tablas · 9 relaciones 1:N**).
- **Vistas analíticas (4):** `vw_ventas_mensuales`, `vw_ventas_por_categoria`, `vw_desempeno_logistico` y `vw_metodos_pago_resumen`, filtradas con la definición oficial de venta (`es_venta_valida`).
- **Implementación ETL en Python:** [step2_clean_silver.py](../scripts/etl/step2_clean_silver.py) y [step3_transform_gold.py](../scripts/etl/step3_transform_gold.py).

---

## 6. Anexo — Esquema `marketing` (embudo B2B de vendedores)

El esquema `marketing` registra la captación B2B de comercios/vendedores (no compradores finales):
- **`leads_calificados`:** `8,000` leads (`2017-06-14` a `2018-05-31`). Principales orígenes: `busqueda_organica` (`2,296`), `busqueda_paga` (`1,586`), `redes_sociales` (`1,350`), `desconocido` (`1,099`), `trafico_directo` (`499`), `correo_electronico` (`493`).
- **`acuerdos_cerrados`:** `842` contratos cerrados (`2017-12-05` a `2018-11-14`; tasa de conversión MQL → acuerdo: **10.53%**). Principales segmentos: `decoracion_hogar` (`105`), `salud_belleza` (`93`), `accesorios_auto` (`77`), `utilidades_domesticas` (`71`).
- **Cruce con `ecommerce`:** **`380` de los `842` acuerdos** (45.1%) registran ventas en `ecommerce.vendedores` (`4,512` pedidos, `5,044` ítems, **R\$ 676,851.48** de GMV = **4.98%** del GMV total). Como describe otro proceso de negocio (captación de vendedores), queda fuera del modelo `gold` y se conserva en `marketing` para análisis de adquisición de vendedores.
