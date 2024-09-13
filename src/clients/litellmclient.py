import json
import os
import boto3
from fastapi import HTTPException
import litellm
from litellm import acompletion, aembedding
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger

creds = GatewayConfig.get("OpenAICreds").get("secret")
azure_endpoint=creds.get("ApiBase")
api_key=creds.get("ApiKey")
azure_tier = GatewayConfig.get("OpenAICreds").get("tier")
azure_region = GatewayConfig.get("OpenAICreds").get("region")
apiversion = GatewayConfig.get("OpenAICreds").get("apiversion")

os.environ['LITELLM_LOG'] = 'DEBUG'

aws_region = GatewayConfig.get("deployment_region")

class LiteLLMClient:
    def __init__(self):
        pass

    @staticmethod
    def get_aws_creds():
        session = boto3.Session()

        credentials = session.get_credentials()

        access_key_id = credentials.access_key
        secret_access_key = credentials.secret_key
        session_token = credentials.token

        return access_key_id, secret_access_key, session_token

        
    async def invoke_llm(self, provider, request_body, request_id, transaction_id):
        
        base_model = request_body.get("model")
        if provider=="azure-openai":
            full_model = f"azure/{base_model}-{azure_tier}-{azure_region}"
            request_body["api_base"] = azure_endpoint
            request_body["api_version"] = apiversion
            request_body["api_key"] = api_key
        elif provider=="amazon-bedrock":
            full_model = f"bedrock/{base_model}"
            aws_access_key_id, aws_secret_access_key, aws_session_token = self.get_aws_creds()
            print("AWS creds: ", (aws_access_key_id, aws_secret_access_key, aws_session_token))
            request_body["aws_access_key_id"] = aws_access_key_id
            request_body["aws_secret_access_key"] = aws_secret_access_key
            request_body["aws_session_token"] = aws_session_token

        request_body["model"] = full_model
        # request_body["complete_response"]=True
        if request_body["stream"]:
            request_body["stream_options"]={"include_usage": True}
        
        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking LLM: {full_model} via LiteLLM for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            output = await acompletion(**request_body)
            Glogger.log(f"LAYER: CLIENTS: LiteLLM model: {full_model} invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            return output
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: LiteLLM model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        
        
            
    async def invoke_embedding(self, provider, request_body, request_id, transaction_id):   
        Glogger.log(f"LAYER: CLIENTS: Invoking embeddings model via LiteLLM for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        base_model = request_body.get("model") 
        if provider=="azure-openai":
            full_model = f"azure/{base_model}-{azure_tier}-{azure_region}"
            request_body["api_base"] = azure_endpoint
            request_body["api_version"] = apiversion
            request_body["api_key"] = api_key
        elif provider=="amazon-bedrock":
            full_model = f"bedrock/{base_model}"
            aws_access_key_id, aws_secret_access_key, aws_session_token = self.get_aws_creds()
            request_body["aws_access_key_id"] = aws_access_key_id
            request_body["aws_secret_access_key"] = aws_secret_access_key
            request_body["aws_session_token"] = aws_session_token
        
        request_body["model"] = full_model

        try:
            output = await aembedding(**request_body)    
            Glogger.log(f"LAYER: CLIENTS: LiteLLM embeddings model invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            return output
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: LiteLLM embeddings model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        