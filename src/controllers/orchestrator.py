from src.generators.openaiogenerator import OpenAIGenerator
from src.generators.bedrockgenerator import BedrockGenerator
from src.utils.payloadschema import Payload
from src.persistence.persistence import ConcurrentPersistence
from src.utils.gatewaylogger import Glogger

openai_generator = OpenAIGenerator()
bedrock_generator = BedrockGenerator()
concurrent_persistence = ConcurrentPersistence()

class GenAIOrchestrator:
    def __init__(self):
        pass
    
    def async_streaming(self, payload: Payload):
        if payload.provider == "azure-openai":
            Glogger.log("LAYER: ORCHESTRATOR: OpenAI Streaming is WIP. Worker ID [{os.getpid()}]")
            return openai_generator.async_openai_generator(payload)
        elif payload.provider == "amazon-bedrock":
            Glogger.log("LAYER: ORCHESTRATOR: Bedrock Streaming. Worker ID [{os.getpid()}]")
            return bedrock_generator.async_bedrock_stream(payload)
            
    async def async_nonstreaming(self, payload: Payload):
        if payload.provider == "azure-openai":
            Glogger.log("LAYER: ORCHESTRATOR: OpenAI Non-Streaming is WIP. Worker ID [{os.getpid()}]")
            return await openai_generator.async_openai(payload)
        elif payload.provider == "amazon-bedrock":
            Glogger.log("LAYER: ORCHESTRATOR: Bedrock Non Streaming. Worker ID [{os.getpid()}]")
            return await bedrock_generator.async_bedrock(payload)   
            
    async def async_embedding(self, payload: Payload):
        if payload.provider == "azure-openai":
            Glogger.log("LAYER: ORCHESTRATOR: Azure OpenAI Streaming is WIP. Worker ID [{os.getpid()}]")
            return await openai_generator.async_openai_embedding(payload)
        elif payload.provider == "amazon-bedrock":
            Glogger.log("LAYER: ORCHESTRATOR: Bedrock Embedding. Worker ID [{os.getpid()}]")
            return await bedrock_generator.async_bedrock(payload)
            
    async def check_persistence_by_request(self,requestid: str):
        return await concurrent_persistence.check_persistence_by_request(requestid)                     