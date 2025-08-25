#!/usr/bin/env python3
"""
Example: Compare all AI models (Gemini, Claude, Bedrock) for stack trace analysis
"""
import os
import sys
import time
from dotenv import load_dotenv

# Add parent directory to path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from ai_models import CommitAnalyzerAgent

load_dotenv()

def run_analysis_with_model(model_name, stack_trace, repo_url):
    """Run analysis with a specific model."""
    print(f"\n{'='*60}")
    print(f"ANALYSIS WITH {model_name.upper()}")
    print(f"{'='*60}")
    
    start_time = time.time()
    
    try:
        # Initialize agent with specific model
        agent = CommitAnalyzerAgent(model_name=model_name)
        print(f"✓ Initialized with {model_name} model")
        
        # Run analysis
        results = agent.analyze_stack_trace(
            stack_trace=stack_trace,
            repo_url=repo_url,
            lookback_days=30,
            max_commits=10
        )
        
        end_time = time.time()
        analysis_time = end_time - start_time
        
        # Display results
        print(f"\n📊 Analysis Results ({analysis_time:.2f}s):")
        print(f"Model Used: {results.get('model_used', 'Unknown')}")
        print(f"Commits Analyzed: {results.get('commits_analyzed', 0)}")
        
        # Most likely commit
        most_likely = results.get('most_likely_commit')
        if most_likely:
            print(f"\n🎯 Most Likely Commit:")
            print(f"  SHA: {most_likely.get('commit_sha', 'Unknown')}")
            print(f"  Confidence: {most_likely.get('confidence_score', 0.0):.2f}")
            print(f"  Reasoning: {most_likely.get('reasoning', '')[:200]}...")
            print(f"  Impact: {most_likely.get('impact_assessment', '')[:200]}...")
            
            if most_likely.get('suggested_fixes'):
                print(f"  Suggested Fixes:")
                for fix in most_likely['suggested_fixes'][:3]:
                    print(f"    - {fix}")
        else:
            print("\n⚠️  No likely commit identified")
        
        # All analysis results
        analysis_results = results.get('analysis_results', [])
        if analysis_results:
            print(f"\n📋 Top Analysis Results:")
            for i, result in enumerate(analysis_results[:3], 1):
                confidence = result.get('confidence_score', 0.0)
                confidence_color = "🟢" if confidence > 0.7 else "🟡" if confidence > 0.4 else "🔴"
                print(f"  {i}. {result.get('commit_sha', 'Unknown')[:8]} - {confidence_color} {confidence:.2f}")
        
        return {
            'model': model_name,
            'success': True,
            'time': analysis_time,
            'commits_analyzed': results.get('commits_analyzed', 0),
            'most_likely_confidence': most_likely.get('confidence_score', 0.0) if most_likely else 0.0,
            'actual_model_used': results.get('model_used', 'Unknown')
        }
        
    except Exception as e:
        end_time = time.time()
        analysis_time = end_time - start_time
        print(f"✗ Analysis failed: {e}")
        return {
            'model': model_name,
            'success': False,
            'time': analysis_time,
            'error': str(e)
        }

def main():
    """Main comparison function."""
    print("🤖 AI Model Comparison for Stack Trace Analysis")
    print("=" * 70)
    
    # Sample stack trace
    stack_trace = """
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['value'] / data['count']
KeyError: 'count'
    """
    
    # Sample repository (replace with a real one for actual analysis)
    repo_url = "https://github.com/example/test-repo"
    
    print(f"Stack Trace: {stack_trace.strip()}")
    print(f"Repository: {repo_url}")
    
    # Models to test
    models = ["gemini", "claude", "bedrock"]
    
    # Run analysis with each model
    results = []
    for model in models:
        result = run_analysis_with_model(model, stack_trace, repo_url)
        results.append(result)
    
    # Comparison summary
    print(f"\n{'='*70}")
    print("📊 COMPARISON SUMMARY")
    print(f"{'='*70}")
    
    print(f"{'Model':<12} {'Status':<8} {'Time(s)':<8} {'Commits':<8} {'Confidence':<12} {'Actual Model':<15}")
    print("-" * 70)
    
    for result in results:
        status = "✓ Success" if result['success'] else "✗ Failed"
        time_str = f"{result['time']:.2f}" if result['success'] else "N/A"
        commits_str = str(result.get('commits_analyzed', 0)) if result['success'] else "N/A"
        confidence_str = f"{result.get('most_likely_confidence', 0):.2f}" if result['success'] else "N/A"
        actual_model = result.get('actual_model_used', 'Unknown') if result['success'] else "N/A"
        
        print(f"{result['model']:<12} {status:<8} {time_str:<8} {commits_str:<8} {confidence_str:<12} {actual_model:<15}")
    
    # Recommendations
    print(f"\n💡 RECOMMENDATIONS:")
    print("-" * 30)
    
    successful_results = [r for r in results if r['success']]
    
    if successful_results:
        fastest = min(successful_results, key=lambda x: x['time'])
        highest_confidence = max(successful_results, key=lambda x: x.get('most_likely_confidence', 0))
        
        print(f"🚀 Fastest: {fastest['model']} ({fastest['time']:.2f}s)")
        print(f"🎯 Highest Confidence: {highest_confidence['model']} ({highest_confidence.get('most_likely_confidence', 0):.2f})")
        
        if len(successful_results) > 1:
            print(f"🔄 Multiple models available - use fallback mechanism for reliability")
    else:
        print("⚠️  No models worked successfully. Check your API keys and configuration.")
    
    print(f"\n🔧 CONFIGURATION TIPS:")
    print("-" * 25)
    print("• Gemini: Fast, cost-effective, good for development")
    print("• Claude: Detailed analysis, excellent reasoning")
    print("• Bedrock: Enterprise integration, AWS security")
    print("• The agent automatically falls back to available models")

if __name__ == "__main__":
    main() 