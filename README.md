# GenAI Gateway
GenAI Gateway is a central, scalable and secure gateway to AWS-hosted and external LLMs with monitoring,auditing and analytics capabilities. The architecture diagram is depicted below:

![architecture](genai-gateway-architecture.drawio.png)

The GenAI Gateway leverages: 
- Nginx to provide maximum performance and stability of the application by load balancing requests within each container
- Gunicorn is a Python WSGI (Web Server Gateway Interface) HTTP server that is commonly used to serve Python web applications in production environments. It is a high-performance server that can handle multiple worker processes and concurrent requests efficiently. Gunicorn supports synchronous communications only, but has robust process management functionality.
- Uvicorn to provide lightweight and asynchronous request handling. Although Gunicorn is a synchronous, is supports using Async worker types like Uvicorn with which Async communication can be established. This is needed for applications with longer wait times. In case of fetching responses from LLMs we should anticipate higher wait times.
- FASTAPI to serve the actual requests at the application layer
- AWS ECS Fargate to host the containerized application on AWS, and AWS Auto Scaling to scale up or down the tasks/containers automatically
- AWS ALB for load balanccing of requests across ECS containers
- AWS Secrets Manager for storing GenAI Gateway's API access tokens, as well as external LLM's access tokens (e.g., Azure OpenAI)
- AWS CloudWatch for logging and alerting (e.g., when 500 errors happen)
- AWS SNS for notification to distribution list (e.g., when 500 errors happen)
- Amazon S3 for persisting requests and responses at the transaction level, for compliance
- Amazon DynamoDB for storing transaction metadata including token counts for chargeback and analytics
- Amazon SQS and Lambda for making persistence to S3 and DynamoDB asynchronously 
- Amazon Bedrock LLMs
- Amazon ECR for storing Docker images
- Terraform for resource provisioning
- GitLab Pipeline for CI/CD

## API Contract

GenAI Gateway provides HTTP APIs with `POST` method and `json` payload format. The following endpoints are supported:

- **/streamprocess** will generate response in streaming mode. The consumer will receive a stream of events. 
- **/process** will generate response in non-streaming model. The consumer will receive the full response in one pass. 
- **/embed** will vectorize the provided input. The consumer will receive the full response in one pass.

Details of the API contract are provided below. 

### Request headers

| Field | Type | Mandatory | Example | Description |
| ----------- | ----------- | ----------- | ----------- | ----------- |
| appid | String | Y | my_app_id | The application ID for which the API token has been generated |
| apitoken | String | Y | 176d8f52-327e-4de4-b960-0c3b9a694a94 | The API token provided for the app |

### Request payload

| Field | Type | Mandatory | Example | Description |
| ----------- | ----------- | ----------- | ----------- | ----------- |
| requestid | String | Y | 2f35c4da029a4402b5f02054c87b227a | The request ID which must be a valid UUID|
| requestdatetime | String | N | 2024-07-23T18:29:17+0000 | Request datatime in "%Y-%m-%dT%H:%M:%S%z" format. If not provided, transaction date will be taken as requestdatetime |
| appid | String | Y | my_app_id | The consumer application ID. It must match the appid and apitoken provided for authentication |
| userid | String | Y | user1 | The user ID. This allows consumer aplications to track usage by users |
| costcenter | String | Y | 12345 | The cost center of the consuming application |
| provider | String | Y | amazon-bedrock, azure-openai | Name of the model vendor |
| apicontext | String | N | chatcompletions | Type of vendor API being called |
| requestbody | Object | Y | <code>{<br> &emsp; "model": "anthropic.claude-3-sonnet-20240229-v1:0",<br> &emsp; "body": {<br> &emsp; &emsp; &emsp;"anthropic_version": "bedrock-2023-05-31",<br> &emsp; &emsp; &emsp;"max_tokens": 20,<br> &emsp; &emsp; &emsp;"system": "You are a car expert.",<br> &emsp; &emsp; &emsp;"messages": [ <br> &emsp; &emsp; &emsp; &emsp; { <br> &emsp; &emsp; &emsp; &emsp; &emsp; "role": "user", <br> &emsp; &emsp; &emsp; &emsp; &emsp; "content": "Compare EV and ICE cars." <br> &emsp; &emsp; &emsp; &emsp; } <br> &emsp; &emsp; &emsp;] <br> &emsp; }, <br> &emsp; "accept": "application/json", <br> &emsp; "contentType": "application/json" <br> }</code> | Body of the request. This is identical to the request payload required by model provider |

### Response codes

| HTTP code | Description | Comments |
| ----------- | ----------- | ----------- |
| 200 | OK | When the GenAI Gateway responds correctly | 
| 500 | Internal Server Error | When there is an exception in the GenAI Gateway, either due to a runtime error or any system exception. The exceptions are logged in the CloudWatch | 
| 422 | Invalid Payload | When the request payload does not contain one or more of the required fileds, or not in the correct format (e.g., invalid JSON string). | 
| 401 | Unauthorized | When the request is made from an unauthorized application | 

### Response payload

| Field | Type | Example | Description |
| ----------- | ----------- | ----------- | ----------- | 
| transactionid | String | 4b065ee1-91cd-425b-8899-c33a21332c02 | The transaction ID |
| transactionstartdate | String | 2024-07-23T18:29:17+0000 | Transaction datatime in "%Y-%m-%dT%H:%M:%S%z" format|
| requestid | String | 2f35c4da029a4402b5f02054c87b227a | The request ID |
| requestdatetime | String | 2024-07-23T18:29:17+0000 | Request datatime in "%Y-%m-%dT%H:%M:%S%z" format|
| appid | String | my_app_id | The consumer application ID|
| userid | String | user1 | The user ID. This allows consumer aplications to track usage by users |
| costcenter | String | 12345 | The cost center of the consuming application |
| provider | String | amazon-bedrock, azure-openai | Name of the model vendor |
| requestbody | Object | <code>{<br> &emsp; "model": "anthropic.claude-3-sonnet-20240229-v1:0",<br> &emsp; "body": {<br> &emsp; &emsp; &emsp;"anthropic_version": "bedrock-2023-05-31",<br> &emsp; &emsp; &emsp;"max_tokens": 20,<br> &emsp; &emsp; &emsp;"system": "You are a car expert.",<br> &emsp; &emsp; &emsp;"messages": [ <br> &emsp; &emsp; &emsp; &emsp; { <br> &emsp; &emsp; &emsp; &emsp; &emsp; "role": "user", <br> &emsp; &emsp; &emsp; &emsp; &emsp; "content": "Compare EV and ICE cars." <br> &emsp; &emsp; &emsp; &emsp; } <br> &emsp; &emsp; &emsp;] <br> &emsp; }, <br> &emsp; "accept": "application/json", <br> &emsp; "contentType": "application/json" <br> }</code> | Body of the request |
| responsebody | Object | <code>{<br> &emsp; "id": "msg_bdrk_01HEcTUpASyQrdr97Zb1kDpa", <br> &emsp; "type": "message", <br> &emsp; "role": "assistant", <br> &emsp; "model": "claude-3-sonnet-20240229", <br> &emsp; "content": [ <br> &emsp; &emsp; { <br> &emsp; &emsp; &emsp; "type": "text", <br> &emsp; &emsp; &emsp; "text": "Certainly! Here's a comparison of electric vehicles (EVs) and internal combustion engine " <br> &emsp; &emsp; } <br> &emsp; ], <br> &emsp; "stop_reason": "max_tokens", <br> &emsp; "stop_sequence": null, <br> &emsp; "usage": { <br> &emsp; &emsp; "input_tokens": 21, <br> &emsp; &emsp; "output_tokens": 20 <br> &emsp; } <br> }</code> | JSON containing full response from the vendor. In case of streaming, the response will come in chunks|

## Deployment Guide

We are currently working to complete the CI/CD pipeline for seamless deployment of the GenAI Gateway to AWS using GitLab Pipeline and Terraform. In the meantime, you can deploy the solution locally on your computer via Docker or Uvicorn. 

Here few assumptions:

1. GitLab environment value is equal to GitLab branch name (this is optional, but will use this approach within deployment instruction).
For example, environment is <b>dev</b>, GitLab branch name is <b>dev</b>.
2. Deployment instructions includes steps for <b>dev</b> environment. 

### Create IAM roles

1. IAM role for GitLab pipeline authentication
Create IAM Role, with the next Trust Relationships:

<b>This step is executing per AWS account.</b>

```
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "Statement1",
            "Effect": "Allow",
            "Principal": {
                "AWS": "arn:aws:iam::979517299116:role/gitlab-runners-prod"
            },
            "Action": [
                "sts:AssumeRole",
                "sts:TagSession"
            ],
            "Condition": {
                "StringEquals": {
                   'aws:PrincipalTag/GitLab:Group': your-group-name 
                   'aws:PrincipalTag/GitLab:Project': your-project-name 
                }
            }
        }
    ]
}
```

Change GitLab:Group to the URLified name of the GitLab group (including sub-groups) and GitLab:Project to to the URLified name of the GitLab project.

For example, if you GitLab project URL is https://gitlab.aws.dev/genai-artifacts/genai-gateway

when IAM role condition is:

```
"Condition": {
                "StringEquals": {
                    "aws:PrincipalTag/GitLab:Group": "genai-usecases",
                    "aws:PrincipalTag/GitLab:Project": "chatbot"
                }
            }
```

Always apply at a minimum a aws:PrincipalTag/GitLab:Group condition. Only checking for project name means other projects with the same name in different groups can assume your role.

AWS Credential Vendor uses this token to query the job that's running, the user who triggered it, and their permissions level to the project. Using this metadata, AWS Credential Vendor will then do two sts:AssumeRole calls, once into the jump account 979517299116 (wwps-proserve-tsd-tooling+gitlab_runner_iam), then second using the jump account's credentials to the IAM Role you provide.

There is no permissions assigned to the IAM role.

2. IAM role for Terraform deployment

Create IAM Role, with the next Trust Relationships:

<b>This step is executing per AWS account.</b>

```
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "Statement1",
            "Effect": "Allow",
            "Principal": {
                "AWS": "<b>ROLE_ARN</b>"
            },
            "Action": [
                "sts:AssumeRole",
                "sts:TagSession"
            ]
        }
    ]
}

```

Replace ROLE_ARN by Authentication role ARN created during the previous step.

Assign minimum required permissions to the deployment role, required only for AWS resource deployment.

### Create Amazon S3 bucket for Terraform state file

<b>This step is executing per AWS account.</b>

1. Sign in to the AWS Management Console and open the Amazon S3 console at https://console.aws.amazon.com/s3/.
2. In the navigation bar on the top of the page, choose the name of the currently displayed AWS Region. Next, choose the Region in which you want to create a bucket.
3. In the left navigation pane, choose Buckets.
4. Choose Create bucket.
5. The Create bucket page opens.
6. Under General configuration, view the AWS Region where your bucket will be created.
7. Under Bucket type, choose General purpose.
8. For Bucket name, enter a name for your bucket.

### Create/update backend Terraform configuration
Update ./conf/dev.conf with a new created bucket.

For example, bucket="851725374757-terraform-state"

### Set/update Terraform environment variables

Update ./vars/dev.conf with new created bucket.

### Create GitLab environment

Go to Operate > Environments in your project.
Select "New environment."
Name it and hit Save

![environment](gitlab_environment.png)

### Create GitLab variable

Go to Settings > CI/CD > Variables in your project.

Create next variables per each GirLab environment:


| Field    | Environments                     | Protected | Expanded | Description                                     |
|----------|---------------------------|-----------|-----------|-------------------------------------------------|
| AWS_ACCOUNT_ID      | dev          | No        | Yes       | IAM role arn for GitLab pipeline authentication |
| AWS_CREDS_TARGET_ROLE | dev          | Yes       | Yes       | GitLab pipeline authentication role ARN         |
| AWS_DEFAULT_REGION | dev          | No        | Yes       | AWS default region                              |
| AWS_PIPELINE_DEPLOY_ROLE | dev          | Yes       | Yes       | IAM role arn for Terraform deployment           |

### GitLab pipeline flow

![flow](gitlab_pipeline_flow.png)

| Stage name               | Description                              |
|--------------------------|------------------------------------------|
| tf-plan           | Run Terraform Plan Plan                  |
| tf-apply-ecr    | Create Amazon ECR repository             |
| docker-push      | Push Docker Image to Amazon ECR repository |
| tf-apply | Run Terraform Apply                      |

GitLab pipeline stages are sequential.

### Run GitLab pipeline

### Manual execution

1. Go to Build > Pipelines.
2. Specify branch name and hit Run Pipline

### Auto execution

After each GitLab commit or merge, GitLab pipline will be triggering automatically.


## Basic Auth Token Generation Step
Currently token generation is being done through helper scripts and needs to be done once per environment.  

### Serving locally with Docker
The Gateway container includes following elements:
1. The python code that is contained in src
2. dockerfile: This builds the container with required dependencies
3. docker-entrypoint.sh: This invokes the processes to start the gateway container. This script is executed inside a Docker container that hosts an NGINX web server and the GenAI Gateway Python application. 
The script generates SSL certificates for secure communication, sets up authentication (using .htpasswd file), and runs the Gateway application.
When the task exists, the Gateway application will stopped.
4. nginx.conf: This NGINX configuration file sets up a web server that listens on port 8443 for HTTPS connections, load balances requests across two backend servers, and handles various URL paths and proxying behavior.
5. serve.py: Python script sets up an NGINX web server and two Gunicorn workers to serve ASGI applications. It handles process management, signal handling, and logging configuration for the NGINX and Gunicorn processes.
6. asgi.py: 
#### Step 0: Pre-requisites
- Docker CLI
- AWS IAM user with full Bedrock (OpenAI API access is not currently permitted in Amazon environment) and Secrets Manager permissions (to generate access tokens for the gateway, and validating API requests)
- set the path to allow searching in present and parent directories
```export PYTHONPATH=$PYTHONPATH:./:../../:../```

#### Step 1: Export `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` as environment variables
- ```export AWS_ACCESS_KEY_ID="<value for your IAM user>"```
- ```export AWS_SECRET_ACCESS_KEY="<value for your IAM user>"```
- ```export AUTHORIZATION_MAP="<access list created using helper or any other method>"```
- ```export GATEWAY_AUDIT_DATA="<kinesis stream which is meant to have all fields including request response>"```
- ```export GATEWAY_METRICS="<kinesis stream which is mean to have only the metrics>"```
- ```export AWS_REGION="<AWS region for the ECS cluster>"```

#### Step 2: Generate access tokens for GenAI Gateway
Access to GenAI Gateway is managed through API tokens that are stored in AWS Secrets Manager. For local testing purposes, you can run `helper_scripts/generete_access_token.py` in your terminal. This will create a secret named `genaigateway_access_list_dev`in AWS secrets Manager in your AWS account and populate it with API tokens (for demo consumers: admin, user1, user2, user3). You will need to complete this step only once. Later when you want to consume the deployed GenAI Gateway, you need to provide the token in your HTTPS request. Therefore, export one of the secret values as an environment variable:

```export GATEWAY_TOKEN="<token mapped to the appid in secrets manager>"```

#### Step 3: Build Docker image

Next steps is building docker container locally (use progress=plain to get detailed trace and consider dropping "--no-cache" option for faster docker builds if there is no change to docker files):
```docker build --build-arg aws_access_key_id=${AWS_ACCESS_KEY_ID} --build-arg aws_secret_access_key=${AWS_SECRET_ACCESS_KEY} --no-cache --pull --rm -f "dockerfile" -t genaigateway:latest "." --progress=plain```

#### Step 4: Start the Docker container
```docker run -it -p 9000:8443 genaigateway:latest```

#### Step 5: Call the gateway
You can run the `test/gateway_bedrock_tests.py` script which makes HTTPS call to your local GenAI Gateway at
`f"https://0.0.0.0:9000/{route}"` where `route` can be `streamprocess`, `process`, and `embed` for streaming, non-streaming and embedding requests respectively. 

#### Troubleshooting tip
If you end up with too many images and run into no space left on device, run below commands to clean up dangling images:

```docker image prune -a```

and for aggressive cleanup, use:

```docker system prune -a```

### Serving locally with Uvicorn
For quick application testing, one can bypass NGInx, Docker and Gunicorn; and directly start the Gateway using Uvicorn server process. You need to complete steps 0, 1 and 2 from above, and run `pip install -r requirements.txt` in your terminal before proceeding to next steps. 

#### Step 3: Generate self-signed SSL certificate

To start uvicorn server with ssl enabled, we need to generate self-signed SSL certificate. To do so, follow the below steps:

- ```mkdir ssl; cd ssl```
- ```openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/C=US/ST=California/L=San Francisco/O=Example Company/OU=IT Department/CN=localhost"```

The above command will generate a cert.pem and a key.pem in ssl folder created earlier

#### Step 4: Start uvicorn server 

Run the following command from the root directory of genai-gateway repository (i.e., run `cd ..` if you have just completed step 3 above):
```uvicorn src.controllers.main:app --host 0.0.0.0 --port 9000  --ssl-certfile=ssl/cert.pem --ssl-keyfile=ssl/key.pem  --log-level=debug```

To start uvicorn in debug mode, add reload and reload-dir options as below

```uvicorn src.controllers.main:app --host 0.0.0.0 --port 9000  --ssl-certfile=ssl/cert.pem --ssl-keyfile=ssl/key.pem  --reload --reload-dir=src```

#### Step 5: Call the gateway
You can run the `test/gateway_bedrock_tests.py` script which makes HTTPS call to your local GenAI Gateway at
`f"https://0.0.0.0:9000/{route}"` where `route` can be `streamprocess`, `process`, and `embed` for streaming, non-streaming and embedding requests respectively. 

## NEXT STEPS
* Include OpenAI access keys once permission is obtained
* Add API route for automated token generation
* Add central guardrail for Bedrock and external LLMs
* Enabling Amazon CloudWatch error logging on Firehose
* Setup Event based crawling on incoming data for Glue crawlers to avoid recrawling all the data everytime the crawler runs
* Set up KMS encryptions on Firehose S3 sinks with restrictive access to confidential data

## Pre-requisites
### 1. Generate self signed certificate for ALB HTTPS listener
* Execute the below 2 commands
* openssl genrsa 2048 > gateway-private-key.pem
* openssl req -new -x509 -nodes -sha256 -days 365 -key gateway-private-key.pem -outform PEM -out gateway-certificate.pem
* For CN field, enter *.amazonaws.com
* example below
* If you enter '.', the field will be left blank.
* -----
* Country Name (2 letter code) [AU]:
* State or Province Name (full name) [Some-State]:
* Locality Name (eg, city) []:
* Organization Name (eg, company) [Internet Widgits Pty Ltd]:
* Organizational Unit Name (eg, section) []:
* Common Name (e.g. server FQDN or YOUR name) []:*.amazonaws.com
* Email Address []:
### 2. Upload the  certificate into AWS Certificate manager.
*  aws acm import-certificate --certificate fileb://gateway-certificate.pem --private-key fileb://gateway-private-key.pem --region <aws-region>