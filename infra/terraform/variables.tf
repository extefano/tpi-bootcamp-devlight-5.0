variable "aws_region" {
  description = "Región AWS (us-east-2 coincide con el Session Pooler de Supabase para mínima latencia)."
  type        = string
  default     = "us-east-2"
}

variable "project_name" {
  description = "Prefijo base para nombrar los recursos AWS."
  type        = string
  default     = "tpi-olist"
}

variable "environment" {
  description = "Entorno de despliegue (dev para pruebas en t3.micro, prod para entrega)."
  type        = string
  default     = "dev"
}

variable "s3_bucket_name" {
  description = "Nombre globalmente único del bucket S3 de Capa Bronze (solo minúsculas, números y guiones)."
  type        = string
}

variable "s3_prefix" {
  description = "Prefijo dentro del bucket S3 donde Lambda guarda los snapshots."
  type        = string
  default     = "bronze"
}

variable "s3_expiration_days" {
  description = "Días antes de expirar snapshots viejos en S3 (mantiene el almacenamiento siempre en Free Tier)."
  type        = number
  default     = 30
}

variable "olist_ro_dsn" {
  description = "DSN PostgreSQL de solo lectura (rol olist_ro en Supabase, Session Pooler puerto 5432)."
  type        = string
  sensitive   = true
}

variable "include_marketing" {
  description = "Incluir marketing.leads_calificados y marketing.acuerdos_cerrados en la extracción Bronze."
  type        = bool
  default     = false
}

variable "enable_lambda_schedule" {
  description = "Habilitar disparo automático de Lambda vía EventBridge (false = disparo manual)."
  type        = bool
  default     = false
}

variable "lambda_schedule_expression" {
  description = "Expresión cron/rate de EventBridge si enable_lambda_schedule=true."
  type        = string
  default     = "rate(7 days)"
}

variable "lambda_layer_zip_path" {
  description = "Ruta al ZIP del Layer psycopg[binary] generado por lambda/build_layer.sh."
  type        = string
  default     = "../../lambda/dist/psycopg-layer-py312-x86_64.zip"
}

variable "ec2_instance_type" {
  description = "Tipo de instancia EC2 (t3.micro para Free Tier $0 + swap; t3.small para entrega/demo)."
  type        = string
  default     = "t3.micro"
}

variable "ec2_key_name" {
  description = "Nombre del EC2 Key Pair existente en AWS para acceso SSH."
  type        = string
}

variable "allowed_ssh_cidr" {
  description = "CIDR autorizado para SSH puerto 22 (ej. 181.x.x.x/32 — nunca dejar 0.0.0.0/0 en producción)."
  type        = string
}

variable "ec2_root_volume_gb" {
  description = "Tamaño en GB del volumen EBS gp3 de la EC2 (hasta 30 GB entra en Free Tier)."
  type        = number
  default     = 20
}

variable "create_swap_gb" {
  description = "Tamaño del archivo swap en GB a crear en user_data (recomendado: 2 para t3.micro, 1 para t3.small)."
  type        = number
  default     = 2
}

variable "git_repo_url" {
  description = "URL pública del repositorio a clonar dentro de la EC2."
  type        = string
  default     = "https://github.com/extefano/tpi-bootcamp-devlight-5.0.git"
}

variable "create_zero_spend_budget" {
  description = "Crear Zero-Spend Budget en AWS Budgets con alertas de gasto real y forecast > $0.00."
  type        = bool
  default     = true
}

variable "budget_alert_emails" {
  description = "Lista de correos electrónicos que recibirán las alertas del Zero-Spend Budget."
  type        = list(string)
  default     = []
}
