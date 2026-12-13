# Infraestructura AWS reproducible — Terraform (`infra/terraform/`)

> **⚠️ IMPORTANTE — NO ejecutar `terraform apply` sobre la cuenta compartida del equipo (Issue #8):**
> La infraestructura productiva del TPI fue desplegada mediante **ClickOps** (`docs/tutoriales/instructivo-aws-clickops.html`) y luego evolucionó con nombres y componentes adicionales (Python `3.14`, `t3.small` + Elastic IP, EventBridge Scheduler, SNS, SSM Trigger, Bedrock Nova 2 Lite, CloudWatch y Caddy HTTPS).
> Este módulo se conserva como **plantilla IaC de referencia** para replicar la base en una **cuenta AWS nueva/limpia**. Correr `terraform apply` sobre la cuenta compartida duplicaría recursos y fallaría por colisión de nombres.

Este módulo replica de forma automatizada la arquitectura base definida en la guía ClickOps (`docs/tutoriales/instructivo-aws-clickops.html`), permitiendo levantar el entorno desde cero en una cuenta AWS nueva en pocos minutos:

- **Zero-Spend Budget** (`budgets.tf`): alerta por email ante gasto real o *forecast* > \$0.00.
- **S3 Bronze privado** (`s3.tf`): cifrado SSE-S3, acceso público bloqueado y expiración automática a 30 días.
- **IAM mínimo privilegio** (`iam.tf`): rol Lambda (`PutObject`) y rol/Instance Profile EC2 (`GetObject`).
- **AWS Lambda Python 3.12** (`lambda.tf`): fuera de VPC (\$0 NAT) + Layer `psycopg[binary]`.
- **EC2 Ubuntu 24.04 + Security Group** (`ec2.tf`): puerto `22` restringido a tu IP, `4000` abierto para Metabase, `5432` **cerrado**, swap automático de 2 GB, Docker Compose y AWS CLI preinstalados.

## Uso rápido

```bash
# 1. Construir el Layer ZIP de psycopg[binary] (una sola vez)
bash lambda/build_layer.sh

# 2. Preparar variables locales (ignorado por Git)
cd infra/terraform
cp terraform.tfvars.example terraform.tfvars
# Editar terraform.tfvars con tu bucket único, olist_ro_dsn, keypair, IP/32 y email

# 3. Validar y desplegar
terraform init
terraform plan
terraform apply

# 4. (Al finalizar pruebas o la materia) Destruir para garantizar costo $0
terraform destroy
```

> **Escalar para la entrega / demo:** cambiá `ec2_instance_type = "t3.small"` y `create_swap_gb = 1` en `terraform.tfvars` y ejecutá `terraform apply` (o cambialo desde la consola AWS en 2 minutos con *Stop → Change instance type → Start*).
