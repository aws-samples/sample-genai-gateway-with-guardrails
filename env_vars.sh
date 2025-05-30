## Use this script when triggering Application with Uvicorn
export AUTHORIZATION_MAP="genai-gateway_access_list_dev"
export GATEWAY_AUDIT_DATA="genai-gateway_all_data_confidential_dev"
export GATEWAY_METRICS="genai-gateway_metrics_dev"
export AWS_REGION="us-east-1"
export OPENAI_SECRET='{"ApiKey":"<your value>","ApiBase":"<your value>"}'
export GATEWAY_GUARDRAILS_IO= "/app/genai/gateway/genai-gateway-guardrails-map-dev"  
export GATEWAY_GUARDRAILS_PII= "/app/genai/gateway/genai-gateway-guardrails-map-dev"  

## GUARDRAILS_IO = #'{"high": "rkdzt4opzoij", "medium": "a9yuso7tfzft, "low":"q522h6kv48lg"}'
## GUARDRAILS_PII = #'{"high": "pg18e9xsos7o", "medium": "6k9xnghcfwk2, "low":"j1b7a3qjjmkg"}'
