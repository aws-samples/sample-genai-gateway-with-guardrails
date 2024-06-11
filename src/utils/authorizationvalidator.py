from src.controllers.gatewayconfig import GatewayConfig
from cachetools.func import ttl_cache
import time
import boto3
import logging
from fastapi import HTTPException
import json
import botocore.exceptions import ClientError

secretsConf = GatewayConfig.get("accessvalidationconf")


@ttl_cache(ttl=60)
def fetch_authorized_apps():
    """
    Fetches the authorized apps from the secrets manager and ensures the appid matches the token provided
    Returns:
        list: returns the list of authorized apps
    """
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager',
        region_name=secretsConf["region"]
    )
    try:
        logging.info("Fetching authorized apps from secrets manager")
        get_secret_value_response = client.get_secret_value(SecretId=secretsConf["genaigateway_access_list"])
    except ClientError as e:
        logging.error(e)
        raise HTTPException(status_code=500, detail="Internal Server Error")
    secretmap = json.loads(get_secret_value_response['SecretString'])
    return secretmap


def validate_authorization(appid: str, secret: str):
    start_time = time.perf_counter()
    approvedapplst = fetch_authorized_apps()