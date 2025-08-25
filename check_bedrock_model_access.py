#!/usr/bin/env python3
"""
Check Bedrock model access and list available models
"""
import os
import sys
import json
import boto3
from dotenv import load_dotenv

load_dotenv()

def check_aws_credentials():
    """Check AWS credentials configuration."""
    print("=== AWS Credentials Check ===")
    
    access_key = os.getenv('AWS_ACCESS_KEY_ID')
    secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
    session_token = os.getenv('AWS_SESSION_TOKEN')
    bearer_token = os.getenv('AWS_BEARER_TOKEN_BEDROCK')
    region = os.getenv('AWS_REGION', 'us-west-2')
    
    print(f"AWS_ACCESS_KEY_ID: {'✓ Set' if access_key else '✗ Not set'}")
    print(f"AWS_SECRET_ACCESS_KEY: {'✓ Set' if secret_key else '✗ Not set'}")
    print(f"AWS_SESSION_TOKEN: {'✓ Set' if session_token else 'Not set'}")
    print(f"AWS_BEARER_TOKEN_BEDROCK: {'✓ Set' if bearer_token else 'Not set'}")
    print(f"AWS_REGION: {region}")
    
    # Determine which token to use
    token_to_use = session_token or bearer_token
    if token_to_use:
        print("🔐 Using session token for authentication")
        return access_key, secret_key, token_to_use, region
    elif access_key and secret_key:
        print("🔑 Using permanent credentials")
        return access_key, secret_key, None, region
    else:
        print("⚠️  No credentials found")
        return None, None, None, region

def create_bedrock_client(access_key, secret_key, session_token, region):
    """Create Bedrock client with appropriate credentials."""
    try:
        if session_token:
            client = boto3.client(
                service_name='bedrock-runtime',
                region_name=region,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                aws_session_token=session_token
            )
            print("✓ Bedrock client created with session token")
        else:
            client = boto3.client(
                service_name='bedrock-runtime',
                region_name=region
            )
            print("✓ Bedrock client created with default credentials")
        
        return client
    except Exception as e:
        print(f"✗ Failed to create Bedrock client: {e}")
        return None

def list_available_models(region):
    """List all available Bedrock models in the region."""
    print(f"\n=== Available Models in {region} ===")
    
    try:
        # Get credentials
        access_key, secret_key, session_token, _ = check_aws_credentials()
        
        # Create bedrock service client (not bedrock-runtime)
        if session_token:
            client = boto3.client(
                service_name='bedrock',
                region_name=region,
                aws_access_key_id=access_key,
                aws_secret_access_key=secret_key,
                aws_session_token=session_token
            )
        else:
            client = boto3.client(
                service_name='bedrock',
                region_name=region
            )
        
        response = client.list_foundation_models()
        models = response.get('modelSummaries', [])
        
        if models:
            print(f"Found {len(models)} models:")
            anthropic_models = []
            
            for model in models:
                model_id = model.get('modelId', 'Unknown')
                model_name = model.get('modelName', 'Unknown')
                provider = model.get('providerName', 'Unknown')
                
                print(f"  - {model_id} ({provider})")
                
                if provider == 'Anthropic':
                    anthropic_models.append(model_id)
            
            if anthropic_models:
                print(f"\n🎯 Anthropic models available: {len(anthropic_models)}")
                for model_id in anthropic_models:
                    print(f"  - {model_id}")
            else:
                print("\n⚠️  No Anthropic models found in this region")
                
            return models
        else:
            print("No models found in this region")
            return []
            
    except Exception as e:
        print(f"✗ Failed to list models: {e}")
        return []

def test_model_access(model_id, region):
    """Test access to a specific model."""
    print(f"\n=== Testing Access to {model_id} ===")
    
    try:
        # Get credentials
        access_key, secret_key, session_token, _ = check_aws_credentials()
        
        # Create client
        client = create_bedrock_client(access_key, secret_key, session_token, region)
        if not client:
            return False
        
        # Test with minimal request
        request_body = {
            "anthropic_version": "bedrock-2023-05-31",
            "max_tokens": 10,
            "messages": [
                {
                    "role": "user",
                    "content": "Hello"
                }
            ]
        }
        
        print(f"Testing model access...")
        response = client.invoke_model(
            modelId=model_id,
            body=json.dumps(request_body)
        )
        
        print("✅ Model access successful!")
        return True
        
    except Exception as e:
        error_msg = str(e)
        print(f"❌ Model access failed: {error_msg}")
        
        if "AccessDeniedException" in error_msg:
            print("\n🔧 This means:")
            print("1. Your AWS account doesn't have access to this specific model")
            print("2. You need to request model access in the AWS Bedrock console")
            print("3. The model might not be available in your region")
            
            print("\n📋 To fix this:")
            print("1. Go to AWS Bedrock console: https://console.aws.amazon.com/bedrock/")
            print("2. Navigate to 'Model access'")
            print("3. Find 'Anthropic' and click 'Request model access'")
            print("4. Wait for approval (usually instant)")
            
        elif "ValidationException" in error_msg:
            print("\n🔧 This means the model ID is invalid or not available in your region")
            
        elif "ResourceNotFoundException" in error_msg:
            print("\n🔧 This means the model doesn't exist")
            
        return False

def test_alternative_models(region):
    """Test alternative model IDs."""
    print(f"\n=== Testing Alternative Models ===")
    
    # Common Anthropic model IDs
    alternative_models = [
        'anthropic.claude-3-haiku-20240307-v1:0',
        'anthropic.claude-3-opus-20240229-v1:0',
        'anthropic.claude-v2:1',
        'anthropic.claude-v2',
        'anthropic.claude-instant-v1'
    ]
    
    working_models = []
    
    for model_id in alternative_models:
        print(f"\nTesting {model_id}...")
        if test_model_access(model_id, region):
            working_models.append(model_id)
    
    if working_models:
        print(f"\n🎉 Working models found: {len(working_models)}")
        for model_id in working_models:
            print(f"  - {model_id}")
        
        print(f"\n💡 Use one of these in your .env file:")
        print(f"BEDROCK_MODEL_ID={working_models[0]}")
    else:
        print("\n❌ No working models found. You need to request model access.")

def main():
    """Main function."""
    print("🔍 Bedrock Model Access Checker")
    print("=" * 40)
    
    # Check credentials
    access_key, secret_key, session_token, region = check_aws_credentials()
    if not access_key or not secret_key:
        print("\n❌ AWS credentials not properly configured")
        return False
    
    # List available models
    models = list_available_models(region)
    
    # Test the default model
    default_model = os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')
    success = test_model_access(default_model, region)
    
    if not success:
        # Test alternative models
        test_alternative_models(region)
    
    return success

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 