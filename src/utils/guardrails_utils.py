"""
util functions to work
with Amazon Bedrock Guarail
and Gateway integration
"""

import os
import json
import logging
import copy
from typing import List
import boto3
import botocore
import botocore.exceptions


# global region config:
REGION = os.getenv("AWS_REGION")

# global client config:
CONFIG = botocore.config.Config(
    read_timeout=3600,
    region_name=REGION,
    retries=dict(total_max_attempts=5, mode="adaptive"),
)

# get logger:
logger = logging.getLogger(__name__)


async def get_paramstore_entry(param_name: str, decryption: bool = False) -> str:
    """
    function to get value from systems manager parameter store

    param_name (str) : parameter name
    decryption (bool): decryption required. default is False.
    """
    param_client = boto3.client("ssm", config=CONFIG)
    param_value = param_client.get_parameter(Name=param_name, WithDecryption=decryption)
    return param_value


# Foundation models compatible with Amazon Bedrock Guardrail as of this writing.
# Source: https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-supported.html
# this list keeps updating so please refer source document and update this map
supported_models_for_guardrail = {
    "amazon-titan-text-lite-v1:0:4k": "Titan Text G1 - Lite",
    "amazon.titan-text-lite-v1": "Titan Text G1 - Lite",
    "amazon.titan-text-express-v1:0:8k": "Titan Text G1 - Express",
    "amazon.titan-text-express-v1": "Titan Text G1 - Express",
    "ai21.j2-mid": "Jurassic-2 Mid",
    "ai21.j2-mid-v1": "Jurassic-2 Mid",
    "ai21.j2-ultra": "Jurassic-2 Ultra",
    "ai21.j2-ultra-v1:0:8k": "Jurassic-2 Ultra",
    "ai21.j2-ultra-v1": "Jurassic-2 Ultra",
    "ai21.jamba-instruct-v1:0": "Jamba-Instruct",
    "anthropic.claude-instant-v1:2:100k": "Claude Instant",
    "anthropic.claude-instant-v1": "Claude Instant",
    "anthropic.claude-v2:0:18k": "Claude",
    "anthropic.claude-v2:0:100k": "Claude",
    "anthropic.claude-v2:1:18k": "Claude",
    "anthropic.claude-v2:1:200k": "Claude",
    "anthropic.claude-v2:1": "Claude",
    "anthropic.claude-v2": "Claude",
    "anthropic.claude-3-sonnet-20240229-v1: 0: 28k": "Claude 3 Sonnet",
    "anthropic.claude-3-sonnet-20240229-v1:0:200k": "Claude 3 Sonnet",
    "anthropic.claude-3-sonnet-20240229-v1:0": "Claude 3 Sonnet",
    "anthropic.claude-3-haiku-20240307-v1:0:48k": "Claude 3 Haiku",
    "anthropic.claude-3-haiku-20240307-v1:0:200k": "Claude 3 Haiku",
    "anthropic.claude-3-haiku-20240307-v1:0": "Claude 3 Haiku",
    "cohere.command-text-v14:7:4k": "Command",
    "cohere.command-text-v14": "Command",
    "cohere.command-light-text-v14:7:4k": "Command Light",
    "cohere.command-light-text-v14": "Command Light",
    "meta.llama2-13b-chat-v1:0:4k": "Llama 2 Chat 13B",
    "meta.llama2-13b-chat-v1": "Llama 2 Chat 13B",
    "meta.11ama2-70b-chat-v1:0:4k": "Llama 2 Chat 70B",
    "meta.llama2-70b-chat-v1": "Llama 2 Chat 70B",
    "mistral.mistral-7b-instruct-v0:2": "Mistral 7B Instruct",
    "mistral.mistral-large-2402-v1:0": "Mistral Large",
}


async def check_model_guardrail_compatibility(model_id: str) -> bool:
    """
          function to check modelId compatibility
          with Amazon Bedrock Guardrail

    Args:
          model_id (str): modelId for the foundational model

    Returns:
          bool: return True if compatible else returns False
    """
    return model_id in supported_models_for_guardrail


async def get_guardrail_latest_version(guardrail_id: str) -> str:
    """
    function to get the latest version for the given guardrail_name

    Args:
    guardrail_id (str): guardrail identifier.

    Returns:
    str: guardrail version as string
    """
    # Return DRAFT if guardrail_id is empty or None
    if not guardrail_id or guardrail_id.strip() == "":
        logger.warning(f"Empty guardrail_id provided, returning DRAFT")
        return "DRAFT"
        
    latest_version = 0  # Initialize with default value
    try:
        bedrock_client = boto3.client("bedrock", config=CONFIG)
        # get guardrail:
        guardrails = bedrock_client.list_guardrails(guardrailIdentifier=guardrail_id)
        # get latest version:
        if guardrails.get("guardrails"):
            latest_version = max(
                0 if guardrail["version"] == "DRAFT" else int(guardrail["version"])
                for guardrail in guardrails["guardrails"]
            )
    except (botocore.exceptions.ClientError, Exception) as err:
        logger.error(f"Error getting guardrail version for {guardrail_id}: {err}")
        if hasattr(err, 'response') and err.response.get("Error", {}).get("Code") == "ResourceNotFoundException":
            raise ValueError(
                f"Invalid guardrail identifier value passed {guardrail_id}!"
            )
        else:
            logger.exception(err)
            # Return DRAFT on any error
            return "DRAFT"
    return "DRAFT" if latest_version == 0 else str(latest_version)


async def clean_guardrail_trace_batch(bedrock_response: dict) -> dict:
    """
    function to remove sensitive information from bedrock guardrail trace

    Args:
            bedrock_response (dict): bedrock response

    Returns:
    dict: desensitized augmented trace
    """
    clean_flag: bool = False
    org_resp = copy.deepcopy(bedrock_response)
    bedrock_guardrail_trace = bedrock_response["amazon-bedrock-trace"]["guardrail"]

    for key, value in bedrock_guardrail_trace.items():
        if key == "modelOutput":
            modeloutput = [
                json.loads(val) for val in bedrock_guardrail_trace["modelOutput"]
            ]
        if key == "outputs":
            for ele in value:
                for p_key, _value in ele.items():
                    if "sensitiveInformationPolicy" in _value:
                        clean_flag: bool = True  # if sensitive information is detected clean flag is enabled.
                        [
                            itm.pop("match")
                            for s_key, s_value in _value.items()
                            for _k, _v in _value.items()
                            for itm in _v
                        ]
                        _outputs = [{p_key: _value}]
                        _modeloutput = [
                            {
                                **ele,
                                **{
                                    "content": [
                                        {"text": "{ANONYMIZED_SENSITIVE_INFORMATION}"}
                                    ]
                                },
                            }
                            for ele in modeloutput
                        ]
    # initialize to modify sensitive content:
    bedrock_mod_trace = {
        "amazon-bedrock-trace": {
            "guardrail": org_resp["amazon-bedrock-trace"]["guardrail"]
        }
    }

    if clean_flag:
        bedrock_guardrail_trace["modelOutput"] = _modeloutput
        bedrock_guardrail_trace["outputs"] = _outputs
        bedrock_mod_trace["amazon-bedrock-trace"]["guardrail"] = bedrock_guardrail_trace

    # combine original response and bedrock_mod_trace to de-sensitize resp if it contains sensitive info:
    bedrock_guardrail_trace = {**org_resp, **bedrock_mod_trace}
    bedrock_guardrail_trace["guardrail_org_trace"] = org_resp["amazon-bedrock-trace"]

    # capture the response character length for intervened responses:
    if org_resp["amazon-bedrock-guardrailAction"] == "INTERVENED":
        try:
            org_content = org_resp["amazon-bedrock-trace"]["guardrail"]["modelOutput"]
            bedrock_guardrail_trace["guardrail_org_trace"]["char_metrics"] = dict(
                resp_char_length=sum(
                    [
                        await get_content_length(json.loads(itm)["content"])
                        for itm in org_content
                    ]
                )
            )
        except KeyError as err:
            logger.info("Guardrail intervention on Input")
            bedrock_guardrail_trace["guardrail_org_trace"]["char_metrics"] = {}
            return bedrock_guardrail_trace
        except Exception as err:
            logger.exception(f"Unknown exception: {err}")

    # capture the response character length for non-intervened responses:
    if org_resp["amazon-bedrock-guardrailAction"] == "NONE":
        bedrock_guardrail_trace["guardrail_org_trace"] = {
            "char_metrics": dict(
                resp_char_length=await get_content_length(org_resp["content"])
            )
        }

    return bedrock_guardrail_trace


async def clean_guardrail_trace_stream(bedrock_guardrail_trace: dict) -> dict:
    """
    function to remove sensitive information from bedrock streaming response

    Args:
    bedrock_guardrail_trace (dict): guardrail trace

    Returns:
    dict: desensitized augemented trace
    """
    clean_flag: bool = False
    org_resp = copy.deepcopy(bedrock_guardrail_trace)
    # capture resp char length for non-INTERVENED model responses:
    if "delta" in org_resp:
        if (
            "text" in org_resp["delta"]
            and org_resp["amazon-bedrock-guardrailAction"] == "NONE"
        ):
            org_resp["guardrail_ong_trace"] = {
                "char_metrics": dict(resp_char_length=len(org_resp["delta"]["text"]))
            }
    if (
        bedrock_guardrail_trace["type"] == "message_stop"
        and bedrock_guardrail_trace["amazon-bedrock-guardrailAction"] == "INTERVENED"
    ):
        try:
            modeloutput = bedrock_guardrail_trace["amazon-bedrock-trace"]["guardrail"][
                "modelOutput"
            ]
        except KeyError:  # for blocked input stream there wont be modelOutput thus key error returns the canary response:
            logger.info("Guardrail intervention on Input")
            bedrock_guardrail_trace["guardrail_ong_trace"] = dict(char_metrics={})
            return bedrock_guardrail_trace
        except Exception as err:
            logger.exception(f"Unknown exception: {err}")

        outputs = bedrock_guardrail_trace["amazon-bedrock-trace"]["guardrail"][
            "outputs"
        ]

        for ele in outputs:
            for key, value in ele.items():
                if "sensitiveInformationPolicy" in value:
                    clean_flag: bool = True
                    [
                        _v.pop("match")
                        for _key, _value in value.items()
                        for itm_k, itm_v in _value.items()
                        for _v in itm_v
                        if itm_k == "piiEntities"
                    ]
                    _outputs = [{key: value}]
                    _modeloutput = [
                        {
                            **json.loads(ele),
                            **{"delta": {"text": "{ANONYMIZED_SENSITIVE_INFORMATION}"}},
                        }
                        for ele in modeloutput
                    ]

        # capture the original guardrail trace for audit:
        bedrock_guardrail_trace["guardrail_ong_trace"] = org_resp[
            "amazon-bedrock-trace"
        ]

        # capture response char length from trace:
        bedrock_guardrail_trace["guardrail_org_trace"]["char_metrics"] = dict(
            resp_char_length=sum(
                [
                    len(json.loads(itm)["delta"]["text"])
                    for itm in org_resp["amazon-bedrock-trace"]["guardrail"][
                        "modelOutput"
                    ]
                ]
            )
        )

        if clean_flag:
            bedrock_guardrail_trace["amazon-bedrock-trace"]["guardrail"][
                "modelOutput"
            ] = _modeloutput
            bedrock_guardrail_trace["amazon-bedrock-trace"]["guardrail"]["outputs"] = (
                _outputs
            )
            return bedrock_guardrail_trace
        else:
            return org_resp
    else:
        return org_resp


async def get_content_length(content: List[dict]) -> int:
    """
    function to get the content length

    Args:
    content (List[dict]): content

    Returns:
    int: content length
    """
    char_len = 0
    for itm in content:
        char_len += len(itm.get("text")) if itm.get("text") else 0
    return char_len
