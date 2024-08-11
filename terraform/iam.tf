resource "aws_iam_role" "genai_task_execution_role" {
  name = "${var.project_code}-${var.environment}-taskexec-role"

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

resource "aws_iam_policy" "genai_task_execution_policy" {
  name        = "${var.project_code}-${var.environment}-task-execpolicy"
  description = "Policy to allow ECS tasks to pull images from ECR"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [
      {
        Effect = "Allow"
        Action = [
          "ecr:GetDownloadUrlForLayer",
          "ecr:BatchGetImage",
          "ecr:BatchCheckLayerAvailability",
          "ecr:GetAuthorizationToken",
          "logs:CreateLogStream",
          "logs:PutLogEvents",
          "secretsmanager:*"
        ]
        Resource = "*"
      }
    ]
  })
}

resource "aws_iam_role" "genai_task_role" {
  name = "${var.project_code}-${var.environment}-genaiTaskRole"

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
    Name = "genaiTaskRole"
  }
}

resource "aws_iam_policy" "genai_task_policy" {
  name        = "${var.project_code}-${var.environment}-genaiTaskPolicy"
  description = "Policy to allow ECS tasks to connect to backend services"

  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [

        {
            "Sid": "BedrockAll",
            "Effect": "Allow",
            "Action": [
                "bedrock:*"
            ],
            "Resource": "*"
        },
        {
            "Sid": "DescribeKey",
            "Effect": "Allow",
            "Action": [
                "kms:DescribeKey"
            ],
            "Resource": "arn:*:kms:*:::*"
        },
        {
            "Sid": "APIsWithAllResourceAccess",
            "Effect": "Allow",
            "Action": [
                "iam:ListRoles",
                "ec2:DescribeVpcs",
                "ec2:DescribeSubnets",
                "ec2:DescribeSecurityGroups"
            ],
            "Resource": "*"
        },
        {
            "Sid": "PassRoleToBedrock",
            "Effect": "Allow",
            "Action": [
                "iam:PassRole"
            ],
            "Resource": "arn:aws:iam::*:role/*AmazonBedrock*",
            "Condition": {
                "StringEquals": {
                    "iam:PassedToService": [
                        "bedrock.amazonaws.com"
                    ]
                }
            }
        },
        {
          Effect = "Allow"
          Action = [
            "kinesis:PutRecord"
          ]
          Resource = "*"
        },
        {
          Effect = "Allow"
          Action = [
            "logs:CreateLogStream",
            "logs:PutLogEvents",
            "secretsmanager:*"
          ]
          Resource = "*"
        }
    ]
  })
}

resource "aws_iam_role_policy_attachment" "genai_task_policy_attachment" {
  role       = aws_iam_role.genai_task_role.name
  policy_arn = aws_iam_policy.genai_task_policy.arn
}

resource "aws_iam_role_policy_attachment" "genai_task_execution_policy_attachment" {
  role       = aws_iam_role.genai_task_execution_role.name
  policy_arn = aws_iam_policy.genai_task_execution_policy.arn
}