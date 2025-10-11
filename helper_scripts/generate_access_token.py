import uuid
import json
import os
import boto3

# Use environment variable or default secret name
authorization_map = os.environ.get('AUTHORIZATION_MAP', 'genai-gateway_access_list_dev')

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
            try:
                secret_if_exists = secrets_manager.get_secret_value(SecretId=authorization_map)
                existing_tokens = json.loads(secret_if_exists['SecretString'])
                new_tokens = json.loads(tokenlst)
                merged_tokens = {**existing_tokens, **new_tokens}
                tokenlst = json.dumps(merged_tokens)
                secrets_manager.update_secret(SecretId=authorization_map, SecretString=tokenlst)
                print("Updated secret")
            except secrets_manager.exceptions.ResourceNotFoundException as rnf:
                print(f"The requested secret {authorization_map} was not found !! creating ...")
                secrets_manager.create_secret(
                   Name=authorization_map,
                   SecretString=tokenlst
                )
            print(f"Tokens generated for apps: {list(json.loads(tokenlst).keys())}")
    except Exception as e:
        print(f"Error: {e}")        