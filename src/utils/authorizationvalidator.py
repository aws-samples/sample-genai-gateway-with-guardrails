from src.controllers.gatewayconfig import GatewayConfig
from cachetools.func import ttl_cache
import time
import boto3
from src.utils.gatewaylogger import Glogger
from fastapi import HTTPException
import json
from botocore.exceptions import ClientError
import os
from src.controllers.gatewayconfig import GatewayConfig

secretsConf = GatewayConfig.get("authorizationconf")


@ttl_cache(ttl=60)
def fetch_authorized_apps():
    """
    Fetches the authorized apps from the secrets manager and ensures the appid matches the token provided
    Returns:
        list: returns the list of authorized apps
    """
    session = boto3.session.Session()

    print("AWS_ACCESS_KEY_ID: ", os.environ.get("AWS_ACCESS_KEY_ID"))
    print("AWS_SECRET_ACCESS_KEY: ", os.environ.get("AWS_SECRET_ACCESS_KEY"))
    client = session.client(
                            service_name='secretsmanager',
                            region_name=GatewayConfig.get("deployment_region"), 
                            # aws_access_key_id=os.environ.get("AWS_ACCESS_KEY_ID"), 
                            # aws_secret_access_key=os.environ.get("AWS_SECRET_ACCESS_KEY"), 
                            # aws_session_token=os.environ.get("AWS_SESSION_TOKEN")
    )
    try:
        Glogger.log("Fetching authorized apps from secrets manager")
        get_secret_value_response = client.get_secret_value(SecretId=secretsConf["genaigateway_access_list"])
    except ClientError as e:
        Glogger.log(f"ERROR: {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
    secretmap = json.loads(get_secret_value_response['SecretString'])
    return secretmap


def validate_authorization(appid: str, secret: str):
    start_time = time.perf_counter()
    approvedapplst = fetch_authorized_apps()
    end_time = time.perf_counter()
    authorized = False
    for k,v in approvedapplst.items():
        if k == appid and v == secret:
            authorized = True
            break
        else:
            continue
    if authorized:
        Glogger.log(f"{appid} Authorized")
    else: 
        Glogger.log(f"{appid} Unauthorized, please ensure the header has apitoken corresponding to the appid provided") 
    return authorized   
