import json
import uuid
import aiohttp
import asyncio
from datetime import datetime, timezone
import os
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
route = "embed" # "process"#"streamprocess" #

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
stream = True if route=="streamprocess" else False
test_function_call = True

MODEL_TO_TEST = "text-embedding-3-small" if route=="embed" else "gpt-4-32k" 


user_prompt = "Compare EV and ICE cars."
number_of_tests = 1

custom_functions = [
    {
        "name": "extract_school_info",
        "description": "Get the school info from the body of the input text",
        "parameters": {
            "type": "object",
            "properties": {
                "name": {
                    "type": "string",
                    "description": "Name of the school"
                },
                "ranking": {
                    "type": "integer",
                    "description": "QS world ranking of the school"
                },
                "country": {
                    "type": "string",
                    "description": "Country of the school"
                },
            }
        }
    }
]

def get_prompt():
    payload = None

    if route=="embed":
        payload = {
            "model": MODEL_TO_TEST,
            "input": user_prompt
        }

    else:

        payload = {
            "model": MODEL_TO_TEST,
            "messages": [
                    {
                        "role": "user",
                        "content": user_prompt
                    }
                ],
            "stream": stream
        }

        if test_function_call:
            payload["functions"] = custom_functions
            payload["function_call"] = "auto"
        
    return payload    

def generate_payload(request_number):
    request_id = uuid.uuid4().hex
    request_datetime = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S%z")
    print(f"{request_number}: Request id {request_id} generated")
    payload = get_prompt()
    apicontext = "embeddings" if (route == "embed") else "chatcompletions"
    print(f"Sending request {payload} to {MODEL_TO_TEST} endpoint {url}") 
    gw_request = {
        "requestid": request_id,
        "requestdatetime": request_datetime,
        "appid": appid,
        "userid": "hasan",
        "costcenter": "proserve",
        "provider": "azure-openai",
        "apicontext": apicontext,
        "requestbody": payload
    }
    return gw_request

async def get_event():
   gateway_headers = {'appid':appid, 'apitoken':apitoken}  
   conn = aiohttp.TCPConnector(limit=0, ttl_dns_cache=300, ssl=False)
   async with aiohttp.ClientSession(connector=conn, trust_env=True) as session:
       for i in range(number_of_tests):
           gw_request = generate_payload(i)
           with open(f'example_payload_openai_{route}.json', 'w') as fp:
               fp.write(json.dumps(gw_request))
           async with session.post(url, headers=gateway_headers, json=gw_request) as response:
               print(f"Response status {response.status}")
               if response.status == 200:
                   if route == "streamprocess":
                       while True:
                           chunk = await response.content.readline()
                           if not chunk:
                               break
                           chunk_obj = json.loads(chunk.decode('utf-8'))
                        #    obj = json.loads(chunk_obj.get("responsebody"))
                           # TODO why do we need json.loads for bedrock test?
                           obj = chunk_obj.get("responsebody")
                           yield obj
                       with open('example_resp_chunk.json', 'w') as fp:
                           fp.write(json.dumps(chunk_obj)) 
                   else: # process or embed
                        result = await response.json()
                        with open(f'example_resp_openai_{route}.json', 'w') as fp:
                           fp.write(json.dumps(result)) 
                        print(f"Response {i}: {result.get('responsebody')}")
               else:
                   print(f"Error: {response.status}, rootcause is {await response.json()}")

async def main():
    async for event in get_event():
        print(f"Event is {event}")
        
asyncio.run(main())