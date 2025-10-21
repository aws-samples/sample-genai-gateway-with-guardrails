locals {
  account_id  = data.aws_caller_identity.current.account_id
  region_name = data.aws_region.current.name
  ecr_repo    = "${var.project_code}-repo-${var.environment}"
}