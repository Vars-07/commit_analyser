#!/usr/bin/env python3
"""
Quick fix for Bedrock model access issues
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()

def main():
    """Main fix function."""
    print("🔧 Bedrock Model Access Fix")
    print("=" * 40)
    
    print("\nThe 'AccessDeniedException' error means your AWS account doesn't have access to the specific Bedrock model.")
    print("This is NOT a credentials issue - your bearer token is working fine!")
    print("\nHere's how to fix it:\n")
    
    print("1️⃣ **Enable Bedrock in your AWS account:**")
    print("   - Go to AWS Bedrock console: https://console.aws.amazon.com/bedrock/")
    print("   - Click 'Get started' or 'Enable Bedrock'")
    print("   - Accept the terms of service")
    
    print("\n2️⃣ **Request model access:**")
    print("   - In Bedrock console, go to 'Model access'")
    print("   - Find 'Anthropic' section")
    print("   - Click 'Request model access' for the models you want")
    print("   - Wait for approval (usually instant)")
    
    print("\n3️⃣ **Check your region:**")
    region = os.getenv('AWS_REGION', 'us-west-2')
    print(f"   - Your current region: {region}")
    print("   - Not all models are available in all regions")
    print("   - Try these regions: us-east-1, us-west-2, eu-west-1, ap-southeast-1")
    
    print("\n4️⃣ **Alternative models to try:**")
    print("   - anthropic.claude-3-haiku-20240307-v1:0 (faster, cheaper)")
    print("   - anthropic.claude-v2:1 (older but reliable)")
    print("   - anthropic.claude-instant-v1 (fastest)")
    
    print("\n5️⃣ **Quick test after fixes:**")
    print("   - Run: python check_bedrock_model_access.py")
    print("   - This will test different models and find working ones")
    
    print("\n🔍 **Why this happens:**")
    print("   - AWS Bedrock requires explicit model access approval")
    print("   - Different models have different availability by region")
    print("   - Some models require additional approval")
    
    print("\n📞 **Need Help?**")
    print("   - AWS Bedrock documentation: https://docs.aws.amazon.com/bedrock/")
    print("   - Model availability: https://docs.aws.amazon.com/bedrock/latest/userguide/models-regions.html")
    
    # Check current configuration
    print(f"\n📋 **Your Current Configuration:**")
    print(f"   AWS_REGION: {os.getenv('AWS_REGION', 'us-west-2')}")
    print(f"   BEDROCK_MODEL_ID: {os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')}")
    print(f"   AWS_BEARER_TOKEN_BEDROCK: {'✓ Set' if os.getenv('AWS_BEARER_TOKEN_BEDROCK') else '✗ Not set'}")
    
    print(f"\n💡 **Quick Commands:**")
    print(f"   # Test model access")
    print(f"   python check_bedrock_model_access.py")
    print(f"   ")
    print(f"   # Try different region")
    print(f"   export AWS_REGION=us-east-1")
    print(f"   python check_bedrock_model_access.py")

if __name__ == "__main__":
    main() 