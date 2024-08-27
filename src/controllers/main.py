import os
import traceback
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError
from src.controllers.orchestrator import GenAIOrchestrator
import logging
import requests
import boto3
import json
from src.controllers.gatewayconfig import GatewayConfig 
from src.utils.authorizationvalidator import validate_authorization
from src.utils.payloadschema import Payload, validate_payload
from src.utils.gatewaylogger import Glogger


app = FastAPI()
gateway_conf = GatewayConfig.load_config()
Glogger.log("Gateway Configurations are loaded successfully --> {gateway_conf}")
orchestrator = GenAIOrchestrator()


async def validate_headers(appid: str = Header(), apitoken: str=Header()):
    authorized = validate_authorization(appid, apitoken)
    if authorized:
        Glogger.log(f"{appid} Authorization check succeeded. Worker ID [{os.getpid()}]")
    else:
        raise PermissionError(f"Invalid header values for appid={appid}. Unauthorized. Ensure you use the right appid and apitoken. Worker ID [{os.getpid()}]")
    
@app.exception_handler(PermissionError)
async def permission_error_handler(request, exc):
    Glogger.log(f"Permission Error: {exc}. Worker ID [{os.getpid()}]")
    print(f"Permission Error: {exc}. Worker ID [{os.getpid()}]")
    return JSONResponse(
        status_code=401,
        content={"message": str(exc)},
    )    

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    Glogger.log(f"HTTP Exception: {exc}. Worker ID [{os.getpid()}]")
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": str(exc)},
    )
    
@app.exception_handler(ValueError)
async def value_error_handler(request, exc):
    Glogger.log(f"Value Error: {exc}. Worker ID [{os.getpid()}]")
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": str(exc)},
    )
    
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    Glogger.log(f"Validation Exception: {exc}. Worker ID [{os.getpid()}]")
    return JSONResponse(
        status_code=400,
        content={"message": str(exc)},
    )
    
@app.post("/streamprocess")
async def get_stream_process(authorized=Depends(validate_headers),
                        payload: Payload = Depends(validate_payload)):
    Glogger.log(f"Received /streamprocess request {payload}. Worker ID [{os.getpid()}]")
    if payload.provider == 'openai' and payload.requestbody.get("stream") is not True:
        raise ValueError("For /streamprocess endpoint, 'stream' should be True")
    return StreamingResponse(orchestrator.async_streaming(payload), media_type="application/x-ndjson")


@app.post("/process")
async def get_stream_process(authorized=Depends(validate_headers),
                        payload: Payload = Depends(validate_payload)):
    Glogger.log(f"Received /process request. Worker ID [{os.getpid()}]")
    return await orchestrator.async_nonstreaming(payload)

@app.post("/embed")
async def get_embedding(authorized=Depends(validate_headers),
                        payload: Payload = Depends(validate_payload)):
    Glogger.log(f"Received /embed request. Worker ID [{os.getpid()}]")
    return await orchestrator.async_embedding(payload)
    
@app.post("/checkpersistence")
async def checkpersistence(authorized=Depends(validate_headers)):
    logging.info("Checking persistence is WIP. Worker ID [{os.getpid()}]")
    return 


@app.get("/healthz")
def get_health():
    return JSONResponse(status_code=200, content={"message": "OK"})

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
