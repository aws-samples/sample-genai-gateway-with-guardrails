import json
import os
from datetime import datetime, timezone
import logging
import ast
from src.controllers.gatewayconfig import GatewayConfig
from src.clients.openaiclient import OpenAIClient
from src.clients.mock_openaiclient import MockOpenAIClient
from src.utils.tokenscalculator import TokensCalculator
from src.persistence.persistence import ConcurrentPersistence
from src.utils.payloadschema import Payload
from src.utils.payloadprocessor import PayloadProcessor
from src.utils.getguardrails import get_guardrailid, get_guardrail_latest_version
from src.utils.guardrails import ApplyGuardrail
from src.utils.guardrails_utils import get_paramstore_entry
import copy

openai_tier = GatewayConfig.get("OpenAICreds").get("tier")
if openai_tier=="demo":
    async_client = MockOpenAIClient()
else:
    async_client = OpenAIClient()

guardrail_dict = GatewayConfig.get("GuardrailConfig")
enable_guardrail=bool(guardrail_dict.get("enable_guardrail"))
guardrailpii_id=guardrail_dict.get("guardrailpii_id")
guardrailother_id=guardrail_dict.get("guardrailother_id")

tokens_calculator = TokensCalculator()
concurrent_persistence = ConcurrentPersistence()

class OpenAIGenerator:
    def __init__(self):
        pass
    
    @staticmethod
    async def async_openai_generator(payload: Payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        
        meta_dict['enable_guardrail'] = enable_guardrail
        
        guardrailed_request_body = copy.deepcopy(request_body)
        guardrail_generator = AzureGuardrailGenerator(guardrailed_request_body, meta_dict)

        if enable_guardrail:
            
            pii_guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('pii', 'output')
            if not request_blocked_flag:
                guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('other', 'input', pii_guardrailed_content)

                if not request_blocked_flag:
                    guardrailed_request_body.update({'messages': ast.literal_eval(guardrailed_content)})
                    output = await async_client.invoke_openai(guardrailed_request_body, request_id, transaction_id)  
        else:
            output = await async_client.invoke_openai(request_body, request_id, transaction_id)

        model = request_body.get("model")
        if "gpt-4o" in model:
            tokens_func_choice = 7
        else:
            tokens_func_choice = 4
        messages = request_body.get("messages")
        functions = request_body.get("functions", None)
        function_choice = request_body.get("function_call", None)
        tools = request_body.get("tools", None)
        tool_choice = request_body.get("tool_choice", None)
        completion_tokens = 0
        tool_call_count = 0
        response_list = []
        if not request_blocked_flag:
            async for item in output:
                item_dict = item.model_dump()
                if len(item_dict['choices']) > 0:
                    data = item_dict['choices'][0]['delta']['content']
                    if data:
                        completion_tokens += 1
                    function_call = item_dict['choices'][0]['delta'].get('function_call', None)    
                    tool_call = None
                    if item_dict['choices'][0]['delta']['tool_calls']:
                        tool_call = item_dict['choices'][0]['delta']['tool_calls'][0]['function']
                    if function_call:
                        arguments = function_call.get('arguments', None)
                        func_name = function_call.get('name', None)
                        if arguments:
                            completion_tokens += 1
                        if func_name:
                            completion_tokens += tokens_calculator.num_tokens_from_string(func_name, model)
                            if function_choice is None or function_choice=='auto':
                                completion_tokens += tokens_func_choice 
                            elif function_choice=='none':
                                completion_tokens += 7 
                    elif tool_call:
                        arguments = tool_call.get('arguments', None)
                        tool_name = tool_call.get('name', None)
                        if arguments:
                            completion_tokens += 1
                        if tool_name:
                            tool_call_count += 1
                            completion_tokens += tokens_calculator.num_tokens_from_string(tool_name, model)
                            if tool_choice is None or tool_choice=='auto':
                                completion_tokens += tokens_func_choice 
                            elif tool_choice=='none':
                                completion_tokens += 7 

                response_list.append(item_dict)
                response_chunk = meta_dict.copy()
                response_chunk["responsebody"]=item_dict
                yield json.dumps(response_chunk) + '\n'
            if tool_call_count>1:
                completion_tokens += 17
            transaction_end_datetime = datetime.now(timezone.utc)
            processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
            logging.info(f"LAYER: GENERATORS: OpenAI processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
            prompt_tokens = tokens_calculator.openai_prompt_token_counter(messages, model, functions, 
                                                                        function_choice, tools, tool_choice, request_id, transaction_id)
            meta_dict['prompttokens'] = prompt_tokens
            meta_dict['completiontokens'] = completion_tokens
            meta_dict['transactionendtime'] = transaction_end_datetime.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
            meta_dict['processingtime'] = processing_time
            meta_dict['streaming'] = True
            logging.info(f"LAYER: GENERATORS: Persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            persist_dict = meta_dict.copy()
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict['responsebody'] = json.dumps(response_list)
            persist_dict['guardrail_assessment'] = guardrail_generator.guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            
        elif request_blocked_flag:
            transaction_end_datetime = datetime.now(timezone.utc)
            processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
            meta_dict['responsebody'] = guardrail_generator.guardrail_blocked_mesages
            persist_dict = meta_dict.copy()
            response_chunk=meta_dict.copy()
            persist_dict['guardrail_assessment'] = guardrail_generator.guardrail_assessment
            persist_dict['requestbody'] = json.dumps(request_body)

            yield  json.dumps(response_chunk)+'\n'
            logging.info(f"LAYER: GENERATORS: Persisting blocked request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
    
    @staticmethod
    async def async_openai(payload: Payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        response = meta_dict.copy()
        
        meta_dict['enable_guardrail'] = enable_guardrail
        
        guardrailed_request_body = copy.deepcopy(request_body)
        guardrail_generator = AzureGuardrailGenerator(guardrailed_request_body, meta_dict)

        if enable_guardrail:
            
            pii_guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('pii', 'output')
            if not request_blocked_flag:
                guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('other', 'input', pii_guardrailed_content)

                if not request_blocked_flag:
                    guardrailed_request_body.update({'messages': ast.literal_eval(guardrailed_content)})
                    output = await async_client.invoke_openai(guardrailed_request_body, request_id, transaction_id)
        else:
            output = await async_client.invoke_openai(request_body, request_id, transaction_id)

        if not request_blocked_flag:
            transaction_end_datetime = datetime.now(timezone.utc)
            processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
            logging.info(f"LAYER: GENERATORS: OpenAI processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
            output_dict = output.model_dump()
            meta_dict['prompttokens'] = output_dict['usage']['prompt_tokens']
            meta_dict['completiontokens'] = output_dict['usage']['completion_tokens']
            meta_dict['transactionendtime'] = transaction_end_datetime.strftime(GatewayConfig.get("dateformat","%Y-%m-%d %H:%M:%S%z"))
            meta_dict['processingtime'] = processing_time
            meta_dict['streaming'] = False
            logging.info(f"LAYER: GENERATORS: Persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
            persist_dict = meta_dict.copy()
            response['responsebody'] = output_dict
            persist_dict['guardrail_assessment'] = guardrail_generator.guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict['responsebody'] = json.dumps(output_dict)
        elif request_blocked_flag:
            response['responsebody'] = guardrail_generator.guardrail_blocked_mesages
            persist_dict = meta_dict.copy()
            persist_dict['guardrail_assessment'] = guardrail_generator.guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict['responsebody'] = guardrail_generator.guardrail_blocked_mesages
            logging.info(f"LAYER: GENERATORS: Persisting blocked request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")

        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        return response

    
    @staticmethod
    async def async_openai_embedding(payload):
        request_body, transaction_start_datetime, meta_dict = PayloadProcessor.process(payload)
        request_id = meta_dict['requestid']
        transaction_id = meta_dict['transactionid']
        logging.info(f"LAYER: GENERATORS: Processing request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        
        meta_dict['enable_guardrail'] = enable_guardrail
        
        guardrailed_request_body = copy.deepcopy(request_body)
        guardrail_generator = AzureGuardrailGenerator(guardrailed_request_body, meta_dict)

        if enable_guardrail:
            
            pii_guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('pii', 'output')
            if not request_blocked_flag:
                guardrailed_content, request_blocked_flag = await guardrail_generator.async_guardrail_process('other', 'input', pii_guardrailed_content)

                if not request_blocked_flag:
                    guardrailed_request_body.update({'messages': ast.literal_eval(guardrailed_content)})
                    embeddings_output = await async_client.invoke_openai_embedding(guardrailed_request_body, request_id, transaction_id)
        else:
            embeddings_output = await async_client.invoke_openai_embedding(request_body, request_id, transaction_id)

        if not request_blocked_flag:
            output_dict = embeddings_output.model_dump()
            transaction_end_datetime = datetime.now(timezone.utc)
            processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
            logging.info(f"LAYER: GENERATORS: OpenAI processing time: {processing_time} for requestid: {request_id}, transactionid : {transaction_id}. Worker ID [{os.getpid()}]")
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

        elif request_blocked_flag:
            response['responsebody'] = guardrail_generator.guardrail_blocked_mesages
            persist_dict=meta_dict.copy()
            persist_dict['guardrail_assessment'] = guardrail_generator.guardrail_assessment
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict[responsebody]= guardrail_generator.guardrail_blocked_mesages

            logging.info(f"LAYER: GENERATORS: Persisting blocked request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        return response


class AzureGuardrailGenerator:

    def __init__(self, request_body, meta_dict):
        self.request_body = request_body
        self.meta_dict = meta_dict
        self.guardrail_strength = self.request_body.get('guardrail_strength', 'high')
        self.messages_str = str(self.request_body.get('messages'))
        self.guardrail_assessment = []
        self.meta_dict['guardrail_id'] = []
        self.meta_dict['guardrail_action'] = []
        self.guardrail_blocked_message = None
        
    async def async_guardrail_process(self, guardrail_type, source, guardrailed_content = None):
        """
            process content through a guardrail system.

            Args:
                guardrail_type (str): The type of guardrail to apply. 
                source (str): input or output.
                guardrailed_content (str, optional): Pre-processed content that has already gone
                                                    through some form of guardrail. Defaults to None.
            Returns:
                tuple: A tuple containing two elements:
                    - guardrailed_content (str): The content after applying the guardrail.
                    - request_blocked_flag (bool): Indicates whether the request was blocked by the guardrail.
            Raises:
                Exception: Any unexpected errors during the guardrail process are logged and re-raised.
            """
        try:
            if guardrail_type == "pii" :
        
                guardrail_id = guardrailpii_id
                self.meta_dict['guardrail_id'].append(guardrail_id)
                prompt = self.messages_str
            else:
                guardrail_id = guardrailother_id
                self.meta_dict['guardrail_id'].append(guardrail_id)
                prompt = guardrailed_content
                
            guardrail_version = await get_guardrail_latest_version(guardrail_id=guardrail_id)
        
            guardrail = ApplyGuardrail(
                            prompt= prompt,
                            provider ='azure-openai',
                            guardrail_id=guardrail_id,
                            guardrail_version= guardrail_version)
            
            org_content, mod_content, request_blocked_flag = await guardrail.clean_assessment(source=source)

            self.guardrail_assessment += mod_content["assessments"]
            self.meta_dict["guardrail_action"] += list((mod_content['assessments'][0]).keys())

            if request_blocked_flag:
                guardrailed_content = None
                self.guardrail_blocked_message = mod_content['outputs'][0]['text']
            
            else:
                guardrailed_content = mod_content['outputs'][0]['text'] if mod_content['outputs']!=[] else org_content
            
            return guardrailed_content, request_blocked_flag
        except Exception as e:
            error_type = e.__class__.__name__
            logger.error(f"Error in guardrail process: {error_type}. Details: {str(e)}", exc_info=True)
        