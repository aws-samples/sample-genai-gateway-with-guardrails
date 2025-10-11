variable "environment" {
  type        = string
  default     = "dev"
  description = "Environment name"
}

variable "project_code" {
  type        = string
  default     = "genai-gateway"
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

#Kinesis Data Streams
variable "kinesis_streams" {
  description = "Two Kinesis Data Streams to hold gateway request/response and gateway metrics respectively"
  type        = map(string)
  default     = { "stream1" = "all_data_confidential", "stream2" = "metrics" }
}

variable "acm_certificates" {
  description = "ACM Certificates for the gateway"
  type        = map(string)
  #default     = { "us-east-1" = "36103112-2637-464c-a243-db13abddd3dd", "us-west-2" = "c107a066-3cc0-49f0-9df9-411253e3ca0f" }
  default     = { "us-east-1" = "9dffb3a1-3f9e-4fad-8210-bedf97157201", "us-west-2" = "c107a066-3cc0-49f0-9df9-411253e3ca0f" }  
}

variable "image_id" {
  description = "Image id. Value will be derived from commit id"
  type        = string
  default     = "latest"
}

# variable "kinesis_streams" {
#   type = map(object({
#     stream_name = string
#     table_schema = list(object({
#       name = string
#       type = string
#     }))
#   }))
#   default = {
#     "stream1" = {
#       stream_name = "all_data_confidential"
#       table_schema = [
#         {
#           "name" : "appid",
#           "type" : "string"
#         },
#         {
#           "name" : "completiontokens",
#           "type" : "string"
#         },
#         {
#           "name" : "costcenter",
#           "type" : "string"
#         },
#         {
#           "name" : "dt",
#           "type" : "string"
#         },
#         {
#           "name" : "processingtime",
#           "type" : "double"
#         },
#         {
#           "name" : "prompttokens",
#           "type" : "string"
#         },
#         {
#           "name" : "provider",
#           "type" : "string"
#         },
#         {
#           "name" : "requestbody",
#           "type" : "string"
#         },
#         {
#           "name" : "requestdatetime",
#           "type" : "string"
#         },
#         {
#           "name" : "requestid",
#           "type" : "string"
#         },
#         {
#           "name" : "responsebody",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionendtime",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionid",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionstartdate",
#           "type" : "string"
#         },
#         {
#           "name" : "userid",
#           "type" : "string"
#           }, {
#           name = "trn_dt"
#           type = "string"
#         }
#         ,
#         {
#           name = "app_id"
#           type = "string"
#         }
#       ]
#     },
#     "stream2" = {
#       stream_name = "metrics"
#       table_schema = [
#         {
#           "name" : "appid",
#           "type" : "string"
#         },
#         {
#           "name" : "completiontokens",
#           "type" : "string"
#         },
#         {
#           "name" : "costcenter",
#           "type" : "string"
#         },
#         {
#           "name" : "dt",
#           "type" : "string"
#         },
#         {
#           "name" : "processingtime",
#           "type" : "double"
#         },
#         {
#           "name" : "prompttokens",
#           "type" : "string"
#         },
#         {
#           "name" : "provider",
#           "type" : "string"
#         },
#         {
#           "name" : "requestdatetime",
#           "type" : "string"
#         },
#         {
#           "name" : "requestid",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionendtime",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionid",
#           "type" : "string"
#         },
#         {
#           "name" : "transactionstartdate",
#           "type" : "string"
#         },
#         {
#           "name" : "userid",
#           "type" : "string"
#         },
#         {
#           name = "trn_dt"
#           type = "string"
#         }
#         ,
#         {
#           name = "app_id"
#           type = "string"
#         }
#       ]
#     }
#   }
# }

