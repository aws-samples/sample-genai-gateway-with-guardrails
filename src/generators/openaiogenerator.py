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
        
        enable_guardrail = request_body.get('enable_guardrail', True)
        meta_dict['enable_guardrail'] = enable_guardrail
        request_blocked_flat = False
        guardrail_assessment = None
        guardrailed_request_body = None
        if enable_guardrail:
            guardrailed_request_body = copy.deepcopy(request_body)
            messages=guardrailed_request_body.get('messages')
            messages_str= str(messages)

            input_prompt_char_len = len(messages_str)
            meta_dict['promptlength'] = input_prompt_char_len
            guardrail_stregth = request_body.get('guardrail_strength', 'high')
       
            guardrail_ssm_name = f'/app/genai/gateway/guardrail-{guardrail_stregth}'
            guardrailpii_ssm_name = f'/app/genai/gateway/piiguardrail-{guardrail_stregth}'
            
            guardrail_id = (await get_paramstore_entry(param_name=guardrail_ssm_name))['Parameter']['Value']
            guardailpii_id = (await get_paramstore_entry(param_name=guardrailpii_ssm_name))['Parameter']['Value']
            
            meta_dict['guardrail_id']=[guardrail_id,guardailpii_id]

            guardrail_version = await get_guardrail_latest_version(guardrail_id=guardrail_id)
            guardrailpii_version = await get_guardrail_latest_version(guardrail_id=guardailpii_id)
            
            
            pii_guardrail = ApplyGuardrail(prompt= messages_str,
                                        provider ='azure-openai',
                                        guardrail_id=guardailpii_id,
                                        guardrail_version= guardrailpii_version)
            org_content_pii, mod_content_pii, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
            guardrail_assessment = mod_content_pii['assessments']
            meta_dict["guardrail_action"] = list((mod_content_pii['assessments'][0]).keys())


            if request_blocked_flag:
                guardrail_blocked_mesages= mod_content['outputs'][0]['text']
            else:

                input_guardrail = ApplyGuardrail(
                                prompt= mod_content_pii['outputs'][0]['text'] if mod_content_pii['outputs']!=[] else org_content_pii,
                                provider ='azure-openai',
                                guardrail_id=guardrail_id,
                                guardrail_version= guardrail_version)
                org_content, mod_content, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
                messages = ast.literal_eval(
                    (mod_content['outputs'][0]['text']) if mod_content['outputs']!=[] else org_content
                )
                guardrailed_request_body.update({'messages': messages})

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
            persist_dict['guardrail_assessment'] = guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            
        elif request_blocked_flag:
            transaction_end_datetime = datetime.now(timezone.utc)
            processing_time = (transaction_end_datetime - transaction_start_datetime).total_seconds()
            meta_dict['responsebody'] = guardrail_blocked_mesages
            persist_dict = meta_dict.copy()
            response_chunk=meta_dict.copy()

            persist_dict['guardrail_assessment'] = guardrail_assessment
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
        
        
        enable_guardrail = request_body.get('enable_guardrail', True)
        meta_dict['enable_guardrail'] = enable_guardrail
        request_blocked_flat = False
        guardrail_assessment = None
        guardrailed_request_body = None
        if enable_guardrail:
            guardrailed_request_body = copy.deepcopy(request_body)
            messages=guardrailed_request_body.get('messages')
            messages_str= str(messages)

            input_prompt_char_len = len(messages_str)
            meta_dict['promptlength'] = input_prompt_char_len
            guardrail_stregth = request_body.get('guardrail_strength', 'high')
       
            guardrail_ssm_name = f'/app/genai/gateway/guardrail-{guardrail_stregth}'
            guardrailpii_ssm_name = f'/app/genai/gateway/piiguardrail-{guardrail_stregth}'
            
            guardrail_id = (await get_paramstore_entry(param_name=guardrail_ssm_name))['Parameter']['Value']
            guardailpii_id = (await get_paramstore_entry(param_name=guardrailpii_ssm_name))['Parameter']['Value']

            meta_dict['guardrail_id']=[guardrail_id,guardailpii_id]

            guardrail_version = await get_guardrail_latest_version(guardrail_id=guardrail_id)
            guardrailpii_version = await get_guardrail_latest_version(guardrail_id=guardailpii_id)
            
            
            pii_guardrail = ApplyGuardrail(prompt= messages_str,
                                        provider ='azure-openai',
                                        guardrail_id=guardailpii_id,
                                        guardrail_version= guardrailpii_version)
            org_content_pii, mod_content_pii, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
            guardrail_assessment = mod_content_pii['assessments']
            meta_dict["guardrail_action"] = list((mod_content_pii['assessments'][0]).keys())
            
            if request_blocked_flag:
                guardrail_blocked_mesages= mod_content['outputs'][0]['text']
            else:

                input_guardrail = ApplyGuardrail(
                                prompt= mod_content_pii['outputs'][0]['text'] if mod_content_pii['outputs']!=[] else org_content_pii,
                                provider ='azure-openai',
                                guardrail_id=guardrail_id,
                                guardrail_version= guardrail_version)
                org_content, mod_content, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
                messages = ast.literal_eval(
                    (mod_content['outputs'][0]['text']) if mod_content['outputs']!=[] else org_content
                )
                guardrailed_request_body.update({'messages': messages})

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
            persist_dict['guardrail_assessment'] = guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict['responsebody'] = json.dumps(output_dict)
        elif request_blocked_flag:
            response['responsebody'] = guardrail_blocked_mesages
            persist_dict = meta_dict.copy()
            persist_dict['guardrail_assessment'] = guardrail_assessment
            persist_dict['guardrailed_request_body'] = guardrailed_request_body
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict['responsebody'] = guardrail_blocked_mesages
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
        
        enable_guardrail = request_body.get('enable_guardrail', True)
        meta_dict['enable_guardrail'] = enable_guardrail
        request_blocked_flat = False
        guardrail_assessment = None
        guardrailed_request_body = None
        if enable_guardrail:
            guardrailed_request_body = copy.deepcopy(request_body)
            messages=guardrailed_request_body.get('messages')
            messages_str= str(messages)

            input_prompt_char_len = len(messages_str)
            meta_dict['promptlength'] = input_prompt_char_len
            guardrail_stregth = request_body.get('guardrail_strength', 'high')
       
            guardrail_ssm_name = f'/app/genai/gateway/guardrail-{guardrail_stregth}'
            guardrailpii_ssm_name = f'/app/genai/gateway/piiguardrail-{guardrail_stregth}'
            
            guardrail_id = (await get_paramstore_entry(param_name=guardrail_ssm_name))['Parameter']['Value']
            guardailpii_id = (await get_paramstore_entry(param_name=guardrailpii_ssm_name))['Parameter']['Value']

            meta_dict['guardrail_id']=[guardrail_id,guardailpii_id]

            guardrail_version = await get_guardrail_latest_version(guardrail_id=guardrail_id)
            guardrailpii_version = await get_guardrail_latest_version(guardrail_id=guardailpii_id)
            
            
            pii_guardrail = ApplyGuardrail(prompt= messages_str,
                                        provider ='azure-openai',
                                        guardrail_id=guardailpii_id,
                                        guardrail_version= guardrailpii_version)
            org_content_pii, mod_content_pii, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
            guardrail_assessment = mod_content_pii['assessments']
            meta_dict["guardrail_action"] = list((mod_content_pii['assessments'][0]).keys())
            
            if request_blocked_flag:
                guardrail_blocked_mesages= mod_content['outputs'][0]['text']
            else:

                input_guardrail = ApplyGuardrail(
                                prompt= mod_content_pii['outputs'][0]['text'] if mod_content_pii['outputs']!=[] else org_content_pii,
                                provider ='azure-openai',
                                guardrail_id=guardrail_id,
                                guardrail_version= guardrail_version)
                org_content, mod_content, request_blocked_flag = await pii_guardrail.clean_assessment(source='output')
                messages = ast.literal_eval(
                    (mod_content['outputs'][0]['text']) if mod_content['outputs']!=[] else org_content
                )
                guardrailed_request_body.update({'messages': messages})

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
            response['responsebody'] = guardrail_blocked_mesages
            persist_dict=meta_dict.copy()
            persist_dict['guardrail_assessment'] =guardrail_assessment
            persist_dict['requestbody'] = json.dumps(request_body)
            persist_dict[responsebody]= guardrail_blocked_mesages

            logging.info(f"LAYER: GENERATORS: Persisting blocked request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        try:
            await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)
        except Exception as e:
            error_type = e.__class__.__name__
            logging.error(f"LAYER: GENERATORS: Error: of type {error_type} while persisting request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        return response