import json
import os
import datetime
import random
import httpx
import openai
from fastapi import HTTPException
from openai import AsyncAzureOpenAI
from openai.types.chat import ChatCompletionMessage
from openai.types.chat.chat_completion import ChatCompletion, Choice
from openai.types.chat.chat_completion_chunk import ChatCompletionChunk, ChoiceDelta
from openai.types.chat.chat_completion_chunk import Choice as StreamChoice
from openai.types.embedding import Embedding
from openai.types.create_embedding_response import CreateEmbeddingResponse, Usage
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger

creds = json.loads(GatewayConfig.get("OpenAICreds").get("secret"))
azure_tier = GatewayConfig.get("OpenAICreds").get("tier")
azure_region = GatewayConfig.get("OpenAICreds").get("region")
apiversion = GatewayConfig.get("OpenAICreds").get("apiversion")
max_retries = GatewayConfig.get("OpenAICreds").get("client").get("max_retries")
verify = os.environ.get('SSL_CERT_FILE')
http_client = httpx.AsyncClient(verify=verify)

class MockOpenAIClient:
    def __init__(self):
        self.client = AsyncAzureOpenAI(
            azure_endpoint=creds.get("ApiBase"),
            api_key=creds.get("ApiKey"),
            api_version=apiversion,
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
        full_model = f"{base_model}-{azure_tier}-{azure_region}"
        
        try:
            Glogger.log(f"LAYER: CLIENTS: Invoking MOCK OpenAI model: {full_model} for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            if functions:
                function_call = request_body.get("function_call",'auto')
                if stream:
                    output = self.mock_openai_call_stream(model_id=base_model, 
                                                         apicontext="chatcompletions", function_call=True)
                else:
                    output = await self.mock_openai_call(model_id=base_model, 
                                                         apicontext="chatcompletions", function_call=True)
            else:
                if stream:
                    output = self.mock_openai_call_stream(model_id=base_model, 
                                                         apicontext="chatcompletions", function_call=False)
                else:
                    output = await self.mock_openai_call(model_id=base_model, 
                                                         apicontext="chatcompletions", function_call=False)
        
            Glogger.log(f"LAYER: CLIENTS: MOCK OpenAI model: {full_model} invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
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
            Glogger.log(f"ERROR: LAYER: CLIENTS: MOCK OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=f"error_type = {error_type} with cause {str(e)}")
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: MOCK OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            await http_client.aclose()
        
        
            
    async def invoke_openai_embedding(self, request_body, request_id, transaction_id):   
        Glogger.log(f"LAYER: CLIENTS: Invoking MOCK OpenAI embeddings model for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        input_texts = request_body.get("input")
        base_model = request_body.get("model") 
        full_model = f"{base_model}-{azure_tier}-{azure_region}"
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
            Glogger.log(f"LAYER: CLIENTS: Invoking MOCK OpenAI embeddings model for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            output = await self.mock_openai_call(model_id=base_model, 
                                                         apicontext="embedding", function_call=False)
            Glogger.log(f"LAYER: CLIENTS: MOCK OpenAI embeddings model invoked successfully for the requestid {request_id} and transactionid {transaction_id}. Worker ID [{os.getpid()}]")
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
            Glogger.log(f"ERROR: LAYER: CLIENTS: MOCK OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=f"error_type = {error_type} with cause {str(e)}")
        except Exception as e:
            Glogger.log(f"ERROR: LAYER: CLIENTS: MOCK OpenAI model: {full_model} invocation failed for the requestid {request_id} and transactionid {transaction_id} with error {e}. Worker ID [{os.getpid()}]")
            raise HTTPException(status_code=500, detail=str(e))
        finally:
            await http_client.aclose()
        
    async def mock_openai_call(self, model_id="gpt-4o", apicontext="chatcompletions", function_call=False):   

        if apicontext=="chatcompletions":
            if not function_call:
                    
                mock_response = "The mock is still working! ;)"
                output = ChatCompletion(
                        id="foo",
                        model=model_id,
                        object="chat.completion",
                        usage={"prompt_tokens": 7, "completion_tokens": 7, "total_tokens": 14},
                        choices=[
                            Choice(
                                finish_reason="stop",
                                index=0,
                                message=ChatCompletionMessage(
                                    content=mock_response,
                                    role="assistant",
                                ),
                            )
                        ],
                        created=int(datetime.datetime.now().timestamp()),
                    )
                return output
            else:
            
                mock_response = {"arguments": '{\n "name": "Madeup University",\n "ranking": 5,\n "country": "US",\n}',
                                    "name": "mock_func"}
                output = ChatCompletion(
                        id="foo",
                        model=model_id,
                        object="chat.completion",
                        usage={"prompt_tokens": 7, "completion_tokens": 43, "total_tokens": 50},
                        choices=[
                            Choice(
                                finish_reason="function_call",
                                index=0,
                                message=ChatCompletionMessage(
                                    role="assistant",
                                    function_call=mock_response
                                ),
                            )
                        ],
                        created=int(datetime.datetime.now().timestamp()),
                    )
                return output
                    
        elif apicontext=="embedding":
            
            embedding_dim = 1536 
            embedding_list = [random.uniform(-1, 1) for i in range(embedding_dim)]
            output = CreateEmbeddingResponse(data=[Embedding(embedding=embedding_list,index=0,object='embedding')],
                        model = model_id,
                        object="list",
                        usage=Usage(prompt_tokens= 10, total_tokens=10))
        
            return output

    async def mock_openai_call_stream(self, model_id="gpt-4o", apicontext="chatcompletions", function_call=False):   

        if apicontext=="chatcompletions":
            if not function_call:
                mock_response = ["The", "mock", "is", "STILL", "working", "!", ";)"]
                for token in mock_response:
                    yield ChatCompletionChunk(
                        id="foo",
                        model=model_id,
                        object="chat.completion.chunk",
                        choices=[
                            StreamChoice(
                                index=0,
                                finish_reason=None,
                                delta=ChoiceDelta(
                                    content=token,
                                    role="assistant",
                                )
                            ),
                        ],
                        created=int(datetime.datetime.now().timestamp()),
                    )
                
            else:
                
                mock_response = ['{\n}', ' ', ' "', 'name', '":', ' "', 'Made', 'up', ' University', '",\n', ' ', ' "', 'ranking', '":', ' ', '5', ',\n', ' ', ' "', 'country', '":', ' "', 'US', '",\n', '\n', '}']
                for token in mock_response:
                    yield ChatCompletionChunk(
                        id="foo",
                        model=model_id,
                        object="chat.completion.chunk",
                        choices=[
                            StreamChoice(
                                index=0,
                                finish_reason=None,
                                delta=ChoiceDelta(
                                    function_call={"arguments": token, "name": "mock_func"},
                                    role="assistant",
                                )
                            ),
                        ],
                        created=int(datetime.datetime.now().timestamp()),
                    )
                    
        
                    


        

                