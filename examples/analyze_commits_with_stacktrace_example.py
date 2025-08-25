#!/usr/bin/env python3
"""
Example: Analyze Commits with Stacktrace

This example demonstrates how to use the new /analyze-commits-with-stacktrace endpoint
to analyze a list of commits against a stacktrace and get ranked results by confidence.
"""

import asyncio
import aiohttp
import json
from typing import List, Dict, Any
from datetime import datetime, timedelta


class CommitStacktraceAnalyzer:
    """Client for the commit-stacktrace analysis endpoint."""
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.endpoint = f"{base_url}/analyze-commits-with-stacktrace"
    
    async def analyze_commits_with_stacktrace(
        self,
        stack_trace: str,
        commits: List[Dict[str, Any]],
        model: str = "gemini",
        include_reasoning: bool = True,
        include_suggestions: bool = True
    ) -> Dict[str, Any]:
        """Analyze commits against a stacktrace."""
        
        # Prepare request payload
        payload = {
            "stack_trace": stack_trace,
            "commits": commits,
            "model": model,
            "include_reasoning": include_reasoning,
            "include_suggestions": include_suggestions
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(self.endpoint, json=payload) as response:
                if response.status == 200:
                    return await response.json()
                else:
                    error_text = await response.text()
                    raise Exception(f"API request failed: {response.status} - {error_text}")


def create_sample_stacktrace() -> str:
    """Create a sample stacktrace for testing."""
    return """
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_user_data(user_id)
  File "/app/services/user_service.py", line 42, in process_user_data
    user_data = database.get_user(user_id)
  File "/app/database/connection.py", line 78, in get_user
    cursor.execute("SELECT * FROM users WHERE id = %s", (user_id,))
  File "/app/database/postgres.py", line 156, in execute
    return self._connection.execute(query, params)
psycopg2.OperationalError: connection to server at "localhost" (127.0.0.1), port 5432 failed: Connection refused
Is the server running on that host and accepting TCP/IP connections?
"""


def create_sample_commits() -> List[Dict[str, Any]]:
    """Create sample commits for testing."""
    return [
        {
            "sha": "abc123def456",
            "message": "Fix database connection timeout issue",
            "author": "john@company.com",
            "date": "2024-01-15T10:30:00",
            "files_changed": [
                "database/connection.py",
                "database/postgres.py",
                "config/database.yml"
            ],
            "additions": 25,
            "deletions": 8,
            "branch": "main",
            "repo_url": "https://github.com/company/user-service"
        },
        {
            "sha": "def789ghi012",
            "message": "Add connection pooling to improve performance",
            "author": "sarah@company.com",
            "date": "2024-01-14T15:45:00",
            "files_changed": [
                "database/connection.py",
                "database/pool.py",
                "tests/test_connection.py"
            ],
            "additions": 45,
            "deletions": 12,
            "branch": "main",
            "repo_url": "https://github.com/company/user-service"
        },
        {
            "sha": "ghi345jkl678",
            "message": "Update user service error handling",
            "author": "mike@company.com",
            "date": "2024-01-13T09:20:00",
            "files_changed": [
                "services/user_service.py",
                "services/error_handler.py",
                "utils/logger.py"
            ],
            "additions": 18,
            "deletions": 5,
            "branch": "main",
            "repo_url": "https://github.com/company/user-service"
        },
        {
            "sha": "jkl901mno234",
            "message": "Refactor database configuration",
            "author": "alice@company.com",
            "date": "2024-01-12T14:10:00",
            "files_changed": [
                "config/database.yml",
                "config/environment.py",
                "database/connection.py"
            ],
            "additions": 32,
            "deletions": 15,
            "branch": "main",
            "repo_url": "https://github.com/company/user-service"
        },
        {
            "sha": "mno567pqr890",
            "message": "Add new feature: user preferences",
            "author": "bob@company.com",
            "date": "2024-01-11T11:30:00",
            "files_changed": [
                "models/user.py",
                "services/user_service.py",
                "api/user_routes.py"
            ],
            "additions": 67,
            "deletions": 23,
            "branch": "main",
            "repo_url": "https://github.com/company/user-service"
        }
    ]


async def example_basic_analysis():
    """Basic example of analyzing commits with a stacktrace."""
    print("=== Basic Commit-Stacktrace Analysis ===")
    
    analyzer = CommitStacktraceAnalyzer()
    stack_trace = create_sample_stacktrace()
    commits = create_sample_commits()
    
    try:
        result = await analyzer.analyze_commits_with_stacktrace(
            stack_trace=stack_trace,
            commits=commits,
            model="gemini"
        )
        
        print(f"Analysis completed successfully!")
        print(f"Stacktrace Summary: {result['stack_trace_summary']}")
        print(f"Commits Analyzed: {result['commits_analyzed']}")
        print(f"Model Used: {result['model_used']}")
        
        print("\n=== Ranked Commits by Confidence ===")
        for i, commit in enumerate(result['ranked_commits'], 1):
            print(f"\n{i}. Commit: {commit['commit_sha'][:8]} - {commit['message']}")
            print(f"   Confidence: {commit['confidence_score']:.2f}")
            print(f"   Author: {commit['author']}")
            print(f"   Impact: {commit['impact_assessment']}")
            
            if commit['reasoning']:
                print(f"   Reasoning: {commit['reasoning'][:100]}...")
            
            if commit['suggested_fixes']:
                print(f"   Suggested Fixes: {len(commit['suggested_fixes'])}")
        
        return result
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        return None


async def example_without_reasoning():
    """Example without detailed reasoning to reduce response size."""
    print("\n=== Analysis Without Detailed Reasoning ===")
    
    analyzer = CommitStacktraceAnalyzer()
    stack_trace = create_sample_stacktrace()
    commits = create_sample_commits()
    
    try:
        result = await analyzer.analyze_commits_with_stacktrace(
            stack_trace=stack_trace,
            commits=commits,
            model="claude",
            include_reasoning=False,
            include_suggestions=False
        )
        
        print(f"Analysis completed with minimal details!")
        print(f"Commits Analyzed: {result['commits_analyzed']}")
        
        print("\n=== Top 3 Commits ===")
        for i, commit in enumerate(result['ranked_commits'][:3], 1):
            print(f"{i}. {commit['commit_sha'][:8]} - Confidence: {commit['confidence_score']:.2f}")
        
        return result
        
    except Exception as e:
        print(f"Error during analysis: {e}")
        return None


async def example_different_models():
    """Compare different AI models."""
    print("\n=== Comparing Different AI Models ===")
    
    analyzer = CommitStacktraceAnalyzer()
    stack_trace = create_sample_stacktrace()
    commits = create_sample_commits()
    
    models = ["gemini", "claude"]
    results = {}
    
    for model in models:
        try:
            print(f"\nTesting {model} model...")
            result = await analyzer.analyze_commits_with_stacktrace(
                stack_trace=stack_trace,
                commits=commits,
                model=model,
                include_reasoning=True,
                include_suggestions=True
            )
            
            results[model] = result
            
            # Show top result for each model
            top_commit = result['ranked_commits'][0]
            print(f"  Top commit: {top_commit['commit_sha'][:8]} - Confidence: {top_commit['confidence_score']:.2f}")
            
        except Exception as e:
            print(f"  Error with {model}: {e}")
    
    # Compare results
    if len(results) > 1:
        print("\n=== Model Comparison ===")
        for model, result in results.items():
            top_commit = result['ranked_commits'][0]
            print(f"{model}: {top_commit['commit_sha'][:8]} - {top_commit['confidence_score']:.2f}")
    
    return results


async def example_error_handling():
    """Example with error handling and invalid data."""
    print("\n=== Error Handling Example ===")
    
    analyzer = CommitStacktraceAnalyzer()
    
    # Test with invalid stacktrace
    try:
        result = await analyzer.analyze_commits_with_stacktrace(
            stack_trace="",  # Empty stacktrace
            commits=create_sample_commits(),
            model="gemini"
        )
        print("Empty stacktrace handled successfully")
        
    except Exception as e:
        print(f"Expected error with empty stacktrace: {e}")
    
    # Test with invalid commits
    try:
        invalid_commits = [
            {
                "sha": "invalid",
                "message": "Test",
                "author": "test@test.com",
                "date": "invalid-date",  # Invalid date
                "files_changed": [],
                "additions": 0,
                "deletions": 0
            }
        ]
        
        result = await analyzer.analyze_commits_with_stacktrace(
            stack_trace=create_sample_stacktrace(),
            commits=invalid_commits,
            model="gemini"
        )
        print("Invalid commits handled successfully")
        
    except Exception as e:
        print(f"Expected error with invalid commits: {e}")


async def example_real_world_scenario():
    """Example simulating a real-world scenario."""
    print("\n=== Real-World Scenario: Production Error ===")
    
    # Simulate a production error stacktrace
    production_stacktrace = """
Traceback (most recent call last):
  File "/app/worker.py", line 89, in <module>
    process_job(job_data)
  File "/app/services/job_processor.py", line 156, in process_job
    result = payment_service.process_payment(payment_data)
  File "/app/services/payment_service.py", line 234, in process_payment
    transaction = payment_gateway.create_transaction(amount, currency)
  File "/app/integrations/payment_gateway.py", line 78, in create_transaction
    response = requests.post(api_url, json=payload, timeout=30)
  File "/app/venv/lib/python3.9/site-packages/requests/api.py", line 119, in post
    return request('post', url, data=data, json=json, **kwargs)
  File "/app/venv/lib/python3.9/site-packages/requests/api.py", line 61, in request
    return session.request(method=method, url=url, **kwargs)
  File "/app/venv/lib/python3.9/site-packages/requests/api.py", line 542, in request
    resp = self.send(prep, **send_kwargs)
  File "/app/venv/lib/python3.9/site-packages/requests/api.py", line 655, in send
    r = adapter.send(request, **kwargs)
  File "/app/venv/lib/python3.9/site-packages/requests/adapters.py", line 439, in send
    resp = conn.urlopen(
  File "/app/venv/lib/python3.9/site-packages/urllib3/connectionpool.py", line 665, in urlopen
    httplib_response = self._get_response(
  File "/app/venv/lib/python3.9/site-packages/urllib3/connectionpool.py", line 421, in _get_response
    httplib_response = conn.getresponse()
  File "/app/venv/lib/python3.9/site-packages/http/client.py", line 1347, in getresponse
    response.begin()
  File "/app/venv/lib/python3.9/site-packages/http/client.py", line 307, in getresponse
    version, code, message = self._raw_response()
http.client.BadStatusLine: 'HTTP/1.1 502 Bad Gateway'
"""
    
    # Simulate recent commits that might be related
    recent_commits = [
        {
            "sha": "payment123",
            "message": "Update payment gateway timeout configuration",
            "author": "dev@company.com",
            "date": "2024-01-15T08:00:00",
            "files_changed": [
                "integrations/payment_gateway.py",
                "config/payment.yml"
            ],
            "additions": 12,
            "deletions": 3,
            "branch": "main",
            "repo_url": "https://github.com/company/payment-service"
        },
        {
            "sha": "timeout456",
            "message": "Increase HTTP timeout for external API calls",
            "author": "sre@company.com",
            "date": "2024-01-14T16:30:00",
            "files_changed": [
                "integrations/payment_gateway.py",
                "utils/http_client.py"
            ],
            "additions": 8,
            "deletions": 2,
            "branch": "main",
            "repo_url": "https://github.com/company/payment-service"
        },
        {
            "sha": "retry789",
            "message": "Add retry logic for failed payment transactions",
            "author": "backend@company.com",
            "date": "2024-01-13T11:15:00",
            "files_changed": [
                "services/payment_service.py",
                "services/job_processor.py"
            ],
            "additions": 35,
            "deletions": 18,
            "branch": "main",
            "repo_url": "https://github.com/company/payment-service"
        }
    ]
    
    analyzer = CommitStacktraceAnalyzer()
    
    try:
        result = await analyzer.analyze_commits_with_stacktrace(
            stack_trace=production_stacktrace,
            commits=recent_commits,
            model="gemini"
        )
        
        print("Production error analysis completed!")
        print(f"Error Type: {result['stack_trace_summary']['error_type']}")
        print(f"Key Files: {result['stack_trace_summary']['key_files']}")
        
        print("\n=== Most Likely Root Cause Commits ===")
        for i, commit in enumerate(result['ranked_commits'], 1):
            print(f"\n{i}. {commit['commit_sha'][:8]} - {commit['message']}")
            print(f"   Confidence: {commit['confidence_score']:.2f}")
            print(f"   Impact: {commit['impact_assessment']}")
            
            if commit['suggested_fixes']:
                print(f"   Suggested Fix: {commit['suggested_fixes'][0]}")
        
        return result
        
    except Exception as e:
        print(f"Error during production analysis: {e}")
        return None


async def main():
    """Run all examples."""
    print("Commit-Stacktrace Analysis Examples")
    print("=" * 60)
    
    # Check if API is running
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get("http://localhost:8000/health") as response:
                if response.status != 200:
                    print("⚠️  Warning: API server may not be running on localhost:8000")
                    print("   Start the server with: python api.py")
                    print()
    except Exception:
        print("⚠️  Warning: Cannot connect to API server")
        print("   Make sure the server is running on localhost:8000")
        print("   Start with: python api.py")
        print()
    
    # Run examples
    await example_basic_analysis()
    await example_without_reasoning()
    await example_different_models()
    await example_error_handling()
    await example_real_world_scenario()
    
    print("\n" + "=" * 60)
    print("Examples completed!")
    print("\nTo use the API:")
    print("1. Start the server: python api.py")
    print("2. Send POST requests to /analyze-commits-with-stacktrace")
    print("3. Check the API docs at http://localhost:8000/docs")


if __name__ == "__main__":
    # Run the examples
    asyncio.run(main()) 