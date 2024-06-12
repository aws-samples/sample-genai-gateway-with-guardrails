module "elb_sg" {
  source = "terraform-aws-modules/security-group/aws"

  name        = "${var.project_code}_elb_${var.environment}"
  description = "Security group for ELB"
  vpc_id      = module.vpc.vpc_id

  ingress_with_cidr_blocks = [
    {
      from_port   = 80
      to_port     = 80
      protocol    = "tcp"
      description = "HTTP"
      cidr_blocks = module.vpc.vpc_cidr_block
    }
  ]

  tags = {
    Name = "${var.project_code}_https_${var.environment}"
  }

}