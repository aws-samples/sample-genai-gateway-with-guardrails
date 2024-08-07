resource "aws_ecs_cluster" "genaigatewayecs"{
    name = "IaCgenaigatewayecs"
    tags = {
    Name       = "${var.project_code}-${var.environment}"
  }
}

resource "aws_iam_role" "genai_task_execution_role" {
  name = "${var.project_code}-${var.environment}-genaiTaskExecutionRole"

  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Principal = {
          Service = "ecs-tasks.amazonaws.com"
        }
        Action = "sts:AssumeRole"
      }
    ]
  })

  tags = {
    Name = "genaiTaskExecutionRole"
  }
}

resource "aws_ecs_task_definition" "nginx" {
  family                   = "genai-task"
  network_mode             = "awsvpc"
  requires_compatibilities = ["FARGATE"]
  cpu                      = "512"
  memory                   = "1024"
  execution_role_arn       = aws_iam_role.genai_task_execution_role.arn
  # task_role_arn = "arn:aws:iam::851725374757:role/ECSTaskRole"
  # task_role_arn = aws_iam_role.genai_task_role.arn


  container_definitions = jsonencode([
    {
      name      = "${var.project_code}-${var.environment}-genaitaskdef"
      image     = "nginx"
      essential = true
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
          "awslogs-group": "ecs/genai-task",
          "awslogs-region": "us-east-1",
          "awslogs-stream-prefix": "ecs"
        }
      }
    }
  ])
}