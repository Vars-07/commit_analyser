#!/usr/bin/env python3
"""
Example usage of Commit Analyzer Agent with AWS Bedrock
"""
import os
import sys
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_models import CommitAnalyzerAgent

load_dotenv()

def main():
    """Example of using the Commit Analyzer Agent with Bedrock."""
    
    # Sample stack trace
    stack_trace = """
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['items'][0]['value']
KeyError: 'items'
    """
    
    # Sample repository URL
    repo_url = "https://github.com/example/repo"
    
    print("=== Commit Analyzer Agent with AWS Bedrock ===")
    print(f"Stack Trace: {stack_trace.strip()}")
    print(f"Repository: {repo_url}")
    print()
    
    try:
        # Initialize agent with Bedrock
        agent = CommitAnalyzerAgent(model_name="bedrock")
        print("✓ Agent initialized with Bedrock")
        
        # Analyze the stack trace
        print("Analyzing stack trace...")
        results = agent.analyze_stack_trace(
            stack_trace=stack_trace,
            repo_url=repo_url,
            lookback_days=30,
            max_commits=10
        )
        
        # Display results
        print("\n=== Analysis Results ===")
        print(f"Model Used: {results.get('model_used', 'Unknown')}")
        print(f"Commits Analyzed: {results.get('commits_analyzed', 0)}")
        
        if results.get('most_likely_commit'):
            commit = results['most_likely_commit']
            print(f"\nMost Likely Commit: {commit['commit_sha']}")
            print(f"Confidence: {commit['confidence_score']:.2f}")
            print(f"Reasoning: {commit['reasoning']}")
            print(f"Impact Assessment: {commit['impact_assessment']}")
            if commit['suggested_fixes']:
                print("Suggested Fixes:")
                for fix in commit['suggested_fixes']:
                    print(f"  - {fix}")
        else:
            print("\nNo likely commit identified")
        
        # Show all analysis results
        if results.get('analysis_results'):
            print(f"\nAll Analysis Results ({len(results['analysis_results'])} commits):")
            for i, result in enumerate(results['analysis_results'][:3], 1):  # Show top 3
                print(f"{i}. {result['commit_sha']} - Confidence: {result['confidence_score']:.2f}")
        
    except Exception as e:
        print(f"Error: {e}")
        print("\nMake sure you have:")
        print("1. AWS credentials configured (AWS_ACCESS_KEY_ID, AWS_SECRET_ACCESS_KEY)")
        print("2. AWS_REGION set in your environment")
        print("3. Proper permissions to access Bedrock")
        print("4. boto3 installed: pip install boto3")

if __name__ == "__main__":
    main() 