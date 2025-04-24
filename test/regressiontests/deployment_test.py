
from datetime import datetime, timezone
import yaml
import urllib3
import asyncio
import aiohttp
import uuid
import io
import logging
import base64
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

"""This script runs regression tests for all the environments specified in the DEPLOYMENT_MAP
The script requires:
1. yaml files named by "env".yaml for each environment.
2. apitokens for all envs as environment variables. Refer env_var.sh to know the variable names
"""

logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(message)s',
    handlers=[
        logging.FileHandler("regression.log")
    ]
)

#apitoken = os.environ.get("GATEWAY_TOKEN")
apitoken = "af88ae55-ae1d-4b5d-aa8c-ec31cd78c323"

def read_positive_regression_test_config():
    with open(f"deployment_test_config.yaml", "r") as f:
        config = yaml.safe_load(f)
        return config

def encode_image(image_path):
    """
    Encode an image file to base64 string.
    
    Args:
        image_path (str): Path to the image file
        
    Returns:
        str: Base64 encoded string of the image

    """
    try:
        image_bytes = io.BytesIO()
        # Read and encode the image
        with open(image_path, "rb") as image:
            encoded_string = base64.b64encode(image.read()).decode()
            
        return encoded_string
        
    except Exception as e:
        raise IOError(f"Error encoding image: {str(e)}")

async def get_event():
    test_config = read_positive_regression_test_config()
    appid = test_config['appid']
    async with aiohttp.ClientSession() as session:
        for test_name in test_config['positiveTests']:
            request_payload = test_config[test_name]['request_payload']
            requestid = uuid.uuid4().hex
            request_datetime = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%S%z')
            request_payload.update({'requestid': requestid, 'requestdatetime' : request_datetime})
            gateway_header = {"appid": appid, "apitoken": apitoken}
            url = test_config[test_name]["url"]
            if "amazon-titan-embed-image-v1-test" in test_name:
                input_image = test_config[test_name]["request_payload"]["requestbody"]["body"]["inputImage"]
                test_config[test_name]["request_payload"]["requestbody"]["body"]["inputImage"] = encode_image(input_image)
            try:
                async with session.post(url, json=request_payload, headers=gateway_header, ssl=False) as response:
                    if response.status in [200]:
                        yield f"{test_name}:{response.status}"
                    else:
                        yield f"{test_name}:{response.status}"
                    logging.info(f"{test_name}:{response.status}")
            except Exception as e:
                yield f"exception encountered {str(e)} with response"


async def main():
    async for event in get_event():
        print(event)
    
asyncio.run(main())
