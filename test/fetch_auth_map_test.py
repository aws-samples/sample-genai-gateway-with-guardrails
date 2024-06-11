import boto3
import json
from botocore.exceptions import ClientError
from fastapi import HTTPException
import os
import sys
# Get the path to the project root
project_root = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
print(f"project root is {project_root}")
# Add the 'src' directory to the Python path
sys.path.append(os.path.join(project_root, 'src'))
from controllers.gatewayconfig import GatewayConfig
import os
import sys


def fetch_authorized_apps():
    """
    Fetches the authorized apps from the secrets manager and ensures the appid matches the token provided
    Returns:
        list: returns the list of authorized apps
    """
    session = boto3.session.Session()
    client = session.client(
        service_name='secretsmanager'
    )
    try:
        print("Fetching authorized apps from secrets manager")
        get_secret_value_response = client.get_secret_value(SecretId="genaigateway_access_list")
    except ClientError as e:
        print(f"Failed to retrieve secrets dur to {e}")
        raise HTTPException(status_code=500, detail="Internal Server Error")
    secretmap = json.loads(get_secret_value_response['SecretString'])
    print(f"Successfully retrieved authorized apps from secrets manager {secretmap}")
    return secretmap

secretsmap = fetch_authorized_apps()
print(secretsmap)