resource "aws_ecr_repository" "ecr_repo" {
  name                 = "${var.project_code}-repo-${var.environment}"
  image_tag_mutability = "MUTABLE"

  image_scanning_configuration {
    scan_on_push = true
  }
}