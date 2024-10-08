import os
import json
from datetime import datetime, timezone
from typing import Any, Optional, Union
from src.utils.payloadprocessor import PayloadProcessor
from src.utils.payloadschema import Payload
from src.utils.tokenscalculator import TokensCalculator
from src.persistence.persistence import ConcurrentPersistence
from src.clients.bedrockclient import BedrockClient
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger

tokens_calculator = TokensCalculator()
concurrent_persistence = ConcurrentPersistence()
bedrock_client = BedrockClient()

class BedrockGenerator:
    def __init__(self):
        pass
    
    async def async_bedrock(self, payload: Payload):
        """
        Processes a non-streaming request asynchronously
        
        :param payload: The payload for the batch request
        :return: The response body as a dictionary, or None in case of an exception
        """
        request_body, transaction_start_time, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        mode = "non-stream"
        Glogger.log(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        response_headers, output = await bedrock_client.invoke_bedrock(request_body, request_id, transaction_id)
        response = meta_dict.copy()
        response['responsebody'] = output
        Glogger.log(f"LAYER: GENERATORS: Finished processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        await self.post_process_publish(request_body,
                                        response_headers,
                                        output,
                                        meta_dict,
                                        transaction_start_time,
                                        mode
                                        )
        return response
    
    async def async_bedrock_stream(self, payload: Payload):
        """
        Processes a streaming request asynchronously

        :param payload: The payload for the batch request
        :return: The response body as a dictionary, or None in case of an exception
        """
        request_body, transaction_start_time, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        mode = "stream"
        Glogger.log(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        output_stream = bedrock_client.invoke_bedrock_stream(request_body, request_id, transaction_id)
        response_list=[]
        if output_stream is not None:
            async for response_chunk in output_stream:
                item_dict = response_chunk.decode('utf-8')
                if item_dict:
                    response_list.append(item_dict)
                resp_dict = meta_dict.copy()
                resp_dict['responsebody'] = item_dict
                yield json.dumps(resp_dict) + '\n'
        else:
            pass
        Glogger.log(f"LAYER: GENERATORS: Finished processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        await self.post_process_publish(request_body,
                                        None,
                                        response_list,
                                        meta_dict,
                                        transaction_start_time,
                                        mode
                                        )   
        
        
    async def post_process_publish(self, 
                                   request_body: Any,
                                   response_headers: Optional[dict],
                                   response_body: Union[list, dict],
                                   meta_dict: dict,
                                   transaction_start_time: datetime,
                                   mode: str):
        """
        Publishes the response to the response topic

        :param request_body: The request body
        :param response_headers: The response headers
        :param output: The response body
        :param meta_dict: The metadata dictionary
        :param transaction_start_time: The start time of the transaction
        :param mode: The mode of the request (non-streaming or streaming)
        """
        prompt_tokens=0
        completion_tokens=0
        transaction_end_time=datetime.now(timezone.utc)
        processing_time = (
            transaction_end_time - transaction_start_time
        ).total_seconds()
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        Glogger.log(f"LAYER: GENERATORS: Bedrock processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
        if mode == "stream":
            prompt_tokens, completion_tokens = await tokens_calculator.get_bedrock_stream_invocation_metrics(meta_dict, response_body)
        else:
            prompt_tokens, completion_tokens = await tokens_calculator.get_bedrock_invocation_metrics(meta_dict, response_headers)
            
        meta_dict['prompttokens'] = prompt_tokens
        meta_dict['completiontokens'] = completion_tokens
        meta_dict['processingtime'] = processing_time
        meta_dict['transactionendtime'] = transaction_end_time.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
        meta_dict['streaming'] = True if mode=="stream" else False

        persist_dict = meta_dict.copy()
        persist_dict['requestbody'] = json.dumps(request_body)
        persist_dict['responsebody'] = json.dumps(response_body)
        await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)    