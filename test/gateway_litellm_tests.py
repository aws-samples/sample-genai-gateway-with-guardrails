import json
import uuid
import aiohttp
import asyncio
from datetime import datetime, timezone
import os

# route for the gateway endpoint
route = "streamprocess" # "process"#"streamprocess" #
#url = f"https://localhost:9000/{route}"
url = f"https://0.0.0.0:9000/{route}"
appid = "admin"
apitoken = os.environ.get("GATEWAY_TOKEN")
stream = True if route=="streamprocess" else False
test_function_call = False

MODEL_TO_TEST = "anthropic.claude-3-sonnet-20240229-v1:0" 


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
            "stream": stream,
            "max_tokens": 10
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
        "provider": "amazon-bedrock",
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
           with open(f'example_payload_litellm_{route}.json', 'w') as fp:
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
                        with open(f'example_resp_litellm_{route}.json', 'w') as fp:
                           fp.write(json.dumps(result)) 
                        print(f"Response {i}: {result.get('responsebody')}")
               else:
                   print(f"Error: {response.status}, rootcause is {await response.json()}")

async def main():
    async for event in get_event():
        print(f"Event is {event}")
        
asyncio.run(main())