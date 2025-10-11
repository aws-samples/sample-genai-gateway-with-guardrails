#!/bin/bash
set -e

# Variables
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION="us-east-1"
PROJECT_CODE="genai-gateway"
ENVIRONMENT="dev"
IMAGE_TAG="latest"

echo "Deploying GenAI Gateway..."

# Step 1: Create secrets if they don't exist
echo "Creating secrets..."
aws secretsmanager create-secret --name openai_secret --secret-string '{"ApiKey":"dummy","ApiBase":"dummy"}' || echo "Secret already exists"

# Step 2: Deploy infrastructure (ECR first)
echo "Deploying ECR repository..."
cd terraform
terraform init -backend-config=conf/dev.conf
terraform apply -target=aws_ecr_repository.ecr_repo -var-file="vars/dev.tfvars" -auto-approve

# Step 3: Build and push Docker image
echo "Building and pushing Docker image..."
cd ..
docker build -t ${PROJECT_CODE} .

# ECR login
aws ecr get-login-password --region ${REGION} | docker login --username AWS --password-stdin ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com

# Tag and push
docker tag ${PROJECT_CODE}:latest ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${PROJECT_CODE}-repo-${ENVIRONMENT}:${IMAGE_TAG}
docker push ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${PROJECT_CODE}-repo-${ENVIRONMENT}:${IMAGE_TAG}

# Step 4: Deploy remaining infrastructure
echo "Deploying remaining infrastructure..."
cd terraform
terraform apply -var-file="vars/dev.tfvars" -var="image_id=${IMAGE_TAG}" -auto-approve

echo "Deployment complete!"