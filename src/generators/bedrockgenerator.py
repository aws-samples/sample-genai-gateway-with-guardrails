import os
import json
from datetime import datetime, timezone
from typing import Any, Optional, Union, Dict, List
from copy import deepcopy
import ast
from src.utils.payloadprocessor import PayloadProcessor
from src.utils.payloadschema import Payload
from src.utils.tokenscalculator import TokensCalculator
from src.persistence.persistence import ConcurrentPersistence
from src.clients.bedrockclient import BedrockClient
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.gatewaylogger import Glogger
from src.utils.guardrails_utils import (get_guardrail_latest_version, get_paramstore_entry)
from src.utils.guardrails import ApplyGuardrail



tokens_calculator = TokensCalculator()
concurrent_persistence = ConcurrentPersistence()
bedrock_client = BedrockClient()

# set global env variable:
ENV = os.getenv("Tier", "dev")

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
        enable_guardrail = request_body.get('enable_guardrail', True) # guardail should be enabled by default
        self.bedrock_model = request_body.get('model')
        request_blocked_flag = False
        guardrail_assessment = None
        if enable_guardrail:
            # create copy of request body as guardrailed_request_body:
            guardrailed_request_body = deepcopy(request_body)
            body, messages = await self._parse_request_body(guardrailed_request_body)
            # convert messages to str:
            message_str = str(messages)
            
            # get character length of input prompt:
            input_prompt_char_len = len(message_str)
            meta_dict["promptlength"] = input_prompt_char_len
            # get guardrail strength from request:
            guardrail_strength = request_body.get('guardrail_strength', 'high') # default strength is high
            ioguardrail_ssm_param_name = f"/app/genai/gateway/guardrail-{guardrail_strength}"
            piiguardrail_ssm_param_name = f"/app/genai/gateway/piiguardrail-{guardrail_strength}"
            ioguardrail_id = ((await get_paramstore_entry(param_name=ioguardrail_ssm_param_name))['Parameter']['Value']).split('/')[-1]
            piiguardrail_id = ((await get_paramstore_entry(param_name=piiguardrail_ssm_param_name))['Parameter']['Value']).split('/')[-1]
            Glogger.log(f"LAYER: GENERATORS: Guardrail IO ID for request {request_id} is {ioguardrail_id}")
            Glogger.log(f"LAYER: GENERATORS: Guardrail PII ID for request {request_id} is {piiguardrail_id}")
            meta_dict["guardrail_ids"] = [ioguardrail_id, piiguardrail_id]
            # get the latest guardrail version:
            ioguardrail_version = await get_guardrail_latest_version(ioguardrail_id)
            piiguardrail_version = await get_guardrail_latest_version(piiguardrail_id)

            apply_piiguardrail = ApplyGuardrail(prompt=message_str, provider='amazon-bedrock', guardrail_id=piiguardrail_id, guardrail_version=piiguardrail_version)
            org_content_pii, mod_content_pii, request_blocked_flag = await apply_piiguardrail.clean_assessment(source='OUTPUT') # currently guardrail evaluates sensitive info only on OUTPUT source.

            # create assessment details and add action to meta_dict:
            guardrail_assessment = mod_content_pii["assessments"]
            meta_dict["guardrail_action"] = list((mod_content_pii["assessments"][0]).keys())
            
            
            if request_blocked_flag:
                guardrail_blocked_message = json.dumps(mod_content) #mod_content["outputs"][0]["text"]
            else:
                # apply other guardrail filters:
                apply_ioguardrail = ApplyGuardrail(prompt=(mod_content_pii['outputs'][0]['text'] if mod_content_pii['outputs']!=[] else org_content_pii), provider='amazon-bedrock', guardrail_id=ioguardrail_id, guardrail_version=ioguardrail_version)
                org_content, mod_content, request_blocked_flag = await apply_ioguardrail.clean_assessment(source='INPUT')
                # add assessments:
                guardrail_assessment.extend(mod_content["assessments"])
                meta_dict["guardrail_action"].extend(list((mod_content["assessments"][0]).keys()))

                if not request_blocked_flag:
                    # de-sensitize the prompt before invoking LLM:
                    if self.bedrock_model.startswith("anthropic.claude-3"):
                        messages = ast.literal_eval(mod_content["outputs"][0]["text"] if mod_content["outputs"] != [] else org_content)
                        body.update({"messages": messages})
                    elif self.bedrock_model.startswith("anthropic.claude-v2") or self.bedrock_model.startswith("meta.llama"):
                        messages = (mod_content["outputs"][0]["text"] if mod_content["outputs"] != [] else org_content)
                        body.update({"prompt": messages})
                    elif self.bedrock_model.startswith("amazon.titan-text") or self.bedrock_model.startswith("amazon.titan-embed"):
                        messages = (mod_content["outputs"][0]["text"] if mod_content["outputs"] != [] else org_content)
                        body.update({"inputText": messages})
                    else:
                        raise ValueError(f"Unsupported model: {self.bedrock_model}")
                
                    # pass guardrailed request to LLM:
                    response_headers, output = await bedrock_client.invoke_bedrock(guardrailed_request_body, request_id, transaction_id)
                else:
                    guardrail_blocked_message = json.dumps(mod_content) #mod_content["outputs"][0]["text"]

            guardrail_assessment = mod_content["assessments"]
            meta_dict["guadrail_action"] = list((mod_content["assessments"][0]).keys())
            meta_dict["guardrailed_request_body"] = guardrailed_request_body
        else:
            response_headers, output = await bedrock_client.invoke_bedrock(request_body, request_id, transaction_id)
        
        meta_dict["enable_guardrail"] = enable_guardrail

        if not request_blocked_flag:
            response = meta_dict.copy()
            response.pop("s3filekey", None)
            response["responsebody"]=output
            Glogger.log(f"LAYER: GENERATORS: Completed non-streaming request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        else:
            response_headers = {}
            output = guardrail_blocked_message
            response = meta_dict.copy()
            response['responsebody'] = output
            response.pop("s3filekey", None)
            Glogger.log(f"LAYER: GENERATORS: Content for non-streaming blocked by Amazon Bedrock Guardrails for request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        
        await self.post_process_publish(request_body,
                                        response_headers,
                                        output,
                                        meta_dict,
                                        transaction_start_time,
                                        mode,
                                        guardrail_assessment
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
        enable_guardrail = request_body.get('enable_guardrail', True) # guardail should be enabled by default
        self.bedrock_model = request_body.get('model')
        request_blocked_flag = False
        guardrail_assessment = None
        if enable_guardrail:
            # create copy of request body as guardrailed_request_body:
            guardrailed_request_body = deepcopy(request_body)
            body, messages = await self._parse_request_body(guardrailed_request_body)
            messages_str=str(messages)
            # get character length of input prompt:
            input_prompt_char_len = len(messages_str)
            meta_dict["promptlength"] = input_prompt_char_len
            # get guardrail strength from request:
            guardrail_strength = request_body.get('guardrail_strength', 'high') # default strength is high
            ioguardrail_ssm_param_name = f"/app/genai/gateway/guardrail-{guardrail_strength}"
            piiguardrail_ssm_param_name = f"/app/genai/gateway/piiguardrail-{guardrail_strength}"
            ioguardrail_id = (await get_paramstore_entry(param_name=ioguardrail_ssm_param_name))['Parameter']['Value']
            piiguardrail_id = (await get_paramstore_entry(param_name=piiguardrail_ssm_param_name))['Parameter']['Value']
            meta_dict["guardrail_ids"] = [ioguardrail_id, piiguardrail_id]
            # get the latest guardrail version:
            ioguardrail_version = await get_guardrail_latest_version(ioguardrail_id)
            piiguardrail_version = await get_guardrail_latest_version(piiguardrail_id)

            apply_piiguardrail = ApplyGuardrail(prompt=messages_str, provider='amazon-bedrock', guardrail_id=piiguardrail_id, guardrail_version=piiguardrail_version)
            org_content_pii, mod_content_pii, request_blocked_flag = await apply_piiguardrail.clean_assessment(source='OUTPUT') # currently guardrail evaluates sensitive info only on OUTPUT source.

            # create assessment details and add action to metadict:
            guardrail_assessment = mod_content_pii["assessments"]
            meta_dict["guardrail_action"] = list((mod_content_pii["assessments"][0]).keys())

            if request_blocked_flag:
                guardrail_blocked_message = json.dumps(mod_content)
            else:
                # check for other filers on the request:
                apply_ioguardrail = ApplyGuardrail(prompt=(mod_content_pii['outputs'][0]['text'] if mod_content_pii['outputs']!=[] else org_content_pii), provider='amazon-bedrock', guardrail_id=ioguardrail_id, guardrail_version=ioguardrail_version)
                org_content, mod_content, request_blocked_flag = await apply_ioguardrail.clean_assessment(source='INPUT')
                
                if not request_blocked_flag:
                    # de-sensitize the prompt before invoking LLM:
                    if self.bedrock_model.startswith("anthropic.claude-3"):
                        messages=ast.literal_eval(mod_content["outputs"][0]["text"] if mod_content["outputs"]!=[] else org_content)
                        body.update({"messages": messages})
                    elif self.bedrock_model.startswith("anthropic.claude-v2") or self.bedrock_model.startswith("meta.llama"):
                        messages = (mod_content["outputs"][0]["text"] if mod_content["outputs"] != [] else org_content)
                        body.update({"prompt": messages})
                    elif self.bedrock_model.startswith("amazon.titan-text") or self.bedrock_model.startswith("amazon.titan-embed"):
                        messages = (mod_content["outputs"][0]["text"] if mod_content["outputs"] != [] else org_content)
                        body.update({"inputText": messages})
                    else:
                        raise ValueError(f"Unsupported model: {self.bedrock_model}")
                    # pass guardrailed request to LLM:
                    output_stream = bedrock_client.invoke_bedrock_stream(guardrailed_request_body, request_id, transaction_id)
                else:
                    guardrail_blocked_message = json.dumps(mod_content)
                guardrail_assessment.extend(mod_content["assessments"])
                meta_dict["guardrail_action"].extend(list((mod_content["assessments"][0]).keys()))
                meta_dict["guardrailed_request_body"] = guardrailed_request_body
        else:
            output_stream = bedrock_client.invoke_bedrock_stream(request_body, request_id, transaction_id)

        response_list=[]
        if not request_blocked_flag:
            if output_stream is not None:
                async for response_chunk in output_stream:
                    item_dict = response_chunk.decode('utf-8')
                    if item_dict:
                        response_list.append(item_dict)
                    resp_dict = meta_dict.copy()
                    resp_dict['responsebody'] = item_dict
                    yield json.dumps(resp_dict) + '\n'
                Glogger.log(f"LAYER: GENERATORS: Completed streaming request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        else:
            response_list.append(guardrail_blocked_message)
            resp_dict=meta_dict.copy()
            resp_dict["responsebody"] = guardrail_blocked_message
            yield json.dumps(resp_dict) + '\n'
            Glogger.log(f"LAYER: GENERATORS: Content for streaming blocked by Amazon Bedrock Guardrails for request {request_id} with transactionid {transaction_id}. Worker ID [{os.getpid()}]")
        
        await self.post_process_publish(request_body,
                                        None,
                                        response_list,
                                        meta_dict,
                                        transaction_start_time,
                                        mode,
                                        guardrail_assessment
                                        )   
        
        
    async def post_process_publish(self, 
                                   request_body: Any,
                                   response_headers: Optional[dict],
                                   response_body: Union[list, dict],
                                   meta_dict: dict,
                                   transaction_start_time: datetime,
                                   mode: str,
                                   guardrail_assessment: List[Dict[str, Any]]):
        """
        Publishes the response to the response topic

        :param request_body: The request body
        :param response_headers: The response headers
        :param output: The response body
        :param meta_dict: The metadata dictionary
        :param transaction_start_time: The start time of the transaction
        :param mode: The mode of the request (non-streaming or streaming)
        :param guardrail_assessment: The guardrail assessment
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
        meta_dict['streaming'] = (mode=="stream")

        persist_dict = meta_dict.copy()
        # pop guardrailed_request_body from meta_dict as it shouldn't be persisted:
        meta_dict.pop("guardrailed_request_body", None)
        persist_dict['requestbody'] = json.dumps(request_body)
        persist_dict['responsebody'] = json.dumps(response_body)
        persist_dict['guardrail_assessment'] = guardrail_assessment
        await concurrent_persistence.async_concurrent_persist(persist_dict, meta_dict)

    async def _parse_request_body(self,
                                  request_body: Dict[str, Any]) -> Union[Dict, Any]:
        """
        method to parse the request body
        and return messages and content

        Args:
            request_body (Dict[str, Any]): 
            input request body
        Returns:
            Union[Dict, Any]: body and messages
        """
        
        # get the request body:
        body = request_body.get('body')

        # check the model to get messages/prompt/inputText:
        if self.bedrock_model.startswith("anthropic.claude-3"):
            messages=body.get('messages')
        elif self.bedrock_model.startswith("anthropic.claude-v2") or self.bedrock_model.startswith("meta.llama"):
            messages=body.get('prompt')
        elif self.bedrock_model.startswith("amazon.titan-text") or self.bedrock_model.startswith("amazon.titan-embed"):
            messages=body.get('inputText')
        else:
            raise ValueError(f"Unsupported model: {self.bedrock_model}")
        
        return body, messages