#!/usr/bin/env python3
"""
Quick fix script for AWS Bedrock access issues
"""
import os
import sys
from dotenv import load_dotenv

load_dotenv()

def main():
    """Main fix function."""
    print("🔧 AWS Bedrock Access Fix")
    print("=" * 40)
    
    print("\nThe 'AccessDeniedException' error means your AWS account doesn't have access to the Bedrock model.")
    print("Here's how to fix it:\n")
    
    print("1️⃣ **Enable Bedrock in your AWS account:**")
    print("   - Go to AWS Bedrock console: https://console.aws.amazon.com/bedrock/")
    print("   - Click 'Get started' or 'Enable Bedrock'")
    print("   - Accept the terms of service")
    
    print("\n2️⃣ **Request model access:**")
    print("   - In Bedrock console, go to 'Model access'")
    print("   - Find 'Anthropic' models")
    print("   - Click 'Request model access' for the models you want")
    print("   - Wait for approval (usually instant)")
    
    print("\n3️⃣ **Check your region:**")
    region = os.getenv('AWS_REGION', 'us-west-2')
    print(f"   - Your current region: {region}")
    print("   - Not all models are available in all regions")
    print("   - Try: us-east-1, us-west-2, eu-west-1, ap-southeast-1")
    
    print("\n4️⃣ **Verify IAM permissions:**")
    print("   - Your IAM user/role needs 'bedrock:InvokeModel' permission")
    print("   - Add this policy to your IAM user/role:")
    print("""
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Effect": "Allow",
            "Action": [
                "bedrock:InvokeModel",
                "bedrock:ListFoundationModels"
            ],
            "Resource": "*"
        }
    ]
}
    """)
    
    print("\n5️⃣ **Try alternative models:**")
    print("   - Run: python test_bedrock_access.py")
    print("   - This will test different model IDs")
    
    print("\n6️⃣ **Quick test after fixes:**")
    print("   - Run: python test_bedrock_credentials.py")
    print("   - This will verify everything is working")
    
    print("\n🔍 **Common Issues:**")
    print("   - Account not enabled for Bedrock")
    print("   - Model terms not accepted")
    print("   - Wrong region")
    print("   - Insufficient IAM permissions")
    print("   - Model not available in your region")
    
    print("\n📞 **Need Help?**")
    print("   - AWS Bedrock documentation: https://docs.aws.amazon.com/bedrock/")
    print("   - AWS Support: https://aws.amazon.com/support/")
    
    # Check current configuration
    print(f"\n📋 **Your Current Configuration:**")
    print(f"   AWS_REGION: {os.getenv('AWS_REGION', 'us-west-2')}")
    print(f"   BEDROCK_MODEL_ID: {os.getenv('BEDROCK_MODEL_ID', 'anthropic.claude-3-sonnet-20240229-v1:0')}")
    print(f"   AWS_ACCESS_KEY_ID: {'✓ Set' if os.getenv('AWS_ACCESS_KEY_ID') else '✗ Not set'}")
    print(f"   AWS_SECRET_ACCESS_KEY: {'✓ Set' if os.getenv('AWS_SECRET_ACCESS_KEY') else '✗ Not set'}")

if __name__ == "__main__":
    main() 