import json
import logging
import os
import aioboto3
import botocore
from fastapi.exceptions import HTTPException
from src.controllers.gatewayconfig import GatewayConfig

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', handlers=[logging.StreamHandler()])


class BedrockClient:
    def __init__(self):
        pass

    
    async def invoke_bedrock_stream(self, request_body, request_id, transaction_id):
        session = aioboto3.Session()
        async with session.client(service_name="bedrock-runtime", region_name=GatewayConfig.get("deployment_region"), 
                                  aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"), 
                                  aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"), 
                                  aws_session_token="AWS_SESSION_TOKEN") as bedrock_client:
            try:
                modelId = request_body.get("model")
                body = json.dumps(request_body.get("body"))
                logging.info(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                print(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}") 
                response = await bedrock_client.invoke_model_with_response_stream(
                    modelId=modelId,
                    body=body,
                    accept=request_body.get("accept"),
                    contentType=request_body.get("contenttype")
                )
                logging.info(f"LAYER:CLIENTS: Finished invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                print(f"LAYER:CLIENTS: Finished invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}, response is {response}")

                stream = response["body"]
                async for event in stream:
                    if 'chunk' in event:
                        yield event['chunk']['bytes']
            except (
                bedrock_client.exceptions.BadRequestException,
                bedrock_client.exceptions.ModelErrorException,
                bedrock_client.exceptions.ModelNotReadyException,
                bedrock_client.exceptions.ResourceNotFound,
                bedrock_client.exceptions.ValidationException
                ) as e:
                error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                logging.error(f"LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                raise HTTPException(status_code=400, detail=str(e))
            except (botocore.exceptions.ClientError,
                Exception) as e:
                error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                logging.error(f"LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                raise HTTPException(status_code=500, detail=str(e))
            
        async def invoke_bedrock(self, request_body, request_id, transaction_id):
            session = aioboto3.Session()
            async with session.client(service_name="bedrock-runtime",
                                  region_name=GatewayConfig.get("deployment_region"), 
                                  aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"), 
                                  aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"), 
                                  aws_session_token="AWS_SESSION_TOKEN") as bedrock_client: 
                try:
                    modelId = request_body.get("model")
                    body = json.dumps(request_body.get("body"))
                    logging.info(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                    response = await bedrock_client.invoke_model(
                        modelId=modelId,
                        body=body,
                        accept=request_body.get("accept"),
                        contentType=request_body.get("contenttype")
                    )
                    logging.info(f"Finished invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                    output = json.loads(await response["body"].read())
                    response_headers = response['ResponseMetadata']['HTTPHeaders']
                    logging.info(f"LAYER:CLIENTS: Finished processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
                except (
                    bedrock_client.exceptions.BadRequestException,
                    bedrock_client.exceptions.ModelErrorException,
                    bedrock_client.exceptions.ModelNotReadyException,
                    bedrock_client.exceptions.ResourceNotFound,
                    bedrock_client.exceptions.ValidationException
                    ) as e:
                    error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                    logging.error(f"LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                    raise HTTPException(status_code=400, detail=str(e))
                except (botocore.exceptions.ClientError,
                    Exception) as e:
                    error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                    logging.error(f"LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                    raise HTTPException(status_code=500, detail=str(e))