# resource "aws_dynamodb_table" "transaction" {
#   name           = "${var.project_code}_transaction_${var.environment}"
#   billing_mode   = "PROVISIONED"
#   read_capacity  = 20
#   write_capacity = 20
#   hash_key       = "appid_costcenter_transactiondt"
#   range_key      = "transactionid"

#   attribute {
#     name = "appid_costcenter_transactiondt"
#     type = "S"
#   }

#   attribute {
#     name = "transactionid"
#     type = "S"
#   }

#   attribute {
#     name = "requestid"
#     type = "S"
#   }

#   global_secondary_index {
#     name            = "RequestIndex"
#     hash_key        = "requestid"
#     write_capacity  = 10
#     read_capacity   = 10
#     projection_type = "ALL"
#   }

#   tags = {
#     Name = "${var.project_code}_transaction_${var.environment}"
#   }
# }