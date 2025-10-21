#!/bin/bash

# Variables
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION="us-east-1"
PROJECT_CODE="genai-gateway"
ENVIRONMENT="dev"
TERRAFORM_BUCKET="${ACCOUNT_ID}-terraform-state"

echo "Verifying GenAI Gateway deployment..."
echo "=================================="

# Check S3 bucket
echo "✓ Checking S3 bucket for Terraform state..."
aws s3 ls s3://${TERRAFORM_BUCKET} >/dev/null 2>&1 && echo "  ✓ S3 bucket exists" || echo "  ✗ S3 bucket missing"

# Check IAM role
echo "✓ Checking IAM role..."
aws iam get-role --role-name terraform-deployment-role >/dev/null 2>&1 && echo "  ✓ IAM role exists" || echo "  ✗ IAM role missing"

# Check ACM certificate
echo "✓ Checking ACM certificate..."
CERT_COUNT=$(aws acm list-certificates --region ${REGION} --query 'length(CertificateSummaryList[?DomainName==`*.amazonaws.com`])' --output text)
[ "$CERT_COUNT" -gt 0 ] && echo "  ✓ ACM certificate exists" || echo "  ✗ ACM certificate missing"

# Check Secrets Manager
echo "✓ Checking Secrets Manager..."
aws secretsmanager describe-secret --secret-id openai_secret >/dev/null 2>&1 && echo "  ✓ OpenAI secret exists" || echo "  ✗ OpenAI secret missing"

# Check SSM parameter
echo "✓ Checking SSM parameter..."
aws ssm get-parameter --name "/app/genai/gateway/${PROJECT_CODE}-guardrails-map-${ENVIRONMENT}" >/dev/null 2>&1 && echo "  ✓ SSM parameter exists" || echo "  ✗ SSM parameter missing"

# Check ECR repository
echo "✓ Checking ECR repository..."
aws ecr describe-repositories --repository-names "${PROJECT_CODE}-repo-${ENVIRONMENT}" >/dev/null 2>&1 && echo "  ✓ ECR repository exists" || echo "  ✗ ECR repository missing"

# Check ECR image
echo "✓ Checking ECR image..."
IMAGE_COUNT=$(aws ecr list-images --repository-name "${PROJECT_CODE}-repo-${ENVIRONMENT}" --query 'length(imageIds)' --output text 2>/dev/null || echo "0")
[ "$IMAGE_COUNT" -gt 0 ] && echo "  ✓ Docker image exists in ECR" || echo "  ✗ Docker image missing in ECR"

# Check VPC
echo "✓ Checking VPC..."
VPC_ID=$(aws ec2 describe-vpcs --filters "Name=tag:Name,Values=${PROJECT_CODE}_${ENVIRONMENT}" --query 'Vpcs[0].VpcId' --output text 2>/dev/null || echo "None")
[ "$VPC_ID" != "None" ] && echo "  ✓ VPC exists: $VPC_ID" || echo "  ✗ VPC missing"

# Check ECS cluster
echo "✓ Checking ECS cluster..."
aws ecs describe-clusters --clusters "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" >/dev/null 2>&1 && echo "  ✓ ECS cluster exists" || echo "  ✗ ECS cluster missing"

# Check ECS service
echo "✓ Checking ECS service..."
SERVICE_STATUS=$(aws ecs describe-services --cluster "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" --services webapp-service --query 'services[0].status' --output text 2>/dev/null || echo "MISSING")
[ "$SERVICE_STATUS" = "ACTIVE" ] && echo "  ✓ ECS service is active" || echo "  ✗ ECS service not active (Status: $SERVICE_STATUS)"

# Check ECS service health
if [ "$SERVICE_STATUS" = "ACTIVE" ]; then
    RUNNING_COUNT=$(aws ecs describe-services --cluster "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" --services webapp-service --query 'services[0].runningCount' --output text 2>/dev/null || echo "0")
    DESIRED_COUNT=$(aws ecs describe-services --cluster "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" --services webapp-service --query 'services[0].desiredCount' --output text 2>/dev/null || echo "0")
    echo "  📊 ECS Tasks: $RUNNING_COUNT/$DESIRED_COUNT running"
    if [ "$RUNNING_COUNT" -eq "$DESIRED_COUNT" ]; then
        echo "  ✓ All tasks healthy"
    else
        echo "  ⚠️  Some tasks not running - checking failures..."
        echo "  🔍 Service events:"
        aws ecs describe-services --cluster "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" --services webapp-service --query 'services[0].events[0:2].[createdAt,message]' --output table 2>/dev/null
    fi
fi

# Check ALB
echo "✓ Checking Application Load Balancer..."
ALB_ARN=$(aws elbv2 describe-load-balancers --names "genai-gateway-${ENVIRONMENT}-alb" --query 'LoadBalancers[0].LoadBalancerArn' --output text 2>/dev/null || echo "None")
[ "$ALB_ARN" != "None" ] && echo "  ✓ ALB exists" || echo "  ✗ ALB missing"

# Get ALB DNS name
if [ "$ALB_ARN" != "None" ]; then
    ALB_DNS=$(aws elbv2 describe-load-balancers --load-balancer-arns "$ALB_ARN" --query 'LoadBalancers[0].DNSName' --output text)
    echo "  📍 ALB DNS: https://$ALB_DNS"
fi

echo "=================================="
echo "Verification complete!"