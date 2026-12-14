# Olist vs TERRA-REF: comparativa para elegir la base del TP

Cifras obtenidas consultando las dos bases cargadas en Supabase (solo lectura).

## Recomendación: Olist

Es la opción con menos riesgo para llegar a un modelo estrella y un dashboard defendibles: el dominio se entiende sin explicación, tiene relaciones N:N directas y cubre ventas, logística, pagos, satisfacción y geografía.

TERRA-REF es más original y tiene una historia muy buena (sequía y crecimiento del sorgo), pero exige explicar el dominio y cuidar más la granularidad. Conviene si el equipo prioriza diferenciarse.

## Vista rápida

| Criterio | Olist | TERRA-REF |
|---|---|---|
| Dominio | E-commerce en Brasil | Agricultura de precisión (sorgo, Arizona) |
| Tablas | 11 (`ecommerce` 9 + `marketing` 2) | 13 (`bety`) |
| Tamaño en Supabase (de 500 MB) | 224 MB | 323 MB |
| Hecho principal | `order_items`: 112.650 | `traits`: 754.653 |
| Período | sep 2016 a oct 2018 (útil: ene 2017 a ago 2018) | abr a sep 2017 y abr a ago 2018 (225 días con mediciones) |
| Relaciones N:N | Directas: pedidos con productos y vendedores vía `order_items` | Indirectas: variedades, parcelas y variables se cruzan a través de `traits` |
| Curva de aprendizaje | Baja | Media o alta |
| Originalidad | Baja (dataset muy conocido en Kaggle) | Alta |
| Datos incompletos por el plan Free | No | Sí: muestra de 250.000 de 1.170.394 fotos |

## Olist

### Qué se puede mostrar

| Pregunta | Lo que dicen los datos |
|---|---|
| ¿Cuánto se vende? | 13,6 M BRL en productos y 2,25 M en fletes, sobre 98.666 pedidos con ítems |
| ¿Hay estacionalidad? | Noviembre 2017 tuvo 7.544 pedidos contra 4.631 en octubre (+63 %) |
| ¿Se cumple la entrega? | 12,6 días promedio; 6,8 % de los entregados llega después de la fecha estimada |
| ¿La demora afecta la reseña? | Sí: 4,28 estrellas a tiempo contra 2,26 con atraso |
| ¿Cómo se paga? | Tarjeta de crédito es el medio principal (76.795 pagos, 3,5 cuotas promedio), luego boleto (19.784) |
| ¿Qué se vende más? | Por facturación: belleza y salud, relojes y regalos, cama/mesa/baño, deporte, informática |
| ¿Dónde están los clientes? | SP 41.746, RJ 12.852, MG 11.635 (sobre 99.441 registros de cliente) |
| ¿Vuelven a comprar? | Poco: 2.997 de 96.096 clientes únicos (3,1 %) |

### Cuidados de calidad

- Los meses de los extremos están casi vacíos (sep 2016: 4, dic 2016: 1, sep 2018: 16, oct 2018: 4) y noviembre 2016 no tiene pedidos. Filtrar a ene 2017 a ago 2018.
- `customer_id` cambia en cada pedido; para clientes reales usar `customer_unique_id`.
- `geolocation` tiene 1.000.163 filas para 19.015 prefijos: agrupar a una fila por prefijo. Hay 42 puntos fuera de Brasil y 278 clientes sin coordenadas.
- 610 productos sin categoría y 2 categorías sin traducción.
- Reseñas: 100.000 filas para 99.441 pedidos y 99.173 `review_id` distintos. Agregar por pedido antes de unir.
- No unir `order_items` con `order_payments` sin agregar antes uno de los dos.
- `order_purchase_timestamp` no tiene zona horaria y las otras fechas del pedido sí. Unificar en el modelo OLAP.
- `marketing` aporta poco: de 842 leads cerrados solo 380 tienen vendedor en `sellers`, y 797 declaran facturación vacía o cero.

### Modelo estrella tentativo

- **Hechos:** `fact_order_items` (grano: ítem de pedido), `fact_orders` (grano: pedido, con tiempos de entrega, pago total y puntaje).
- **Dimensiones:** fecha, cliente, producto (con categoría), vendedor, geografía, medio de pago.

## TERRA-REF

### Qué se puede mostrar

| Pregunta | Lo que dicen los datos |
|---|---|
| ¿Cómo crece el cultivo? | `canopy_height` (98.137 mediciones) y `canopy_cover` (165.782) permiten curvas por variedad y temporada |
| ¿Cómo afecta la sequía? | 9 ago 2017: hoja a 43,6 °C en el grupo sin riego contra 33,2 °C en el otro. 30 ago, invertido: 36,3 contra 44,9 °C |
| ¿Qué variedades rinden más? | 353 variedades; 351 medidas en 2017 y 326 en 2018 |
| ¿Cómo se ve el lote? | `sites` tiene fila y columna: se puede armar un mapa de parcelas |
| ¿Cómo viene el clima? | Datos diarios de 2017, 2018 y 2021 a 2025 |
| ¿Se pueden ver fotos? | `sensor_files` guarda el enlace a cada archivo; solo el 20,6 % de las combinaciones parcela y fecha con mediciones tiene archivo en la muestra |

### Cuidados de calidad

- Hay 89.215 combinaciones de parcela, variedad, tratamiento, variable, método y fecha con más de una fila. Definir si el hecho guarda cada lectura o el promedio diario.
- `traits.mean` mezcla variables con unidades distintas: nunca promediar sin filtrar por variable.
- `leaf_temperature` está en Kelvin y algunas variables no tienen unidad.
- Todas las filas tienen `checked = 0`: no sirve como filtro de calidad.
- La sequía solo existe en 2017 y compara dos grupos con riego cortado en quincenas distintas. 2018 es una temporada aparte, no un control simultáneo.
- Falta el clima 2019 y 2020. `weather_envlog` solo cubre abr 2017 a ago 2018.
- Solo 149 de 353 variedades tienen coordenadas de origen.
- Las fotos térmicas y los escaneos 3D de la muestra son de 2018; los mosaicos completos, de 2017.

### Modelo estrella tentativo

- **Hechos:** `fact_trait_daily` (grano: parcela, variable, método y día), `fact_weather_daily`.
- **Dimensiones:** fecha, parcela (con fila y columna), variedad, variable, método, tratamiento.

## Para decidir en equipo

1. ¿La consigna pide relaciones N:N como tablas puente explícitas? Si es así, Olist cumple más claramente. Esta comparativa no revisó la consigna oficial.
2. ¿Pesa más la originalidad o la seguridad de llegar a tiempo?
3. ¿Alguien del equipo se anima a explicar el dominio agrícola en la defensa?
