#!/usr/bin/env python3
"""
Check AI model availability and configuration.
"""

import os
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

def check_environment():
    """Check environment variables and model availability."""
    print("🔍 Checking AI Model Availability")
    print("=" * 50)
    
    # Check for required packages
    print("\n📦 Package Availability:")
    
    try:
        import google.generativeai as genai
        print("✅ google-generativeai - Available")
        GEMINI_AVAILABLE = True
    except ImportError:
        print("❌ google-generativeai - Not installed")
        GEMINI_AVAILABLE = False
    
    try:
        import anthropic
        print("✅ anthropic - Available")
        CLAUDE_AVAILABLE = True
    except ImportError:
        print("❌ anthropic - Not installed")
        CLAUDE_AVAILABLE = False
    
    try:
        import boto3
        print("✅ boto3 - Available")
        BEDROCK_AVAILABLE = True
    except ImportError:
        print("❌ boto3 - Not installed")
        BEDROCK_AVAILABLE = False
    
    # Check environment variables
    print("\n🔑 Environment Variables:")
    
    # Gemini
    gemini_key = os.getenv('GEMINI_API_KEY')
    if gemini_key:
        print("✅ GEMINI_API_KEY - Set")
    else:
        print("❌ GEMINI_API_KEY - Not set")
    
    # Claude
    claude_key = os.getenv('ANTHROPIC_API_KEY')
    if claude_key:
        print("✅ ANTHROPIC_API_KEY - Set")
    else:
        print("❌ ANTHROPIC_API_KEY - Not set")
    
    # AWS Bedrock
    aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
    aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
    aws_session_token = os.getenv('AWS_SESSION_TOKEN')
    aws_bearer_token = os.getenv('AWS_BEARER_TOKEN_BEDROCK')
    aws_region = os.getenv('AWS_REGION', 'us-west-2')
    
    if aws_access_key and aws_secret_key:
        print("✅ AWS_ACCESS_KEY_ID - Set")
        print("✅ AWS_SECRET_ACCESS_KEY - Set")
    elif aws_session_token:
        print("✅ AWS_SESSION_TOKEN - Set")
    elif aws_bearer_token:
        print("✅ AWS_BEARER_TOKEN_BEDROCK - Set")
    else:
        print("❌ AWS credentials - Not configured")
    
    print(f"✅ AWS_REGION - {aws_region}")
    
    # Model availability summary
    print("\n🎯 Model Availability Summary:")
    
    models_available = []
    
    if GEMINI_AVAILABLE and gemini_key:
        models_available.append("gemini")
        print("✅ Gemini - Available")
    else:
        print("❌ Gemini - Not available")
    
    if CLAUDE_AVAILABLE and claude_key:
        models_available.append("claude")
        print("✅ Claude - Available")
    else:
        print("❌ Claude - Not available")
    
    if BEDROCK_AVAILABLE and (aws_access_key or aws_session_token or aws_bearer_token):
        models_available.append("bedrock")
        print("✅ Bedrock - Available")
    else:
        print("❌ Bedrock - Not available")
    
    print(f"\n📊 Total models available: {len(models_available)}")
    if models_available:
        print(f"Available models: {', '.join(models_available)}")
    else:
        print("❌ No models are available!")
        print("\n🔧 Setup Instructions:")
        print("1. Create a .env file with your API keys")
        print("2. For Gemini: Get API key from https://makersuite.google.com/app/apikey")
        print("3. For Claude: Get API key from https://console.anthropic.com/")
        print("4. For Bedrock: Configure AWS credentials")
    
    return models_available

def test_model_connection():
    """Test connection to available models."""
    print("\n🧪 Testing Model Connections:")
    print("=" * 50)
    
    models = check_environment()
    
    for model in models:
        print(f"\n🔍 Testing {model}...")
        try:
            from ai_models import CommitAnalyzerAgent
            agent = CommitAnalyzerAgent(model_name=model)
            print(f"✅ {model} - Connection successful")
        except Exception as e:
            print(f"❌ {model} - Connection failed: {str(e)}")

if __name__ == "__main__":
    test_model_connection() 