import os
from typing import Union, List, Dict, Any, Optional, Literal
import tiktoken # openai models use this
import math
import base64
from PIL import Image
import requests
from io import BytesIO
from src.controllers.gatewayconfig import GatewayConfig
import json
import logging

# encoding_name = "cl100k_base" # this is the encoding used across all gpt and embedding models 
encoding_cl100k_base = tiktoken.get_encoding("cl100k_base") # used across gpt-4, gpt-3.5-turbo, etc.
encoding_o200k_base = tiktoken.get_encoding("o200k_base") # used for gpt-4o

class TokensCalculator:
    def __init__(self):
        pass
        
    async def get_bedrock_stream_invocation_metrics(self, meta_dict:dict[str,Any], response_list: List[bytes]):
        prompt_tokens = 0
        completion_tokens = 0
        logging.info(f"LAYER: PERSISTENCE: Stream Token calculator for Requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}. Worker ID [{os.getpid()}]")
        try:
            #For Bedrock stream, the last response chunk contains invocation metrics
            output = response_list[len(response_list) - 1] 
            metric = json.loads(output)
            # for blocked message the request doesn't reach model invocation so returning default values for prompt and completion tokens:
            if 'amazon-bedrock-invocationMetrics' not in metric:
                return prompt_tokens, completion_tokens
            prompt_tokens += metric['amazon-bedrock-invocationMetrics']['inputTokenCount']
            completion_tokens += metric['amazon-bedrock-invocationMetrics']['outputTokenCount']
        except IndexError as e:
            logging.error(f"LAYER: PERSISTENCE: No Tokens returned for requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}. WORKERID=[{os.getpid()}]")    
        return prompt_tokens, completion_tokens
    
    async def get_bedrock_invocation_metrics(self, meta_dict:dict[str, Any], response_headers):
        logging.info(f"LAYER: PERSISTENCE: Token calculator for Requestid: {meta_dict['requestid']}, transactionid: {meta_dict['transactionid']}. Worker ID [{os.getpid()}]")
        prompt_tokens = 0
        completion_tokens = 0
        # for blocked message the request doesn't reach model invocation so returning default values for prompt_tokens and completion_tokens:
        prompt_tokens=response_headers.get('x-amzn-bedrock-input-token-count',0)
        # For embedding x-amzn-bedrock-output-token-count is not present in the response
        completion_tokens=response_headers.get('x-amzn-bedrock-output-token-count',0)
        return prompt_tokens, completion_tokens
    
    def num_tokens_from_string(self, string: str, model: str) -> int:
        """Returns the number of tokens in a text string."""
        if "gpt-4o" in model:
            encoding = encoding_o200k_base
        else:
            encoding = encoding_cl100k_base
        # encoding = tiktoken.get_encoding(self.encoding_name)
        num_tokens = len(encoding.encode(string))
        return num_tokens
    
    def openai_prompt_token_counter(
        self,
        messages: list,
        model="gpt-3.5-turbo",
        functions: Optional[List[Dict]] = None,
        function_choice: Optional[Union[str, Dict]] = None,
        tools: Optional[List[Dict]] = None,
        tool_choice: Optional[Union[str, Dict]] = None,
        request_id: str = None,
        transaction_id: str = None
    ):
        """
        Return the number of prompt tokens used by a list of messages.

        Partly borrowed from https://github.com/openai/openai-cookbook/blob/main/examples/How_to_count_tokens_with_tiktoken.ipynb AND
        https://github.com/BerriAI/litellm/blob/main/litellm/utils.py
        """

        if "gpt-4o" in model:
                encoding = encoding_o200k_base
                tokens_func_choice = 7
        else:
                encoding = encoding_cl100k_base
                tokens_func_choice = 4

        if model == "gpt-3.5-turbo-0301":
            tokens_per_message = (
                4  # every message follows <|start|>{role/name}\n{content}<|end|>\n
            )
            tokens_per_name = -1  # if there's a name, the role is omitted
        else:
            tokens_per_message = 3
            tokens_per_name = 1

        num_tokens = 0
        includes_system_message = False

        tool_message_count = sum(1 for msg in messages if msg.get("role")=="tool")
        if tool_message_count==1:
            num_tokens += 5
        elif tool_message_count>1:
            num_tokens += 24

        for message in messages:
            if message.get("role",None) != "tool":
                num_tokens += tokens_per_message
            if message.get("role", None) == "system":
                includes_system_message = True
            for key, value in message.items():
                if isinstance(value, str):
                    if key not in ["tool_call_id"]:
                        num_tokens += len(encoding.encode(value, disallowed_special=()))
                    if key == "name":
                        num_tokens += tokens_per_name
                elif isinstance(value, dict):
                    if key=="function_call":
                        num_tokens += len(encoding.encode(value.get("arguments",""), disallowed_special=()))
                        num_tokens += len(encoding.encode(value.get("name",""), disallowed_special=()))
                        num_tokens += tokens_per_name
                        if "gpt-4o" in model:
                            num_tokens += tokens_per_message
                elif isinstance(value, List):
                    for c in value:
                        if c["type"] == "text":
                            num_tokens += len(encoding.encode(c["text"], disallowed_special=()))
                        elif c["type"] == "function":
                            if isinstance(c["function"],dict):
                                func_dict = c["function"]
                                num_tokens += len(encoding.encode(func_dict.get("arguments"), disallowed_special=()))
                                num_tokens += tokens_per_message
                                num_tokens += tokens_per_name
                                if tool_message_count>1:
                                    args_json = json.loads(func_dict.get("arguments"))
                                    num_tokens += 2-2*len(args_json)
                        elif c["type"] == "image_url":
                            if isinstance(c["image_url"], dict):
                                image_url_dict = c["image_url"]
                                detail = image_url_dict.get("detail", "auto")
                                url = image_url_dict.get("url")
                            elif isinstance(c["image_url"], str):
                                detail = "auto"
                                url = c["image_url"]
                            try:
                                img_tokens = self.calculage_img_tokens(raw_img_data=url, mode=detail)
                                num_tokens += img_tokens
                                logging.info(f"LAYER: PERSISTENCE: Successfully completed image token calculation for requestid: {request_id}, transactionid: {transaction_id}. WORKERID=[{os.getpid()}]")

                            except Exception as e:
                                error_type = e.__class__.__name__
                                logging.error(f"LAYER: PERSISTENCE: An unexpected error occured during image token calculation {error_type} - [Error={str(e)}] for requestid: {request_id}, transactionid: {transaction_id}. WORKERID=[{os.getpid()}]")

        
        num_tokens += 3  # every reply is primed with <|start|>assistant<|message|>

        if functions:
            formatted_function_definitions = self._format_function_definitions(functions)
            num_tokens += len(encoding.encode(formatted_function_definitions))
            num_tokens += 9  # Additional tokens for function definition of tools
        # If there's a system message and tools are present, subtract four tokens
        if functions and includes_system_message:
            num_tokens -= 4
        # If function_choice is 'none', add one token.
        # If it's an object, add 4 + the number of tokens in the function name.
        # If it's undefined or 'auto', don't add anything.
        if function_choice == "none":
            num_tokens += 1
        elif isinstance(function_choice, dict):
            num_tokens += tokens_func_choice
            num_tokens += len(encoding.encode(function_choice["name"]))

        if tools:
            formatted_function_definitions = self._format_tool_definitions(tools)
            num_tokens += len(encoding.encode(formatted_function_definitions))
            num_tokens += 9  # Additional tokens for function definition of tools
        # If there's a system message and tools are present, subtract four tokens
        if tools and includes_system_message:
            num_tokens -= 4
        # If tool_choice is 'none', add one token.
        # If it's an object, add 4 + the number of tokens in the function name.
        # If it's undefined or 'auto', don't add anything.
        if tool_choice == "none":
            num_tokens += 1
        elif isinstance(tool_choice, dict):
            num_tokens += tokens_func_choice
            num_tokens += len(encoding.encode(tool_choice["function"]["name"]))

        logging.info(f"LAYER: PERSISTENCE: Successfully completed prompt token calculation for requestid: {request_id}, transactionid: {transaction_id}. WORKERID=[{os.getpid()}]")
        return num_tokens

    def _format_function_definitions(self, functions):
        """Formats function definitions in the format that OpenAI appears to use.
        Based on https://github.com/forestwanglin/openai-java/blob/main/jtokkit/src/main/java/xyz/felh/openai/jtokkit/utils/TikTokenUtils.java
        """
        lines = []
        lines.append("namespace functions {")
        lines.append("")
        for function in functions:
            if function_description := function.get("description"):
                lines.append(f"// {function_description}")
            function_name = function.get("name")
            parameters = function.get("parameters", {})
            properties = parameters.get("properties")
            if properties and properties.keys():
                lines.append(f"type {function_name} = (_: {{")
                formatted_object_parameters = self._format_object_parameters(parameters, 0)
                lines.append(formatted_object_parameters)
                lines.append("}) => any;")
            else:
                lines.append(f"type {function_name} = () => any;")
            lines.append("")
        lines.append("} // namespace functions")
        return "\n".join(lines)

    def _format_tool_definitions(self, tools):
        """Formats tool definitions in the format that OpenAI appears to use.
        Based on https://github.com/forestwanglin/openai-java/blob/main/jtokkit/src/main/java/xyz/felh/openai/jtokkit/utils/TikTokenUtils.java
        """
        lines = []
        lines.append("namespace functions {")
        lines.append("")
        for tool in tools:
            function = tool.get("function")
            if function_description := function.get("description"):
                lines.append(f"// {function_description}")
            function_name = function.get("name")
            parameters = function.get("parameters", {})
            properties = parameters.get("properties")
            if properties and properties.keys():
                lines.append(f"type {function_name} = (_: {{")
                formatted_object_parameters = self._format_object_parameters(parameters, 0)
                lines.append(formatted_object_parameters)
                lines.append("}) => any;")
            else:
                lines.append(f"type {function_name} = () => any;")
            lines.append("")
        lines.append("} // namespace functions")
        return "\n".join(lines)

    def _format_object_parameters(self, parameters, indent):
        properties = parameters.get("properties")
        if not properties:
            return ""
        required_params = parameters.get("required", [])
        lines = []
        for key, props in properties.items():
            description = props.get("description")
            if description:
                lines.append(f"// {description}")
            question = "?"
            if required_params and key in required_params:
                question = ""
            formatted_type = self._format_type(props, indent)
            lines.append(f"{key}{question}: {formatted_type},")
        return "\n".join([" " * max(0, indent) + line for line in lines])


    def _format_type(self, props, indent):
        type = props.get("type")
        if type == "string":
            if "enum" in props:
                return " | ".join([f'"{item}"' for item in props["enum"]])
            return "string"
        elif type == "array":
            # items is required, OpenAI throws an error if it's missing
            formatted_type = self._format_type(props['items'], indent)
            return f"{formatted_type}[]"
        elif type == "object":
            formatted_object_parameters = self._format_object_parameters(props, indent + 2)
            return f"{{\n{formatted_object_parameters}\n}}"
        elif type in ["integer", "number"]:
            if "enum" in props:
                return " | ".join([f'"{item}"' for item in props["enum"]])
            return "number"
        elif type == "boolean":
            return "boolean"
        elif type == "null":
            return "null"
        else:
            # This is a guess, as an empty string doesn't yield the expected token count
            return "any"


    def calculage_img_tokens(
        self,
        raw_img_data,
        mode: Literal["low", "high", "auto"] = "auto",
        base_tokens: int = 85,  # openai default - https://openai.com/pricing
    ):
        if mode == "low":
            return base_tokens
        elif mode == "high" or mode == "auto":
            width, height = self.get_image_dimensions(raw_img_data)
            if width>2048 or height>2048:
                aspect_ratio = width/height
                if aspect_ratio>1:
                    width, height = 2048, math.ceil(2048/aspect_ratio)
                else:
                    width, height = math.ceil(2048*aspect_ratio), 2048

            if width>=height and height>768:
                width, height = math.ceil((768/height)*width), 768
            elif height>width and width>768:
                width, height = 768, math.ceil((768/width)*height)

            tiles_width = math.ceil(width/512)
            tiles_height = math.ceil(height/512)

            total_tokens = base_tokens + 2*base_tokens*(tiles_width*tiles_height)

            return total_tokens
        
    def get_image_dimensions(self, raw_data):
        img_data = None

        # check if data is a URL by trying to parse it
        try:
            response = requests.get(raw_data)
            response.raise_for_status() # check if the request was successful
            img_data = response.content
        except Exception:
            # Data is not a URL, handle as base64
            header, encoded = raw_data.split(",",1)
            img_data = base64.b64decode(encoded)

        image_stream = BytesIO(img_data)
        image = Image.open(image_stream)
        width, height = image.size

        return width, height