#!/usr/bin/env python3
import sys
import os

print(f"Python version: {sys.version}")
print(f"Current working directory: {os.getcwd()}")
print(f"Python path: {sys.path}")

# Test basic imports
try:
    import fastapi
    print("✓ FastAPI imported successfully")
except ImportError as e:
    print(f"✗ FastAPI import failed: {e}")

try:
    import uvicorn
    print("✓ Uvicorn imported successfully")
except ImportError as e:
    print(f"✗ Uvicorn import failed: {e}")

try:
    import gunicorn
    print("✓ Gunicorn imported successfully")
except ImportError as e:
    print(f"✗ Gunicorn import failed: {e}")

# Test environment variables
required_env_vars = [
    'AWS_REGION',
    'AUTHORIZATION_MAP', 
    'GATEWAY_AUDIT_DATA',
    'GATEWAY_METRICS',
    'OPENAI_SECRET',
    'GATEWAY_GUARDRAILS_IO',
    'GATEWAY_GUARDRAILS_PII'
]

print("\nEnvironment variables:")
for var in required_env_vars:
    value = os.environ.get(var, 'NOT SET')
    print(f"{var}: {value}")

# Test application import
try:
    sys.path.insert(0, '/opt/app')
    sys.path.insert(0, '/opt/app/src')
    import src.controllers.main as mainapp
    print("✓ Main application imported successfully")
    
    # Test ASGI import
    import asgi
    print("✓ ASGI module imported successfully")
    print(f"apphttps1: {asgi.apphttps1}")
    print(f"apphttps2: {asgi.apphttps2}")
    
except Exception as e:
    print(f"✗ Application import failed: {e}")
    import traceback
    traceback.print_exc()

# Test config loading
try:
    from src.controllers.gatewayconfig import GatewayConfig
    config = GatewayConfig.load_config()
    print("✓ Gateway config loaded successfully")
except Exception as e:
    print(f"✗ Gateway config loading failed: {e}")
    import traceback
    traceback.print_exc()