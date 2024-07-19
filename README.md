# GenAI Gateway
GenAI Gateway is a central, scalable and secure gateway to AWS-hosted and external LLMs with monitoring,auditing and analytics capabilities. The architecture diagram is depicted below:

![architecture](GenAIArchitectureWithAlarms.jpg)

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

GenAI Gateway provides HTTP APIs with `POST` method and `json` payload format. More details will be added soon!

## Deployment Guide

We are currently working to complete the CI/CD pipeline for seamless deployment of the GenAI Gateway to AWS using GitLab Pipeline and Terraform. In the meantime, you can deploy the solution locally on your computer via Docker or Uvicorn. 

### Serving locally with Docker
The Gateway container includes following elements:
1. The python code that is contained in src
2. dockerfile: This builds the container with required dependencies
3. docker-entrypoint.sh: This invokes the processes to start the gateway container. This script is executed inside a Docker container that hosts an NGINX web server and the GenAI Gateway Python application. 
The script generates SSL certificates for secure communication, sets up authentication (using .htpasswd file), and runs the Gateway application.
When the task exists, the Gateway application will stopped.
4. ngniz.conf: This NGINX configuration file sets up a web server that listens on port 8443 for HTTPS connections, load balances requests across two backend servers, and handles various URL paths and proxying behavior.
5. serve.py: Python script sets up an NGINX web server and two Gunicorn workers to serve ASGI applications. It handles process management, signal handling, and logging configuration for the NGINX and Gunicorn processes.

#### Step 0: Pre-requisites
- Docker CLI
- AWS IAM user with full Bedrock (OpenAI API access is not currently permitted in Amazon environment) and Secrets Manager permissions (to generate access tokens for the gateway, and validating API requests)
- set the path to allow searching in present and parent directories
```export PYTHONPATH=$PYTHONPATH:./:../../:../```

#### Step 1: Export `AWS_ACCESS_KEY_ID` and `AWS_SECRET_ACCESS_KEY` as environment variables
- ```export AWS_ACCESS_KEY_ID="<value for your IAM user>"```
- ```export AWS_SECRET_ACCESS_KEY="<value for your IAM user>"```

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