import json
import os
import httpx
import openai
from fastapi import HTTPException
from openai import AsyncAzureOpenAI
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger

creds = json.loads(GatewayConfig.get("OpenAICreds").get("secret"))
azure_tier = GatewayConfig.get("OpenAICreds").get("tier")
azure_region = GatewayConfig.get("OpenAICreds").get("region")
apiversion = GatewayConfig.get("OpenAICreds").get("apiversion")
max_retries = GatewayConfig.get("OpenAICreds").get("client").get("max_retries")
verify = os.environ.get('SSL_CERT_FILE')
http_client = httpx.AsyncClient(verify=verify)

class OpenAIClient:
    def __init__(self):
        self.client = AsyncAzureOpenAI(
            azure_endpoint=creds.get("ApiBase"),
            api_key=creds.get("ApiKey"),
            api_version=apiversion,
            http_client=http_client,
            max_retries=max_retries)
        
    
    async def invoke_openai(self, request_body, request_id, transaction_id):
        
        base_model = request_body.get("model")
        full_model = f"{base_model}-{azure_tier}-{azure_region}"

        request_body["model"] = full_model
        
        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking OpenAI model: {full_model} for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            output = await self.client.chat.completions.create(**request_body)
            Glogger.log(f"LAYER: CLIENTS: OpenAI model: {full_model} invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            return output
        except (openai.APIConnectionError,
                openai.APIError,
                openai.APIResponseValidationError,
                openai.APIStatusError,
                openai.APITimeoutError,
                openai.AuthenticationError,
                openai.BadRequestError,
                openai.ConflictError,
                openai.InternalServerError,
                openai.NotFoundError,
                openai.RateLimitError,
                #openai.DeploymentNotFoundError, trying to capture this as we have noticed this in real systems. However this 
                openai.APIError) as e:
            error_type = e.__class__.__name__
            Glogger.log(f"ERROR: LAYER: CLIENTS: OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=f"error_type = {error_type} with cause {str(e)}")
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            await http_client.aclose()
        
        
            
    async def invoke_openai_embedding(self, request_body, request_id, transaction_id):   
        Glogger.log(f"LAYER: CLIENTS: Invoking OpenAI embeddings model for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        base_model = request_body.get("model") 
        full_model = f"{base_model}-{azure_tier}-{azure_region}"
        request_body["model"] = full_model

        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking OpenAI embeddings model for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            output = await self.client.embeddings.create(**request_body)    
            Glogger.log(f"LAYER: CLIENTS: OpenAI embeddings model invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            return output
        except (openai.APIConnectionError,
            openai.APIError,
            openai.APIResponseValidationError,
            openai.APIStatusError,
            openai.APITimeoutError,
            openai.AuthenticationError,
            openai.BadRequestError,
            openai.ConflictError,
            openai.InternalServerError,
            openai.NotFoundError,
            openai.RateLimitError,
            #openai.DeploymentNotFoundError, trying to capture this as we have noticed this in real systems. However this 
            openai.APIError) as e:
            error_type = e.__class__.__name__
            Glogger.log(f"ERROR: LAYER: CLIENTS: OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=f"error_type = {error_type} with cause {str(e)}")
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            await http_client.aclose()
        