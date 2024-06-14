#from src.generators.azureoaigenerator import AzureOAIGenerator
from generators.bedrockgenerator import BedrockGenerator
from utils.payloadschema import Payload
from persistence import ConcurrentPersistence
import logging

#azure_oai_generator = AzureOAIGenerator()
bedrock_generator = BedrockGenerator()


class GenAIOrchestrator:
    def __init__(self):
        pass
    
    def async_streaming(self, payload: Payload):
        if payload.provider == "openai-streaming":
            logging.info("OpenAI Streaming is WIP")
            #openai_generator.async_streaming(payload)
        elif payload.provider == "bedrock":
            bedrock_generator.async_streaming(payload)
            
    async def async_nonstreaming(self, payload: Payload):
        if payload.provider == "openai":
            logging.info("OpenAI Non-Streaming is WIP")
        elif payload.provider == "bedrock":
            bedrock_generator.async_nonstreaming(payload)   
            
    async def async_embedding(self, payload: Payload):
        if payload.provider == "azure-openai":
            logging.info("Azure OpenAI Streaming is WIP")
        elif payload.provider == "bedrock":
            bedrock_generator.async_bedrock(payload)
            
    async def check_persistence_by_request(self,requestid: str):
        return #await concurrent_persistence.check_persistence_by_request(requestid)                     