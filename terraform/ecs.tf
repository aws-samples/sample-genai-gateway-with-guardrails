resource "aws_ecs_cluster" "genaigatewayecs"{
    name = "IaCgenaigatewayecs-${var.project_code}-${var.environment}"
    tags = {
    Name       = "${var.project_code}-${var.environment}"
  }
}


resource "aws_ecs_task_definition" "nginx" {
  family                   = "genai-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "2048"
  memory                   = "4096"
  execution_role_arn       = aws_iam_role.genai_task_execution_role.arn
  task_role_arn = aws_iam_role.genai_task_role.arn

  container_definitions = jsonencode([
    {
      name      = "${var.project_code}-${var.environment}-genai"
      image     = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${data.aws_region.current.id}.amazonaws.com/${var.project_code}-repo-${var.environment}:${var.image_id}"
      imagePullPolicy = "ALWAYS"
      essential = true
      environment = [
          {
              "name": "OPENAI_API_VERSION",
              "value": "notinuse"
          },
          {
              "name": "AWS_REGION",
              "value": "${data.aws_region.current.id}"
          },
          {
              "name": "GATEWAY_AUDIT_DATA",
              "value": "${var.project_code}_all_data_confidential_${var.environment}"
          },
          {
              "name": "GATEWAY_METRICS",
              "value": "${var.project_code}_metrics_${var.environment}"
          },
          {
              "name": "AUTHORIZATION_MAP",
              "value": "${var.project_code}_access_list_${var.environment}"
          },
          {
            "name": "GATEWAY_GUARDRAILS_IO",
            "value": "${jsonencode(local.guardrail_arn_map.io)}"
          },
          {
            "name": "GATEWAY_GUARDRAILS_PII",
            "value": "${jsonencode(local.guardrail_arn_map.pii)}"
          }
      ]
      secrets = [
          {
              "name": "OPENAI_SECRET",
              "valueFrom": "${data.aws_secretsmanager_secret.openai_secret.arn}"
          }
      ]
      portMappings = [
        {
          containerPort = 8443
          hostPort      = 8443
          protocol      = "tcp"
        }
      ]
      "logConfiguration": {
        "logDriver": "awslogs",
        "options": {
          "awslogs-group": "ecs/genai-task-${var.project_code}-${var.environment}",
          "awslogs-region": "${data.aws_region.current.id}",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ])
  depends_on = [ awscc_bedrock_guardrail.iogateway_guardrail,awscc_bedrock_guardrail.piigateway_guardrail]
}

resource "aws_cloudwatch_log_group" "ecs_log_group" {
  name = "ecs/genai-task-${var.project_code}-${var.environment}"
  retention_in_days = 30
}

resource "aws_ecs_service" "genaigatewayservice" {
  name            = "webapp-service"
  cluster         = aws_ecs_cluster.genaigatewayecs.id
  task_definition = aws_ecs_task_definition.nginx.arn
  desired_count   = 2
  launch_type     = "FARGATE"

  network_configuration {
    subnets          = module.vpc.private_subnets
    security_groups  = [aws_security_group.ecs_sg.id]
    assign_public_ip = false
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.genaiecs.arn
    container_name   = "${var.project_code}-${var.environment}-genai"
    container_port   = 8443
  }

  health_check_grace_period_seconds = 300

}

resource "aws_lb_target_group" "genaiecs" {
  name     = "terraform-ecs-tg"
  port     = 443
  protocol = "HTTPS"
  target_type = "ip"
  vpc_id   = module.vpc.vpc_id
  health_check {
    path                = "/healthz"
    interval            = 60
    timeout             = 30
    healthy_threshold   = 2
    unhealthy_threshold = 5
    matcher             = "200-399"
    protocol = "HTTPS"
  }

  tags = {
    Name = "terraform-ecs-tg"
  }
}

# ALB HTTPS Listener
resource "aws_lb_listener" "https" {
  load_balancer_arn = aws_lb.terrform-genai.arn
  port              = "443"
  protocol          = "HTTPS"
  ssl_policy        = "ELBSecurityPolicy-2016-08"
  #certificate_arn   = "arn:aws:acm:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:certificate/36103112-2637-464c-a243-db13abddd3dd"
  certificate_arn = "arn:aws:acm:${data.aws_region.current.id}:${data.aws_caller_identity.current.account_id}:certificate/${var.acm_certificates[data.aws_region.current.id]}"
  default_action {
    type                    = "forward"
    target_group_arn        = aws_lb_target_group.genaiecs.arn
  }
}

resource "aws_security_group" "ecs_sg" {
  vpc_id = module.vpc.vpc_id

  ingress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    security_groups = [aws_security_group.alb_sg.id]
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "ecs_sg"
  }
}

data "aws_ssm_parameter" "guardrail_arns_map" {
  name = "/app/genai/gateway/${var.project_code}-guardrails-map-${var.environment}"
  depends_on = [ awscc_bedrock_guardrail.iogateway_guardrail,awscc_bedrock_guardrail.piigateway_guardrail]
}

# get guardrails map value from ssm and use in resource:
locals {
  guardrail_arn_map = jsondecode(data.aws_ssm_parameter.guardrail_arns_map.value)
}
