# Diagrama de Arquitectura — Olist Analytics

El diagrama de arquitectura **oficial** es la **Opción B (todo en uno)**: [`propuesta-b-completo.svg`](propuesta-b-completo.svg),
con la arquitectura de datos y la franja de despliegue en una sola lámina. Suma lo que hoy tiene el proyecto: portal web
(Caddy + Streamlit + Metabase), asistente con Amazon Bedrock, monitoreo con CloudWatch, Security Group y despliegue con GitHub Actions.
Convenciones: **línea continua = datos**, **línea punteada = llamadas y notificaciones**, flechas de un solo sentido,
**naranja = AWS** y **gris oscuro = fuera de AWS**.

![Diagrama de arquitectura (Opción B)](export/propuesta-b-completo.png)

## Versión anterior y otra opción descartada

`diagrama.svg` (versión original, reconstruida desde Canva) ya **no es el diagrama oficial**: se conserva porque de él sale la capa base
de `arquitectura-olist-animada.html`. La **Opción A** (dos láminas) quedó como alternativa descartada.

![Versión anterior](export/diagrama.png)

**Opción A — dos láminas:** arquitectura de datos ([`propuesta-a-datos.svg`](propuesta-a-datos.svg)) + despliegue aparte ([`propuesta-a-deployment.svg`](propuesta-a-deployment.svg)).

![Opción A: arquitectura de datos](export/propuesta-a-datos.png)

![Opción A: deployment](export/propuesta-a-deployment.png)

**Opción A — dos láminas:** arquitectura de datos ([`propuesta-a-datos.svg`](propuesta-a-datos.svg)) + despliegue aparte ([`propuesta-a-deployment.svg`](propuesta-a-deployment.svg)).

![Opción A: arquitectura de datos](export/propuesta-a-datos.png)

![Opción A: deployment](export/propuesta-a-deployment.png)

## Archivos

| Archivo | Qué es |
|---|---|
| **`propuesta-b-completo.svg`** | **Diagrama oficial** (Opción B). Es la fuente que se edita; su PNG está en `export/propuesta-b-completo.png` |
| `diagrama.svg` | Versión anterior. Alimenta la capa base del HTML animado (sección siguiente) |
| `assets/` | Íconos PNG (`aws-lambda.png`, `amazon-s3.png`…), fuente Poppins (licencia OFL en `assets/fonts/OFL.txt`) y SVG originales descargados (`assets/svg/`) |
| `arquitectura-olist-animada.html` | Versión interactiva y animada, sin conexión ni CDN: flujos animados, filtros, clics por componente y simulación ELT. Su capa base (`#diagrama-base`) **se genera** desde `diagrama.svg` |
| `export/diagrama.png` | PNG 4096 × 3072, para el informe y las presentaciones |
| `export/diagrama-autocontenido.svg` | Un solo archivo con fuentes e íconos embebidos (sirve en Google Docs, `<img>` y GitHub) |
| `tools/` | Scripts para previsualizar, comparar, exportar y descargar íconos |

## Cómo está organizado `diagrama.svg`

Sistema de coordenadas: `viewBox="0 0 768 576"` (exporta a 1024 × 768 px). Capas, de abajo hacia arriba:

1. **`#capa-fondo`**: franjas de color `fondo-arena`, `fondo-ocre`, `fondo-salmon`, `fondo-rosa` y `fondo-blanco`, más la línea de puntos `frontera-supabase-aws`. Para recolorear basta con cambiar el `fill`.
2. **`#capa-contenedores`**: `caja-ec2`, `caja-medallion`, `caja-olist` y `monitor`.
3. **`#capa-flechas`**: un `<g id="flecha-origen-destino">` por flecha, con su rótulo si lo tiene.
   - Clases: `flecha` (negra, opacidad 0,6), `flecha discontinua` y `flecha naranja`.
   - Puntas: `marker-end="url(#punta)"`; para doble sentido se agrega también `marker-start`.
4. **`#capa-nodos`**: un `<g id="nodo-…">` por componente (ícono + textos). Para mover uno entero se le agrega `transform="translate(dx dy)"` y después se ajustan las flechas que llegan.

Los textos usan clases (`titulo-grande`, `titulo`, `rotulo`, `rotulo-flecha`, `numero`, `capa-titulo`, `capa-subtitulo`) y van centrados: cada línea es un `<tspan>` con su `x`/`y`.

## Flujo de trabajo

Requisitos: Python 3.12 + `pip install playwright pillow numpy fonttools brotli` y `python -m playwright install chromium`.

```bash
cd docs/arquitectura
# 1. editar diagrama.svg (a mano, con un agente o en Inkscape)
# 2. previsualizar
python tools/render.py diagrama.svg .tmp/preview.png 2
# 3. regenerar entregables: PNG, SVG autocontenido y capa base del HTML animado
python tools/empaquetar.py
```

| Herramienta | Uso |
|---|---|
| `tools/render.py <svg/html> <png> [escala]` | Render a PNG con Chromium headless |
| `tools/empaquetar.py [escala]` | Genera `export/` y actualiza `#diagrama-base` en el HTML animado |
| `tools/comparar.py <a.svg> <b.svg> [nombre]` | Diferencia píxel a píxel entre dos versiones (`.tmp/<nombre>_diff.png` y `_lado.png`) |
| `tools/zoom.py <a.png> <b.png> x y w h <salida.png>` | Ver de cerca la misma zona en dos renders |
| `tools/descargar_icono.py <url> <nombre> [px] [color]` | Baja un ícono de internet a `assets/<nombre>.png`; si es SVG lo convierte a PNG transparente |
| `tools/construir_iconos.py [nombre fuente id estilo]` | Crea un ícono "baldosa" con el estilo del diagrama: **naranja** para AWS (glifo oficial de AWS Architecture Icons) u **oscuro** para lo demás (Simple Icons / Lucide) |

Ejemplos:
- `python tools/descargar_icono.py https://cdn.jsdelivr.net/npm/simple-icons@13.21.0/icons/docker.svg docker 512`
- `python tools/construir_iconos.py aws-glue aws AWSGlue naranja`
- `python tools/construir_iconos.py docker si docker oscuro`

## HTML animado

`arquitectura-olist-animada.html` mantiene las capas interactivas: `#canva-extensions`, `#animated-paths`,
`#hotspots-layer` y el arreglo `PACKET_DEFS`. Esas capas se editan directamente en el HTML. La capa
`#diagrama-base` **no se edita a mano**: `tools/empaquetar.py` la reescribe con el contenido de
`diagrama.svg`, con los estilos acotados para que no choquen con el resto de la página.
