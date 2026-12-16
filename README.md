# TP Final Bootcamp Devlight 5.0 — Data & Cloud: Olist

Plataforma analítica end-to-end sobre el dataset público de comercio electrónico brasileño **Olist** (sep 2016 – oct 2018): desde la base transaccional en **PostgreSQL (Supabase)** hasta un **Data Warehouse Medallion** (`bronze` → `silver` → `gold`), dashboards ejecutivos en **Metabase**, un **Portal + Asistente IA** con **Streamlit** y **Amazon Bedrock (Nova 2 Lite)**, y despliegue automatizado **CI/CD** con **GitHub Actions (OIDC + AWS SSM)**.

### Accesos principales
- **Portal (Dashboards + Asistente IA):** https://dashboard-g10-olist.dev.ar/
- **Metabase:** https://dashboard-g10-olist.dev.ar/collection/root
- **Tablero Kanban (GitHub Projects):** https://github.com/extefano/tpi-bootcamp-devlight-5.0/projects

---

## Arquitectura general

![Diagrama de arquitectura](docs/arquitectura/export/propuesta-b-completo.png)

Diagrama editable ([`propuesta-b-completo.svg`](docs/arquitectura/propuesta-b-completo.svg)) e instrucciones en [docs/arquitectura](docs/arquitectura/README.md). Detalle de componentes y flujos:

```mermaid
flowchart LR
  subgraph OLTP["Origen Transaccional"]
    SB[(Supabase PostgreSQL 17<br/>ecommerce + marketing)]
  end

  subgraph AWS_ING["Ingesta, Orquestación y Monitoreo AWS"]
    EB[EventBridge<br/>ejecución diaria o a demanda] --> L[AWS Lambda · Python 3.14<br/>extract_olist_bronze.py]
    L --> S3[(Amazon S3 · Data Lake<br/>bronze / silver / gold)]
    L --> SSM[AWS Systems Manager<br/>SendCommand sin SSH]
    SNS[Amazon SNS<br/>resultado de cada corrida por mail]
    CW[Amazon CloudWatch<br/>logs y alarmas]
  end

  subgraph EC2["Servidor EC2 t3.small · Ubuntu (Docker Compose)"]
    SSM --> ETL[Orquestador ETL Python<br/>bronze → silver → gold]
    S3 --> ETL
    ETL --> DW[(PostgreSQL 16 DW<br/>bronze / silver / gold)]
    DW --> MB[Metabase 0.65<br/>Dashboards sobre gold]
    DW -->|rol ia_ro READ ONLY| IA[Portal Streamlit + Asistente IA<br/>Bedrock Nova 2 Lite + sqlglot]
    MB --> CADDY[Caddy 2.8<br/>HTTPS + puerta de entrada]
    IA --> CADDY
  end

  subgraph CICD["GitHub + CI/CD"]
    GH[GitHub Actions<br/>ci.yml / deploy-portal.yml] -->|OIDC sin claves estáticas| SSM
  end

  SB --> L
  ETL -->|snapshots silver / gold| S3
  ETL --> SNS
  L -.-> CW
  IA -.-> CW
  CADDY --> USER((Usuario))
```

---

## Modelo de datos (Arquitectura Medallion)

- **Origen OLTP (`ecommerce` y `marketing` en Supabase):** 11 tablas (99.441 pedidos, 112.650 ítems, 103.886 pagos, 100.000 reseñas, 32.951 productos, 3.095 vendedores, 1.000.163 registros de geolocalización, 8.000 leads y 842 acuerdos).
- **Capas en el DW (`postgres-dw`):**
  1. `bronze`: copia cruda hidratada desde S3 (`scripts/etl/step1_load_bronze.py`).
  2. `silver`: limpieza, normalización de geolocalización por prefijo postal, traducción de categorías faltantes y validación temporal (`scripts/etl/step2_clean_silver.py`).
  3. `gold`: **esquema en constelación** con **2 tablas de hechos** (`hecho_pedidos`, `hecho_items_pedido`) y **6 dimensiones** (`dim_fecha`, `dim_estado_pedido`, `dim_cliente`, `dim_metodo_pago`, `dim_vendedor`, `dim_producto`), unidas por **9 relaciones 1:N**, sin copo de nieve y con totales auditados (99.441 pedidos, 112.650 ítems y R$ 15.843.553,24). Se complementa con **4 vistas analíticas** listas para Metabase y el asistente: `vw_ventas_mensuales`, `vw_ventas_por_categoria`, `vw_desempeno_logistico` y `vw_metodos_pago_resumen`.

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

## Análisis, storytelling y exploraciones

### Storytelling y análisis (Olist)
- [olist/storytelling.md](olist/storytelling.md): guion de 5 a 7 minutos en tres actos (freno del crecimiento, recompra, operación y entregas), con las consultas de sus 9 gráficos sobre `gold` en [olist/storytelling_graficos.sql](olist/storytelling_graficos.sql).
- [olist/historia_estrategica.md](olist/historia_estrategica.md): guion alternativo de 5 minutos.
- [olist/analisis_exploratorio.md](olist/analisis_exploratorio.md): tablas, relaciones y cuidados de calidad del origen (fan-out entre ítems, pagos y reseñas; `customer_id` vs. `customer_unique_id`).

### Capa OLAP en Supabase (`olist/olap/`)
Modelo dimensional alternativo en el esquema `olap` de Supabase, construido directamente sobre `ecommerce` y `marketing`. Es independiente del `gold` del Data Warehouse, que es el que usan Metabase y el asistente. Ejecutar en orden:

1. [01_schema.sql](olist/olap/01_schema.sql): dimensiones y hechos (ventas, pedidos, pagos y funnel de marketing).
2. [02_carga.sql](olist/olap/02_carga.sql): carga completa en una transacción, con controles contra el origen.
3. [03_vistas.sql](olist/olap/03_vistas.sql): vistas para Metabase (ventas mensuales, categorías, entregas por estado y funnel).

### TERRA-REF (dataset evaluado)
- [propuestas/comparativa_olist_vs_terraref.md](propuestas/comparativa_olist_vs_terraref.md): comparativa que recomienda Olist.
- [terraref/olap/README.md](terraref/olap/README.md): capa OLAP sobre el OLTP `bety` (cultivares de sorgo).

### Visualizaciones interactivas (`graficos/`)
Páginas HTML para abrir en el navegador:

| Página | Contenido |
|---|---|
| [ecommerce-ventas](graficos/ecommerce-ventas/index.html) | Ventas del e-commerce Olist |
| [esquema-constelacion](graficos/esquema-constelacion/index.html) | Propuesta interactiva de modelo en constelación (incluye `hecho_pagos`) |
| [modelo-olap](graficos/modelo-olap/index.html) | Modelo OLAP propuesto para TERRA-REF |
| [ranking-cultivares](graficos/ranking-cultivares/index.html) | Ranking de cultivares de sorgo |
| [historia-cultivares](graficos/historia-cultivares/index.html) | Por qué un año de datos no alcanza para elegir cultivar |
| [estres-cultivares](graficos/estres-cultivares/index.html) | Cultivares de sorgo bajo estrés hídrico |

---

## CI/CD con GitHub Actions

El repositorio cuenta con dos pipelines automatizados en `.github/workflows/`:

| Workflow | Disparador | Qué hace |
|---|---|---|
| **CI** ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) | `push` y `pull_request` a `main`, manual | Ejecuta los tests unitarios del asistente (`pytest` en `ia/tests/`) y valida la configuración combinada de `docker-compose.yml` + `docker-compose.local.yml` + `docker-compose.portal.yml`. |
| **CD** ([`.github/workflows/deploy-portal.yml`](.github/workflows/deploy-portal.yml)) | `push` a `main` en `ia/**` o `infra/docker/**`, o manual (`workflow_dispatch`) | Corre `pytest` como compuerta previa, se autentica en AWS mediante **OpenID Connect (OIDC)** sin claves estáticas, y ejecuta el despliegue remoto en EC2 vía **AWS SSM (`SendCommand`)** sin SSH: `git pull --ff-only`, `docker compose up -d --build` sobre los servicios objetivo y verificación de estado con control de concurrencia. |

---

## 🛠️ Tecnologías y Herramientas

### Base de Datos, OLTP & DW

![PostgreSQL 17 (Supabase)](https://img.shields.io/badge/PostgreSQL_17-Supabase_OLTP-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![PostgreSQL 16 (DW)](https://img.shields.io/badge/PostgreSQL_16-Data_Warehouse-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?style=for-the-badge&logo=supabase&logoColor=white)
![SQL](https://img.shields.io/badge/SQL-336791?style=for-the-badge&logoColor=white)

### ETL & Datos

![Python 3.14](https://img.shields.io/badge/Python_3.14-Lambda_y_ETL-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Python 3.12](https://img.shields.io/badge/Python_3.12-Portal_y_CI-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Pandas](https://img.shields.io/badge/Pandas-150458?style=for-the-badge&logo=pandas&logoColor=white)
![NumPy](https://img.shields.io/badge/NumPy-013243?style=for-the-badge&logo=numpy&logoColor=white)
![Pytest](https://img.shields.io/badge/Pytest-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)

### Cloud & Servicios AWS

![AWS Lambda](https://img.shields.io/badge/AWS_Lambda-FF9900?style=for-the-badge&logo=awslambda&logoColor=white)
![Amazon S3](https://img.shields.io/badge/Amazon_S3-569A31?style=for-the-badge&logo=amazons3&logoColor=white)
![Amazon EC2](https://img.shields.io/badge/Amazon_EC2-t3.small-FF9900?style=for-the-badge&logo=amazonec2&logoColor=white)
![AWS SSM](https://img.shields.io/badge/AWS_SSM-232F3E?style=for-the-badge&logoColor=white)
![Amazon SNS](https://img.shields.io/badge/Amazon_SNS-CC2264?style=for-the-badge&logoColor=white)
![EventBridge](https://img.shields.io/badge/EventBridge-E7157B?style=for-the-badge&logoColor=white)
![Amazon CloudWatch](https://img.shields.io/badge/Amazon_CloudWatch-E7157B?style=for-the-badge&logo=amazoncloudwatch&logoColor=white)
![AWS IAM](https://img.shields.io/badge/AWS_IAM-DD344C?style=for-the-badge&logoColor=white)
![Amazon Bedrock](https://img.shields.io/badge/Amazon_Bedrock-Nova_2_Lite-232F3E?style=for-the-badge&logoColor=white)

### Contenedores, BI, Portal & IA

![Docker](https://img.shields.io/badge/Docker-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Docker Compose](https://img.shields.io/badge/Docker_Compose-2496ED?style=for-the-badge&logo=docker&logoColor=white)
![Metabase](https://img.shields.io/badge/Metabase-0.65-509EE3?style=for-the-badge&logo=metabase&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.46-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white)
![Caddy](https://img.shields.io/badge/Caddy-2.8-1F88C0?style=for-the-badge&logo=caddy&logoColor=white)
![SQLGlot](https://img.shields.io/badge/SQLGlot-2D3748?style=for-the-badge&logoColor=white)

### CI/CD, Gestión & IaC

![Git](https://img.shields.io/badge/Git-F05032?style=for-the-badge&logo=git&logoColor=white)
![GitHub](https://img.shields.io/badge/GitHub-181717?style=for-the-badge&logo=github&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub_Actions-OIDC_+_pytest-2088FF?style=for-the-badge&logo=githubactions&logoColor=white)
![GitHub Projects](https://img.shields.io/badge/GitHub_Projects-Kanban-181717?style=for-the-badge&logo=github&logoColor=white)
![Terraform](https://img.shields.io/badge/Terraform-7B42BC?style=for-the-badge&logo=terraform&logoColor=white)
![Ansible](https://img.shields.io/badge/Ansible-EE0000?style=for-the-badge&logo=ansible&logoColor=white)

| Capa | Tecnologías y servicios |
|---|---|
| **Base OLTP y DW** | PostgreSQL 17 (Supabase, OLTP con RLS), PostgreSQL 16 (Data Warehouse en Docker), SQL |
| **ETL y Análisis** | Python 3.14 (Lambda y ETL en EC2) y 3.12 (portal y CI) — `pandas`, `numpy`, `psycopg`, `boto3` |
| **Cloud (AWS)** | Lambda, S3, EC2 (t3.small), Systems Manager (SSM), SNS, EventBridge, CloudWatch, IAM, Security Groups, Amazon Bedrock (Nova 2 Lite) |
| **Contenedores, BI y Portal** | Docker, Docker Compose, Caddy 2.8, Metabase 0.65, Streamlit 1.46, `sqlglot` |
| **CI/CD, Gestión e IaC** | Git, GitHub, GitHub Projects (Kanban), GitHub Actions (OIDC + `pytest`), Terraform y Ansible (plantillas de referencia) |

---

## Estructura del repositorio

```text
.
├── .github/workflows/       # Pipelines CI (pytest + compose) y CD (AWS OIDC + SSM)
├── olist/                   # DDL OLTP, carga a Supabase, EDA, storytelling y capa OLAP
├── lambda/                  # Función AWS Lambda (extracción OLTP -> S3) y build de layer
├── scripts/                 # Orquestador y pipeline ETL Medallion (bronze/silver/gold)
├── sql/                     # Scripts SQL auxiliares (rol read-only en Supabase)
├── ia/                      # Portal Streamlit, asistente IA (Bedrock + sqlglot), tests y eval
├── infra/
│   ├── docker/              # Docker Compose (DW, Metabase, Portal, Asistente, Caddy)
│   ├── terraform/           # Plantillas IaC de referencia (EC2, S3, Lambda, IAM, Budgets)
│   └── ansible/             # Playbook de referencia para aprovisionamiento
├── docs/arquitectura/       # Diagrama de arquitectura oficial (Opción B, SVG + PNG), versión anterior animada (HTML) y exportes
├── docs/tutoriales/         # Guías operativas (AWS ClickOps, GitHub CLI para agentes)
├── graficos/                # Visualizaciones HTML interactivas (Olist y TERRA-REF)
├── terraref/                # Capa OLAP del dataset TERRA-REF (exploración)
├── propuestas/              # Evaluación y comparativa de datasets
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

### 2. Ejecutar el ETL en contenedor (opcional)
El servicio `etl` ([Dockerfile.etl](infra/docker/Dockerfile.etl)) queda fuera del arranque normal (perfil `etl`). Requiere un `.env` en la raíz y otro en `infra/docker/`. Desde `infra/docker`:
```bash
docker compose --profile etl run --rm etl                                          # muestra las opciones
docker compose --profile etl run --rm etl python scripts/orchestrator.py <opciones>
```
La carpeta `data/bronze/` se comparte con el contenedor.

### 3. Ejecutar tests unitarios del asistente IA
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