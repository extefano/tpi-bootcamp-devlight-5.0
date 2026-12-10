# Configuración reproducible de servidor — Ansible (`infra/ansible/`)

Este playbook configura cualquier servidor **Ubuntu 24.04 LTS** (ya sea una EC2 creada con ClickOps/Terraform o un VPS externo) de forma idempotente:

- Detecta automáticamente si el servidor tiene ≤ 1.5 GB RAM (`t3.micro`): crea un **swapfile de 2 GB** y ajusta `JAVA_OPTS=-Xmx512m` + `shared_buffers=128MB`. Si luego subís a `t3.small` (2 GB RAM) y volvés a correr el playbook, ajusta automáticamente a `-Xmx900m` y `shared_buffers=256MB`.
- Instala **Docker Engine + Compose plugin** y **AWS CLI v2**.
- Copia `infra/docker/docker-compose.yml`, `00_init_schemas.sql` y `scripts/hydrate_bronze_from_s3.sh`.
- Genera `infra/docker/.env` con permisos `0600` leyendo `DW_POSTGRES_PASSWORD` y `S3_BUCKET` desde tus variables de entorno (nunca commiteadas en Git) y levanta `postgres-dw` + `metabase-app`.

## Uso rápido

```bash
# 1. Crear inventario local (ignorado por Git)
cp infra/ansible/inventory.ini.example infra/ansible/inventory.ini
# Editar inventory.ini con la IP pública de tu EC2 y la ruta a tu clave .pem

# 2. Ejecutar playbook
DW_POSTGRES_PASSWORD="TuPasswordAlfanumerica2026" \
S3_BUCKET="tpi-olist-bronze-equipo5-2026" \
ansible-playbook -i infra/ansible/inventory.ini infra/ansible/playbook.yml
```
