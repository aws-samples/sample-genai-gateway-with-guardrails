from src.generators.openaiogenerator import OpenAIGenerator
from src.generators.bedrockgenerator import BedrockGenerator
from src.generators.litellmgenerator import LiteLLMGenerator
from src.utils.payloadschema import Payload
from src.persistence.persistence import ConcurrentPersistence
from src.utils.gatewaylogger import Glogger
from src.controllers.gatewayconfig import GatewayConfig
from fastapi import HTTPException

apiformat = GatewayConfig.get("apiformat")

if apiformat=="openai":
    litellm_generator = LiteLLMGenerator()
elif apiformat=="original":
    openai_generator = OpenAIGenerator()
    bedrock_generator = BedrockGenerator()
else:
    Glogger.log(f"ERROR: LAYER: ORCHESTRATOR: API format {apiformat} is not supported")
    raise HTTPException(status_code=500, detail=f"API format {apiformat} is not supported")

concurrent_persistence = ConcurrentPersistence()

class GenAIOrchestrator:
    def __init__(self):
        pass
    
    def async_streaming(self, payload: Payload):
        if apiformat=="openai":
            return litellm_generator.async_litellm_generator(payload)
        # apiformat=="original"
        elif payload.provider == "azure-openai":
            return openai_generator.async_openai_generator(payload)
        elif payload.provider == "amazon-bedrock":
            return bedrock_generator.async_bedrock_stream(payload)
            
    async def async_nonstreaming(self, payload: Payload):
        if apiformat=="openai":
            return await litellm_generator.async_litellm(payload)
        # apiformat=="original"
        elif payload.provider == "azure-openai":
            return await openai_generator.async_openai(payload)
        elif payload.provider == "amazon-bedrock":
            return await bedrock_generator.async_bedrock(payload)   
            
    async def async_embedding(self, payload: Payload):
        if apiformat=="openai":
            return await litellm_generator.async_litellm_embedding(payload)
        # apiformat=="original"
        if payload.provider == "azure-openai":
            return await openai_generator.async_openai_embedding(payload)
        elif payload.provider == "amazon-bedrock":
            return await bedrock_generator.async_bedrock(payload)
            
    async def check_persistence_by_request(self,requestid: str):
        return await concurrent_persistence.check_persistence_by_request(requestid)                     