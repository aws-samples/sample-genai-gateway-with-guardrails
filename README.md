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

### Deploying via GitLab Pipeline

#### Assumptions:

1. GitLab environment value is equal to the GitLab branch name (this can be changed based on customer preferences, but we will use this approach in our deployment instructions). For example, for deploying to the <b>dev</b> environment, GitLab <b>dev</b> branch is used.
2. Deployment instructions in the readme includes steps for <b>dev</b> environment. Similar setps can be used for higher environments.

#### Step 1: Generate self signed certificate for ALB HTTPS listener
Generate self signed certificate for ALB HTTPS listener by executing the following 2 commands:
- ```openssl genrsa 2048 > gateway-private-key.pem```
- ```openssl req -new -x509 -nodes -sha256 -days 365 -key gateway-private-key.pem -outform PEM -out gateway-certificate.pem```

When prompted, ensure you provide the necessary details:
- Country Name (2 letter code): US
- State or Province Name (full name): E.g., California
- Locality Name (e.g., city): Los Angeles
- Organization Name (e.g., company): e.g., Internet Widgits Pty Ltd
- Organizational Unit Name (e.g., section): Human Resources
- Common Name (e.g., server FQDN or YOUR name): *.amazonaws.com
- Email Address: alias@amazon.com

#### Step 2: Import SSL certificate into AWS Certificate Manager
Once created, the certificate and private key should be imported into AWS Certificate Manager by running. Note: Change the region in the below command as per your env:
- ```aws acm import-certificate --certificate fileb://gateway-certificate.pem --private-key fileb://gateway-private-key.pem --region "us-east-1"```

Next, insert the generated certificate ID in the "acm_certificates" variable in `terraform/variables.tf` file. 

#### Step 3: Create IAM role for GitLab Pipeline authentication
###### NOTE: For troubleshooting, if you intend to run terraform apply from your local setup, you can skip step 3 and 4
This step is only suitable for AWS employees deploying to their Isengard accounts. In customer engagements, this step needs to be replaced with customer's process for GitLab Pipeline authentication in order to use customer's GitLab runner. For each AWS account where you want to deploy the GenAI Gateway, create an IAM Role with the following Trust Relationships:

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
                   'aws:PrincipalTag/GitLab:Group': <your-gitlab-group-name>
                   'aws:PrincipalTag/GitLab:Project': <your-gitlab-project-name> 
                }
            }
        }
    ]
}
```

Change <your-gitlab-group-name> to the name of your GitLab Group and <your-gitlab-project-name> to the name of your GitLab project. For example, if your GitLab project URL is https://gitlab.aws.dev/genai-artifacts/genai-gateway, then your IAM role condition should be:

```
"Condition": {
                "StringEquals": {
                    "aws:PrincipalTag/GitLab:Group": "genai-artifacts",
                    "aws:PrincipalTag/GitLab:Project": "genai-gateway"
                }
            }
```

Make sure you specify both aws:PrincipalTag/GitLab:Group and aws:PrincipalTag/GitLab:Project conditions. If you only specify project name, other projects with the same name in other GitLab groups will be able to assume your role.

AWS Credential Vendor uses this token to query the GitLab job that is running, the user who triggered it, and their permissions level to the project. Using this metadata, AWS Credential Vendor will then perform two sts:AssumeRole calls: One into the account 979517299116 (wwps-proserve-tsd-tooling+gitlab_runner_iam), an another using the 979517299116 account's credentials into the IAM Role you provide.

There is no permissions assigned to the IAM role.

#### Step 4: Create IAM role for Terraform deployment

For each AWS account where you want to deploy the GenAI Gateway, create an IAM Role with the following Trust Relationships:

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

Replace ROLE_ARN with the GitLab Pipeline authentication role ARN you created in the previous step. Assign minimum required permissions to the deployment role, required only for AWS resource deployment.

#### Step 5: Create Amazon S3 bucket for Terraform state file

For each AWS account where you want to deploy the GenAI Gateway, complete the following steps:

1. Sign in to the AWS Management Console and open the Amazon S3 console at https://console.aws.amazon.com/s3/.
2. In the navigation bar on the top of the page, choose the name of the currently displayed AWS Region. Next, choose the Region in which you want to create a bucket.
3. In the left navigation pane, choose Buckets.
4. Choose Create bucket.
5. The Create bucket page opens.
6. Under General configuration, view the AWS Region where your bucket will be created.
7. Under Bucket type, choose General purpose.
8. For Bucket name, enter a name for your bucket.

#### Step 6: Create secret for OpenAI API Key and API Base 
Create a secret in your AWS account(s) Secrets Manager called `openai_secret` and initialize it with `ApiKey` and `ApiBase` actual or dummy values. 

#### Step 7: Update GenAI Gateway configuration
Update ./config/gateway.conf with your parameters. 

#### Step 8: Create/update backend Terraform configuration
Update ./conf/dev.conf with the newly created S3 bucket.

For example, bucket="851725374757-terraform-state"
NOTE: If you end up changing accounts used and hit "ACCESS DENIED" errors for terraform init, the cause could be ".terraform" state may hold some information. Delete the .terraform file  (rm -rf .terraform) and rerun

Update ./vars/dev.conf with the newly created S3 bucket.

#### Step 10: Create GitLab environment

1. Go to Operate > Environments in your project.
2. Select "New environment."
3. Name it and hit Save

![environment](diagrams/gitlab_environment.png)

#### Step 11: Create GitLab variable

1. Go to Settings > CI/CD > Variables in your GitLab project.

2. Create the following variables for each GitLab environment:


| Field    | Environments                     | Protected | Expanded | Description                                     |
|----------|---------------------------|-----------|-----------|-------------------------------------------------|
| AWS_ACCOUNT_ID      | dev          | No        | Yes       | IAM role arn for GitLab pipeline authentication |
| AWS_CREDS_TARGET_ROLE | dev          | Yes       | Yes       | GitLab pipeline authentication role ARN         |
| AWS_DEFAULT_REGION | dev          | No        | Yes       | AWS default region                              |
| AWS_PIPELINE_DEPLOY_ROLE | dev          | Yes       | Yes       | IAM role arn for Terraform deployment           |

#### Step 12: Run GitLab pipeline

##### Manual execution

1. Go to Build > Pipelines.
2. Specify branch name and hit Run Pipline

##### Automatic execution

After each GitLab commit or merge into the target branch (e.g., dev), GitLab pipline for the corresponding environment (e.g., dev) will be triggered automatically.

The GitLab pipeline flow can be seen in the following image with stage descriptions in the subsequent table:

![flow](diagrams/gitlab_pipeline_flow.png)

| Stage name               | Description                              |
|--------------------------|------------------------------------------|
| tf-plan           | Run Terraform Plan                  |
| tf-apply-ecr    | Create Amazon ECR repository             |
| docker-build      | Build Docker Image  |
| docker-push      | Push Docker Image to Amazon ECR repository |
| tf-apply | Run Terraform Apply to provision resources                |

GitLab pipeline stages are sequential.

After the pipleine has successfully run, go to EC2/Load Balancing console and copy the DNS name of the `genai-gateway-<env>-alb`load balancer. This is the URL that consumers can use to make HTTPS calls to the GenAI Gateway. 


#### Step 13: Auth Token Generation for Consumers
Access to GenAI Gateway is managed through API tokens that are stored in AWS Secrets Manager. As the admin, you can run `helper_scripts/generete_access_token.py` in your terminal to create/update the secret in AWS Secrets Manager and populate it with API tokens for each consuming application/user (e.g., for demo consumers: admin, user1, user2, user3). You will need to complete this step only once. Later when consumers want to call the GenAI Gateway, they need to provide the token in their HTTPS request header. Please see `test/gateway_bedrock_tests.py` or `test/gateway_openai_tests.py` for examples. 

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
Access to GenAI Gateway is managed through API tokens that are stored in AWS Secrets Manager. You can run `helper_scripts/generete_access_token.py` in your terminal. This will create a secret in AWS secrets Manager in your AWS account and populate it with API tokens (e.g., for demo consumers: admin, user1, user2, user3). You will need to complete this step only once. Later when you want to consume the deployed GenAI Gateway, you need to provide the token in your HTTPS request. Therefore, export one of the secret values as an environment variable:

```export GATEWAY_TOKEN="<token mapped to the appid in secrets manager>"```

#### Step 3a: Option - Using Docker image

Next steps is building docker container locally (use progress=plain to get detailed trace and consider dropping "--no-cache" option for faster docker builds if there is no change to docker files):
```docker build --no-cache --pull --rm -f "Dockerfile" -t genaigateway:latest "." --progress=plain```

#### Step 4a: Start the Docker container
```docker run -it -p 9000:8443 genaigateway:latest```

#### Step 5a: Call the gateway
You can run the `test/gateway_bedrock_tests.py` script which makes HTTPS call to your local GenAI Gateway at
`f"https://0.0.0.0:9000/{route}"` where `route` can be `streamprocess`, `process`, and `embed` for streaming, non-streaming and embedding requests respectively. 

#### Troubleshooting tip
If you end up with too many images and run into no space left on device, run below commands to clean up dangling images:

```docker image prune -a```

and for aggressive cleanup, use:

```docker system prune -a```

### Step 3b: - Option - Serving locally with Uvicorn
For quick application testing, one can bypass NGInx, Docker and Gunicorn; and directly start the Gateway using Uvicorn server process. You need to complete steps 0, 1 and 2 from above, and run `pip install -r requirements.txt` in your terminal before proceeding to next steps. 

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
Below are some examples of queries that are possible with the data persisted in S3 through Kinesis Firehose:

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

## NEXT STEPS
* Add API route for automated access token generation
* Add rate limiting functionality 
* Enabling Amazon CloudWatch error logging on Firehose
* Setup Event based crawling on incoming data for Glue crawlers to avoid recrawling all the data everytime the crawler runs
* Set up KMS encryptions on Firehose S3 sinks with restrictive access to confidential data
* Currently terraform/crawlers.tf has a bracket permission for glue_role_policy. This needs to be narrowed.
* Use firehose file output formats to be parquet which supports schema evolution natively
