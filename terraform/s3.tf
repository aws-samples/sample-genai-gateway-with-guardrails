resource "aws_s3_bucket" "elb_logs" {
  bucket = "${local.account_id}-${var.project_code}-elb-logs-${var.environment}"

  tags = {
    Name = "${local.account_id}-${var.project_code}-logs-${var.environment}"
  }
}