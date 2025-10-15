import json
import uuid
import aiohttp
import asyncio
from datetime import datetime, timezone
import os
import boto3
import boto3

def get_alb_dns_name():
    """Get ALB DNS name from AWS"""
    try:
        elbv2 = boto3.client('elbv2')
        response = elbv2.describe_load_balancers()
        
        for lb in response['LoadBalancers']:
            if 'genai-gateway' in lb['LoadBalancerName']:
                print(f"Found ALB: {lb['LoadBalancerName']} -> {lb['DNSName']}")
                return lb['DNSName']
        
        print("No GenAI Gateway ALB found")
        return None
    except Exception as e:
        print(f"Error getting ALB DNS: {e}")
        return None

# route for the gateway endpoint
route = "process"  # "streamprocess" #"embed" #

# Get ALB DNS dynamically
alb_dns = get_alb_dns_name()
if alb_dns:
    url = f"https://{alb_dns}/{route}"
    print(f"Using ALB URL: {url}")
else:
    # Fallback to localhost for local testing
    url = f"https://0.0.0.0:9000/{route}"
    print(f"Using localhost URL: {url}")

appid = "admin"
apitoken = os.environ.get("GATEWAY_TOKEN")


# MODEL_TO_TEST = "amazon.titan-embed-text-v1"
# MODEL_TO_TEST = "amazon.titan-text-express-v1"
# MODEL_TO_TEST = "meta.llama3-70b-instruct-v1:0"
# MODEL_TO_TEST = "meta.llama2-13b-chat-v1"
MODEL_TO_TEST = "anthropic.claude-3-sonnet-20240229-v1:0"
# MODEL_TO_TEST = "anthropic.claude-3-haiku-20240307-v1:0"
# MODEL_TO_TEST = "anthropic.claude-v2:1"
# MODEL_TO_TEST = "anthropic.claude-3-opus-20240229-v1:0"  --- Not available


user_prompt = "what is duck typing?"
system_prompt = "You are programming expert"
number_of_tests = 1


def get_prompt():
    payload = None
    if MODEL_TO_TEST.startswith("amazon.titan-text"):
        payload = {
            "inputText": user_prompt,
            "textGenerationConfig": {
                "temperature": 0.7,
                "topP": 0.5,
                "maxTokenCount": 200,
                "stopSequences": [],
            },
        }
    elif MODEL_TO_TEST.startswith("amazon.titan-embed"):
        payload = {"inputText": user_prompt}
    elif MODEL_TO_TEST.startswith("meta.llama"):
        payload = {
            "prompt": user_prompt,
            "max_gen_len": 20,
            "temperature": 0.7,
            # "top_p": 0.5
        }
    elif MODEL_TO_TEST.startswith("anthropic.claude-v2"):
        payload = {
            "prompt": f"Human:{user_prompt} Assistant:",
            "max_tokens_to_sample": 20,
            "temperature": 0.7,
        }
    elif MODEL_TO_TEST.startswith("anthropic.claude-3"):
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 20,
            "system": system_prompt,
            "messages": [{"role": "user", "content": user_prompt}],
            # "temperature": 0.7
        }

    return payload


def generate_payload(request_number):
    request_id = uuid.uuid4().hex
    request_datetime = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z")
    print(f"{request_number}: Request id {request_id} generated")
    payload = get_prompt()
    apicontext = "chatcompletions" if ("process" in route) else "embeddings"
    print(f"Sending request {payload} to {MODEL_TO_TEST} endpoint {url}")
    gw_request = {
        "requestid": request_id,
        "requestdatetime": request_datetime,
        "appid": appid,
        "userid": "krishgk",
        "costcenter": "proserve",
        "provider": "amazon-bedrock",
        "apicontext": apicontext,
        "requestbody": {
            "model": MODEL_TO_TEST,
            "body": payload,
            "accept": "application/json",
            "contentType": "application/json",
        },
    }
    return gw_request


async def get_event():
    gateway_headers = {"appid": appid, "apitoken": apitoken}
    print(gateway_headers)
    conn = aiohttp.TCPConnector(limit=0, ttl_dns_cache=300, ssl=False)
    async with aiohttp.ClientSession(connector=conn, trust_env=True) as session:
        for i in range(number_of_tests):
            gw_request = generate_payload(i)
            with open("example_payload.json", "w") as fp:
                fp.write(json.dumps(gw_request))
            async with session.post(
                url, headers=gateway_headers, json=gw_request
            ) as response:
                print(f"Response status {response.status}")
                if response.status == 200:
                    if route == "streamprocess":
                        with open("example_resp_chunk.json", "w") as fp:
                            while True:
                                chunk = await response.content.readline()
                                if not chunk:
                                    break
                                chunk_obj = json.loads(chunk.decode("utf-8"))
                                obj = json.loads(chunk_obj.get("responsebody"))
                                yield obj
                                fp.write(json.dumps(chunk_obj))
                    else:  # process or embed
                        result = await response.json()
                        with open("example_resp.json", "w") as fp:
                            fp.write(json.dumps(result))
                        print(f"Response {i}: {result.get('responsebody')}")
                else:
                    try:
                        error_msg = await response.json()
                        print(f"Error: {response.status}, rootcause is {error_msg}")
                    except:
                        error_text = await response.text()
                        print(f"Error: {response.status}, rootcause is {error_text[:500]}")


async def main():
    async for event in get_event():
        print(f"Event is {event}")


asyncio.run(main())
