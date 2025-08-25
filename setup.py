"""
Setup Script for Commit Analyzer Agent

This script helps users set up and configure the commit analyzer agent.
"""

import os
import sys
import subprocess
import json
from pathlib import Path


def check_python_version():
    """Check if Python version is compatible."""
    if sys.version_info < (3, 8):
        print("❌ Python 3.8 or higher is required")
        return False
    print(f"✅ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    return True


def install_dependencies():
    """Install required dependencies."""
    print("📦 Installing dependencies...")
    
    try:
        subprocess.check_call([
            sys.executable, "-m", "pip", "install", "-r", "requirements.txt"
        ])
        print("✅ Dependencies installed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ Failed to install dependencies: {e}")
        return False


def create_env_file():
    """Create .env file with template."""
    env_file = Path(".env")
    
    if env_file.exists():
        print("⚠️ .env file already exists")
        response = input("Do you want to overwrite it? (y/N): ")
        if response.lower() != 'y':
            return True
    
    env_template = """# GitHub API Configuration
GITHUB_TOKEN=your_github_personal_access_token_here

# AI Model API Keys
GEMINI_API_KEY=your_gemini_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here

# Application Configuration
DEFAULT_MODEL=gemini  # Options: gemini, claude
MAX_COMMITS_TO_ANALYZE=50
MAX_STACK_TRACE_LENGTH=10000

# GitHub Repository Settings
DEFAULT_BRANCH=main
COMMIT_LOOKBACK_DAYS=30
"""
    
    try:
        with open(env_file, 'w') as f:
            f.write(env_template)
        print("✅ .env file created successfully")
        print("📝 Please edit the .env file with your API keys")
        return True
    except Exception as e:
        print(f"❌ Failed to create .env file: {e}")
        return False


def validate_api_keys():
    """Validate API keys are set."""
    print("🔑 Validating API keys...")
    
    required_keys = ['GITHUB_TOKEN', 'GEMINI_API_KEY']
    missing_keys = []
    
    for key in required_keys:
        if not os.getenv(key) or os.getenv(key) == f'your_{key.lower()}_here':
            missing_keys.append(key)
    
    if missing_keys:
        print(f"❌ Missing or invalid API keys: {', '.join(missing_keys)}")
        print("💡 Please set the following environment variables:")
        for key in missing_keys:
            print(f"   - {key}")
        return False
    
    print("✅ API keys are configured")
    return True


def test_installation():
    """Test the installation."""
    print("🧪 Testing installation...")
    
    try:
        # Test imports
        from commit_analyzer import CommitAnalyzer
        from stack_trace_parser import StackTraceParser
        from github_client import GitHubClient
        from ai_models import CommitAnalyzerAgent
        
        print("✅ All modules imported successfully")
        
        # Test stack trace parsing
        test_trace = """Traceback (most recent call last):
  File "test.py", line 10, in <module>
    result = 1 / 0
ZeroDivisionError: division by zero"""
        
        parser = StackTraceParser()
        parsed = parser.parse(test_trace)
        
        if parsed.error_type == "ZeroDivisionError":
            print("✅ Stack trace parsing works correctly")
        else:
            print("⚠️ Stack trace parsing may have issues")
        
        return True
        
    except ImportError as e:
        print(f"❌ Import error: {e}")
        return False
    except Exception as e:
        print(f"❌ Test failed: {e}")
        return False


def create_example_scripts():
    """Create example scripts."""
    print("📝 Creating example scripts...")
    
    examples_dir = Path("examples")
    examples_dir.mkdir(exist_ok=True)
    
    # Create a simple test script
    test_script = """#!/usr/bin/env python3
\"\"\"
Quick Test Script for Commit Analyzer Agent

This script provides a quick way to test the commit analyzer agent.
\"\"\"

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from commit_analyzer import quick_analyze

def main():
    # Example stack trace
    stack_trace = \"\"\"
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['value'] / data['count']
KeyError: 'count'
    \"\"\"
    
    # Example repository (replace with your own)
    repo_url = "https://github.com/example/repo"
    
    print("🔍 Testing Commit Analyzer Agent...")
    
    try:
        results = quick_analyze(stack_trace, repo_url)
        
        if 'error' in results:
            print(f"❌ Test failed: {results['error']}")
        else:
            print("✅ Test completed successfully!")
            print(f"Commits analyzed: {results.get('commits_analyzed', 0)}")
            
            most_likely = results.get('most_likely_commit')
            if most_likely:
                print(f"Most likely commit: {most_likely.get('commit_sha', 'Unknown')[:8]}")
                print(f"Confidence: {most_likely.get('confidence_score', 0):.2%}")
        
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    main()
"""
    
    try:
        with open(examples_dir / "quick_test.py", 'w') as f:
            f.write(test_script)
        
        # Make it executable
        os.chmod(examples_dir / "quick_test.py", 0o755)
        
        print("✅ Example scripts created")
        return True
    except Exception as e:
        print(f"❌ Failed to create example scripts: {e}")
        return False


def show_next_steps():
    """Show next steps for the user."""
    print("\n🎉 Setup completed successfully!")
    print("\n📋 Next Steps:")
    print("1. Edit the .env file with your API keys:")
    print("   - Get GitHub token from: https://github.com/settings/tokens")
    print("   - Get Gemini API key from: https://makersuite.google.com/app/apikey")
    print("   - Get Claude API key from: https://console.anthropic.com/")
    
    print("\n2. Test the installation:")
    print("   python examples/quick_test.py")
    
    print("\n3. Run the web interface:")
    print("   streamlit run app.py")
    
    print("\n4. Run the API server:")
    print("   uvicorn api:app --reload")
    
    print("\n5. Use the Python API:")
    print("   from commit_analyzer import CommitAnalyzer")
    print("   analyzer = CommitAnalyzer()")
    print("   results = analyzer.analyze_stack_trace(stack_trace, repo_url)")
    
    print("\n📚 Documentation:")
    print("- README.md: Basic usage and setup")
    print("- examples/: Example scripts")
    print("- API docs: http://localhost:8000/docs (when running API server)")


def main():
    """Main setup function."""
    print("🔧 Commit Analyzer Agent Setup")
    print("=" * 40)
    
    # Check Python version
    if not check_python_version():
        return False
    
    # Install dependencies
    if not install_dependencies():
        return False
    
    # Create .env file
    if not create_env_file():
        return False
    
    # Create example scripts
    if not create_example_scripts():
        return False
    
    # Test installation
    if not test_installation():
        print("⚠️ Installation test failed, but setup completed")
        print("💡 You may need to configure API keys before using the agent")
    
    # Show next steps
    show_next_steps()
    
    return True


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1) 