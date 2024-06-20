# Genai Gateway
Scalable MultiLLM Deployment Platform with Auditing, Monitoring and Analytics capabilities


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

Building docker container locally (use progress=plain to get detailed trace):
docker build --pull --rm -f "dockerfile" -t genaigateway:latest "." --progress=plain


## To start the docker container:
docker run -it -p 9000:8443 genaigateway:latest


## Testing using uvicorn process
#### set the path to allow searching in present and parent directories
export PATH=$PATH:./:../../:../
export PYTHONPATH=$PYTHONPATH:./:../../:../
#### start uvicorn server
uvicorn main:app --host 0.0.0.0 --port 8000