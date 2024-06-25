# Genai Gateway
Scalable MultiLLM Deployment Platform with Auditing, Monitoring and Analytics capabilities
GenAI Gateway uses: 
- NGinx to receive incoming user requests
- Gunicorn is a Python WSGI (Web Server Gateway Interface) HTTP server that is commonly used to serve Python web applications in production environments. It is a high-performance server that can handle multiple worker processes and concurrent requests efficiently. Gunicorn supports synchronous communications only, but has robust process management functionality.
- Uvicorn to provide lightweight and asynchronous request handling. Although Gunicorn is a synchronous, is supports using Async worker types like Uvicorn with which Async communication can be established. This is needed for applications with longer wait times. In case of fetching responses from LLMs we should anticipate higher wait times.
- FASTAPI to serve the actual requests at the application layer


## Setting up the Gateway Container
The Gateway container includes following elements:
1. The python code that is contained in src
2. dockerfile: This builds the container with required dependencies
3. docker-entrypoint.sh: This invokes the processes to start the gateway container. This script is executed inside a Docker container that hosts an NGINX web server and the GenAI Gateway Python application. 
The script generates SSL certificates for secure communication, sets up authentication (using .htpasswd file), and runs the Gateway application.
When the task exists, the Gateway application will stopped.
4. ngniz.conf: This NGINX configuration file sets up a web server that listens on port 8443 for HTTPS connections, load balances requests across two backend servers, and handles various URL paths and proxying behavior.
5. serve.py: Python script sets up an NGINX web server and two Gunicorn workers to serve ASGI applications. It handles process management, signal handling, and logging configuration for the NGINX and Gunicorn processes.

## To build the container:

Building docker container locally (use progress=plain to get detailed trace and consider dropping "--no-cache" option for faster docker builds if there is no change to docker files):

```docker build --no-cache --pull --rm -f "dockerfile" -t genaigateway:latest "." --progress=plain```


## To start the docker container:
```docker run -it -p 9000:8443 genaigateway:latest```

#### Troubleshooting tip:
If you end up with too many images and run into no space left on device, run below commands to clean up dangling images:

```docker image prune -a```

and for aggressive cleanup, use:

```docker system prune -a```

## For quick Application Testing, one can bypass NGInx, Docker and Gunicorn process and directly start the Gateway using Uvicorn server process:
To start uvicorn server with ssl enabled, we need to generate self-signed SSL certificate. To do so, follow the below steps:

* ```mkdir ssl; cd ssl```
##### Below command generates a 2048-bit RSA private key and saves it to the private.key in file in the current directory.
* ```openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes -subj "/C=US/ST=California/L=San Francisco/O=Example Company/OU=IT Department/CN=localhost"```

##### The above command will generate a cert.pem and a key.pem in ssl folder created earlier. This is needed only once when the project is setup.


#### set the path to allow searching in present and parent directories. These steps are to be followed for every test cycle using uvicorn method

```export PYTHONPATH=$PYTHONPATH:./:../../:../```


######## export AWS CREDENTIALS in terminal (or ensure these environment variables are available and valid using profile)
######## NOTE: This process will need to adapt once deployment to ECS and automation is in place.
```
export AWS_ACCESS_KEY_ID=

export AWS_SECRET_ACCESS_KEY=

export AWS_SESSION_TOKEN=
```

#### start uvicorn server from the directory containing main.py (genai-gateway/src/controller)

```uvicorn main:app --host 0.0.0.0 --port 8000  --ssl-certfile=../../ssl/cert.pem --ssl-keyfile=../../ssl/key.pem  --log-level=debug```

######
To start uvicorn in debug mode, add reload and reload-dir options as below

```uvicorn main:app --host 0.0.0.0 --port 8000  --ssl-certfile=../../ssl/cert.pem --ssl-keyfile=../../ssl/key.pem  --reload --reload-dir=../../src```

#### Testing through client process
To test the client, ensure you retrieve appropriate appid: apitoken combination from secrets manager. The tokens here are generated with helper_scripts/generate_access_token.py. Note: everytime the script runs, with adequate permissions, it will reset the tokens in the secrets manager for AUTHORIZATION_MAP (refer config/gateway.yaml). Use the token generation script with caution. It is recommended to have a single point of contact to execute this script for a setup and receive the token to use with the test clients
```
cd test;
export GATEWAY_TOKEN=<token mapped to the appid in secrets manager>
python gateway_bedrock_tests.py
```

## POTENTIAL NEXT STEPS
* Include Open AI access keys
* Add an API route for automated token generation
* Provide cost computations in addition to the token count persistence