# Empaquetado automático del handler Python de extracción Bronze
data "archive_file" "lambda_bronze_zip" {
  type        = "zip"
  source_file = "${path.module}/../../lambda/extract_olist_bronze.py"
  output_path = "${path.module}/../../lambda/dist/extract_olist_bronze.zip"
}

# Layer con psycopg[binary] para Python 3.12 (generado con lambda/build_layer.sh)
resource "aws_lambda_layer_version" "psycopg" {
  layer_name          = "${var.project_name}-${var.environment}-psycopg-py312"
  filename            = "${path.module}/${var.lambda_layer_zip_path}"
  source_code_hash    = filebase64sha256("${path.module}/${var.lambda_layer_zip_path}")
  compatible_runtimes = ["python3.12"]
  description         = "psycopg[binary] para extracción Bronze desde Supabase"
}

resource "aws_cloudwatch_log_group" "lambda_bronze" {
  name              = "/aws/lambda/${var.project_name}-${var.environment}-supabase-to-s3-bronze"
  retention_in_days = 14
}

# Función Lambda fuera de VPC (accede a Supabase por internet SSL y sube a S3 -> costo NAT $0)
resource "aws_lambda_function" "extract_bronze" {
  function_name    = "${var.project_name}-${var.environment}-supabase-to-s3-bronze"
  description      = "Extrae 9 tablas ecommerce de Supabase a S3 Bronze (.csv.gz + manifest.json)"
  role             = aws_iam_role.lambda_bronze.arn
  handler          = "extract_olist_bronze.lambda_handler"
  runtime          = "python3.12"
  architectures    = ["x86_64"]
  filename         = data.archive_file.lambda_bronze_zip.output_path
  source_code_hash = data.archive_file.lambda_bronze_zip.output_base64sha256
  layers           = [aws_lambda_layer_version.psycopg.arn]
  memory_size      = 512
  timeout          = 120

  environment {
    variables = {
      OLIST_RO_DSN      = var.olist_ro_dsn
      S3_BUCKET         = aws_s3_bucket.bronze.bucket
      S3_PREFIX         = var.s3_prefix
      INCLUDE_MARKETING = tostring(var.include_marketing)
    }
  }

  depends_on = [
    aws_cloudwatch_log_group.lambda_bronze,
    aws_iam_role_policy_attachment.lambda_logs,
    aws_iam_role_policy.lambda_s3_write,
  ]
}

# Disparo programado opcional vía EventBridge (desactivado por defecto)
resource "aws_cloudwatch_event_rule" "bronze_schedule" {
  count               = var.enable_lambda_schedule ? 1 : 0
  name                = "${var.project_name}-${var.environment}-bronze-schedule"
  description         = "Disparo periódico de extracción Bronze de Olist"
  schedule_expression = var.lambda_schedule_expression
}

resource "aws_cloudwatch_event_target" "bronze_schedule" {
  count     = var.enable_lambda_schedule ? 1 : 0
  rule      = aws_cloudwatch_event_rule.bronze_schedule[0].name
  target_id = "OlistBronzeLambda"
  arn       = aws_lambda_function.extract_bronze.arn
}

resource "aws_lambda_permission" "allow_eventbridge" {
  count         = var.enable_lambda_schedule ? 1 : 0
  statement_id  = "AllowExecutionFromEventBridge"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.extract_bronze.function_name
  principal     = "events.amazonaws.com"
  source_arn    = aws_cloudwatch_event_rule.bronze_schedule[0].arn
}
