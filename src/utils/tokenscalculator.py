import os
from typing import Union, List, Dict, Any
import tiktoken # openai models use this
from src.controllers.gatewayconfig import GatewayConfig
import json
import logging
encoding_name = "cl100k_base" # this is the encoding used across all gpt and embedding models 

class TokensCalculator:
    def __init__(self):
        self.encoding_name = encoding_name
        
    async def get_bedrock_stream_invocation_metrics(self, meta_dict:dict[str,Any], response_list: List[bytes]):
        prompt_tokens = 0
        completion_tokens = 0
        logging.info(f"LAYER: PERSISTENCE: Stream Token calculator for Requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}")
        try:
            #For Bedrock stream, the last response chunk contains invocation metrics
            output = response_list[len(response_list) - 1] 
            metric = json.loads(output)
            prompt_tokens = metric['amazon-bedrock-invocationMetrics']['inputTokenCount']
            completion_tokens = metric['amazon-bedrock-invocationMetrics']['outputTokenCount']
        except IndexError as e:
            logging.error(f"LAYER: PERSISTENCE: No Tokens returned for requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}. WORKERID=[{os.getpid()}]")    
        return prompt_tokens, completion_tokens
    
    async def get_bedrock_invocation_metrics(self, meta_dict:dict[str, Any], response_headers):
        logging.info(f"LAYER: PERSISTENCE: Token calculator for Requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}")
        prompt_tokens = 0
        completion_tokens = 0
        prompt_tokens=response_headers['x-amzn-bedrock-input-token-count']
        # For embedding x-amzn-bedrock-output-token-count is not present in the response
        completion_tokens=response_headers['x-amzn-bedrock-output-token-count'] if 'x-amzn-bedrock-output-token-count' in response_headers else None
        return prompt_tokens, completion_tokens