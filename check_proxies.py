#!/usr/bin/env python3
"""
Script to check proxy settings in the environment
"""
import os
import sys

def check_proxy_vars():
    """Check all possible proxy environment variables."""
    print("=== Checking Proxy Environment Variables ===")
    
    proxy_vars = [
        'HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy',
        'HTTP_PROXY_USER', 'HTTPS_PROXY_USER', 'http_proxy_user', 'https_proxy_user',
        'HTTP_PROXY_PASS', 'HTTPS_PROXY_PASS', 'http_proxy_pass', 'https_proxy_pass',
        'NO_PROXY', 'no_proxy', 'ALL_PROXY', 'all_proxy'
    ]
    
    found_proxies = {}
    for var in proxy_vars:
        if var in os.environ:
            found_proxies[var] = os.environ[var]
            print(f"  {var}: {os.environ[var]}")
    
    if not found_proxies:
        print("  No proxy environment variables found")
    
    return found_proxies

def check_requests_proxies():
    """Check if requests library has cached proxy settings."""
    print("\n=== Checking Requests Library Proxy Settings ===")
    try:
        import requests
        
        # Check default proxies
        if hasattr(requests.Session, '_default_proxies'):
            print(f"  requests.Session._default_proxies: {requests.Session._default_proxies}")
        
        # Create a session and check its proxies
        session = requests.Session()
        print(f"  session.proxies: {session.proxies}")
        
        # Check if there are any global settings
        if hasattr(requests, 'proxies'):
            print(f"  requests.proxies: {requests.proxies}")
            
    except Exception as e:
        print(f"  Error checking requests: {e}")

def check_anthropic_import():
    """Check what happens when importing anthropic."""
    print("\n=== Checking Anthropic Import ===")
    try:
        import anthropic
        print("  ✓ Anthropic imported successfully")
        
        # Check if there are any global settings in anthropic
        if hasattr(anthropic, 'proxies'):
            print(f"  anthropic.proxies: {anthropic.proxies}")
            
    except Exception as e:
        print(f"  ✗ Anthropic import failed: {e}")

def test_anthropic_init_with_debug():
    """Test Anthropic initialization with detailed debugging."""
    print("\n=== Testing Anthropic Initialization with Debug ===")
    try:
        import anthropic
        
        # Save environment
        original_env = dict(os.environ)
        
        # Clear all proxy variables
        proxy_vars = [
            'HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy',
            'HTTP_PROXY_USER', 'HTTPS_PROXY_USER', 'http_proxy_user', 'https_proxy_user',
            'HTTP_PROXY_PASS', 'HTTPS_PROXY_PASS', 'http_proxy_pass', 'https_proxy_pass',
            'NO_PROXY', 'no_proxy', 'ALL_PROXY', 'all_proxy'
        ]
        
        for var in proxy_vars:
            if var in os.environ:
                print(f"  Clearing {var}: {os.environ[var]}")
                del os.environ[var]
        
        try:
            # Try to create the client
            api_key = 'ABSKQmVkcm9ja0FQSUtleS1oM20wLWF0LTk5MDc0MzQwNDkwNzpNdmpvbnlMY1JSeFpMNk1takhSSFBNMUlVTVN5QmR6ZjN0aU9qUWdrSFp2SEU1Q1F1NXRmUy8vaHQrUT0='
            print("  Attempting to create Anthropic client...")
            client = anthropic.Anthropic(api_key=api_key)
            print("  ✓ Anthropic client created successfully")
            return True
        except Exception as e:
            print(f"  ✗ Anthropic initialization failed: {e}")
            print(f"  Error type: {type(e).__name__}")
            return False
        finally:
            # Restore environment
            os.environ.clear()
            os.environ.update(original_env)
            
    except Exception as e:
        print(f"  ✗ Error in test: {e}")
        return False

if __name__ == "__main__":
    check_proxy_vars()
    check_requests_proxies()
    check_anthropic_import()
    test_anthropic_init_with_debug() 