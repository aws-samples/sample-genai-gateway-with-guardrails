"""
Util function to apply
guardrails for both
Azure openai and Amazon
bedrock models
"""

import os
import logging
import json
import copy
from typing import Tuple, Optional
import boto3
import botocore
import botocore.exceptions
from src.controllers.gatewayconfig import GatewayConfig
from src.utils.guardrails_utils import get_guardrail_latest_version

# global REGION config:
REGION = os.environ.get("AWS_REGION")

# global client config:
CONFIG = botocore.config.Config(
    read_timeout=3600,
    region_name=REGION,
    retries=dict(total_max_attempts=5, mode="adaptive"),
)

# get logger:
logger = logging.getLogger(__name__)

guardrail_dict = GatewayConfig.get("GuardrailConfig")
logger.info(f"Guardrail config loaded: {guardrail_dict}")

# Handle potential double JSON encoding from environment variables
try:
    guardrailpii_id_raw = guardrail_dict.get("guardrailpii_id")
    logger.info(f"Raw guardrailpii_id: {guardrailpii_id_raw} (type: {type(guardrailpii_id_raw)})")
    
    if isinstance(guardrailpii_id_raw, str):
        # Try to parse as JSON
        try:
            guardrailpii_id_dict = json.loads(guardrailpii_id_raw)
        except json.JSONDecodeError:
            # If JSON parsing fails, treat as a single guardrail ID
            guardrailpii_id_dict = {"high": guardrailpii_id_raw, "medium": guardrailpii_id_raw, "low": guardrailpii_id_raw}
    else:
        guardrailpii_id_dict = guardrailpii_id_raw or {}
        
    logger.info(f"Parsed guardrailpii_id_dict: {guardrailpii_id_dict}")
except Exception as e:
    logger.error(f"Failed to parse guardrailpii_id: {e}")
    guardrailpii_id_dict = {}

try:
    guardrailother_id_raw = guardrail_dict.get("guardrailother_id")
    logger.info(f"Raw guardrailother_id: {guardrailother_id_raw} (type: {type(guardrailother_id_raw)})")
    
    if isinstance(guardrailother_id_raw, str):
        # Try to parse as JSON
        try:
            guardrailother_id_dict = json.loads(guardrailother_id_raw)
        except json.JSONDecodeError:
            # If JSON parsing fails, treat as a single guardrail ID
            guardrailother_id_dict = {"high": guardrailother_id_raw, "medium": guardrailother_id_raw, "low": guardrailother_id_raw}
    else:
        guardrailother_id_dict = guardrailother_id_raw or {}
        
    logger.info(f"Parsed guardrailother_id_dict: {guardrailother_id_dict}")
except Exception as e:
    logger.error(f"Failed to parse guardrailother_id: {e}")
    guardrailother_id_dict = {}


class ApplyGuardrail:
    def __init__(
        self,
        prompt: str,
        provider: str,
        guardrail_id: str,
        guardrail_version: Optional[str] = "DRAFT",
    ):
        self.prompt = prompt
        self.provider = provider
        self.guardrail_id = guardrail_id
        self.client = boto3.client("bedrock-runtime", config=CONFIG)
        self.guardrail_version = guardrail_version

    def _apply_guardrail(self) -> str | None:
        """
        method to apply guardrail on
        prompt passed to the class

        Returns:
            str|None: guardrailed response
        """
        return self.client.apply_guardrail(
            guardrailIdentifier=self.guardrail_id,
            guardrailVersion=self.guardrail_version,
            source=self.source,
            content=[{"text": {"text": self.prompt}}],
        )

    async def remove_sensitive_info(self, piiEntities: list[dict]) -> list[dict]:
        """
        method to remove sensitive
        information from guardrail
        response

        Args:
            piiEntities (list[dict]): if sensitive information
            was intervened by guardrail

        Returns:
            list[dict]: de-sensitized piiEntities
        """
        result = []
        for ele in piiEntities:
            ele.pop("match")
            result.append(ele)
        return result

    async def check_blocked_input(self, assessment_topics: dict) -> bool:
        """
        check guardrail response
        for blocked content

        Args:
            assessment_topics (dict): topics
            to be assessed

        Returns:
            bool: return True if blocked
            else returns False
        """
        # iterate assessment:
        for ele in assessment_topics:
            for key, value in ele.items():
                if isinstance(value, dict):
                    for topic, content in value.items():
                        if any(
                            val in itm.values()
                            for itm in content
                            for val in ["DENY", "BLOCKED"]
                        ):
                            return True
        return False

    async def clean_assessment(
        self, source: str
    ) -> Tuple[str | dict, str | dict | None, bool]:
        self.source = source.upper()
        self.blocked_content_flag: bool = False
        assert self.source in [
            "INPUT",
            "OUTPUT",
        ], f"source can be either INPUT or OUTPUT. {source} was provided!"
        guardrail_resp = self._apply_guardrail()
        if guardrail_resp["action"] == "NONE":
            return self.prompt, guardrail_resp, self.blocked_content_flag
        else:
            # in case of intervention return the reason:
            guardrail_resp.pop("ResponseMetadata")
            original_resp = copy.deepcopy(guardrail_resp)
            # check input/output violated DENY topics:
            self.blocked_content_flag = await self.check_blocked_input(
                guardrail_resp["assessments"]
            )
            if self.blocked_content_flag:
                return original_resp, guardrail_resp, self.blocked_content_flag
            # we keep this info to persist in S3
            # check for sensitive info and remove PII in entities:
            # modified_assessments=[]
            # for ele in guardrail_resp['assessments']:
            #  for key, value in ele.items():
            # if key=='sensitiveInformationPolicy':
            # modified_pii_entities = await self.remove_sensitive_info(value['piiEntities'])
            # modified_assessments.append({'sensitiveInformationPolicy': ('piiEntities':modified_pii_entities}})
            # else:
            # modified_assessments.append({key: value})
            # guardrail_resp['assessments']=modified_assessments
            return original_resp, guardrail_resp, self.blocked_content_flag


class GuardrailGenerator:
    def __init__(self, request_body, meta_dict):
        self.request_body = request_body
        self.meta_dict = meta_dict
        self.guardrail_strength = self.request_body.get("guardrail_strength", "high")
        self.messages_str = str(
            self.request_body.get("messages")
            or self.request_body.get("input")
            or self.request_body.get("body").get("messages")
            or self.request_body.get("body").get("prompt")
            or self.request_body.get("body").get("inputText")
        )
        self.guardrail_assessment = []
        self.meta_dict["guardrail_id"] = []
        self.meta_dict["guardrail_action"] = []
        self.guardrail_blocked_message = None

    async def guardrail_process(
        self,
        guardrail_type: str,
        source: str,
        guardrailed_content: Optional[str] = None,
    ):
        """
        process content through a guardrail system.

        Args:
            guardrail_type (str): The type of guardrail to apply.
            source (str): input or output.
            guardrailed_content (str, optional): Pre-processed content that has already gone
                                                through some form of guardrail. Defaults to None.
        Returns:
            guardrailed_content (str): The content after applying the guardrail.
            request_blocked_flag (bool): Indicates whether the request was blocked by the guardrail.
        Raises:
            Exception: Any unexpected errors during the guardrail process are logged and re-raised.
        """
        try:
            if guardrail_type == "pii":
                # Handle case where guardrailpii_id_dict might be a string
                if isinstance(guardrailpii_id_dict, dict):
                    guardrail_id = guardrailpii_id_dict.get(self.guardrail_strength, list(guardrailpii_id_dict.values())[0] if guardrailpii_id_dict else "")
                else:
                    guardrail_id = guardrailpii_id_dict or ""  # Use as single ID
                prompt = self.messages_str
            else:
                # Handle case where guardrailother_id_dict might be a string
                if isinstance(guardrailother_id_dict, dict):
                    guardrail_id = guardrailother_id_dict.get(self.guardrail_strength, list(guardrailother_id_dict.values())[0] if guardrailother_id_dict else "")
                else:
                    guardrail_id = guardrailother_id_dict or ""  # Use as single ID
                prompt = guardrailed_content
                
            # Skip guardrail processing if no valid ID
            if not guardrail_id or guardrail_id.strip() == "":
                logger.warning(f"No valid guardrail ID for {guardrail_type}, skipping guardrail processing")
                return guardrailed_content or self.messages_str, False
                
            self.meta_dict["guardrail_id"].append(guardrail_id)

            guardrail_version = await get_guardrail_latest_version(
                guardrail_id=guardrail_id
            )

            guardrail = ApplyGuardrail(
                prompt=prompt,
                provider=self.meta_dict.get("provider"),
                guardrail_id=guardrail_id,
                guardrail_version=guardrail_version,
            )

            (
                org_content,
                mod_content,
                request_blocked_flag,
            ) = await guardrail.clean_assessment(source=source)

            self.guardrail_assessment += mod_content["assessments"]
            self.meta_dict["guardrail_action"] += list(
                (mod_content["assessments"][0]).keys()
            )

            if request_blocked_flag:
                self.guardrail_blocked_message = json.dumps(mod_content)
                guardrailed_content = self.guardrail_blocked_message

            else:
                guardrailed_content = (
                    mod_content["outputs"][0]["text"]
                    if mod_content["outputs"] != []
                    else org_content
                )

            return guardrailed_content, request_blocked_flag
        except Exception as e:
            error_type = e.__class__.__name__
            logger.error(
                f"Error in guardrail process: {error_type}. Details: {str(e)}",
                exc_info=True,
            )
            # Return original content and no blocking if guardrail fails
            return guardrailed_content or self.messages_str, False
