module "elb" {
  source = "terraform-aws-modules/elb/aws"

  name = "${var.project_code}-${var.environment}"

  subnets         = module.vpc.private_subnets
  security_groups = [module.elb_sg.security_group_id]
  internal        = false

  listener = [
    {
      instance_port     = 80
      instance_protocol = "HTTP"
      lb_port           = 80
      lb_protocol       = "HTTP"
    }
  ]

  health_check = {
    target              = "HTTP:80/"
    interval            = 30
    healthy_threshold   = 2
    unhealthy_threshold = 2
    timeout             = 5
  }

  #access_logs = {
  #  bucket = aws_s3_bucket.elb_logs.bucket
  #}

   tags = {
    Name       = "${var.project_code}-${var.environment}"
  }

}