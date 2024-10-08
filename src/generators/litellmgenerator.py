import json
import os
from datetime import datetime, timezone
import logging
from src.controllers.gatewayconfig import GatewayConfig
from src.clients.litellmclient import LiteLLMClient
from src.utils.tokenscalculator import TokensCalculator
from src.persistence.persistence import ConcurrentPersistence
from src.utils.payloadschema import Payload
from src.utils.payloadprocessor import PayloadProcessor


async_client = LiteLLMClient()
tokens_calculator = TokensCalculator()
concurrent_persistence = ConcurrentPersistence()

class LiteLLMGenerator:
    def __init__(self):
        pass
    
    @staticmethod
    async def async_litellm_generator(payload: Payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        provider = payload.provider
        output = await async_client.invoke_llm(provider, request_body, request_id, transaction_id)
        
        completion_tokens = 0
        response_list = []
        async for item in output:
            item_dict = item.model_dump()
            # print(item)
            # print("\n---------------------------------------------------------")
            response_list.append(item_dict)
            response_chunk = meta_dict.copy()
            response_chunk["responsebody"]=item_dict
            yield json.dumps(response_chunk) + '\n'
        transaction_end_datetime = datetime.now(timezone.utc)
        processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
        logging.info(f"LAYER: GENERATORS: LiteLLM processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
        prompt_tokens = item_dict.get("usage").get("prompt_tokens") # LiteLLM sends usage in last chunk
        completion_tokens = item_dict.get("usage").get("completion_tokens")
        meta_dict['prompttokens'] = prompt_tokens
        meta_dict['completiontokens'] = completion_tokens
        meta_dict['transactionendtime'] = transaction_end_datetime.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
        meta_dict['processingtime'] = processing_time
        meta_dict['streaming'] = True
        logging.info(f"LAYER: GENERATORS: Persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        persist_dict = meta_dict.copy()
        persist_dict['requestbody'] = json.dumps(request_body)
        persist_dict['responsebody'] = json.dumps(response_list)
        
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
    
    @staticmethod
    async def async_litellm(payload: Payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        response = meta_dict.copy()
        provider = payload.provider
        output = await async_client.invoke_llm(provider, request_body, request_id, transaction_id)
        transaction_end_datetime = datetime.now(timezone.utc)
        processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
        logging.info(f"LAYER: GENERATORS: LiteLLM processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
        output_dict = output.model_dump()
        meta_dict['prompttokens'] = output_dict['usage']['prompt_tokens']
        meta_dict['completiontokens'] = output_dict['usage']['completion_tokens']
        meta_dict['transactionendtime'] = transaction_end_datetime.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
        meta_dict['processingtime'] = processing_time
        meta_dict['streaming'] = False
        logging.info(f"LAYER: GENERATORS: Persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        persist_dict = meta_dict.copy()
        response['responsebody'] = output_dict
        persist_dict['requestbody'] = json.dumps(request_body)
        persist_dict['responsebody'] = json.dumps(output_dict)
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        return response
    
    
    @staticmethod
    async def async_litellm_embedding(payload: Payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        provider = payload.provider
        embeddings_output = await async_client.invoke_embedding(provider, request_body, request_id, transaction_id)
        output_dict = embeddings_output.model_dump()
        transaction_end_datetime = datetime.now(timezone.utc)
        processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
        logging.info(f"LAYER: GENERATORS: LiteLLM processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
        meta_dict['promptokens'] = output_dict['usage']['prompt_tokens']
        meta_dict['transactionendtime'] = transaction_end_datetime.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
        meta_dict['processingtime'] = processing_time
        meta_dict['streaming'] = False
        response = meta_dict.copy()
        response['responsebody'] = output_dict
        persist_dict = meta_dict.copy()
        persist_dict['requestbody'] = json.dumps(request_body)
        persist_dict['responsebody'] = json.dumps(output_dict)
        logging.info(f"LAYER: GENERATORS: Persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        return response