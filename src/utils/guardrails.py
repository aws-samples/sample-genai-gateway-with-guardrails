"""
Util function to apply
guardrails for both 
Azure openai and Amazon
bedrock models
"""

import os
import logging
import copy
from typing import Tuple, Optional
import boto3
import botocore
import botocore.exceptions

# global REGION config:
REGION = os.environ.get("AWS_REGION")

# global client config:
CONFIG = botocore.config.Config(read_timeout=3600, region_name=REGION)

# get logger:
logger = logging.getLogger(__name__)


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
            content=[{"text":{
                        "text": self.prompt}
                      }
                    ]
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
