resource "aws_kinesis_stream" "gateway-kinesis-data-streams" {
  for_each =  var.kinesis_streams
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


resource "aws_kinesis_firehose_delivery_stream" "firehose_streams" {
    for_each = var.kinesis_streams
    name        = "${var.project_code}_${each.value}_${var.environment}_firehose"
    destination = "extended_s3"
  
    extended_s3_configuration {
        role_arn       = aws_iam_role.firehose_role.arn
        bucket_arn     = aws_s3_bucket.bucket.arn
        buffering_size = 64
    # https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html
        dynamic_partitioning_configuration {
           enabled = "true"
        }
    # Example prefix using partitionKeyFromQuery, applicable to JQ processor
    prefix              = "data/dt=!{partitionKeyFromQuery:dt}/appid=!{partitionKeyFromQuery:appid}"
    error_output_prefix = "errors/dt=!{partitionKeyFromQuery:dt}/appid=!{partitionKeyFromQuery:appid}/!{firehose:error-output-type}/"
    processing_configuration {
      enabled = "true"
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