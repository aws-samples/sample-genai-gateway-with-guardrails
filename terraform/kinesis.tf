resource "aws_kinesis_stream" "gateway-kinesis-data-streams" {
  for_each         = var.kinesis_streams
  name             = "${var.project_code}_${each.value}_${var.environment}"
  shard_count      = 2
  retention_period = 48

  shard_level_metrics = [
    "IncomingBytes",
    "OutgoingBytes",
  ]

  stream_mode_details {
    stream_mode = "PROVISIONED"
  }

  tags = {
    Name = "${var.project_code}_${var.environment}"
  }
}

# Define the IAM policy document for the Firehose role
data "aws_iam_policy_document" "firehose_role_policy" {
  statement {
    effect = "Allow"
    actions = [
      "kinesis:DescribeStream",
      "kinesis:GetShardIterator",
      "kinesis:GetRecords",
      "kinesis:ListShards"
    ]
    resources = [
      for stream in aws_kinesis_stream.gateway-kinesis-data-streams : "${stream.id}"
    ]

  }

  statement {
    effect = "Allow"
    actions = [
      "s3:AbortMultipartUpload",
      "s3:GetBucketLocation",
      "s3:GetObject",
      "s3:ListBucket",
      "s3:ListBucketMultipartUploads",
      "s3:PutObject"
    ]
    resources = [
      aws_s3_bucket.gateway_data.arn,
      "${aws_s3_bucket.gateway_data.arn}/*"
    ]
  }
  statement {
    effect = "Allow"
    actions = [
      "glue:GetDatabase",
      "glue:GetTable",
      "glue:GetTableVersion",
      "glue:GetTableVersions",
      "glue:CreateTable",
      "glue:UpdateTable",
      "glue:BatchUpdatePartition"
    ]
    resources = ["*"]
  }
}

# Create the IAM role for Firehose
resource "aws_iam_role" "firehose_role" {
  name               = "firehose-role"
  assume_role_policy = data.aws_iam_policy_document.assume_role_policy.json
}

# Attach the policy to the Firehose role
resource "aws_iam_role_policy" "firehose_role_policy" {
  name   = "firehose-role-policy"
  role   = aws_iam_role.firehose_role.id
  policy = data.aws_iam_policy_document.firehose_role_policy.json
}

# Define the trust policy for the Firehose role
data "aws_iam_policy_document" "assume_role_policy" {
  statement {
    actions = ["sts:AssumeRole"]
    principals {
      type        = "Service"
      identifiers = ["firehose.amazonaws.com"]
    }
  }
}


resource "aws_kinesis_firehose_delivery_stream" "firehose_streams" {
  for_each    = var.kinesis_streams
  name        = "${var.project_code}_${each.value}_${var.environment}_firehose"
  destination = "extended_s3"

  extended_s3_configuration {
    role_arn           = aws_iam_role.firehose_role.arn
    bucket_arn         = aws_s3_bucket.gateway_data.arn
    buffering_size     = 64
    compression_format = "UNCOMPRESSED"
    # https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html
    dynamic_partitioning_configuration {
      enabled = true
    }
    data_format_conversion_configuration {
      input_format_configuration {
        deserializer {
          hive_json_ser_de {}
        }
      }

      output_format_configuration {
        serializer {
          parquet_ser_de {}
        }
      }

      schema_configuration {
        database_name = aws_glue_catalog_database.gw_db.name
        role_arn      = aws_iam_role.firehose_role.arn
        table_name    = "${var.project_code}_${each.value}_${var.environment}_firehose"
      }
    }
    # Example prefix using partitionKeyFromQuery, applicable to JQ processor
    #Note the trn_dt and app_id used as partition fields to avoid duplicate columns while crawling saved data
    prefix              = "${var.project_code}_${each.value}_${var.environment}_firehose/trn_dt=!{partitionKeyFromQuery:dt}/app_id=!{partitionKeyFromQuery:appid}/"
    error_output_prefix = "errors/!{firehose:error-output-type}/"
    processing_configuration {
      enabled = true
      # JQ processor example
      processors {
        type = "MetadataExtraction"
        parameters {
          parameter_name  = "JsonParsingEngine"
          parameter_value = "JQ-1.6"
        }
        parameters {
          parameter_name  = "MetadataExtractionQuery"
          parameter_value = "{dt:.dt,appid:.appid}"
        }
      }
    }
  }
  kinesis_source_configuration {
    kinesis_stream_arn = aws_kinesis_stream.gateway-kinesis-data-streams[each.key].arn
    role_arn           = aws_iam_role.firehose_role.arn
  }
}
