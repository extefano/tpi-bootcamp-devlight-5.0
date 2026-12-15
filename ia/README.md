# Portal Olist Analytics + Asistente IA de datos (issue #12)

App Streamlit 1.46 (Python 3.12) servida en **https://dashboard-g10-olist.dev.ar/portal/** detrás de Caddy (HTTPS con certificado automático),
con **pantalla de login propia en Streamlit** y sesión persistente en el navegador (cookie firmada con HMAC-SHA256).
Tiene dos pestañas: **Dashboards** (tableros de Metabase con enlace público, embebidos) y
**Asistente IA** (preguntas en lenguaje natural → SQL de solo lectura sobre `gold`).

## Cómo responde una pregunta

```mermaid
flowchart LR
  P[Pregunta] --> IA[Nova 2 Lite en Bedrock<br/>salida estructurada: consulta / aclaracion / fuera_de_alcance]
  IA --> V[Validador sqlglot<br/>solo SELECT sobre gold + reglas de negocio + LIMIT]
  V -- rechaza --> IA
  V --> DB[(Postgres rol ia_ro<br/>READ ONLY + timeout 15 s)]
  DB -- error --> IA
  DB --> R[Redacción anclada a los datos<br/>solo números de la tabla]
  R --> UI[Respuesta + supuestos + gráfico + tabla + SQL]
```

Capas de defensa (de la más fuerte a la más débil):

| Capa | Qué garantiza | Dónde |
|---|---|---|
| Rol `ia_ro` + transacción `READ ONLY` + `statement_timeout` | Imposible escribir; consultas largas se cortan | `infra/docker/sql/10_rol_ia_ro.sql`, `nucleo/db.py` |
| Validador con parser SQL | 1 sola sentencia `SELECT`, solo `gold.*`, sin funciones de sistema, `LIMIT` | `nucleo/validador.py` |
| Reglas de negocio | `es_venta_valida` en montos, `es_entregado` en tiempos, nunca `AVG(ratio_flete)`, nunca unir los 2 hechos | `nucleo/validador.py` |
| Salida estructurada | La IA solo puede devolver consulta / aclaración / fuera de alcance | `nucleo/llm.py` |
| Contexto curado | Esquema, reglas y consultas verificadas | `nucleo/contexto_gold.md` |
| Reintento con el error | Hasta 2 correcciones | `nucleo/agente.py` |
| Redacción anclada | Si la IA menciona un número que no está en la tabla, se descarta el texto | `nucleo/redaccion.py` |
| Límite de uso | Preguntas/minuto por sesión y tope diario | `nucleo/limites.py` |

Repreguntas: se recuerdan las últimas 3 consultas de la sesión. Las preguntas repetidas se responden desde una caché en memoria,
sin volver a llamar al modelo.

**Observabilidad:** cada invocación a Bedrock queda registrada en Amazon CloudWatch (`/aws/bedrock/olist-asistente-ia`), con una alarma
si el servicio empieza a limitar pedidos (*throttling*), y la app guarda su bitácora de preguntas en `ia-logs/consultas.jsonl`.

## Operación

```bash
cd infra/docker
docker compose -f docker-compose.yml -f docker-compose.local.yml -f docker-compose.portal.yml up -d --build
# Tests del validador y de la redacción
docker exec olist-asistente-ia python -m pytest -q tests
# Examen automático (llama a Bedrock; ~20 preguntas)
docker exec olist-asistente-ia python -m eval.run_eval
# Bitácora de preguntas
tail -f ia-logs/consultas.jsonl
```

Publicar un tablero en el portal: en Metabase (con usuario del equipo) → abrir el tablero → **Compartir → Crear enlace público**.
Aparece solo en la pestaña Dashboards (se refresca cada minuto).

Permisos AWS: el rol de la EC2 (`olist-ec2-dw-role`) necesita `bedrock:InvokeModel` sobre Nova 2 Lite
(política `OlistBedrockNovaInvokePolicy`). La EC2 debe tener IMDSv2 con *hop limit* 2 para que el contenedor use el rol.
La entrada por voz del asistente usa la barra inferior estilo WhatsApp (`nucleo/barra_chat`) con **Web Speech API (`es-AR`)**
en el navegador (sin costo ni permisos AWS extra).

## PWA (issue #36)

El portal es instalable (Android, escritorio e iOS «Agregar a inicio»). Sin conexión muestra una pantalla offline con botón *Reintentar*; no hay caché offline de datos.

- Caddy (imagen propia con `replace-response`, `infra/docker/caddy/Dockerfile`) sirve `<prefijo>/manifest.webmanifest`, `<prefijo>/sw.js`, `<prefijo>/offline.html`, `<prefijo>/pwa-install.js` e íconos desde `infra/docker/caddy/pwa/`, e inyecta los tags PWA en el `<head>` de Streamlit.
- Botón **Instalar app** (issue #44): `pwa-install.js` muestra un botón flotante cerrable que dispara el diálogo nativo (`beforeinstallprompt`) en Chrome/Edge/Android o abre instrucciones breves en iOS/otros navegadores; se oculta automáticamente cuando la app ya corre instalada (`standalone`).
- El service worker (scope = prefijo) solo atiende navegaciones fallidas; no toca websocket, sesión ni Metabase.
- Funciona igual bajo `/portal/` (producción) y `/QA/` (develop): los archivos PWA usan rutas relativas y el Caddyfile los sirve por prefijo con un snippet.
- Regenerar íconos: `python scripts/generar_iconos_pwa.py` (requiere `pillow`).

## Identidad visual

La paleta cálida del portal (fondo `#FBF6F1`, acento `#ED5700`, ciruela `#8E448F`, verde `#156441`, tipografía **Poppins** y arcos concéntricos) está centralizada en `.streamlit/config.toml` y `nucleo/estilos.py`. Para replicar los mismos colores en los tableros de Metabase, consultar [docs/paleta-estetica-olist.md](../docs/paleta-estetica-olist.md).
