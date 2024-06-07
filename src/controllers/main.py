import os
import traceback
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.responses import JSONResponse, StreamingResponse
from fastapi.exceptions import RequestValidationError
import src.controllers.orchestrator import GenAIOrchestrator
import logging
import requests
import boto3
import json
import yaml



    
app = FastAPI()
appconf = read_config_file(os.path.join(os.path.dirname(__file__), '../config/gateway.yaml'))
orchestrator = GenAIOrchestrator(appconf)

async def validate_headers(appid: str = Header(), apitoken: str=Header()):
    authorized = validate_authorization(appid, apitoken)
    if authorized:
        logging.info(f"{appid} Authorized")
    else:
        raise PermissionError(f"Invalid header values for appid={appid}. Unauthorized. Ensure you use the right appid and apitoken")
    
@app.exception_handler(PermissionError)
async def permission_error_handler(request, exc):
    logging.error(f"Permission Error: {exc}")
    return JSONResponse(
        status_code=401,
        content={"message": str(exc)},
    )    

@app.exception_handler(HTTPException)
async def http_exception_handler(request, exc):
    logging.error(f"HTTP Exception: {exc}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"message": str(exc)},
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    logging.error(f"Validation Exception: {exc}")
    return JSONResponse(
        status_code=400,
        content={"message": str(exc)},
    )
    
@app.post("/streamprocess")
async def get_stream_process(authorized=Depends(validate_headers),
                        payload: Payload = Depends(validate_payload)):
    await validate_headers(appid, apitoken)
    return await orchestrator.streamprocess(requestid)

@app.post("/embed")
async def get_embedding(authorized=Depends(validate_headers),
                        payload: Payload = Depends(validate_payload)):
    await validate_headers(appid, apitoken)
    return await orchestrator.embedding(payload)
    