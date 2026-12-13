# Diagrama de Arquitectura Animado — Olist Analytics

Esta carpeta contiene la versión interactiva y animada del diagrama de arquitectura del proyecto, construida directamente sobre el SVG original exportado desde Canva.

## Archivos

- **`arquitectura-olist-animada.html`**: diagrama autocontenido en HTML + CSS + JS (funciona 100% offline abriéndolo con doble clic en cualquier navegador).
  - Conserva el gráfico vectorial base de Canva (`viewBox 768×576`).
  - Incorpora los componentes agregados al proyecto:
    - **Security Group (`:80 / :443 únicamente`)** en recuadro rojo envolviendo EC2, Caddy, Streamlit y Metabase (dejando Usuarios y Amazon Bedrock afuera).
    - **Git + CI/CD**: `PC del Equipo` → `GitHub + Actions (CI pytest · CD OIDC)` → `AWS Systems Manager`.
    - **Portal HTTPS + BI + IA**: `Usuarios & Equipo (olist-g10.dev.ar)` ↔ `Caddy (:80/:443)` → `Streamlit (ia_ro)` y `Metabase` ↔ `GOLD` + `Amazon Bedrock (Nova 2 Lite)`.
  - Incluye paquetes animados en tiempo real, filtros por flujo, control de pausa/velocidad, clics interactivos por componente y botón **`Simular ejecución ELT`** (recorrido paso a paso).
- **`AWS_Devlights_Bootcamp.svg`**: archivo SVG fuente exportado desde Canva.

## Cómo trabajar sobre este diagrama

1. Abrí `docs/arquitectura/arquitectura-olist-animada.html` directamente en tu navegador (Chrome, Edge o Firefox) para ver la animación.
2. Para ajustar posiciones, textos, colores o rutas de paquetes animados, editá las capas `#canva-extensions`, `#animated-paths`, `#hotspots-layer` y el arreglo `PACKET_DEFS` al final del archivo HTML.
3. Si actualizás el diseño en Canva y exportás un nuevo `.svg`, podés reemplazar el contenido dentro de `<g id="canva-original-layer">` manteniendo el mismo `viewBox="0 0 768 576"`.
