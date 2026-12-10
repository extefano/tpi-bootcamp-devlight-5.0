output "s3_bronze_bucket" {
  description = "Nombre del bucket S3 de Capa Bronze."
  value       = aws_s3_bucket.bronze.bucket
}

output "lambda_function_name" {
  description = "Nombre de la función AWS Lambda de extracción Bronze."
  value       = aws_lambda_function.extract_bronze.function_name
}

output "ec2_instance_id" {
  description = "ID de la instancia EC2 (DW + Metabase)."
  value       = aws_instance.dw_metabase.id
}

output "ec2_public_ip" {
  description = "IP pública de la EC2."
  value       = aws_instance.dw_metabase.public_ip
}

output "metabase_url" {
  description = "URL pública de Metabase (esperar 1-3 min en el primer arranque)."
  value       = "http://${aws_instance.dw_metabase.public_ip}:4000"
}

output "ssh_command" {
  description = "Comando SSH para conectarse a la EC2."
  value       = "ssh -i ${var.ec2_key_name}.pem ubuntu@${aws_instance.dw_metabase.public_ip}"
}

output "lambda_test_invoke_command" {
  description = "Comando AWS CLI para disparar la Lambda manualmente."
  value       = "aws lambda invoke --region ${var.aws_region} --function-name ${aws_lambda_function.extract_bronze.function_name} /tmp/lambda_out.json && cat /tmp/lambda_out.json"
}

output "zero_spend_budget_name" {
  description = "Nombre del Zero-Spend Budget creado (o null si no se configuraron emails)."
  value       = length(aws_budgets_budget.zero_spend) > 0 ? aws_budgets_budget.zero_spend[0].name : null
}
