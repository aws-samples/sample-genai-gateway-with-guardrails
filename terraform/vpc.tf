module "vpc" {
  source = "terraform-aws-modules/vpc/aws"

  name = "${var.project_code}_${var.environment}-old"
  cidr = var.vpc_cidr

  azs                  = var.vpc_azs
  private_subnets      = var.vpc_private_subnets
  public_subnets       = var.vpc_public_subnets
  enable_dns_hostnames = true
  enable_dns_support   = true
  enable_nat_gateway   = true
  enable_vpn_gateway   = false

  tags = {
    Name = "${var.project_code}_${var.environment}"
  }

}


