from aiobotocore.session import get_session
import asyncio
import json
import logging
import boto3
import uuid
from datetime import datetime, timezone
from botocore.exceptions import ClientError

session = get_session()
bedrock_model = "amazon.titan-text-express-v1"
route = "streamprocess" #"process" #"embed" # 
url = f"https://0.0.0.0:8000/{route}"

user_prompt = "Write a very short paragraph on chatbots."
system_prompt = "You are a chatbot expert."
number_of_tests = 1

async def get_prompt(MODEL_TO_TEST):
    payload = None
    if MODEL_TO_TEST.startswith("amazon.titan-text"):
        payload = {
             "inputText":user_prompt,
            #  "textGenerationConfig": {
            #      "temperature": 0.7,
            #      "topP": 0.5,
            #      "maxTokenCount": 200,
            #      "stopSequences": []
            #  }
        }
    elif MODEL_TO_TEST.startswith("amazon.titan-embed"):
        payload = {
            "inputText": user_prompt
            }
    elif MODEL_TO_TEST.startswith("meta.llama"):
        payload = {
            "prompt": user_prompt,
            "max_gen_len": 20,
            "temperature": 0.7,
            "top_p": 0.5
        }  
    elif MODEL_TO_TEST.startswith("anthropic.claude-v2"):
        payload = {
            "prompt": f"\n\nHuman:{user_prompt} \n\nAssistant",
            "max_tokens_to_sample": 20,
            "temperature": 0.7
        }
    elif MODEL_TO_TEST.startswith("anthropic.claude-3"):
        payload = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 20,
            "system": system_prompt,
            "messages": [
                {
                    "role": "user",
                    "content": user_prompt
                }
            ],
            "temperature": 0.7
        }    
        
    return payload    


async def invoke_bedrock_stream_test(bedrock_model, payload):
    async with session.create_client("bedrock-runtime", region_name="us-east-1") as client:
            response = await client.invoke_model_with_response_stream(
                modelId=bedrock_model,
                body=json.dumps(payload),
                # Accept="application/json",
                # ContentType="application/json",
            )
            print(f"Response from Bedrock: {response}")
            #return response
            async for event in response["body"]:
                if "chunk" in event:
                    chunk = event["chunk"]["bytes"]
                    print(chunk.decode("utf-8"), end="", flush=True)
                    yield chunk.decode("utf-8")
       
async def whatismyrole():
    async with session.create_client("sts", region_name="us-west-2") as client:
        try:
            response = await client.get_caller_identity()
            print(f"Assumed role ARN: {response['Arn']}")
        except ClientError as e:
            print(f"Error getting caller identity: {e}")         

async def get_model_list():
    async with session.create_client("bedrock", region_name="us-east-1") as client:
        response = await client.list_foundation_models()
        print(f"Available models: {response['modelSummaries']}")
        return response['modelSummaries']

async def run_tests():
    for i in range(number_of_tests):
        payload = await get_prompt(bedrock_model)
        async for chunk in invoke_bedrock_stream_test(bedrock_model, payload):
                print(chunk, end="")
        # else:
        #     response = await invoke_bedrock(bedrock_model, payload)
        #     print(f"Response from Bedrock: {response}")

            
async def main():
    #await run_tests()
    myrole = await whatismyrole()
    print(f"Role: {myrole}")
    model_list = await get_model_list()
    for index, model in enumerate(model_list):
       print(f"Model {index}: {model['modelArn']}")
 
asyncio.run(main())