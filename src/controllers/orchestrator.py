#from src.generators.azureoaigenerator import AzureOAIGenerator
from src.generators.bedrockgenerator import BedrockGenerator
from src.utils.payloadschema import Payload
from src.utils.persistence import ConcurrentPersistence
import logging

#azure_oai_generator = AzureOAIGenerator()
bedrock_generator = BedrockGenerator()


class GenAIOrchestrator:
    def __init__(self):
        pass
    
    def async_streaming(self, payload: Payload):
        if payload.provider == "azure-openai":
            logging.info("Azure OpenAI Streaming is WIP")
            #azure_oai_generator.async_streaming(payload)
        elif payload.provider == "bedrock":
            bedrock_generator.async_streaming(payload)
            
    async def async_nonstreaming(self, payload: Payload):
        if payload.provider == "azure-openai":
            logging.info("Azure OpenAI Streaming is WIP")
        elif payload.provider == "bedrock":
            bedrock_generator.async_nonstreaming(payload)   
            
    async def async_embedding(self, payload: Payload):
        if payload.provider == "azure-openai":
            logging.info("Azure OpenAI Streaming is WIP")
        elif payload.provider == "bedrock":
            bedrock_generator.async_embedding(payload)
            
    async def check_persistence_by_request(self,requestid: str):
        return await concurrent_persistence.check_persistence_by_request(requestid)                     