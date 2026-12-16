# Olist: el negocio vive de captar clientes, y la entrega es lo que lo sostiene

Guion para la presentación final: **5 minutos**, 3 actos, 9 gráficos y un cierre.

**Tesis:** Olist crece casi solo con clientes nuevos. Fidelizar no alcanza para salvar el negocio, porque la recompra tiene un techo bajo. Lo que sí está en nuestras manos es la entrega: el atraso reduce la poca recompra que hay y empeora las reseñas.

**Modelo:** esquema `gold` (pipeline Python Medallion) · `hecho_pedidos` (grano pedido) · `hecho_items_pedido` (grano ítem) · dimensiones `dim_fecha`, `dim_estado_pedido`, `dim_cliente`, `dim_producto`, `dim_vendedor`, `dim_metodo_pago`.
**Criterios:** venta válida = `dim_estado_pedido.es_venta_valida = TRUE` · tendencias con `dim_fecha.es_mes_completo = TRUE` (ene-2017 a jul-2018) · cliente = `dim_cliente` (grano `id_cliente_unico`) · recompra medida sobre cohorte `elegible_recompra = TRUE` (primera compra ≤ mar-2018).

---

## Acto 1 · El escenario y el freno (1 min 30 s)

**Pregunta protagonista:** ¿cuánto del volumen depende de clientes nuevos, y qué empuja la facturación?

- En 2017 los pedidos se multiplican por 6; en 2018 se estancan entre 6.000 y 7.000 por mes.
- **Más del 97 % de los compradores de cada mes son nuevos** (`es_primer_pedido = TRUE`).
- El ticket promedio se mantiene estable (R$ 125–150): lo que se frena es la cantidad de pedidos, no su valor.

**1. Evolución mensual de pedidos, GMV y ticket promedio**
Línea o combo (barras + línea) desde `hecho_pedidos` + `dim_fecha` + `dim_estado_pedido`. Filtro `es_venta_valida = TRUE` y `es_mes_completo = TRUE`. Métricas: `Count(id_pedido)`, `Sum(valor_productos + total_flete)` y `Sum(valor_productos) / Count(id_pedido)`, agrupadas por `anio_mes`.

**2. Clientes nuevos vs. recurrentes por mes**
Barras apiladas (100 % o absoluto) desde `hecho_pedidos`, segmentado por `es_primer_pedido`, mismos filtros que el gráfico 1, midiendo `Count(id_pedido)`.

**3. Top categorías por GMV**
Barras horizontales desde `hecho_items_pedido` + `dim_producto` + `dim_estado_pedido`. Filtro `es_venta_valida = TRUE`, agrupado por `categoria`, `Sum(valor_total_item)` descendente (top 10).

---

## Acto 2 · El giro: lo que la recompra no puede resolver (1 min 30 s)

**Pregunta protagonista:** ¿cuánto cae la recompra si la primera entrega llega tarde, y qué más la mueve?

Cohorte `elegible_recompra = TRUE` (primera compra hasta mar-2018, para que todos hayan tenido tiempo de volver):

- **Techo estructural:** vuelve a comprar entre el 3 y el 4 %. Fidelizar sola no salva el negocio.
- **Pero la entrega pesa:** con la primera entrega a tiempo la recompra es más alta que con entrega tardía.
- **Puente al acto 3:** el atraso también empeora las reseñas, la vidriera de un negocio que vive de captar clientes.

**4. Tasa de recompra — cohorte madura vs. toda la base**
Barras de dos columnas desde `dim_cliente`: % de `es_cliente_recurrente = TRUE` filtrando `elegible_recompra = TRUE` frente al mismo % sin filtrar.

**5. Recompra según si la primera entrega fue tardía**
Barras desde `dim_cliente` (`elegible_recompra = TRUE`), agrupado por `primera_compra_fue_tardia`, midiendo % de `es_cliente_recurrente = TRUE`.

**6. Recompra según puntaje de la primera reseña y uso de voucher**
Dos barras comparativas desde `dim_cliente` (`elegible_recompra = TRUE`): (a) % de `es_cliente_recurrente = TRUE` por corte de `puntaje_primera_review` (≤2 vs. ≥4) y (b) el mismo % por `uso_voucher_primera_compra`.

---

## Acto 3 · Dónde está la palanca: la entrega (1 min 30 s)

**Pregunta protagonista:** ¿dónde se pierde el tiempo de entrega, y qué le cuesta eso al negocio?

| Etapa | Peso relativo |
|---|---|
| Aprobación del pago | bajo |
| Despacho del vendedor | medio |
| **Tránsito del correo** | **alto — cuello de botella principal** |

- El cuello de botella es la **logística de transporte**, no el pago ni el vendedor.
- El 8,1 % de los pedidos entregados llega después de la fecha estimada, y eso cuesta casi 1,7 estrellas de reseña.

**7. Reparto de tiempos de entrega**
Barras apiladas (total o por `anio_mes`) desde `hecho_pedidos` filtrando `dim_estado_pedido.es_entregado = TRUE`, con `Average(dias_aprobacion)`, `Average(dias_despacho_vendedor)` y `Average(dias_transito_correo)`.

**8. Entrega tardía / multivendedor vs. reseñas**
Dos barras desde `hecho_pedidos` (`es_entregado = TRUE`): (a) % de `es_resena_negativa = TRUE` y `Average(puntaje_resena_promedio)` por `es_entrega_tardia`, (b) lo mismo por `es_multivendedor`.

**9. Atraso promedio por región/estado**
Barras horizontales o mapa desde `hecho_pedidos` + `dim_cliente` (`es_entregado = TRUE`), agrupado por `region` o `estado`, con `Average(dias_demora)` (negativo = llegó antes; positivo = llegó después).

---

## Cierre · Qué haríamos (45 s)

1. **Atacar el tránsito** en las regiones con más atraso (acuerdos con transportistas o centros de distribución).
2. **Exigir plazos de despacho** a los vendedores y categorías que más se atrasan (`despacho_en_termino = FALSE` en `hecho_items_pedido`).
3. **Medir en el tablero:** % de entregas tarde, % de reseñas de 1–2 ★ y recompra a 90 días.

*Queda margen para una pregunta.*

---

## Anexo · Para la ronda de preguntas

| Pregunta | Dato o estado |
|---|---|
| ¿Qué peso tienen las cuotas y los medios de pago en el ticket? | Pendiente — `dim_metodo_pago.rango_cuotas` vs. `Average(valor_productos)` en `hecho_pedidos`. Poco prioritario porque el ticket no cayó. |
| ¿Qué vendedores incumplen más su plazo de despacho y qué volumen mueven? | Pendiente — `hecho_items_pedido` + `dim_vendedor`, `despacho_en_termino = FALSE` vs. `Sum(precio)`, filtrando vendedores con mínimo de pedidos. |
| ¿Qué categorías tienen mayor ticket y menor peso de flete (`ratio_flete`)? | Pendiente — dispersión `Average(precio)` vs. `Average(ratio_flete)` por `categoria` en `hecho_items_pedido`. |
| ¿Cuánto tarda en volver quien vuelve? | Mediana ~28 días desde la primera compra. |
| ¿Qué categorías de primera compra retienen más? | Muebles/decoración y cama-mesa-baño rondan 4,5–4,6 %; ninguna llega al 5 %. |
