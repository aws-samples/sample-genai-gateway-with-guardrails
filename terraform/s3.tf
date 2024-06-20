resource "aws_s3_bucket" "elb_logs" {
  bucket = "${local.account_id}-${var.project_code}-elb-logs-${var.environment}"

  tags = {
    Name = "${local.account_id}-${var.project_code}-logs-${var.environment}"
  }
}

resource "aws_s3_bucket" "gateway_data" {
  bucket = "${local.account_id}-${var.project_code}-genai-gateway-${var.environment}"

  tags = {
    Name = "${local.account_id}-${var.project_code}-data-${var.environment}"
  }
}

