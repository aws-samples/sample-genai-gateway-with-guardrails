from src.generators.openaiogenerator import OpenAIGenerator
from src.generators.bedrockgenerator import BedrockGenerator
from src.utils.payloadschema import Payload
from src.persistence.persistence import ConcurrentPersistence
import logging

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s: %(message)s', handlers=[logging.StreamHandler()])

openai_generator = OpenAIGenerator()
bedrock_generator = BedrockGenerator()
concurrent_persistence = ConcurrentPersistence()

class GenAIOrchestrator:
    def __init__(self):
        pass
    
    def async_streaming(self, payload: Payload):
        if payload.provider == "openai-streaming":
            logging.info("OpenAI Streaming is WIP")
            return openai_generator.async_openai_generator(payload)
        elif payload.provider == "bedrock":
            print("Bedrock Streaming")
            return bedrock_generator.async_bedrock_stream(payload)
            
    async def async_nonstreaming(self, payload: Payload):
        if payload.provider == "openai":
            logging.info("OpenAI Non-Streaming is WIP")
            return await openai_generator.async_openai(payload)
        elif payload.provider == "bedrock":
            return await bedrock_generator.async_bedrock(payload)   
            
    async def async_embedding(self, payload: Payload):
        if payload.provider == "azure-openai":
            logging.info("Azure OpenAI Streaming is WIP")
            return await openai_generator.async_openai_embedding(payload)
        elif payload.provider == "bedrock":
            return await bedrock_generator.async_bedrock(payload)
            
    async def check_persistence_by_request(self,requestid: str):
        return await concurrent_persistence.check_persistence_by_request(requestid)                     