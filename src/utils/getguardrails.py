import boto3
import botocore
import logging
import json
from typing import Optional
from src.controllers.gatewayconfig import GatewayConfig


async def get_secret_value(secret_id: str) -> str:
    """
    Function to retrieve secret value from AWS Secrets Manager

    Args:
                    secret_id (str): secret id to retrieve

    Returns:
                    str: secret value as string
    """
    try:
        client = boto3.client(
            "secretsmanager", region_name=GatewayConfig.get("deployment_region")
        )
        response = client.get_secret_value(SecretId=secret_id)
        return response["SecretString"]
    except (botocore.exceptions.ClientError, Exception) as err:
        if err.response["Error"]["Code"] == "ResourceNotFoundException":
            logging.error(f"The requested secret {secret_id} was not found!")
        else:
            logging.error(f"Error retrieving secret: {err}")


async def get_guardrailid(secret_id: str,  strength: Optional[str] = 'high') -> str:
    """
    Function to get guardrail id using secret_id

    Args:
                    secret_id (str): secret id to retrieve
                    strength (str): strength of the guardrail
                    (high, medium or low). Default is high

    Returns:
                    str: guardrail id
    """
    arn = json.loads(get_secret_value(secret_id))[strength]
    return arn.split("/")[-1]


# sourced from AWS documentation: https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-supported.html
supported_models_for_guardrail = {
    "amazon.titan-text-lite-v1:0:4k": "Titan Text G1 - Lite",
    "amazon.titan-text-lite-v1": "Titan Text G1 - Lite",
    "amazon.titan-text-express-v1:0:8k": "Titan Text G1 - Express",
    "amazon.titan-text-express-v1": "Titan Text G1 - Express",
    "ai21.j2-mid": "Jurassic-2 Mid",
    "ai21.j2-ultra-v1:0:8k": "Jurassic-2 Ultra",
    "ai21.j2-ultra-v1": "Jurassic-2 Ultra",
    "anthropic.claude-instant-v1:2:100k": "Claude Instant",
    "anthropic.claude-instant-v1": "Claude Instant",
    "anthropic.claude-v2:0:18k": "Claude",
    "anthropic.claude-v2:0:100k": "Claude",
    "anthropic.claude-v2:1:18k": "Claude",
    "anthropic.claude-v2:1:200k": "Claude",
    "anthropic.claude-v2:1": "Claude",
    "anthropic.claude-v2": "Claude",
    "anthropic.claude-3-sonnet-20240229-v1:0:28k": "Claude 3 Sonnet",
    "anthropic.claude-3-sonnet-20240229-v1:0:200k": "Claude 3 Sonnet",
    "anthropic.claude-3-sonnet-20240229-v1:0": "Claude 3 Sonnet",
    "anthropic.claude-3-haiku-20240307-v1:0:48k": "Claude 3 Haiku",
    "anthropic.claude-3-haiku-20240307-v1:0:200k": "Claude 3 Haiku",
    "anthropic.claude-3-haiku-20240307-v1:0": "Claude 3 Haiku",
    "cohere.command-text-v14:7:4k": "Command",
    "cohere.command-text-v14": "Command",
    "meta.llama2-13b-chat-v1:0:4k": "Llama 2 Chat 13B",
    "meta.llama2-13b-chat-v1": "Llama 2 Chat 13B",
    "meta.llama2-70b-chat-v1:0:4k": "Llama 2 Chat 70B",
    "meta.llama2-70b-chat-v1": "Llama 2 Chat 70B",
}


async def check_model_guardrail_compatibility(model_id: str) -> bool:
    """
    function to check model guardrail compatibility

    Args:
                    model_id (str): modelId of the foundational model
                    used on amazon bedrock

    Returns:
                    bool: returns true if the model is compatible with guardrail
                    otherwise returns false
    """
    return model_id in supported_models_for_guardrail


async def get_guardrail_latest_version(guardrail_id: str) -> str:
    """
    Function to get the latest version of a guardrail from Amazon Bedrock

    Args:
        guardrail_id (str): The identifier of the guardrail

    Returns:
        str: The latest version of the guardrail, or None if an error occurs
    """
    try:
        bedrock_client = boto3.client(
            "bedrock", 
            region_name=GatewayConfig.get("deployment_region")
        )
        
        guardrails = bedrock_client.list_guardrails(guardrailIdentifier=guardrail_id)

        latest_version = max(
            [
                0 if guardrail["version"] == "DRAFT" else int(guardrail["version"])
                for guardrail in guardrails["guardrails"]
            ]
        )
    
    except botocore.exceptions.ClientError as err:
        if err.response['Error']['Code'] == 'ResourceNotFoundException':
            logging.error(f"The requested guardrail {guardrail_id} was not found!")
        else:
            logging.error(f"Error retrieving guardrail version: {err}")
    return "DRAFT" if latest_version == 0 else str(latest_version)
