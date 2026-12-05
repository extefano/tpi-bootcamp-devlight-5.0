### **Brazilian E-Commerce by Olist**

**Qué es y de dónde sale**

Es un conjunto de **datos comerciales 100% reales** publicados de forma abierta por **Olist**, una empresa brasileña que conecta a pequeños comercios con los principales marketplaces de Brasil. Está disponible públicamente en Kaggle (\[https\://www\.kaggle.com/datasets/olistbr/brazilian-ecommerce\](https\://www\.kaggle.com/datasets/olistbr/brazilian-ecommerce)) y registra **99.441 pedidos** realizados entre **2016 y 2018** (\~1,5 millones de filas sumando la tabla de geolocalización). Para proteger la privacidad, los identificadores están anonimizados, los códigos postales recortados a los primeros 5 dígitos (zip\_code\_prefix) y las menciones a empresas en los comentarios fueron reemplazadas por nombres de casas de *Game of Thrones*.

### **Por qué conviene para el TP Final**

* **Cumple todas las consignas del TP:** es una base relacional OLTP de 9 tablas con decenas de miles de registros y relaciones **N:N reales** (orders ↔ products y orders ↔ sellers resueltas mediante order\_items), lista para desnormalizar en PostgreSQL y levantar en AWS EC2 (t3.small, 2 GB RAM) sin quedarse cortos de memoria.  
* **Tendencias genuinas para analizar:** al ser transacciones reales y no generadas al azar, aparecen patrones claros en Metabase como picos de estacionalidad (por ejemplo, Black Friday en noviembre de 2017), evolución de facturación entre 2016 y 2018, uso intensivo de pagos en cuotas con tarjeta de crédito y correlación directa entre atrasos logísticos y reseñas negativas (1 a 5 estrellas).  
* **Gran potencial visual en el dashboard:** combina ventas, fletes, medios de pago, tiempos de despacho/entrega (real vs. estimado), reseñas de satisfacción y coordenadas geográficas de todo Brasil para armar mapas por estado/ciudad, rankings de categorías y análisis de desempeño de vendedores.  
* **Criterios de desnormalización claros para el informe:** justifica de forma natural el paso de OLTP a modelo estrella (juntar products con su tabla de traducción de categorías, construir una dimensión geográfica limpia a partir de geolocation, separar dim\_date y cuidar la granularidad entre ítems y pagos para no duplicar métricas).

### **Estructura de las 9 tablas y sus campos**

| Tabla | Claves | Campos |
| :---- | :---- | :---- |
| **orders** | **PK:** order\_id  **FK:** customer\_id | order\_id, customer\_id, order\_status, order\_purchase\_timestamp, order\_approved\_at, order\_delivered\_carrier\_date, order\_delivered\_customer\_date, order\_estimated\_delivery\_date |
| **order\_items** | **PK:** (order\_id, order\_item\_id) **FK:** order\_id, product\_id, seller\_id | order\_id, order\_item\_id, product\_id, seller\_id, shipping\_limit\_date, price, freight\_value |
| **order\_payments** | **PK:** (order\_id, payment\_sequential) **FK:** order\_id | order\_id, payment\_sequential, payment\_type, payment\_installments, payment\_value |
| **order\_reviews** | **PK:** (review\_id, order\_id) **FK:** order\_id | review\_id, order\_id, review\_score, review\_comment\_title, review\_comment\_message, review\_creation\_date, review\_answer\_timestamp |
| **customers** | **PK:** customer\_id  **Ref:** customer\_zip\_code\_prefix | customer\_id, customer\_unique\_id, customer\_zip\_code\_prefix, customer\_city, customer\_state |
| **sellers** | **PK:** seller\_id  **Ref:** seller\_zip\_code\_prefix | seller\_id, seller\_zip\_code\_prefix, seller\_city, seller\_state |
| **products** | **PK:** product\_id  **FK:** product\_category\_name | product\_id, product\_category\_name, product\_name\_lenght, product\_description\_lenght, product\_photos\_qty, product\_weight\_g, product\_length\_cm, product\_height\_cm, product\_width\_cm |
| **product\_category\_name\_translation** | **PK:** product\_category\_name | product\_category\_name, product\_category\_name\_english |
| **geolocation** | *Sin PK única en crudo*  **Ref:** geolocation\_zip\_code\_prefix | geolocation\_zip\_code\_prefix, geolocation\_lat, geolocation\_lng, geolocation\_city, geolocation\_state |

### 

### **Cuatro detalles técnicos a mencionar al grupo**

* **geolocation sin clave única:** un mismo zip\_code\_prefix tiene múltiples coordenadas (lat, lng), por lo que antes de cruzarla en el OLAP hay que agruparla a 1 fila por prefijo para no multiplicar pedidos.  
* **Dos IDs en customers:** el sistema genera un customer\_id distinto por cada pedido; para analizar clientes reales y recompra se usa customer\_unique\_id.  
* **Granularidad entre ítems, pagos y reseñas:** un pedido puede tener varios ítems en order\_items y varios medios de pago en order\_payments (por ejemplo, voucher \+ tarjeta), así que nunca deben unirse directo sin agregar antes uno de los lados.  
* **Formato de prefijos y nombres:** conviene guardar los zip\_code\_prefix como texto (VARCHAR(5)) para no perder los ceros iniciales de São Paulo, y tener en cuenta que products trae el typo original lenght en dos columnas.

