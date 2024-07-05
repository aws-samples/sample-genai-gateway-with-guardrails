terraform {
  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 5.52.0"
    }

    awscc = {
      source = "hashicorp/awscc"
      version = "~> 1.0"
    }
  }
  required_version = ">= 0.12"
}

# Configure the AWS Provider
provider "aws" {

  default_tags {
    tags = {
      Environment  = var.environment
      Project_code = var.project_code
      Project_name = var.project_name
    }
  }

}

provider "awscc" {
  region = "us-east-1"
}