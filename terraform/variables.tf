variable "environment" {
  type        = string
  default     = "Dev"
  description = "Environment name"
}

variable "project_code" {
  type        = string
  default     = "genai_gateway"
  description = "Project code"
}

variable "project_name" {
  type        = string
  default     = "GenAI Gateway"
  description = "Project name"
}

# VPC variables defined as below

# VPC CIDR Block
variable "vpc_cidr" {
  description = "VPC CIDR Block"
  type        = string
  default     = "10.0.0.0/16"
}

# VPC Availability Zones
variable "vpc_azs" {
  description = "A list of availability zones names or ids in the region"
  type        = list(string)
  default     = ["us-east-1a", "us-east-1b"]
}

# VPC Public Subnets
variable "vpc_public_subnets" {
  description = "A list of public subnets inside the VPC"
  type        = list(string)
  default     = ["10.0.101.0/24", "10.0.102.0/24"]
}

# VPC Private Subnets
variable "vpc_private_subnets" {
  description = "A list of private subnets inside the VPC"
  type        = list(string)
  default     = ["10.0.1.0/24", "10.0.2.0/24"]
}

# Kinesis Data Streams
variable "kinesis_streams" {
  description = "Two Kinesis Data Streams to hold gateway request/response and gateway metrics respectively"
  type        = map(string)
  default     = {"stream1" = "gw-data-stream-confidential", "stream2" = "gw-metrics"}
}

#TODO Need to cross link the crawler to firehose output
variable "crawler_configs" {
  type = map(object({
    name       = string
    stream_key = string
  }))

  default = {
    crawler1 = {
      name       = "crawler1"
      stream_key = "stream1"
    },
    crawler2 = {
      name       = "crawler2"
      stream_key = "stream2"
    }
  }
}
