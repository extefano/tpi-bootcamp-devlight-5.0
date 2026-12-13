# TP Final Bootcamp Devlight 5.0 — Data & Cloud: Olist

Plataforma analítica end-to-end sobre el dataset público de comercio electrónico brasileño **Olist** (sep 2016 – oct 2018): desde la base transaccional en **PostgreSQL (Supabase)** hasta un **Data Warehouse Medallion** (`bronze` → `silver` → `gold`), dashboards ejecutivos en **Metabase**, un **Portal + Asistente IA** con **Streamlit** y **Amazon Bedrock (Nova 2 Lite)**, y despliegue automatizado **CI/CD** con **GitHub Actions (OIDC + AWS SSM)**.

### Accesos principales
- **Portal (Dashboards + Asistente IA):** https://dashboard-g10-olist.dev.ar/
- **Metabase:** https://dashboard-g10-olist.dev.ar/collection/root
- **Tablero Kanban (GitHub Projects):** https://github.com/extefano/tpi-bootcamp-devlight-5.0/projects

---

## Arquitectura general

```mermaid
flowchart LR
  subgraph OLTP["Origen Transaccional"]
    SB[(Supabase PostgreSQL 16<br/>ecommerce + marketing)]
  end

  subgraph AWS_ING["Ingesta y Orquestación AWS"]
    EB[EventBridge<br/>programación diaria] --> L[AWS Lambda<br/>extract_olist_bronze.py]
    L --> S3[(Amazon S3<br/>copias crudas comprimidas)]
    L --> SSM[AWS Systems Manager<br/>SendCommand sin SSH]
    L --> SNS[Amazon SNS<br/>notificación por mail]
  end

  subgraph EC2["Servidor EC2 Linux (Docker Compose)"]
    SSM --> ETL[Orquestador ETL Python<br/>bronze → silver → gold]
    S3 --> ETL
    ETL --> DW[(PostgreSQL 16 DW<br/>bronze / silver / gold)]
    DW --> MB[Metabase<br/>Dashboards sobre gold]
    DW -->|rol ia_ro READ ONLY| IA[Portal Streamlit + Asistente IA<br/>Bedrock Nova 2 Lite + sqlglot]
    MB --> CADDY[Caddy<br/>HTTPS + puerta de entrada]
    IA --> CADDY
  end

  subgraph CICD["GitHub + CI/CD"]
    GH[GitHub Actions<br/>ci.yml / deploy-portal.yml] -->|OIDC sin claves estáticas| SSM
  end

  SB --> L
  CADDY --> USER((Usuario))
```

---

## Modelo de datos (Arquitectura Medallion)

- **Origen OLTP (`ecommerce` y `marketing` en Supabase):** 11 tablas (99.441 pedidos, 112.650 ítems, 103.886 pagos, 100.000 reseñas, 32.951 productos, 3.095 vendedores, 1.000.163 registros de geolocalización, 8.000 leads y 842 acuerdos).
- **Capas en el DW (`postgres-dw`):**
  1. `bronze`: copia cruda hidratada desde S3 (`scripts/etl/step1_load_bronze.py`).
  2. `silver`: limpieza, normalización de geolocalización por prefijo postal, traducción de categorías faltantes y validación temporal (`scripts/etl/step2_clean_silver.py`).
  3. `gold`: **esquema en constelación** con **2 tablas de hechos** (`hecho_pedidos`, `hecho_items_pedido`) y **6 dimensiones** (`dim_fecha`, `dim_estado_pedido`, `dim_cliente`, `dim_metodo_pago`, `dim_vendedor`, `dim_producto`), sin copo de nieve y con totales auditados (99.441 pedidos, 112.650 ítems y R$ 15.843.553,24).

Documentación detallada del modelo y análisis exploratorio:
- [olist/README.md](olist/README.md) · [olist/EDA_OLIST.md](olist/EDA_OLIST.md) · [olist/ANALITICA_Y_CONSULTAS_OLAP.md](olist/ANALITICA_Y_CONSULTAS_OLAP.md)

---

## Dashboard y Asistente IA

### Dashboard en Metabase (*Olist - Diagnóstico de Crecimiento y Operación*)
Organizado en tres pestañas conectadas exclusivamente al esquema `gold`:
1. **Crecimiento y Demanda:** evolución mensual de ventas/pedidos, vendedores activos vs. venta por vendedor, clientes nuevos vs. recurrentes y brecha oferta–demanda por región.
2. **Recompra y Valor:** tasa de recompra sobre cohorte madura (primera compra hasta marzo 2018), impacto del atraso en la primera entrega, asociación con cupones y desempeño por región/categoría.
3. **Operación y Entregas:** desglose de días por etapa de entrega, reseñas negativas por tramo de atraso, ranking de vendedores con despacho tardío y pedidos mono vs. multi-vendedor.

### Portal Streamlit y Asistente IA (`ia/`)
Reúne los tableros embebidos de Metabase y un asistente conversacional que traduce preguntas en lenguaje natural a SQL sobre `gold` usando **Amazon Bedrock (Nova 2 Lite)** con múltiples capas de seguridad: rol PostgreSQL `ia_ro` de solo lectura (`READ ONLY` + `statement_timeout`), validación sintáctica y de reglas de negocio con **`sqlglot`**, redacción anclada a resultados y límites de uso. Ver [ia/README.md](ia/README.md).

---

## CI/CD con GitHub Actions

El repositorio cuenta con dos pipelines automatizados en `.github/workflows/`:

| Workflow | Disparador | Qué hace |
|---|---|---|
| **CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) | `push` y `pull_request` a `main`, manual | Ejecuta los tests unitarios del asistente (`pytest` en `ia/tests/`) y valida la configuración combinada de `docker-compose.yml` + `docker-compose.local.yml` + `docker-compose.portal.yml`. |
| **CD** ([`.github/workflows/deploy-portal.yml`](.github/workflows/deploy-portal.yml)) | `push` a `main` en `ia/**` o `infra/docker/**`, o manual (`workflow_dispatch`) | Corre `pytest` como compuerta previa, se autentica en AWS mediante **OpenID Connect (OIDC)** sin claves estáticas, y ejecuta el despliegue remoto en EC2 vía **AWS SSM (`SendCommand`)** sin SSH: `git pull --ff-only`, `docker compose up -d --build` sobre los servicios objetivo y verificación de estado con control de concurrencia. |

---

## Stack tecnológico

| Capa | Tecnologías y servicios |
|---|---|
| **Base OLTP y DW** | PostgreSQL 16, Supabase (OLTP con RLS), SQL |
| **ETL y Análisis** | Python 3.12 (`pandas`, `numpy`, `psycopg`, `boto3`) |
| **Cloud (AWS)** | Lambda, S3, EC2, Systems Manager (SSM), SNS, EventBridge, IAM, Security Groups, Amazon Bedrock (Nova 2 Lite) |
| **Contenedores, BI y Portal** | Docker, Docker Compose, Caddy, Metabase, Streamlit, `sqlglot` |
| **CI/CD, Gestión e IaC** | Git, GitHub, GitHub Projects (Kanban), GitHub Actions (OIDC + `pytest`), Terraform y Ansible (plantillas de referencia) |

---

## Estructura del repositorio

```text
.
├── .github/workflows/       # Pipelines CI (pytest + compose) y CD (AWS OIDC + SSM)
├── olist/                   # DDL OLTP, carga a Supabase, EDA y documentación OLAP
├── lambda/                  # Función AWS Lambda (extracción OLTP -> S3) y build de layer
├── scripts/                 # Orquestador y pipeline ETL Medallion (bronze/silver/gold)
├── sql/                     # Scripts SQL auxiliares (rol read-only en Supabase)
├── ia/                      # Portal Streamlit, asistente IA (Bedrock + sqlglot), tests y eval
├── infra/
│   ├── docker/              # Docker Compose (DW, Metabase, Portal, Asistente, Caddy)
│   ├── terraform/           # Plantillas IaC de referencia (EC2, S3, Lambda, IAM, Budgets)
│   └── ansible/             # Playbook de referencia para aprovisionamiento
├── docs/tutoriales/         # Guías operativas (AWS ClickOps, GitHub CLI para agentes)
├── propuestas/              # Evaluación inicial de datasets
├── CONTEXTO_AGENTES.md      # Contexto técnico de Supabase y entorno para colaboradores
├── AGENTS.md                # Reglas del repositorio para agentes de IA (RTK + Kanban)
└── .agents/                 # Skills del repo (github-issues-kanban) y plugin RTK
```

---

## Desarrollo local y pruebas

### 1. Levantar el stack con Docker Compose
```bash
cd infra/docker
cp .env.example .env   # completar contraseñas y variables requeridas
docker compose -f docker-compose.yml -f docker-compose.local.yml -f docker-compose.portal.yml up -d --build
```

### 2. Ejecutar tests unitarios del asistente IA
```bash
cd ia
pip install -r requirements.txt
python -m pytest -v tests
```

---

## Flujo de trabajo del equipo y herramientas para agentes

- **GitHub Issues + Kanban:** toda propuesta técnica, cambio de modelo/ETL o decisión de diseño se registra en una Issue vinculada al [tablero Kanban](https://github.com/extefano/tpi-bootcamp-devlight-5.0/projects) y se cierra automáticamente desde el Pull Request (`Closes #<numero>`). Ver `AGENTS.md`.
- **RTK (Rust Token Killer):** opcional para humanos y **obligatorio para agentes de IA cuando está instalado** (configurado en `.agents/plugins/rtk/` y `AGENTS.md`) para comprimir salidas de comandos y ahorrar tokens. El repositorio funciona igual sin él.

<details>
<summary>Instalación y verificación de RTK (Windows / macOS / Linux)</summary>

**Windows (PowerShell):**
```powershell
winget install rtk-ai.rtk
winget install BurntSushi.ripgrep.MSVC
rtk init -g
rtk init -g --agent antigravity
rtk gain
./scripts/check-rtk.ps1
```

**macOS / Linux:**
```bash
brew install rtk   # o: curl -fsSL https://raw.githubusercontent.com/rtk-ai/rtk/refs/heads/master/install.sh | sh
rtk init -g
rtk init -g --agent antigravity
rtk gain
./scripts/check-rtk.sh
```
</details>