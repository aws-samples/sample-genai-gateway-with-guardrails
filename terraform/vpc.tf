module "vpc" {
  source = "terraform-aws-modules/vpc/aws"

  name = "${var.project_code}_${var.environment}"
  cidr = var.vpc_cidr

  azs             = var.vpc_azs
  private_subnets = var.vpc_private_subnets
  public_subnets  = var.vpc_public_subnets

  tags = {
    Name = "${var.project_code}_${var.environment}"
  }

}