# Generic Variables
environment  = "qa"
project_code = "genai-gateway"
project_name = "GenAI Gateway"

# VPC Variables
vpc_cidr            = "10.0.0.0/16"
vpc_azs             = ["us-west-2a", "us-west-2b", "us-west-2c"]
vpc_public_subnets  = ["10.0.101.0/24", "10.0.102.0/24", "10.0.103.0/24"]
vpc_private_subnets = ["10.0.1.0/24", "10.0.2.0/24", "10.0.3.0/24"]

# Kinesis Data Streams
kinesis_streams = {"stream1" = "all_data_confidential", "stream2" = "metrics"}