# GenAI Gateway
GenAI Gateway is a central, scalable and secure gateway to AWS-hosted and external LLMs with monitoring,auditing and analytics capabilities. The architecture diagram is depicted below:

![](diagrams/genai-gateway-architecture.drawio.png)

The GenAI Gateway leverages: 
- Nginx to provide maximum performance and stability of the application by load balancing requests within each container
- Gunicorn is a Python WSGI (Web Server Gateway Interface) HTTP server that is commonly used to serve Python web applications in production environments. It is a high-performance server that can handle multiple worker processes and concurrent requests efficiently. Gunicorn supports synchronous communications only, but has robust process management functionality.
- Uvicorn to provide lightweight and asynchronous request handling. Although Gunicorn is a synchronous, is supports using Async worker types like Uvicorn with which Async communication can be established. This is needed for applications with longer wait times. In case of fetching responses from LLMs we should anticipate higher wait times.
- FASTAPI to serve the actual requests at the application layer
- AWS ECS Fargate to host the containerized application on AWS, and AWS Auto Scaling to scale up or down the tasks/containers automatically
- Amazon ECR for storing Docker image of the GenAI Gateway application
- AWS ALB for load balanccing of requests across ECS containers
- AWS Secrets Manager for storing GenAI Gateway's API access tokens, as well as external LLM's access tokens (e.g., Azure OpenAI)
- AWS CloudWatch for logging and alerting (e.g., when 500 errors happen)
- AWS SNS for notification to distribution list (e.g., when 500 errors happen)
- Amazon Kinesis for streaming request and response data and metadata to S3 (for compliance and analytics/charge back)
- Amazon S3 for persisting requests and responses at the transaction level (for compliance), in addition to transaction metadata/metrics (e.g., token counts) for analytics and charge back
- AWS Glue crawler and Amazon Athena for exposing SQL table of transaction metadata for analytics and charge back
- Amazon Bedrock LLMs
- Amazon Bedrock Guardrails for centralized governance and safeguard for both Amazon Bedrock and other third party LLMs.
- Terraform for resource provisioning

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
| requestbody | Object | Y | For Bedrock Claude 3 with "original" format:<br> <code>{<br> &emsp; "model": "anthropic.claude-3-sonnet-20240229-v1:0",<br> &emsp; "body": {<br> &emsp; &emsp; &emsp;"anthropic_version": "bedrock-2023-05-31",<br> &emsp; &emsp; &emsp;"max_tokens": 20,<br> &emsp; &emsp; &emsp;"system": "You are a car expert.",<br> &emsp; &emsp; &emsp;"messages": [ <br> &emsp; &emsp; &emsp; &emsp; { <br> &emsp; &emsp; &emsp; &emsp; &emsp; "role": "user", <br> &emsp; &emsp; &emsp; &emsp; &emsp; "content": "Compare EV and ICE cars." <br> &emsp; &emsp; &emsp; &emsp; } <br> &emsp; &emsp; &emsp;] <br> &emsp; }, <br> &emsp; "accept": "application/json", <br> &emsp; "contentType": "application/json" <br> }</code> <br> <br> For OpenAI GPT-4o (or any other LLM e.g., from Bedrock) with "openai" format:<br> <code>{<br> &emsp; "model": "GPT-4o",<br> &emsp;&emsp;"messages": [ <br> &emsp; &emsp; &emsp; &emsp; { <br> &emsp; &emsp; &emsp; &emsp; &emsp; "role": "user", <br> &emsp; &emsp; &emsp; &emsp; &emsp; "content": "Compare EV and ICE cars." <br> &emsp; &emsp; &emsp; &emsp; } <br>&emsp;&emsp;], <br> &emsp;&emsp;"stream": false <br>}</code> | Body of the request. If apiformat="original" in config/gateway.conf, this must be identical to the request payload required by model provider. If apiformat="openai" in config/gateway.conf, this must be in the OpenAI request format. |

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
| responsebody | Object | For Bedrock Claude 3 with "original" format:<br> <code>{<br> &emsp; "id": "msg_bdrk_01HEcTUpASyQrdr97Zb1kDpa", <br> &emsp; "type": "message", <br> &emsp; "role": "assistant", <br> &emsp; "model": "claude-3-sonnet-20240229", <br> &emsp; "content": [ <br> &emsp; &emsp; { <br> &emsp; &emsp; &emsp; "type": "text", <br> &emsp; &emsp; &emsp; "text": "Certainly! Here's a comparison of electric vehicles (EVs) and internal combustion engine " <br> &emsp; &emsp; } <br> &emsp; ], <br> &emsp; "stop_reason": "max_tokens", <br> &emsp; "stop_sequence": null, <br> &emsp; "usage": { <br> &emsp; &emsp; "input_tokens": 21, <br> &emsp; &emsp; "output_tokens": 20 <br> &emsp; } <br> }</code> <br> For OpenAI GPT-4o (or any other LLM e.g., from Bedrock) with "openai" format:<br> <code>{<br>&emsp;&emsp;"id": "chatcmpl-8a797a9f-3702-44d1-a0f4-4ddc77dc04d7"<br>&emsp;&emsp;"choices": [<br>&emsp; &emsp; &emsp;&emsp;{<br>&emsp; &emsp; &emsp; &emsp; "finish_reason": "length",<br>&emsp;&emsp;&emsp; &emsp; &emsp; "index": 0,<br>&emsp;&emsp;&emsp; &emsp; &emsp; "message": {<br>&emsp;&emsp;&emsp; &emsp; &emsp; &emsp; &emsp;  "content": "EV (Electric Vehicle) and ICE (",<br>&emsp;&emsp;&emsp; &emsp; &emsp; &emsp; &emsp; "role": "assistant",<br>&emsp;&emsp;&emsp; &emsp; &emsp; &emsp; &emsp; "tool_calls": [],<br>&emsp;&emsp;&emsp; &emsp; &emsp; &emsp; &emsp; "function_call": null<br>&emsp;&emsp;&emsp; &emsp; &emsp; }<br>&emsp;&emsp;&emsp; &emsp; }<br>&emsp;&emsp;],<br>&emsp;&emsp;"created": 1726521075,<br>&emsp;&emsp;"model": "GPT-4o",<br>&emsp;&emsp;"object": "chat.completion",<br>&emsp;&emsp;"system_fingerprint": null,<br>&emsp;&emsp;"usage": {<br>&emsp;&emsp;&emsp; &emsp; "prompt_tokens": 15,<br>&emsp;&emsp; &emsp;&emsp; "completion_tokens": 10,<br>&emsp;&emsp;&emsp; &emsp; "total_tokens": 25<br>&emsp;&emsp;}<br>}<br></code>| JSON containing full response from the vendor. In case of streaming, the response will come in chunks|

## Deployment Guide

#### Prerequisites:
- AWS CLI installed
- Docker installed and running
- Terraform installed

#### AWS Credentials Setup

Before running the deployment script, configure your AWS credentials:

```bash
# Option 1: Configure AWS CLI with your credentials
aws configure

# Option 2: Set environment variables
export AWS_ACCESS_KEY_ID="your-access-key"
export AWS_SECRET_ACCESS_KEY="your-secret-key"
export AWS_DEFAULT_REGION="us-east-1"

# Option 3: Use AWS profile
export AWS_PROFILE="your-profile-name"

# Verify credentials work
aws sts get-caller-identity
```

#### Automated Deployment

Run the automated deployment:
```bash
./deploy.sh
```

**What deploy.sh does:**
1. **Creates S3 bucket** for Terraform state with format `{ACCOUNT_ID}-terraform-state`
2. **Creates IAM role** for Terraform deployment with PowerUserAccess policy
3. **Updates Terraform backend** configuration automatically
4. **Generates SSL certificate** using OpenSSL with predefined settings
5. **Imports certificate to ACM** and updates Terraform variables automatically
6. **Creates Secrets Manager secret** `openai_secret` with dummy values
7. **Deploys ECR repository** first to prepare for Docker image
8. **Builds and pushes Docker image** to ECR
9. **Deploys VPC and networking** components
10. **Deploys ALB and security groups** for load balancing
11. **Deploys remaining infrastructure** including ECS, Bedrock Guardrails, and supporting resources

The script handles existing resources gracefully and continues deployment even if some resources already exist.

#### Deployment Verification

After deployment, run the verification script to ensure all resources are created successfully:

```bash
./verify.sh
```

**What verify.sh checks:**
- S3 bucket for Terraform state
- IAM role for Terraform deployment
- ACM certificate
- Secrets Manager secret
- SSM parameter for guardrails
- ECR repository and Docker image
- VPC and networking components
- ECS cluster and service status
- Application Load Balancer and DNS endpoint

#### Auth Token Generation for Consumers
Access to GenAI Gateway is managed through API tokens that are stored in AWS Secrets Manager. As the admin, you can run the token generation script to create/update the secret in AWS Secrets Manager and populate it with API tokens for each consuming application/user (e.g., for demo consumers: admin, user1, user2, user3). You will need to complete this step only once. Later when consumers want to call the GenAI Gateway, they need to provide the token in their HTTPS request header.

```bash
pip install -r requirements.txt
python helper_scripts/generate_access_token.py
```

After generating tokens, check the generated token mapping in `helper_scripts/app_token_mapping.json` and export one of the token values:

```bash
export GATEWAY_TOKEN="<token_value_from_app_token_mapping.json>"
```

#### Testing the Gateway

The test scripts automatically discover the ALB DNS name from your AWS account. Simply set your API token and run the tests:

```bash
# Set your API token from the generated mapping
export GATEWAY_TOKEN="<token_value_from_app_token_mapping.json>"

# Run the tests (no URL configuration needed)
python test/gateway_bedrock_tests.py
python test/gateway_openai_tests.py
```

Please see `test/gateway_bedrock_tests.py` or `test/gateway_openai_tests.py` for examples.

**Successful Test Examples:**

*Client-side test execution in IDE terminal:*
![Client Test](diagrams/gw-test-in-ide-terminal.png)

*Server-side ECS logs showing successful invocation:*
![Server Logs](diagrams/Successful-gw-invocation-tests-cwlogs.png) 

## LOCAL SETUP

As a developer, you may want to customize the GenAI Gateway app (core functionality within the FastAPI app) and test it locally before deploying the end-to-end solution on AWS. This section, and the next, provide a step by step guide for local deployment. Note, you have 2 options to test the application. Using Docker is closer to what would be the set up in ECS, however, it adds in additional layers of Docker and Gunicorn. If you need a quick way to test Gateway code changes, you can head to option using Uvicorn where you will directly launch the FASTAPI application without requiring Docker. 

The Gateway container includes following elements:
1. The python code that is contained in src
2. dockerfile: This builds the container with required dependencies
3. docker-entrypoint.sh: This invokes the processes to start the gateway container. This script is executed inside a Docker container that hosts an NGINX web server and the GenAI Gateway Python application. 
The script generates SSL certificates for secure communication, sets up authentication (using .htpasswd file), and runs the Gateway application. When the task exists, the Gateway application will be stopped.
4. nginx.conf: This NGINX configuration file sets up a web server that listens on port 8443 for HTTPS connections, load balances requests across two backend servers, and handles various URL paths and proxying behavior.
5. serve.py: Python script sets up an NGINX web server and two Gunicorn workers to serve ASGI applications. It handles process management, signal handling, and logging configuration for the NGINX and Gunicorn processes.
6. asgi.py: This creates to instances of the fastAPI app per process for improved performance. 

#### Step 0: Pre-requisites
- Docker CLI
- AWS IAM user with full Bedrock (OpenAI API access is not currently permitted in Amazon environment) and Secrets Manager permissions (to generate access tokens for the gateway, and validating API requests)
- set the path to allow searching in present and parent directories
```export PYTHONPATH=$PYTHONPATH:./:../../:../```

#### Step 1: Set the following environment variables in Dockerfile
- ```ENV AWS_ACCESS_KEY_ID="<value for your IAM user>"```
- ```ENV AWS_SECRET_ACCESS_KEY="<value for your IAM user>"```
- ```ENV AUTHORIZATION_MAP="<Secret Manager secret name for access list created using helper script or any other method>"```
- ```ENV GATEWAY_AUDIT_DATA="<kinesis stream which is meant to have all fields including request response>"```
- ```ENV GATEWAY_METRICS="<kinesis stream which is meant to have only the metrics>"```
- ```ENV AWS_REGION="<AWS region>"```
- ```ENV OPENAI_SECRET='{"ApiKey":"<your value>","ApiBase":"<your value>"}'```
- ```ENV GATEWAY_GUARDRAILS_IO='{SSM param /app/genai/gateway/$project_code-guardrails-map-$env for key io}'```
- ```ENV GATEWAY_GUARDRAILS_PII='{SSM param /app/genai/gateway/$project_code-guardrails-map-$env for key pii}'```

#### Step 2: Generate access tokens for GenAI Gateway
Access to GenAI Gateway is managed through API tokens that are stored in AWS Secrets Manager. You can run the token generation script to create a secret in AWS Secrets Manager in your AWS account and populate it with API tokens (e.g., for demo consumers: admin, user1, user2, user3). You will need to complete this step only once. Later when you want to consume the deployed GenAI Gateway, you need to provide the token in your HTTPS request. Therefore, export one of the secret values as an environment variable:

```bash
python helper_scripts/generate_access_token.py
export GATEWAY_TOKEN="<token mapped to the appid in secrets manager>"
```

#### Step 3a: Option - Using Docker image

Next steps is building docker container locally (use progress=plain to get detailed trace and consider dropping "--no-cache" option for faster docker builds if there is no change to docker files):
```docker build --no-cache --pull --rm -f "Dockerfile" -t genaigateway:latest "." --progress=plain```

#### Step 4a: Start the Docker container
```docker run -it -p 9000:8443 genaigateway:latest```

#### Step 5a: Call the gateway
You can run the `test/gateway_bedrock_tests.py` script which makes HTTPS call to your local GenAI Gateway at
`f"https://0.0.0.0:9000/{route}"` where `route` can be `streamprocess`, `process`, and `embed` for streaming, non-streaming and embedding requests respectively. 

#### Troubleshooting tip
If you end up with too many docker images and run into no space left on device, run below commands to clean up dangling images:

```docker image prune -a```

and for aggressive cleanup, use:

```docker system prune -a```

### Step 3b: - Option - Serving locally with Uvicorn
For quick application testing, one can bypass Nginx, Docker and Gunicorn; and directly start the Gateway app using Uvicorn server process. You need to complete steps 0, 1 and 2 from above, and run `pip install -r requirements.txt` in your terminal before proceeding to next steps. 

#### Step 4b: Generate self-signed SSL certificate

To start uvicorn server with ssl enabled, we need to generate self-signed SSL certificate. To do so, follow the below steps:

- ```mkdir ssl; cd ssl```
- ```openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/C=US/ST=California/L=San Francisco/O=Example Company/OU=IT Department/CN=localhost"```

The above command will generate a cert.pem and a key.pem in ssl folder created earlier

#### Step 5b: Start uvicorn server 

Run the following command from the root directory of genai-gateway repository (i.e., run `cd ..` if you have just completed step 3 above):
```uvicorn src.controllers.main:app --host 0.0.0.0 --port 9000  --ssl-certfile=ssl/cert.pem --ssl-keyfile=ssl/key.pem  --log-level=debug```

To start uvicorn in debug mode, add reload and reload-dir options as below

```uvicorn src.controllers.main:app --host 0.0.0.0 --port 9000  --ssl-certfile=ssl/cert.pem --ssl-keyfile=ssl/key.pem  --reload --reload-dir=src```

#### Step 6b: Call the gateway
You can run the `test/gateway_bedrock_tests.py` script which makes HTTPS call to your local GenAI Gateway at
`f"https://0.0.0.0:9000/{route}"` where `route` can be `streamprocess`, `process`, and `embed` for streaming, non-streaming and embedding requests respectively. 

#### Step 7: Run Regression Tests
You can run `regressiontests/deployment_tests.py` scipt which can make HTTP calls to either the local GenAI Gateway or the ECS cluster for all the supported LLM models. 

```python deployment_test.py```

Test name & response code will be recorded in regression.log file.

## ANALYTICS

Upon running the crawlers which are created through terraform, every environment will have 2 Athena tables. One with all the confidential data like requests/prompts and responses/completions, and another with just the metrics. Role based authorization of this data is beyond the scope of this offerring. If required LakeFormation with LF tags is what is recommended. 
The kinesis streams data is persisted to S3 through kinesis data firehose every 300s i.e. 5 min or when buffer reaches 64MB, whichever happens first. This configuration can be modified in kinesis.tf based on requirement.

```
resource "aws_kinesis_firehose_delivery_stream" "firehose_streams" {
  for_each    = var.kinesis_streams
  name        = "${var.project_code}_${each.value}_${var.environment}_firehose"
  destination = "extended_s3"

  extended_s3_configuration {
    role_arn           = aws_iam_role.firehose_role.arn
    bucket_arn         = aws_s3_bucket.gateway_data.arn
    buffering_size     = 64 # size in MB
    buffering_interval = 300 # interval in seconds
    # https://docs.aws.amazon.com/firehose/latest/dev/dynamic-partitioning.html
    dynamic_partitioning_configuration {
      enabled = true
    }
    # Example prefix using partitionKeyFromQuery, applicable to JQ processor
    #Note the trn_dt and app_id used as partition fields to avoid duplicate columns while crawling saved data
    prefix              = "${var.project_code}_${each.value}_${var.environment}_firehose/trn_dt=!{partitionKeyFromQuery:dt}/app_id=!{partitionKeyFromQuery:appid}/"
    error_output_prefix = "errors/!{firehose:error-output-type}/"
    processing_configuration {
      enabled = true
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
      # Add new line delimiter
      processors {
        type = "AppendDelimiterToRecord"
      }
    }
  }
  kinesis_source_configuration {
    kinesis_stream_arn = aws_kinesis_stream.gateway-kinesis-data-streams[each.key].arn
    role_arn           = aws_iam_role.firehose_role.arn
  }
}
```

Applications requiring realtime metrics can connect to Kinesis streams as consumers. Below are some examples of queries that are possible with the data persisted in S3 through Kinesis Data Firehose. 

Run this if Crawler is not scheduled:
![MsckRepair](diagrams/MSCKRepairMetricsTable.png)

For usage calculations:
![UsageCalculations](diagrams/UsageAthena.png)

To Browse persisted data:
![BrowsePersistedData](diagrams/MonthlyTransactions.png)



## Troubleshooting Schema Evolution issues
In dev environments, deletion of older partitions is also an option which is rarely acceptable in production environments. 
By default Kinesis writes data out as json which is not ideal for schema evolution. If you encounter an issue where the table definition changed overtime and you encounter errors as below:

```HIVE_PARTITION_SCHEMA_MISMATCH: There is a mismatch between the table and partition schemas. The types are incompatible and cannot be coerced. The column 'promptokens' in table 'genai-gateway_dev_db.genai_gateway_all_data_confidential_dev_firehose' is declared as type 'int', but partition 'trn_dt=20240812/app_id=admin' declared column 'streaming' as type 'boolean'.```

Use the workaround technique provided in SQL :

```
-- Ideally formats like parquet should be used to avoid challenges with schema evolution leading to errors as below:
--HIVE_PARTITION_SCHEMA_MISMATCH: There is a mismatch between the table and partition schemas. 
--The types are incompatible and cannot be coerced. The column 'promptokens' in table 'genai-gateway_dev_db.genai_gateway_all_data_confidential_dev_firehose' is declared as type 'int', but partition 'trn_dt=20240812/app_id=admin' declared column 'streaming' as type 'boolean'.

CREATE EXTERNAL TABLE genai_gateway_all_data_confidential_dev_firehose_new (
    `transactionid` string COMMENT 'from deserializer', 
  `dt` string COMMENT 'from deserializer', 
  `transactionstartdate` string COMMENT 'from deserializer', 
  `requestid` string COMMENT 'from deserializer', 
  `requestdatetime` string COMMENT 'from deserializer', 
  `appid` string COMMENT 'from deserializer', 
  `provider` string COMMENT 'from deserializer', 
  `costcenter` string COMMENT 'from deserializer', 
  `userid` string COMMENT 'from deserializer', 
  `prompttokens` string COMMENT 'from deserializer', 
  `completiontokens` string COMMENT 'from deserializer', 
  `processingtime` double COMMENT 'from deserializer', 
  `transactionendtime` string COMMENT 'from deserializer', 
  `requestbody` string COMMENT 'from deserializer', 
  `responsebody` string COMMENT 'from deserializer', 
  `promptokens` int COMMENT 'from deserializer', 
  `streaming` boolean COMMENT 'from deserializer'
)
PARTITIONED BY (trn_dt STRING, app_id STRING)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
  'ignore.malformed.json' = 'true',
  'case.insensitive' = 'true'
)
STORED AS INPUTFORMAT 'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://XXXXXXXXXXXX-genai-gateway-dev/genai-gateway_all_data_confidential_dev_firehose/'
TBLPROPERTIES ('has_encrypted_data'='false');



CREATE EXTERNAL TABLE genai_gateway_metrics_dev_firehose_new (
  `transactionid` string COMMENT 'from deserializer', 
  `dt` string COMMENT 'from deserializer', 
  `transactionstartdate` string COMMENT 'from deserializer', 
  `requestid` string COMMENT 'from deserializer', 
  `requestdatetime` string COMMENT 'from deserializer', 
  `appid` string COMMENT 'from deserializer', 
  `provider` string COMMENT 'from deserializer', 
  `costcenter` string COMMENT 'from deserializer', 
  `userid` string COMMENT 'from deserializer', 
  `prompttokens` string COMMENT 'from deserializer', 
  `completiontokens` string COMMENT 'from deserializer', 
  `processingtime` double COMMENT 'from deserializer', 
  `transactionendtime` string COMMENT 'from deserializer', 
  `promptokens` int COMMENT 'from deserializer', 
  `streaming` boolean COMMENT 'from deserializer'
)
PARTITIONED BY (trn_dt STRING, app_id STRING)
ROW FORMAT SERDE 'org.openx.data.jsonserde.JsonSerDe'
WITH SERDEPROPERTIES (
  'ignore.malformed.json' = 'true',
  'case.insensitive' = 'true'
)
STORED AS INPUTFORMAT 'org.apache.hadoop.mapred.TextInputFormat'
OUTPUTFORMAT 'org.apache.hadoop.hive.ql.io.HiveIgnoreKeyTextOutputFormat'
LOCATION 's3://XXXXXXXXXXXX-genai-gateway-dev/genai-gateway_metrics_dev_firehose/'
TBLPROPERTIES ('has_encrypted_data'='false');


msck repair table genai_gateway_all_data_confidential_dev_firehose_new;
msck repair table genai_gateway_metrics_dev_firehose_new;
```
