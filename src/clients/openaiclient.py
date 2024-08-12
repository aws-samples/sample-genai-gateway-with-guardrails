import json
import os
import httpx
import openai
from fastapi import HTTPException
from openai import AsyncAzureOpenAI
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger

creds = GatewayConfig.get("OpenAICreds").get("secret")
openai_tier = GatewayConfig.get("OpenAICreds").get("tier")
openai_region = GatewayConfig.get("OpenAICreds").get("region")
max_retries = GatewayConfig.get("OpenAICreds").get("client").get("max_retries")
verify = os.environ.get('SSL_CERT_FILE')
http_client = httpx.AsyncClient(verify=verify)

class OpenAIClient:
    def __init__(self):
        self.client = AsyncAzureOpenAI(
            azure_endpoint=creds.get("ApiBase"),
            api_key=creds.get("ApiKey"),
            api_version=creds.get("ApiVersion"),
            http_client=http_client,
            max_retries=max_retries)
        
    
    async def invoke_openai(self, request_body, request_id, transaction_id):
        messages = request_body.get("messages")
        temperature = request_body.get("temperature", None)
        stream = request_body.get("stream", False)
        n = request_body.get("n", 1)
        seed = request_body.get("seed", None)
        max_tokens = request_body.get("max_tokens", None)
        functions = request_body.get("functions", None)
        
        base_model = request_body.get("model")
        full_model = f"{base_model}-{openai_tier}-{openai_region}"
        
        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking OpenAI model: {full_model} for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            if functions:
                function_call = request_body.get("function_call",'auto')
                output = await self.client.chat.completions.create(
                    model=full_model,
                    messages=messages,
                    temperature=temperature,
                    stream=stream,
                    n=n,
                    seed=seed,
                    max_tokens=max_tokens,
                    functions=functions,
                    function_call=function_call
                )
            else:
                output = await self.client.chat.completions.create(
                    model=full_model,
                    messages=messages,
                    temperature=temperature,
                    stream=stream,
                    n=n,
                    seed=seed,
                    max_tokens=max_tokens
                )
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
        input_texts = request_body.get("input")
        base_model = request_body.get("model") 
        full_model = f"{base_model}-{openai_tier}-{openai_region}"
        user = request_body.get("user")
        encoding_format = request_body.get("encoding_format", "float")
        dimensions = request_body.get("dimensions", 1536)    
            
            #prepare the base arguments for embeddings.create call
        embed_args = {
            'model': full_model,
            'input': input_texts,
            'user': user    
        }
        if user is not None:
            embed_args['user'] = user
        if dimensions is not None:
            embed_args['dimensions'] = dimensions
        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking OpenAI embeddings model for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            output = await self.client.embeddings.create(
                **embed_args
            )    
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
        