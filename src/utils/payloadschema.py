from datetime import datetime
from typing import Union, List, Optional
from uuid import UUID

from pydantic import BaseModel, validator

class Payload(BaseModel):
    requestid: str
    requestdatetime: Optional[str] # If not provided, transaction date will be taken as requestdatetime
    appid: str
    userid: str
    costcenter:str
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
            datetime.strptime(value, '%Y-%m-%d %H:%M:%S')
        except ValueError:
            raise ValueError(f"Invalid datetime, requestdatetime should be a valid datetime, received {value}"
        return value