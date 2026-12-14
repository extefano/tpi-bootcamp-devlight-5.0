# Storytelling Olist (presentación de 5 a 7 minutos)

**Idea principal:** Olist depende de captar clientes nuevos y la recompra tiene techo, así que para sostener las ventas hay que arreglar la operación.

## Tesis ejecutiva
- **Problema:** entre enero y julio de 2018, los vendedores activos por mes subieron un 29% (968 a 1.245), pero los pedidos bajaron un 13% y las ventas un 7%. Sumar vendedores no alcanzó para crecer.
- **Estrategia, en 3 frentes:** acercar la oferta a las zonas con demanda, quitar fricciones en la entrega y lograr que vuelvan los que ya compraron.

## Hilo conductor
Olist creció sumando clientes que compran una sola vez. Cuando ese crecimiento se frena, sumar vendedores no alcanza: hay que cuidar la experiencia de cada compra, y esa experiencia se decide sobre todo en la entrega.

Filtros base (salvo que se indique otra cosa): `es_venta_valida = True` en ventas y `es_entregado = True` en entregas.

---

## Acto 1: Creció en 2017, se frenó en 2018 (1,5 min)

> Olist creció fuerte en 2017, entra en una meseta en 2018 y más del 96% de los pedidos de cada trimestre son de clientes nuevos.

### 1. Las ventas crecieron en 2017 y se frenaron en 2018
- **Gráfico:** combo mensual (barras de monto vendido, línea de pedidos).
- **Metabase:** `hecho_pedidos` por `anio_mes`, con `es_mes_completo = True` (hasta julio 2018). `Sum(valor_productos)` y `Count(id_pedido)`.
- **Qué se ve:** las ventas pasan de R$ 120 mil en enero de 2017 a un pico de R$ 1 millón en noviembre (Black Friday). En 2018 se mantienen entre R$ 840 y 990 mil, y bajan desde junio.
- **Conclusión:** el crecimiento se frenó.

### 2. Más de 96 de cada 100 pedidos son de clientes nuevos
- **Gráfico:** barras apiladas al 100% (nuevos vs. recurrentes).
- **Metabase:** `hecho_pedidos` por trimestre, segmentado por `es_primer_pedido`, con `es_mes_completo = True`. `Count(id_pedido)`.
- **Qué se ve:** entre el 96,5% y el 97,9% de los pedidos de cada trimestre son de clientes nuevos.
- **Conclusión:** cada mes hay que volver a conseguir casi todas las ventas.

### 3. Tres estados concentran el 63% de las ventas
- **Gráfico:** barras horizontales por estado.
- **Metabase:** `hecho_pedidos` + `dim_cliente`, por `estado`. `Sum(valor_productos)`.
- **Qué se ve:** São Paulo tiene el 38% de las ventas, Río de Janeiro el 13% y Minas Gerais el 12%. El Nordeste suma un 11%, con menos del 2% de los vendedores.
- **Conclusión:** la demanda está concentrada, y en el Nordeste hay compradores con poca oferta cerca. El 95% de lo que compran viene de otra región.
- **Para decir:** "Cuando un cliente del Nordeste compra a un vendedor de su región, el pedido tarda 14 días en vez de 20, el flete baja un 35% y la nota sube de 3,8 a 4,2."

**Transición:** si casi todos son nuevos, ¿podemos hacer que vuelvan?

---

## Acto 2: La recompra ayuda, pero no salva (1,5 min)

> La recompra ronda el 4% y una primera entrega tardía la baja cerca de un 23% (de 4,0% a 3,1%).

### 4. Solo 4 de cada 100 clientes vuelven a comprar
- **Gráfico:** número grande (KPI).
- **Metabase:** `dim_cliente` con `elegible_recompra = True` (primera compra hasta marzo 2018). % de `es_cliente_recurrente = True`.
- **Qué se ve:** 3,9% de los clientes volvió a comprar.
- **Conclusión:** de cada 100 clientes, unos 96 no vuelven.

### 5. Si la primera entrega llega tarde, la recompra cae un 23%
- **Gráfico:** dos barras (a tiempo vs. tarde).
- **Metabase:** mismo filtro que el 4, agrupado por `primera_compra_fue_tardia`.
- **Qué se ve:** la recompra es 4,0% con entrega a tiempo y 3,1% con entrega tarde.
- **Conclusión:** fallar la primera entrega reduce cerca de un 23% las chances de que vuelvan.

### 6. Con cupón vuelven apenas un poco más: 4,7% contra 3,9%
- **Gráfico:** dos barras (con y sin voucher).
- **Metabase:** mismo filtro que el 4, agrupado por `uso_voucher_primera_compra`.
- **Cuidado al contarlo:** muestra una asociación, no prueba que el cupón cause la recompra.
- **Qué se ve:** con cupón vuelve el 4,7%; sin cupón, el 3,9%.
- **Conclusión:** el cupón es una palanca para probar, no una solución probada: la diferencia es chica y son solo 2.593 clientes.
- **Para decir:** "La categoría de la primera compra también pesa: cama, mesa y baño tiene 5,9% de recompra y artículos novedosos, 1,9%."

**Transición:** la entrega afecta la recompra y también lo que ven los clientes nuevos, que son las reseñas.

---

## Acto 3: Dónde arreglar la operación (3 min)

> Cada pedido mal entregado puede terminar en una reseña pública que le cuesta a la próxima venta.

### 7. La demora está en el transporte, no en el despacho
- **Gráfico:** barra apilada con las tres etapas.
- **Metabase:** `hecho_pedidos`. `Average` de `dias_aprobacion`, `dias_despacho_vendedor` y `dias_transito_correo`.
- **Qué se ve:** de 12,6 días promedio, 9,3 son de transporte, 2,9 de despacho y 0,4 de aprobación. En las entregas tardías el transporte sube a 25,7 días.
- **Conclusión:** el principal cuello de botella es el transporte.
- **Para decir:** "En el 72% de las entregas tardías, el vendedor había despachado a tiempo." (pedidos de un solo vendedor)

### 8. Desde 4 días de atraso, al menos 6 de cada 10 califican mal
- **Gráfico:** barras por tramo de atraso.
- **Metabase:** `hecho_pedidos` con reseña no nula, por tramos de `dias_demora`. % de `es_resena_negativa = True` (1 y 2 estrellas).
- **Qué se ve:** las reseñas de 1 y 2 estrellas son 9,5% a tiempo, 20% con 1 a 3 días de atraso, 62% con 4 a 7 y 79% con 8 o más.
- **Conclusión:** pasados los 3 días de atraso, la mayoría de los clientes califica mal.

### 9. Si el pedido se divide, 1 de cada 2 califica mal
- **Gráfico:** dos barras (uno vs. varios vendedores).
- **Metabase:** `hecho_pedidos` con reseña no nula, por `es_multivendedor`. % de `es_resena_negativa = True`.
- **Qué se ve:** con un vendedor, 13% de reseñas negativas; con varios, 48%.
- **Conclusión:** partir el pedido empeora mucho la experiencia. Son pocos casos (1.275 pedidos), pero muy fáciles de identificar.

---

## Cierre (30 seg)

**Conclusión:** Olist no tiene solo un problema de cantidad de vendedores. Casi todos sus clientes compran una vez, y una mala entrega le cuesta una reseña negativa y la chance de que vuelvan. Antes de salir a buscar más, conviene cuidar mejor a los que llegan.

1. **Acercar la oferta:** sumar vendedores en el Nordeste (Salvador, Recife, Fortaleza) y mejorar la última milla en Río de Janeiro.
2. **Quitar fricciones:** acortar el transporte en rutas largas, controlar a quienes despachan tarde y hacer seguimiento por envío en pedidos partidos.
3. **Fidelizar:** proteger la primera entrega, probar cupones para la segunda compra y ofrecer categorías con más recompra.

## Datos de reserva para el jurado
- **Nordeste:** la recompra allí es 3,0%, contra 4,3% en Río de Janeiro.
- **Río de Janeiro:** 13% de las ventas, 12% de entregas tarde y nota 3,86.
- **Sin stock:** 609 pedidos pagados quedaron como no disponibles, con nota 1,53.
- **Contexto:** el paro de camioneros de mayo y junio de 2018 puede explicar parte de las demoras.

## Gráfico de apoyo (fuera de los 9)

### Apoyo. Moda y hogar son las que más recompran; el Nordeste, la que menos
- **Gráfico:** dos paneles de barras horizontales (categoría y región).
- **Metabase:** mismo filtro que el 4, agrupado por `categoria_primera_compra` (desde 1.000 clientes) y por `region`.
- **Qué se ve:** moda, bolsos y accesorios tiene 7,0% de recompra; muebles y decoración y cama, mesa y baño, 5,9%. Por región, el Sudeste tiene 4,1% y el Nordeste, 3,0%.
- **Conclusión:** conviene probar acciones de recompra primero en esas categorías. En el Nordeste hay margen para mejorar.
