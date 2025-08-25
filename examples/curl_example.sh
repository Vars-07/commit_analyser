#!/bin/bash

# Example: Analyze Commits with Stacktrace using curl
# This script demonstrates how to use the /analyze-commits-with-stacktrace endpoint

echo "=== Commit-Stacktrace Analysis with curl ==="

# Base URL for the API
API_URL="http://localhost:8000"

# Check if API is running
echo "Checking API health..."
curl -s "$API_URL/health" > /dev/null
if [ $? -ne 0 ]; then
    echo "❌ API server is not running on $API_URL"
    echo "   Start the server with: python api.py"
    exit 1
fi
echo "✅ API server is running"

# Create a temporary JSON file with the request payload
cat > /tmp/analysis_request.json << 'EOF'
{
  "stack_trace": "Traceback (most recent call last):\n  File \"app.py\", line 25, in <module>\n    result = process_user_data(user_id)\n  File \"/app/services/user_service.py\", line 42, in process_user_data\n    user_data = database.get_user(user_id)\n  File \"/app/database/connection.py\", line 78, in get_user\n    cursor.execute(\"SELECT * FROM users WHERE id = %s\", (user_id,))\n  File \"/app/database/postgres.py\", line 156, in execute\n    return self._connection.execute(query, params)\npsycopg2.OperationalError: connection to server at \"localhost\" (127.0.0.1), port 5432 failed: Connection refused\nIs the server running on that host and accepting TCP/IP connections?",
  "commits": [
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
    }
  ],
  "model": "gemini",
  "include_reasoning": true,
  "include_suggestions": true
}
EOF

echo ""
echo "=== Basic Analysis ==="
echo "Sending request to analyze commits with stacktrace..."

# Make the API request
response=$(curl -s -X POST \
  -H "Content-Type: application/json" \
  -d @/tmp/analysis_request.json \
  "$API_URL/analyze-commits-with-stacktrace")

# Check if request was successful
if [ $? -eq 0 ]; then
    echo "✅ Request successful!"
    echo ""
    echo "=== Response Summary ==="
    
    # Extract and display key information using jq if available
    if command -v jq &> /dev/null; then
        echo "Stacktrace Summary:"
        echo "$response" | jq -r '.stack_trace_summary'
        echo ""
        echo "Commits Analyzed: $(echo "$response" | jq -r '.commits_analyzed')"
        echo "Model Used: $(echo "$response" | jq -r '.model_used')"
        echo ""
        echo "=== Top Ranked Commits ==="
        echo "$response" | jq -r '.ranked_commits[] | "\(.commit_sha[0:8]) - \(.message) (Confidence: \(.confidence_score))"'
    else
        echo "Response received (install jq for better formatting):"
        echo "$response" | head -20
    fi
else
    echo "❌ Request failed"
    echo "Response: $response"
fi

echo ""
echo "=== Minimal Analysis (without reasoning) ==="

# Create minimal request
cat > /tmp/minimal_request.json << 'EOF'
{
  "stack_trace": "Traceback (most recent call last):\n  File \"app.py\", line 10, in <module>\n    result = database.query(\"SELECT * FROM users\")\n  File \"/app/database.py\", line 45, in query\n    return self.connection.execute(sql)\nOperationalError: database connection failed",
  "commits": [
    {
      "sha": "minimal123",
      "message": "Fix database connection issue",
      "author": "dev@company.com",
      "date": "2024-01-15T12:00:00",
      "files_changed": ["database.py"],
      "additions": 10,
      "deletions": 2,
      "branch": "main"
    }
  ],
  "model": "claude",
  "include_reasoning": false,
  "include_suggestions": false
}
EOF

# Make minimal request
minimal_response=$(curl -s -X POST \
  -H "Content-Type: application/json" \
  -d @/tmp/minimal_request.json \
  "$API_URL/analyze-commits-with-stacktrace")

if [ $? -eq 0 ]; then
    echo "✅ Minimal analysis successful!"
    if command -v jq &> /dev/null; then
        echo "Top commit: $(echo "$minimal_response" | jq -r '.ranked_commits[0] | "\(.commit_sha[0:8]) - \(.confidence_score)"')"
    else
        echo "Minimal analysis completed"
    fi
else
    echo "❌ Minimal analysis failed"
fi

echo ""
echo "=== Error Handling Example ==="

# Test with invalid data
echo "Testing with empty stacktrace..."
error_response=$(curl -s -X POST \
  -H "Content-Type: application/json" \
  -d '{"stack_trace": "", "commits": [], "model": "gemini"}' \
  "$API_URL/analyze-commits-with-stacktrace")

if [ $? -eq 0 ]; then
    echo "✅ Empty stacktrace handled gracefully"
else
    echo "❌ Error with empty stacktrace: $error_response"
fi

# Clean up
rm -f /tmp/analysis_request.json /tmp/minimal_request.json

echo ""
echo "=== Usage Examples ==="
echo "1. Basic analysis:"
echo "   curl -X POST -H \"Content-Type: application/json\" \\"
echo "     -d @request.json $API_URL/analyze-commits-with-stacktrace"
echo ""
echo "2. Minimal analysis (faster):"
echo "   curl -X POST -H \"Content-Type: application/json\" \\"
echo "     -d '{\"stack_trace\": \"...\", \"commits\": [...], \"include_reasoning\": false}' \\"
echo "     $API_URL/analyze-commits-with-stacktrace"
echo ""
echo "3. Different AI model:"
echo "   curl -X POST -H \"Content-Type: application/json\" \\"
echo "     -d '{\"stack_trace\": \"...\", \"commits\": [...], \"model\": \"claude\"}' \\"
echo "     $API_URL/analyze-commits-with-stacktrace"
echo ""
echo "4. View API documentation:"
echo "   open $API_URL/docs"
echo ""
echo "=== Request Format ==="
echo "The request should include:"
echo "- stack_trace: The error stacktrace to analyze"
echo "- commits: Array of commit objects with sha, message, author, date, files_changed, etc."
echo "- model: AI model to use (gemini, claude, bedrock)"
echo "- include_reasoning: Whether to include detailed reasoning (default: true)"
echo "- include_suggestions: Whether to include suggested fixes (default: true)"
echo ""
echo "=== Response Format ==="
echo "The response includes:"
echo "- stack_trace_summary: Parsed information about the stacktrace"
echo "- commits_analyzed: Number of commits processed"
echo "- ranked_commits: Array of commits sorted by confidence score"
echo "- analysis_timestamp: When the analysis was performed"
echo "- model_used: Which AI model was used"
echo "- analysis_metadata: Additional analysis information" 