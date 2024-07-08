import json
import os
import aioboto3
import botocore
from fastapi.exceptions import HTTPException
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger
from src.utils.getguardrails import get_guardrailid, check_model_guardrail_compatibility

GUARDRAIL_ID = get_guardrailid(secret_id="gateway-guardrailid")
class BedrockClient:
    def __init__(self):
        pass

    
    async def invoke_bedrock_stream(self, request_body, request_id, transaction_id):
        session = aioboto3.Session()
        async with session.client(service_name="bedrock-runtime", region_name=GatewayConfig.get("deployment_region")) as bedrock_client:
            try:
                modelId = request_body.get("model")
                body = json.dumps(request_body.get("body"))
                Glogger.log(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]") 
                model_guardrail_compatibility = check_model_guardrail_compatibility(modelId)
                if not model_guardrail_compatibility:
                    Glogger.log(f"LAYER:CLIENTS: Model {modelId} is not compatible with amazon bedrock guardrail. Worker ID [{os.getpid()}]")
                print(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}")
                
                response = await bedrock_client.invoke_model_with_response_stream(
                    modelId=modelId,
                    body=body,
                    accept=request_body.get("accept"),
                    contentType=request_body.get("contentType"),
                    guardrailIdentifier=GUARDRAIL_ID,
                    guardrailVersion='DRAFT'
                ) if model_guardrail_compatibility else await bedrock_client.invoke_model_with_response_stream(
                    modelId=modelId,
                    body=body,
                    accept=request_body.get("accept"),
                    contentType=request_body.get("contentType")
                )
                Glogger.log(f"LAYER:CLIENTS: Finished invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                if response.get("body", None) is None:
                    return
                stream = response["body"]
                async for event in stream:
                    if 'chunk' in event:
                        yield event['chunk']['bytes']
            except (
                bedrock_client.exceptions.ModelErrorException,
                bedrock_client.exceptions.ModelStreamErrorException,
                bedrock_client.exceptions.ResourceNotFoundException,
                bedrock_client.exceptions.ValidationException,
                bedrock_client.exceptions.ModelTimeoutException,
                bedrock_client.exceptions.ServiceQuotaExceededException,
                bedrock_client.exceptions.ThrottlingException,
                botocore.exceptions.ParamValidationError,
                botocore.exceptions.ClientError,
                ) as e:
                error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                Glogger.log(f"ERROR: LAYER:CLIENTS: Exception {error_type}, details={e} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                raise HTTPException(status_code=400, detail=str(e))
            except (bedrock_client.exceptions.AccessDeniedException,
                    bedrock_client.exceptions.InternalServerException,
                    bedrock_client.exceptions.ModelNotReadyException,
                    Exception) as e:
                error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                Glogger.log(f"ERROR: LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                raise HTTPException(status_code=500, detail=str(e))
            
    async def invoke_bedrock(self, request_body, request_id, transaction_id):
            session = aioboto3.Session()
            async with session.client(service_name="bedrock-runtime",
                                  region_name=GatewayConfig.get("deployment_region")) as bedrock_client: 
                try:
                    modelId = request_body.get("model")
                    body = json.dumps(request_body.get("body"))
                    Glogger.log(f"LAYER:CLIENTS: Invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                    model_guardrail_compatibility = check_model_guardrail_compatibility(modelId)
                    if not model_guardrail_compatibility:
                        Glogger.log(f"LAYER:CLIENTS: Model {modelId} is not compatible with amazon bedrock guardrail. Worker ID [{os.getpid()}]")
                    response = await bedrock_client.invoke_model(
                        modelId=modelId,
                        body=body,
                        accept=request_body.get("accept"),
                        contentType=request_body.get("contentType"),
                        guardrailIdentifier=GUARDRAIL_ID,
                        guardrailVersion='DRAFT'
                    ) if model_guardrail_compatibility else await bedrock_client.invoke_model(
                        modelId=modelId,
                        body=body,
                        accept=request_body.get("accept"),
                        contentType=request_body.get("contentType")
                    )
                    Glogger.log(f"Finished invoking bedrock model {modelId} for requestid: {request_id} and transactionid: {transaction_id}. Worker ID [{os.getpid()}]")
                    output = json.loads(await response["body"].read())
                    response_headers = response['ResponseMetadata']['HTTPHeaders']
                    Glogger.log(f"LAYER:CLIENTS: Finished processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
                    return response_headers, output
                except (
                    bedrock_client.exceptions.ModelErrorException,
                    bedrock_client.exceptions.ModelStreamErrorException,
                    bedrock_client.exceptions.ResourceNotFoundException,
                    bedrock_client.exceptions.ValidationException,
                    bedrock_client.exceptions.ModelTimeoutException,
                    bedrock_client.exceptions.ServiceQuotaExceededException,
                    bedrock_client.exceptions.ThrottlingException,
                    botocore.exceptions.ParamValidationError,
                    botocore.exceptions.ClientError,
                    ) as e:
                    error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                    Glogger.log(f"ERROR: LAYER:CLIENTS: Exception {error_type}, details={e} occurred while invoking {request_body.get('model')} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                    raise HTTPException(status_code=400, detail=str(e))
                except (bedrock_client.exceptions.AccessDeniedException,
                        bedrock_client.exceptions.InternalServerException,
                        bedrock_client.exceptions.ModelNotReadyException,
                        Exception) as e:
                    error_type = f"{e.__class__.__module__}.{e.__class__.__name__}"
                    Glogger.log(f"ERROR: LAYER:CLIENTS: Exception {error_type} occurred while invoking {request_body} for requestid:{request_id} and transactionid:{transaction_id}. Worker ID [{os.getpid()}]")
                    raise HTTPException(status_code=500, detail=str(e))