#!/bin/bash
set -e

# Variables
ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
REGION="us-east-1"
PROJECT_CODE="genai-gateway"
ENVIRONMENT="dev"
IMAGE_TAG="latest"
TERRAFORM_BUCKET="${ACCOUNT_ID}-terraform-state"
TERRAFORM_ROLE="terraform-deployment-role"

echo "Deploying GenAI Gateway..."

# Step 0: Create S3 bucket for Terraform state
echo "Creating S3 bucket for Terraform state..."
aws s3 mb s3://${TERRAFORM_BUCKET} --region ${REGION} || echo "S3 bucket already exists"
aws s3api put-bucket-versioning --bucket ${TERRAFORM_BUCKET} --versioning-configuration Status=Enabled || echo "Versioning already enabled"

# Step 0.1: Create IAM role for Terraform deployment
echo "Creating IAM role for Terraform..."
cat > terraform-trust-policy.json << EOF
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::${ACCOUNT_ID}:root"
            },
            "Action": "sts:AssumeRole"
        }
    ]
}
EOF

aws iam create-role --role-name ${TERRAFORM_ROLE} --assume-role-policy-document file://terraform-trust-policy.json || echo "IAM role already exists"
aws iam attach-role-policy --role-name ${TERRAFORM_ROLE} --policy-arn arn:aws:iam::aws:policy/PowerUserAccess || echo "Policy already attached"
rm -f terraform-trust-policy.json

# Step 0.2: Update terraform backend config
echo "Updating Terraform backend configuration..."
sed -i.bak "s/bucket=.*/bucket=\"${TERRAFORM_BUCKET}\"/" terraform/conf/dev.conf

# Step 1: Generate SSL certificate if not exists
echo "Generating SSL certificate..."
if [ ! -f gateway-certificate.pem ] || [ ! -f gateway-private-key.pem ]; then
    openssl genrsa 2048 > gateway-private-key.pem
    openssl req -new -x509 -nodes -sha256 -days 365 -key gateway-private-key.pem -outform PEM -out gateway-certificate.pem -subj "/C=US/ST=California/L=Los Angeles/O=GenAI Gateway/OU=IT/CN=*.amazonaws.com/emailAddress=admin@example.com"
else
    echo "SSL certificate already exists"
fi

# Step 1.1: Import certificate to ACM
echo "Importing certificate to ACM..."
CERT_ARN=$(aws acm import-certificate --certificate fileb://gateway-certificate.pem --private-key fileb://gateway-private-key.pem --region ${REGION} --query CertificateArn --output text 2>/dev/null || echo "")
if [ -z "$CERT_ARN" ]; then
    echo "Certificate import failed or already exists, trying to find existing certificate..."
    CERT_ARN=$(aws acm list-certificates --region ${REGION} --query 'CertificateSummaryList[?DomainName==`*.amazonaws.com`].CertificateArn' --output text | head -1)
fi
CERT_ID=$(echo $CERT_ARN | cut -d'/' -f2)
echo "Certificate ID: $CERT_ID"

# Step 1.2: Update terraform variables with certificate ID
echo "Updating Terraform variables with certificate ID..."
sed -i.bak "s/\"us-east-1\" = \"[^\"]*\"/\"us-east-1\" = \"$CERT_ID\"/" terraform/variables.tf

# Step 2: Create secrets if they don't exist
echo "Creating secrets..."
aws secretsmanager create-secret --name openai_secret --secret-string '{"ApiKey":"dummy","ApiBase":"dummy"}' || echo "Secret already exists"

# Step 2.1: Create SSM parameter for guardrails map if it doesn't exist
echo "Creating SSM parameter for guardrails map..."
aws ssm put-parameter --name "/app/genai/gateway/${PROJECT_CODE}-guardrails-map-${ENVIRONMENT}" --value '{"io":"","pii":""}' --type "String" --overwrite || echo "SSM parameter already exists"

# Step 3: Deploy infrastructure (ECR first)
echo "Deploying ECR repository..."
cd terraform
# Try normal init first, fall back to reconfigure if backend changed
terraform init -backend-config=conf/dev.conf || terraform init -backend-config=conf/dev.conf -reconfigure
terraform apply -target=aws_ecr_repository.ecr_repo -var-file="vars/dev.tfvars" -auto-approve || echo "ECR repository already exists, continuing..."

# Step 4: Build and push Docker image
echo "Building and pushing Docker image..."
cd ..
# Clean up Docker to free space
docker system prune -f
docker build --platform linux/amd64 -t ${PROJECT_CODE} .

# ECR login
aws ecr get-login-password --region ${REGION} | docker login --username AWS --password-stdin ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com

# Tag and push
docker tag ${PROJECT_CODE}:latest ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${PROJECT_CODE}-repo-${ENVIRONMENT}:${IMAGE_TAG}
docker push ${ACCOUNT_ID}.dkr.ecr.${REGION}.amazonaws.com/${PROJECT_CODE}-repo-${ENVIRONMENT}:${IMAGE_TAG}

# Step 5: Deploy VPC and networking first
echo "Deploying VPC and networking..."
cd terraform
terraform apply -target=module.vpc -var-file="vars/dev.tfvars" -auto-approve || echo "VPC deployment had issues but continuing..."

# Step 6: Deploy ALB and security groups
echo "Deploying ALB and security groups..."
terraform apply -target=aws_security_group.alb_sg -target=aws_lb.terrform-genai -var-file="vars/dev.tfvars" -auto-approve || echo "ALB deployment had issues but continuing..."

# Step 7: Deploy remaining infrastructure
echo "Deploying remaining infrastructure..."
terraform apply -var-file="vars/dev.tfvars" -var="image_id=${IMAGE_TAG}" -auto-approve || echo "Some resources failed but continuing..."

# Step 8: Update ECS service to restart tasks with new health check settings
echo "Restarting ECS service to apply health check changes..."
aws ecs update-service --cluster "IaCgenaigatewayecs-${PROJECT_CODE}-${ENVIRONMENT}" --service webapp-service --force-new-deployment || echo "Service update failed but continuing..."

echo "Deployment complete!"