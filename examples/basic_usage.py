"""
Basic Usage Example for Commit Analyzer Agent

This script demonstrates how to use the commit analyzer agent to analyze
stack traces and identify potential root cause commits.
"""

import os
import sys
from datetime import datetime

# Add parent directory to path to import modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from commit_analyzer import CommitAnalyzer
from utils import ResultExporter, StackTraceValidator


def main():
    """Main example function."""
    
    print("🔍 Commit Analyzer Agent - Basic Usage Example")
    print("=" * 50)
    
    # Example stack trace
    example_stack_trace = """
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['value'] / data['count']
KeyError: 'count'
    """
    
    # Example repository (replace with your own)
    repo_url = "https://github.com/example/repo"
    
    # Validate stack trace
    print("📋 Validating stack trace...")
    if not StackTraceValidator.is_valid_stack_trace(example_stack_trace):
        print("❌ Invalid stack trace provided")
        return
    
    cleaned_trace = StackTraceValidator.clean_stack_trace(example_stack_trace)
    print("✅ Stack trace is valid")
    
    # Initialize analyzer
    print("\n🤖 Initializing analyzer...")
    try:
        analyzer = CommitAnalyzer(model_name="gemini")
        print("✅ Analyzer initialized successfully")
    except Exception as e:
        print(f"❌ Failed to initialize analyzer: {e}")
        print("💡 Make sure you have set up your API keys in the environment variables")
        return
    
    # Perform analysis
    print("\n🔍 Performing analysis...")
    try:
        results = analyzer.analyze_stack_trace(
            stack_trace=cleaned_trace,
            repo_url=repo_url,
            branch="main",
            lookback_days=30,
            max_commits=20
        )
        
        if 'error' in results:
            print(f"❌ Analysis failed: {results['error']}")
            return
        
        print("✅ Analysis completed successfully")
        
    except Exception as e:
        print(f"❌ Analysis failed: {e}")
        return
    
    # Display results
    print("\n📊 Analysis Results")
    print("-" * 30)
    
    # Stack trace summary
    stack_info = results.get('stack_trace_analysis', {})
    print(f"Error Type: {stack_info.get('error_type', 'Unknown')}")
    print(f"Language: {stack_info.get('language', 'Unknown')}")
    print(f"Framework: {stack_info.get('framework', 'Unknown')}")
    print(f"Files Affected: {len(stack_info.get('affected_files', []))}")
    print(f"Commits Analyzed: {results.get('commits_analyzed', 0)}")
    
    # Most likely commit
    most_likely = results.get('most_likely_commit')
    if most_likely:
        print(f"\n🎯 Most Likely Root Cause:")
        print(f"Commit SHA: {most_likely.get('commit_sha', 'Unknown')}")
        print(f"Confidence: {most_likely.get('confidence_score', 0):.2%}")
        print(f"Reasoning: {most_likely.get('reasoning', 'No reasoning provided')}")
        
        if most_likely.get('suggested_fixes'):
            print(f"\n🔧 Suggested Fixes:")
            for i, fix in enumerate(most_likely.get('suggested_fixes', []), 1):
                print(f"  {i}. {fix}")
    else:
        print("\n⚠️ No likely root cause commit identified")
    
    # Top commits by confidence
    analysis_results = results.get('analysis_results', [])
    if analysis_results:
        print(f"\n📈 Top 5 Commits by Confidence:")
        sorted_results = sorted(analysis_results, key=lambda x: x.get('confidence_score', 0), reverse=True)
        
        for i, result in enumerate(sorted_results[:5], 1):
            sha = result.get('commit_sha', '')[:8]
            confidence = result.get('confidence_score', 0)
            message = result.get('message', '')[:60] + '...' if len(result.get('message', '')) > 60 else result.get('message', '')
            print(f"  {i}. {sha} ({confidence:.2%}) - {message}")
    
    # Export results
    print(f"\n💾 Exporting results...")
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Export to JSON
    json_file = f"analysis_results_{timestamp}.json"
    ResultExporter.to_json(results, json_file)
    print(f"✅ Results exported to {json_file}")
    
    # Export to Markdown
    md_file = f"analysis_results_{timestamp}.md"
    ResultExporter.to_markdown(results, md_file)
    print(f"✅ Results exported to {md_file}")
    
    print(f"\n🎉 Example completed successfully!")
    print(f"📁 Check the generated files for detailed results")


if __name__ == "__main__":
    main() 