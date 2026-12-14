# Identidad Visual y Paleta de Colores — Portal Olist Analytics (Grupo 10)

Guía de referencia visual derivada de la presentación del proyecto (`Presentacion_Olist_Grupo10_Devlights_AWS.pptx`) para mantener consistencia entre:

1. **Portal web Streamlit** (`ia/` — login, navegación, Dashboards y Asistente IA).
2. **Tableros y gráficos de Metabase** (aplicación manual en cada pregunta/dashboard).

---

## 1. Paleta oficial del proyecto

### Superficies, bordes y tipografía

| Token | Hex | Uso principal |
| :--- | :---: | :--- |
| Fondo principal (Canvas) | `#FBF6F1` | Lienzo crema cálido de toda la aplicación |
| Superficie elevada (Cards) | `#FFFFFF` | Tarjetas de contenido, formularios, marco de dashboards y respuestas IA |
| Superficie secundaria | `#F4E7DA` | Barra lateral, pills neutros, mensajes del usuario y fondos suaves |
| Borde cálido | `#E6CAB1` | Bordes de tarjetas, inputs, divisores y marco del embed de Metabase |
| Acento tierra / Arena | `#C9996D` | Separadores destacados y series secundarias/neutras en gráficos |
| Texto principal (Títulos) | `#2A1A12` | Encabezados, números KPI y títulos de gráficos |
| Texto cuerpo | `#5D4B41` | Párrafos, descripciones y etiquetas de ejes |
| Texto secundario (Muted) | `#7A685D` | Captions, pies de página, metadatos y texto auxiliar |

- **Tipografía:** `Poppins` (pesos `400`, `500`, `600`, `700`; fallback `sans-serif`).
- **Motivo gráfico:** arcos concéntricos cálidos en degradado `#FFE5DE` → `#FFAD87` → `#E1A16A` → `#C9996D` (en portada/login y esquina superior derecha de las vistas internas).

### Acentos semánticos (alineados a la Slide 8 del PPT)

| Rol semántico | Color principal | Tono oscuro / hover | Fondo suave (tint) | Uso en el portal y en BI |
| :--- | :---: | :---: | :---: | :--- |
| **Primario / Marca / BI** | `#ED5700` | `#B84200` | `#FFE5DE` | Botones primarios, pestaña activa, foco de KPIs y serie principal en gráficos |
| **Asistente IA / Insights** | `#8E448F` | `#6E3270` | `#F4E8F5` (borde `#D7B5D8`) | Distintivos del Asistente IA (Bedrock), tarjetas de sugerencias e insights destacados |
| **Positivo / Validado** | `#156441` | `#0F4C31` | `#E6F4EC` | Entregas a tiempo, crecimiento/recompra positiva, badge de consulta validada y estado en producción |
| **Crítico / Negativo** | `#9E2A2B` | `#7D1F20` | `#FDE8E8` | Atrasos severos (`>7` días), caídas, alertas críticas y errores |

---

## 2. Cómo alinear los gráficos y tableros en Metabase (paso a paso)

Como la instancia utiliza **Metabase Open Source**, el marco externo del tablero se integra automáticamente desde el portal Streamlit (`#FFFFFF` con borde `#E6CAB1` sobre el fondo `#FBF6F1`), mientras que los colores de las series y métricas dentro de cada gráfico se ajustan directamente en Metabase.

### A. Orden recomendado de colores por serie (gráficos de barras, líneas y torta)

Copiar y pegar estos códigos hexadecimales en **Visualización → Display → Color** de cada pregunta en Metabase:

1. **Serie principal / Volumen / Destacado:** `#ED5700` *(naranja Olist)*
2. **Serie base / Comparativa neutra / Barras de contexto:** `#E1A16A` o `#C9996D` *(ocre / arena)*
3. **Serie positiva / Meta / Entregas a tiempo:** `#156441` *(verde bosque)*
4. **Serie secundaria / Segmento especial / Cupones:** `#8E448F` *(ciruela)*
5. **Serie crítica / Atraso severo / Contracción:** `#9E2A2B` *(rojo terracota)*
6. **Línea de tendencia / Total general:** `#2A1A12` *(espresso oscuro)*

### B. Convención por pestaña del dashboard de Olist

| Pestaña de Metabase | Gráfico / KPI típico | Colores sugeridos |
| :--- | :--- | :--- |
| **1. Crecimiento y Demanda** | Pedidos/GMV mensual | Barras base `#E1A16A`, pico o foco `#ED5700`, línea de tendencia `#2A1A12` |
| **1. Crecimiento y Demanda** | Top categorías / métodos de pago | Principal `#ED5700`, secundarias `#C9996D` y `#8E448F` |
| **2. Recompra y Valor** | Cohorte / recompra a tiempo vs. tardía | A tiempo `#156441`, tardía `#9E2A2B`, con cupón `#8E448F`, referencia `#ED5700` |
| **3. Operación y Entrega** | Tramos de atraso (`A tiempo`, `1–3 d`, `4–7 d`, `>7 d`) | `#156441` → `#E1A16A` → `#ED5700` → `#9E2A2B` *(misma escala que la Slide 7 del PPT)* |
| **3. Operación y Entrega** | Brecha regional (demanda vs. oferta) | Demanda `#ED5700` vs. oferta `#156441` (o `#C9996D`) |

### C. Reglas rápidas de formato condicional en tablas de Metabase

- **Bueno / sobre objetivo** (ej. entrega a tiempo, score ≥ 4,2, recompra alta): fondo `#E6F4EC`, texto `#156441`.
- **Atención / intermedio** (ej. atraso 1–3 días, score 3,0–4,0): fondo `#FFE5DE`, texto `#B84200`.
- **Crítico / bajo objetivo** (ej. atraso ≥ 4 días, score < 3,0, flete alto): fondo `#FDE8E8`, texto `#9E2A2B`.

---

## 3. Dónde está implementada la estética en el código

- [ia/.streamlit/config.toml](../ia/.streamlit/config.toml): tokens nativos del tema de Streamlit (`primaryColor`, `backgroundColor`, `secondaryBackgroundColor`, `textColor`, etc.).
- [ia/nucleo/estilos.py](../ia/nucleo/estilos.py): paleta centralizada (`PALETA`, `COLORES_GRAFICO`), carga de fuente **Poppins**, arcos concéntricos SVG y estilos de tarjetas, navegación, login, iframe de Metabase y chat IA.
- [ia/assets/](../ia/assets/): logos de Devlights (`devlights.png`) y AWS (`aws.png`) usados en la pantalla de login.
