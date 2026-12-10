# Zero-Spend Budget (los primeros 2 budgets en AWS Budgets son gratuitos)
# Dispara alerta por email apenas el gasto REAL o PROYECTADO (forecast) supere $0.01 USD.

resource "aws_budgets_budget" "zero_spend" {
  count = var.create_zero_spend_budget && length(var.budget_alert_emails) > 0 ? 1 : 0

  name         = "${var.project_name}-${var.environment}-zero-spend-budget"
  budget_type  = "COST"
  limit_amount = "1.0"
  limit_unit   = "USD"
  time_unit    = "MONTHLY"

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 1
    threshold_type             = "PERCENTAGE"
    notification_type          = "ACTUAL"
    subscriber_email_addresses = var.budget_alert_emails
  }

  notification {
    comparison_operator        = "GREATER_THAN"
    threshold                  = 1
    threshold_type             = "PERCENTAGE"
    notification_type          = "FORECASTED"
    subscriber_email_addresses = var.budget_alert_emails
  }
}
