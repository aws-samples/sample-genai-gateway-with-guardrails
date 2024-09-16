from datetime import datetime
from typing import Union, List, Optional
from uuid import UUID
from src.controllers.gatewayconfig import GatewayConfig
from pydantic import BaseModel, validator

apiformat = GatewayConfig.get("apiformat")

# Include all essential qualifiers for a request as per business needs. This class defines the structure of the incoming requests to the Gateway
class Payload(BaseModel):
    requestid: str
    requestdatetime: Optional[str] # If not provided, transaction date will be taken as requestdatetime
    appid: str
    userid: str
    costcenter:str
    provider:str
    apicontext:Optional[str]  #Not required for Bedrock models
    requestbody:dict
 

    @validator('requestid')
    def id_validator(cls, value: str) -> str:
        try:
            UUID(value)
        except ValueError:
            raise ValueError(f"Invalid UUID, requestid should be a valid UUID, received {value}")    
        return value

    @validator('requestdatetime')
    def datetime_validator(cls, value: str, values) -> str:
        try:
            datetime.strptime(value, '%Y-%m-%dT%H:%M:%S%z')
        except ValueError:
            raise ValueError(f"Invalid datetime, requestdatetime should be a valid datetime, received {value}")
        return value
    
    @validator('provider')
    def provider_validator(cls, value: str) -> str:
        if value not in GatewayConfig.get('allowedProviders'):
            raise ValueError(f"Invalid provider, received {value}")
        return value
    
    @validator('requestbody')
    def requestbody_validator(cls, value: dict, values) -> str:
        if apiformat=="openai":
        # if values.get('provider') == 'openai': # or values.get('provider') == 'anthropic': - Need to explore if we want to validate payload similar to openai since anthropic now has messages api in use
            if "messages" not in value.keys() and ("input" not in value.keys()):
                raise ValueError(f"Missing messages in requestbody, received {value}")
        elif values.get('provider') == 'amazon-bedrock':
            if "body" not in value.keys():
                raise ValueError(f"Missing body in requestbody, received {value}")
        if "model" not in value.keys():
            raise ValueError(f"Missing model in requestbody, received {value}")
        if not any(value['model'].startswith(allowedmodel) for allowedmodel in GatewayConfig.get('allowedModels')):
            raise ValueError(f"Invalid model, requestbody should contain a valid model, received {value}")
        return value
    
def validate_payload(payload: Payload) -> Payload:
    return payload    