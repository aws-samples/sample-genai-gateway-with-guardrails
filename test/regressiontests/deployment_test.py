import json
import uuid
from datetime import datetime, timezone
import requests
import yaml
import os
import csv
import urllib3
import asyncio
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

"""This script runs regression tests for all the environments specified in the DEPLOYMENT_MAP
The script requires:
1. yaml files named by "env".yaml for each environment.
2. apitokens for all envs as environment variables. Refer env_var.sh to know the variable names
"""




deployment_map = ["dev-useast1"]

async def read_positive_regression_test_config(env):
    with open(f"{env}.yaml", "r") as f:
        config = await yaml.safe_load(f)
    return config

async def get_event(test: str):
    test_config = read_positive_regression_test_config(env)
    appid = test_config['appid']
    

async def main():
    testlist = read_positive_regression_test_config("dev-useast1")
    tasks = []
    for test in testlist:
        task = asyncio.create_task(get_event(test))
        tasks.append(task)
    await asyncio.gather(*tasks)
    
asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
asyncio.run(main())