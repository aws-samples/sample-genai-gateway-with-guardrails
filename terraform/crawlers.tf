resource "aws_glue_catalog_database" "gw_db" {
  name = "${var.project_code}_${var.environment}_db"
}

# Define the IAM policy document for the Glue role
data "aws_iam_policy_document" "glue_role_policy" {
  statement {
    effect = "Allow"
    actions = [
      "s3:GetObject",
      "s3:PutObject",
      "s3:DeleteObject",
      "s3:ListBucket"
    ]
    resources = [
      "*"
      # "arn:aws:s3:::${aws_s3_bucket.gateway_data}/*",
      # "arn:aws:s3:::${aws_s3_bucket.gateway_data}"
    ]
  }

  statement {
    effect = "Allow"
    actions = [
      "logs:CreateLogGroup",
      "logs:CreateLogStream",
      "logs:PutLogEvents"
    ]
    resources = [
      "arn:aws:logs:*:*:/aws-glue/*"
    ]
  }

  statement {
    effect = "Allow"
    actions = [
      "glue:*",
      "iam:ListRolePolicies",
      "iam:GetRole",
      "iam:GetRolePolicy"
    ]
    resources = [
      "*"
    ]
  }
}

# Define the trust policy for the Glue role
data "aws_iam_policy_document" "glue_assume_role_policy" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["glue.amazonaws.com"]
    }
  }
}

# Create the IAM role for Glue
resource "aws_iam_role" "glue_role" {
  name               = "${var.project_code}-${var.environment}-glue-role"
  assume_role_policy = data.aws_iam_policy_document.glue_assume_role_policy.json
}

# Attach the policy to the Glue role
resource "aws_iam_role_policy" "glue_role_policy" {
  name   = "glue-role-policy"
  role   = aws_iam_role.glue_role.id
  policy = data.aws_iam_policy_document.glue_role_policy.json
}




#TODO Need to read and cross link with firehose sink
resource "aws_glue_crawler" "gateway_crawlers" {
  for_each = var.kinesis_streams
  #schedule      = "cron(0 1 * * ? *)" #commenting to save costs
  name          = "${var.project_code}_${each.value}_${var.environment}_crawler"
  role          = aws_iam_role.glue_role.arn
  database_name = aws_glue_catalog_database.gw_db.name

  s3_target {
    path = "s3://${aws_s3_bucket.gateway_data.bucket}/${var.project_code}_${each.value}_${var.environment}_firehose"
  }

  schema_change_policy {
    update_behavior = "UPDATE_IN_DATABASE"
    delete_behavior = "DELETE_FROM_DATABASE"
  }
}

