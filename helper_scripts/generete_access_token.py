import uuid
import yaml
import json
import os
import boto3 

current_dir = os.path.dirname(os.path.realpath(__file__))
secrets_manager = boto3.client('secretsmanager')

#If deterministic access token generation is required, consider using settings from yaml and using uuid5 to get predictable tokens
# def read_config_file(config_file):
#     with open(config_file,'rb') as file:
#         confdata = yaml.safe_load(file)
    # return confdata

def read_access_request_file(appfile):
    with open(appfile, 'r') as f:
        tokenlst = f.read().splitlines()
    return tokenlst

def generate_tokens():
    """
    Generate a unique token for each application
    """
    #conf = read_config_file(os.path.join(current_dir, '../config/gateway.yaml'))
    applist = read_access_request_file(os.path.join(current_dir, 'app_list_for_token_generation.txt'))
    tokenlst ={}
    for app in applist:
        guid = str(uuid.uuid4())
        tokenlst[app] = guid
    return tokenlst    
    

if __name__ == '__main__':
    try: 
        with open(os.path.join(current_dir,'app_token_mapping.json'), 'w') as f:
            tokenlst = json.dumps(generate_tokens())
            f.write(tokenlst)
            secrets_manager.create_secret(
                   Name='genaigateway_access_list',
                   SecretString=tokenlst
            )
    except Exception as e:
        print(f"Error: {e}")        