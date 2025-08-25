"""
AI Models Module

This module provides integration with AI models (Gemini and Claude) for analyzing
relationships between stack traces and commits to identify potential root causes.
"""

import os
import json
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    import anthropic
    CLAUDE_AVAILABLE = True
except ImportError:
    CLAUDE_AVAILABLE = False

try:
    import boto3
    BEDROCK_AVAILABLE = True
except ImportError:
    BEDROCK_AVAILABLE = False


def check_model_availability(model_name):
    """Check if a specific model is available with proper credentials."""
    if model_name == "gemini":
        if not GEMINI_AVAILABLE:
            return False, "google-generativeai package not installed"
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            return False, "GEMINI_API_KEY not set"
        return True, "Available"
    
    elif model_name == "claude":
        if not CLAUDE_AVAILABLE:
            return False, "anthropic package not installed"
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            return False, "ANTHROPIC_API_KEY not set"
        return True, "Available"
    
    elif model_name == "bedrock":
        if not BEDROCK_AVAILABLE:
            return False, "boto3 package not installed"
        # Check for AWS credentials
        aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        aws_session_token = os.getenv('AWS_SESSION_TOKEN') or os.getenv('AWS_BEARER_TOKEN_BEDROCK')
        
        if not (aws_access_key and aws_secret_key) and not aws_session_token:
            return False, "AWS credentials not configured"
        return True, "Available"
    
    return False, f"Unknown model: {model_name}"


@dataclass
class AnalysisResult:
    """Result of AI analysis of commit-stack trace relationship."""
    commit_sha: str
    confidence_score: float
    reasoning: str
    relevant_changes: List[str]
    impact_assessment: str
    suggested_fixes: List[str]
    model_used: str


class AIModelAnalyzer:
    """Base class for AI model analysis."""
    
    def __init__(self, model_name: str = "gemini"):
        """Initialize AI model analyzer."""
        self.model_name = model_name.lower()
        self.model = None
        self._initialize_model()
    
    def _initialize_model(self):
        """Initialize the specified AI model."""
        try:
            if self.model_name == "gemini" and GEMINI_AVAILABLE:
                self.model = GeminiAnalyzer()
            elif self.model_name == "claude" and CLAUDE_AVAILABLE:
                try:
                    self.model = ClaudeAnalyzer()
                except Exception as claude_error:
                    print(f"Claude initialization failed: {claude_error}")
                    print("Falling back to Gemini...")
                    if GEMINI_AVAILABLE:
                        try:
                            self.model = GeminiAnalyzer()
                            self.model_name = "gemini"
                        except Exception as gemini_error:
                            print(f"Gemini fallback also failed: {gemini_error}")
                            raise ValueError("Neither Claude nor Gemini are available")
                    else:
                        raise ValueError("Neither Claude nor Gemini are available")
            elif self.model_name == "bedrock" and BEDROCK_AVAILABLE:
                try:
                    self.model = BedrockAnalyzer()
                except Exception as bedrock_error:
                    print(f"Bedrock initialization failed: {bedrock_error}")
                    print("Falling back to other models...")
                    
                    # Try Claude first
                    if CLAUDE_AVAILABLE:
                        try:
                            self.model = ClaudeAnalyzer()
                            self.model_name = "claude"
                            print("✓ Successfully fell back to Claude")
                        except Exception as claude_error:
                            print(f"Claude fallback failed: {claude_error}")
                            # Try Gemini as last resort
                            if GEMINI_AVAILABLE:
                                try:
                                    self.model = GeminiAnalyzer()
                                    self.model_name = "gemini"
                                    print("✓ Successfully fell back to Gemini")
                                except Exception as gemini_error:
                                    print(f"Gemini fallback also failed: {gemini_error}")
                                    raise ValueError("No AI models are available")
                            else:
                                raise ValueError("No AI models are available")
                    # If Claude not available, try Gemini
                    elif GEMINI_AVAILABLE:
                        try:
                            self.model = GeminiAnalyzer()
                            self.model_name = "gemini"
                            print("✓ Successfully fell back to Gemini")
                        except Exception as gemini_error:
                            print(f"Gemini fallback failed: {gemini_error}")
                            raise ValueError("No AI models are available")
                    else:
                        raise ValueError("No AI models are available")
            else:
                raise ValueError(f"Model {self.model_name} not available or not properly configured")
        except Exception as e:
            print(f"Error initializing AI model {self.model_name}: {e}")
            raise e
    
    def analyze_commit_stack_trace_relationship(self, 
                                              stack_trace_info: Dict,
                                              commits: List[Dict],
                                              repo_url: str) -> List[AnalysisResult]:
        """Analyze relationship between stack trace and commits."""
        return self.model.analyze_commit_stack_trace_relationship(
            stack_trace_info, commits, repo_url
        )
    
    def get_most_likely_commit(self, 
                              stack_trace_info: Dict,
                              commits: List[Dict],
                              repo_url: str) -> Optional[AnalysisResult]:
        """Get the most likely commit that caused the stack trace."""
        results = self.analyze_commit_stack_trace_relationship(
            stack_trace_info, commits, repo_url
        )
        
        if not results:
            return None
        
        # Return the result with highest confidence
        return max(results, key=lambda x: x.confidence_score)


class GeminiAnalyzer:
    """Gemini AI model analyzer."""
    
    def __init__(self):
        """Initialize Gemini analyzer."""
        api_key = os.getenv('GEMINI_API_KEY')
        if not api_key:
            raise ValueError("GEMINI_API_KEY environment variable is required")
        
        # Clear any proxy environment variables that might interfere
        original_proxies = {}
        for proxy_var in ['HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy']:
            if proxy_var in os.environ:
                original_proxies[proxy_var] = os.environ[proxy_var]
                del os.environ[proxy_var]
        
        try:
            genai.configure(api_key=api_key)
            self.model = genai.GenerativeModel('gemini-pro')
        finally:
            # Restore original proxy settings
            for proxy_var, value in original_proxies.items():
                os.environ[proxy_var] = value
    
    def analyze_commit_stack_trace_relationship(self, 
                                              stack_trace_info: Dict,
                                              commits: List[Dict],
                                              repo_url: str) -> List[AnalysisResult]:
        """Analyze relationship using Gemini."""
        results = []
        
        for commit in commits:
            try:
                analysis = self._analyze_single_commit(commit, stack_trace_info, repo_url)
                if analysis:
                    results.append(analysis)
            except Exception as e:
                print(f"Error analyzing commit {commit.get('sha', 'unknown')}: {e}")
                continue
        
        return results
    
    def _analyze_single_commit(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> Optional[AnalysisResult]:
        """Analyze a single commit against the stack trace."""
        
        prompt = self._build_analysis_prompt(commit, stack_trace_info, repo_url)
        
        try:
            response = self.model.generate_content(prompt)
            analysis_data = self._parse_gemini_response(response.text)
            
            if analysis_data:
                return AnalysisResult(
                    commit_sha=commit.get('sha', ''),
                    confidence_score=analysis_data.get('confidence_score', 0.0),
                    reasoning=analysis_data.get('reasoning', ''),
                    relevant_changes=analysis_data.get('relevant_changes', []),
                    impact_assessment=analysis_data.get('impact_assessment', ''),
                    suggested_fixes=analysis_data.get('suggested_fixes', []),
                    model_used='gemini'
                )
        except Exception as e:
            print(f"Error in Gemini analysis: {e}")
        
        return None
    
    def _build_analysis_prompt(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> str:
        """Build analysis prompt for Gemini."""
        
        prompt = f"""
You are an expert software engineer analyzing the relationship between a stack trace and a Git commit to determine if the commit likely caused the error.

STACK TRACE INFORMATION:
- Error Type: {stack_trace_info.get('error_type', 'Unknown')}
- Error Message: {stack_trace_info.get('error_message', 'Unknown')}
- Language: {stack_trace_info.get('language', 'Unknown')}
- Framework: {stack_trace_info.get('framework', 'Unknown')}
- Affected Files: {', '.join(stack_trace_info.get('affected_files', []))}
- Function Names: {', '.join(stack_trace_info.get('function_names', []))}
- Line Numbers: {', '.join(map(str, stack_trace_info.get('line_numbers', [])))}

COMMIT INFORMATION:
- SHA: {commit.get('sha', 'Unknown')}
- Message: {commit.get('message', 'Unknown')}
- Author: {commit.get('author', 'Unknown')}
- Date: {commit.get('date', 'Unknown')}
- Files Changed: {', '.join(commit.get('files_changed', []))}
- Additions: {commit.get('additions', 0)}
- Deletions: {commit.get('deletions', 0)}
- Diff: {commit.get('diff', 'No diff available')}

Repository: {repo_url}

Please analyze the relationship between this commit and the stack trace. Consider:
1. Whether the commit modified files mentioned in the stack trace
2. Whether the commit message or changes relate to the error
3. The likelihood that this commit introduced the bug
4. The impact of the changes on the affected code

Respond with a JSON object containing:
{{
    "confidence_score": <float between 0.0 and 1.0>,
    "reasoning": "<detailed explanation of your analysis>",
    "relevant_changes": ["<list of specific changes that might relate to the error>"],
    "impact_assessment": "<assessment of how this commit might have caused the error>",
    "suggested_fixes": ["<list of potential fixes or rollback strategies>"]
}}

Only respond with valid JSON.
"""
        return prompt
    
    def _parse_gemini_response(self, response: str) -> Optional[Dict]:
        """Parse Gemini response into structured data."""
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                return None
            
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error parsing Gemini response: {e}")
            return None


class ClaudeAnalyzer:
    """Claude AI model analyzer using direct Anthropic API."""
    
    def __init__(self):
        """Initialize Claude analyzer."""
        api_key = os.getenv('ANTHROPIC_API_KEY')
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")
        
        # Save entire environment and clear all proxy-related variables
        original_env = dict(os.environ)
        
        # Clear ALL possible proxy-related environment variables
        proxy_vars = [
            'HTTP_PROXY', 'HTTPS_PROXY', 'http_proxy', 'https_proxy',
            'HTTP_PROXY_USER', 'HTTPS_PROXY_USER', 'http_proxy_user', 'https_proxy_user',
            'HTTP_PROXY_PASS', 'HTTPS_PROXY_PASS', 'http_proxy_pass', 'https_proxy_pass',
            'NO_PROXY', 'no_proxy', 'ALL_PROXY', 'all_proxy'
        ]
        
        for var in proxy_vars:
            if var in os.environ:
                del os.environ[var]
        
        try:
            # Also clear any requests session proxies that might be cached
            import requests
            if hasattr(requests.Session, '_default_proxies'):
                requests.Session._default_proxies = {}
            
            # For anthropic 0.25.1, use simple initialization
            self.client = anthropic.Anthropic(api_key=api_key)
        finally:
            # Restore entire environment
            os.environ.clear()
            os.environ.update(original_env)
    
    def analyze_commit_stack_trace_relationship(self, 
                                              stack_trace_info: Dict,
                                              commits: List[Dict],
                                              repo_url: str) -> List[AnalysisResult]:
        """Analyze relationship using Claude."""
        results = []
        
        for commit in commits:
            try:
                analysis = self._analyze_single_commit(commit, stack_trace_info, repo_url)
                if analysis:
                    results.append(analysis)
            except Exception as e:
                print(f"Error analyzing commit {commit.get('sha', 'unknown')}: {e}")
                continue
        
        return results
    
    def _analyze_single_commit(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> Optional[AnalysisResult]:
        """Analyze a single commit against the stack trace."""
        
        prompt = self._build_analysis_prompt(commit, stack_trace_info, repo_url)
        
        try:
            response = self.client.messages.create(
                model="claude-3-sonnet-20240229",
                max_tokens=2000,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )
            
            analysis_data = self._parse_claude_response(response.content[0].text)
            
            if analysis_data:
                return AnalysisResult(
                    commit_sha=commit.get('sha', ''),
                    confidence_score=analysis_data.get('confidence_score', 0.0),
                    reasoning=analysis_data.get('reasoning', ''),
                    relevant_changes=analysis_data.get('relevant_changes', []),
                    impact_assessment=analysis_data.get('impact_assessment', ''),
                    suggested_fixes=analysis_data.get('suggested_fixes', []),
                    model_used='claude'
                )
        except Exception as e:
            print(f"Error in Claude analysis: {e}")
        
        return None
    
    def _build_analysis_prompt(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> str:
        """Build analysis prompt for Claude."""
        
        prompt = f"""
You are an expert software engineer analyzing the relationship between a stack trace and a Git commit to determine if the commit likely caused the error.

STACK TRACE INFORMATION:
- Error Type: {stack_trace_info.get('error_type', 'Unknown')}
- Error Message: {stack_trace_info.get('error_message', 'Unknown')}
- Language: {stack_trace_info.get('language', 'Unknown')}
- Framework: {stack_trace_info.get('framework', 'Unknown')}
- Affected Files: {', '.join(stack_trace_info.get('affected_files', []))}
- Function Names: {', '.join(stack_trace_info.get('function_names', []))}
- Line Numbers: {', '.join(map(str, stack_trace_info.get('line_numbers', [])))}

COMMIT INFORMATION:
- SHA: {commit.get('sha', 'Unknown')}
- Message: {commit.get('message', 'Unknown')}
- Author: {commit.get('author', 'Unknown')}
- Date: {commit.get('date', 'Unknown')}
- Files Changed: {', '.join(commit.get('files_changed', []))}
- Additions: {commit.get('additions', 0)}
- Deletions: {commit.get('deletions', 0)}
- Diff: {commit.get('diff', 'No diff available')}

Repository: {repo_url}

Please analyze the relationship between this commit and the stack trace. Consider:
1. Whether the commit modified files mentioned in the stack trace
2. Whether the commit message or changes relate to the error
3. The likelihood that this commit introduced the bug
4. The impact of the changes on the affected code

Respond with a JSON object containing:
{{
    "confidence_score": <float between 0.0 and 1.0>,
    "reasoning": "<detailed explanation of your analysis>",
    "relevant_changes": ["<list of specific changes that might relate to the error>"],
    "impact_assessment": "<assessment of how this commit might have caused the error>",
    "suggested_fixes": ["<list of potential fixes or rollback strategies>"]
}}

Only respond with valid JSON.
"""
        return prompt
    
    def _parse_claude_response(self, response: str) -> Optional[Dict]:
        """Parse Claude response into structured data."""
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                return None
            
            json_str = response[json_start:json_end]
            return json.loads(json_str)
        
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error parsing Claude response: {e}")
            return None


class BedrockAnalyzer:
    """Claude AI model analyzer using AWS Bedrock."""
    
    def __init__(self):
        """Initialize Bedrock analyzer."""
        if not BEDROCK_AVAILABLE:
            raise ValueError("boto3 is required for Bedrock. Install with: pip install boto3")
        
        # Get AWS credentials from environment
        aws_access_key = os.getenv('AWS_ACCESS_KEY_ID')
        aws_secret_key = os.getenv('AWS_SECRET_ACCESS_KEY')
        aws_session_token = os.getenv('AWS_SESSION_TOKEN') or os.getenv('AWS_BEARER_TOKEN_BEDROCK')
        aws_region = os.getenv('AWS_REGION', 'us-west-2')
        
        # Initialize Bedrock client with credentials
        if aws_session_token:
            # Use session token (temporary credentials)
            self.client = boto3.client(
                service_name='bedrock-runtime',
                region_name=aws_region,
                aws_access_key_id=aws_access_key,
                aws_secret_access_key=aws_secret_key,
                aws_session_token=aws_session_token
            )
        else:
            # Use default credential chain (IAM roles, profiles, etc.)
            self.client = boto3.client(
                service_name='bedrock-runtime',
                region_name=aws_region
            )
        
        # Default model ID for Claude
        self.model_id = os.getenv('BEDROCK_MODEL_ID', 'us.anthropic.claude-sonnet-4-20250514-v1:0')
        
        # Test model access during initialization
        self._test_model_access()
    
    def _test_model_access(self):
        """Test if we have access to the specified model."""
        try:
            # Simple test request
            request_body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 10,
                "messages": [
                    {
                        "role": "user",
                        "content": "test"
                    }
                ]
            }
            
            self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body)
            )
            
        except Exception as e:
            error_msg = str(e)
            if "AccessDeniedException" in error_msg:
                raise ValueError(
                    f"Access denied to Bedrock model '{self.model_id}'. "
                    f"This usually means:\n"
                    f"1. Your AWS account doesn't have Bedrock access enabled\n"
                    f"2. You haven't accepted the model terms of service\n"
                    f"3. The model is not available in your region\n"
                    f"4. Your IAM permissions don't include bedrock:InvokeModel\n\n"
                    f"Run 'python test_bedrock_access.py' to diagnose the issue.\n"
                    f"Error: {error_msg}"
                )
            elif "ValidationException" in error_msg:
                raise ValueError(
                    f"Invalid model ID '{self.model_id}'. "
                    f"Please check the model ID and region.\n"
                    f"Run 'python test_bedrock_access.py' to see available models.\n"
                    f"Error: {error_msg}"
                )
            else:
                raise ValueError(f"Bedrock initialization failed: {error_msg}")
    
    def analyze_commit_stack_trace_relationship(self, 
                                              stack_trace_info: Dict,
                                              commits: List[Dict],
                                              repo_url: str) -> List[AnalysisResult]:
        """Analyze relationship using Claude via Bedrock."""
        results = []
        
        for commit in commits:
            try:
                analysis = self._analyze_single_commit(commit, stack_trace_info, repo_url)
                if analysis:
                    results.append(analysis)
            except Exception as e:
                print(f"Error analyzing commit {commit.get('sha', 'unknown')}: {e}")
                continue
        
        return results
    
    def _analyze_single_commit(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> Optional[AnalysisResult]:
        """Analyze a single commit against the stack trace."""
        
        prompt = self._build_analysis_prompt(commit, stack_trace_info, repo_url)
        
        # Check prompt size (rough estimate: 1 token ≈ 4 characters)
        prompt_size = len(prompt)
        if prompt_size > 30000:  # Conservative limit
            print(f"Warning: Large prompt ({prompt_size} chars), truncating further...")
            # Further truncate the prompt
            prompt = prompt[:25000] + "\n\n[Content truncated due to size limits]"
        
        try:
            # Prepare the request body for Bedrock
            request_body = {
                "anthropic_version": "bedrock-2023-05-31",
                "max_tokens": 1000,  # Reduced from 2000 to save input space
                "messages": [
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            }
            
            # Make the Bedrock API call
            response = self.client.invoke_model(
                modelId=self.model_id,
                body=json.dumps(request_body)
            )
            
            # Parse the response with better error handling
            if not response or 'body' not in response:
                print(f"Error: Invalid response from Bedrock API")
                return None
            
            try:
                response_body = json.loads(response['body'].read())
            except (json.JSONDecodeError, AttributeError) as e:
                print(f"Error parsing Bedrock response body: {e}")
                return None
            
            if not response_body or 'content' not in response_body:
                print(f"Error: Missing content in Bedrock response")
                return None
            
            content_list = response_body.get('content', [])
            if not content_list or len(content_list) == 0:
                print(f"Error: Empty content in Bedrock response")
                return None
            
            content = content_list[0].get('text', '')
            if not content:
                print(f"Error: No text content in Bedrock response")
                return None
            
            analysis_data = self._parse_claude_response(content)
            
            if analysis_data and isinstance(analysis_data, dict):
                return AnalysisResult(
                    commit_sha=commit.get('sha', ''),
                    confidence_score=analysis_data.get('confidence_score', 0.0),
                    reasoning=analysis_data.get('reasoning', ''),
                    relevant_changes=analysis_data.get('relevant_changes', []),
                    impact_assessment=analysis_data.get('impact_assessment', ''),
                    suggested_fixes=analysis_data.get('suggested_fixes', []),
                    model_used='claude-bedrock'
                )
            else:
                print(f"Warning: Failed to parse analysis data for commit {commit.get('sha', 'unknown')}")
                return None
        except Exception as e:
            error_msg = str(e)
            if "Input is too long" in error_msg or "ValidationException" in error_msg:
                print(f"Error: Input too long for Bedrock model. Try reducing the number of commits or using a different model.")
            else:
                print(f"Error in Bedrock analysis: {e}")
        
        return None
    
    def _build_analysis_prompt(self, commit: Dict, stack_trace_info: Dict, 
                              repo_url: str) -> str:
        """Build analysis prompt for Claude via Bedrock."""
        
        # Truncate long fields to prevent input size issues
        def truncate_text(text, max_length=500):
            if not text:
                return ""
            return text[:max_length] + "..." if len(text) > max_length else text
        
        def truncate_list(items, max_items=10, max_length=100):
            if not items:
                return []
            truncated = items[:max_items]
            return [item[:max_length] + "..." if len(item) > max_length else item for item in truncated]
        
        # Truncate commit message and diff
        commit_message = truncate_text(commit.get('message', 'Unknown'), 300)
        diff_content = truncate_text(commit.get('diff', 'No diff available'), 1000)
        
        # Limit files changed and affected files
        files_changed = truncate_list(commit.get('files_changed', []), 15, 50)
        affected_files = truncate_list(stack_trace_info.get('affected_files', []), 10, 50)
        function_names = truncate_list(stack_trace_info.get('function_names', []), 10, 50)
        
        # Limit line numbers
        line_numbers = stack_trace_info.get('line_numbers', [])[:10]
        print(f"Stack trace info: {stack_trace_info}")
        prompt = f"""Analyze if this commit caused the stack trace error.

STACK TRACE:
- Error: {stack_trace_info.get('error_type', 'Unknown')} - {stack_trace_info.get('error_message', 'Unknown')}
- Language: {stack_trace_info.get('language', 'Unknown')}
- Files: {', '.join(affected_files)}
- Functions: {', '.join(function_names)}
- Lines: {', '.join(map(str, line_numbers))}

COMMIT:
- SHA: {commit.get('sha', 'Unknown')[:8]}
- Message: {commit_message}
- Files: {', '.join(files_changed)}
- Changes: +{commit.get('additions', 0)} -{commit.get('deletions', 0)}
- Diff: {diff_content}

Repo: {repo_url}

Analyze the relationship and respond with JSON:
{{
    "confidence_score": <0.0-1.0>,
    "reasoning": "<brief explanation>",
    "relevant_changes": ["<key changes>"],
    "impact_assessment": "<how commit caused error>",
    "suggested_fixes": ["<fixes>"]
}}"""
        
        return prompt
    
    def _parse_claude_response(self, response: str) -> Optional[Dict]:
        """Parse Claude response into structured data."""
        if not response or not isinstance(response, str):
            print(f"Error: Invalid response format - type: {type(response)}")
            return None
        
        try:
            # Extract JSON from response
            json_start = response.find('{')
            json_end = response.rfind('}') + 1
            
            if json_start == -1 or json_end == 0:
                print(f"Error: No JSON found in response: {response[:200]}...")
                return None
            
            json_str = response[json_start:json_end]
            print(f"Debug: Extracted JSON string: {json_str[:200]}...")
            
            parsed_data = json.loads(json_str)
            
            # Validate required fields
            if not isinstance(parsed_data, dict):
                print(f"Error: Response is not a dictionary, got: {type(parsed_data)}")
                return None
            
            # Ensure required fields exist with defaults
            result = {
                'confidence_score': parsed_data.get('confidence_score', 0.0),
                'reasoning': parsed_data.get('reasoning', 'No reasoning provided'),
                'relevant_changes': parsed_data.get('relevant_changes', []),
                'impact_assessment': parsed_data.get('impact_assessment', 'No impact assessment'),
                'suggested_fixes': parsed_data.get('suggested_fixes', [])
            }
            
            print(f"Debug: Successfully parsed response with confidence: {result['confidence_score']}")
            return result
        
        except (json.JSONDecodeError, ValueError) as e:
            print(f"Error parsing Claude response: {e}")
            print(f"Response content: {response[:500]}...")
            return None


class CommitAnalyzerAgent:
    """Main agent class that orchestrates the analysis."""
    
    def __init__(self, model_name: str = "gemini"):
        """Initialize the commit analyzer agent."""
        self.ai_analyzer = AIModelAnalyzer(model_name)
        self.model_name = model_name
    
    def analyze_stack_trace(self, 
                           stack_trace: str,
                           repo_url: str,
                           branch: str = "main",
                           lookback_days: int = 30,
                           max_commits: int = 2) -> Dict[str, Any]:
        """Main method to analyze a stack trace and find potential root cause commits."""
        
        from stack_trace_parser import StackTraceParser
        from github_client import GitHubClient
        
        # Parse stack trace
        parser = StackTraceParser()
        parsed_trace = parser.parse(stack_trace)
        stack_trace_info = parser.extract_key_information(parsed_trace)
        
        # Get GitHub client with error handling
        try:
            github_client = GitHubClient()
        except Exception as e:
            print(f"Error initializing GitHub client: {e}")
            # Return a basic result without GitHub data
            return {
                'stack_trace_analysis': stack_trace_info,
                'commits_analyzed': 0,
                'analysis_results': [],
                'most_likely_commit': None,
                'model_used': self.model_name,
                'analysis_timestamp': datetime.now().isoformat(),
                'error': f"GitHub client initialization failed: {e}"
            }
        
        # Get relevant commits
        commits = self._get_relevant_commits(
            github_client, repo_url, stack_trace_info, branch, lookback_days, max_commits
        )
        commits = commits[:10]
        
        # Analyze with AI
        analysis_results = self.ai_analyzer.analyze_commit_stack_trace_relationship(
            stack_trace_info, commits, repo_url
        )
        
        # Get most likely commit
        most_likely = self.ai_analyzer.get_most_likely_commit(
            stack_trace_info, commits, repo_url
        )
        
        # Prepare results with original commit metadata
        results = {
            'stack_trace_analysis': stack_trace_info,
            'commits_analyzed': len(commits),
            'analysis_results': [
                {
                    'commit_sha': result.commit_sha,
                    'confidence_score': result.confidence_score,
                    'reasoning': result.reasoning,
                    'relevant_changes': result.relevant_changes,
                    'impact_assessment': result.impact_assessment,
                    'suggested_fixes': result.suggested_fixes,
                    'model_used': result.model_used,
                    # Add original commit metadata
                    'author': next((c.get('author', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'message': next((c.get('message', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'date': next((c.get('date', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'files_changed': next((c.get('files_changed', []) for c in commits if c.get('sha') == result.commit_sha), []),
                    'additions': next((c.get('additions', 0) for c in commits if c.get('sha') == result.commit_sha), 0),
                    'deletions': next((c.get('deletions', 0) for c in commits if c.get('sha') == result.commit_sha), 0)
                }
                for result in analysis_results
            ],
            'most_likely_commit': {
                'commit_sha': most_likely.commit_sha,
                'confidence_score': most_likely.confidence_score,
                'reasoning': most_likely.reasoning,
                'relevant_changes': most_likely.relevant_changes,
                'impact_assessment': most_likely.impact_assessment,
                'suggested_fixes': most_likely.suggested_fixes,
                'model_used': most_likely.model_used,
                # Add original commit metadata for most likely commit
                'author': next((c.get('author', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'message': next((c.get('message', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'date': next((c.get('date', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'files_changed': next((c.get('files_changed', []) for c in commits if c.get('sha') == most_likely.commit_sha), []),
                'additions': next((c.get('additions', 0) for c in commits if c.get('sha') == most_likely.commit_sha), 0),
                'deletions': next((c.get('deletions', 0) for c in commits if c.get('sha') == most_likely.commit_sha), 0)
            } if most_likely else None,
            'model_used': self.model_name,
            'analysis_timestamp': datetime.now().isoformat()
        }
        
        return results

    def analyze_stack_trace_with_specific_commits(self, 
                                                stack_trace: str,
                                                repo_url: str,
                                                commit_shas: List[str],
                                                branch: str = "main") -> Dict[str, Any]:
        """Analyze a stack trace against specific commit SHAs to find the most likely root cause."""
        
        from stack_trace_parser import StackTraceParser
        from github_client import GitHubClient
        
        # Parse stack trace
        parser = StackTraceParser()
        parsed_trace = parser.parse(stack_trace)
        stack_trace_info = parser.extract_key_information(parsed_trace)
        
        # Get GitHub client with error handling
        try:
            github_client = GitHubClient()
        except Exception as e:
            print(f"Error initializing GitHub client: {e}")
            # Return a basic result without GitHub data
            return {
                'stack_trace_analysis': stack_trace_info,
                'commits_analyzed': 0,
                'analysis_results': [],
                'most_likely_commit': None,
                'model_used': self.model_name,
                'analysis_timestamp': datetime.now().isoformat(),
                'error': f"GitHub client initialization failed: {e}"
            }
        
        # Get specific commits by SHA
        commits = self._get_commits_by_shas(github_client, repo_url, commit_shas)
        
        if not commits:
            return {
                'stack_trace_analysis': stack_trace_info,
                'commits_analyzed': 0,
                'analysis_results': [],
                'most_likely_commit': None,
                'model_used': self.model_name,
                'analysis_timestamp': datetime.now().isoformat(),
                'error': f"No valid commits found for the provided SHAs: {commit_shas}"
            }
        
        # Analyze with AI
        analysis_results = self.ai_analyzer.analyze_commit_stack_trace_relationship(
            stack_trace_info, commits, repo_url
        )
        
        # Get most likely commit
        most_likely = self.ai_analyzer.get_most_likely_commit(
            stack_trace_info, commits, repo_url
        )
        
        # Prepare results with original commit metadata
        results = {
            'stack_trace_analysis': stack_trace_info,
            'commits_analyzed': len(commits),
            'analysis_results': [
                {
                    'commit_sha': result.commit_sha,
                    'confidence_score': result.confidence_score,
                    'reasoning': result.reasoning,
                    'relevant_changes': result.relevant_changes,
                    'impact_assessment': result.impact_assessment,
                    'suggested_fixes': result.suggested_fixes,
                    'model_used': result.model_used,
                    # Add original commit metadata
                    'author': next((c.get('author', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'message': next((c.get('message', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'date': next((c.get('date', 'Unknown') for c in commits if c.get('sha') == result.commit_sha), 'Unknown'),
                    'files_changed': next((c.get('files_changed', []) for c in commits if c.get('sha') == result.commit_sha), []),
                    'additions': next((c.get('additions', 0) for c in commits if c.get('sha') == result.commit_sha), 0),
                    'deletions': next((c.get('deletions', 0) for c in commits if c.get('sha') == result.commit_sha), 0)
                }
                for result in analysis_results
            ],
            'most_likely_commit': {
                'commit_sha': most_likely.commit_sha,
                'confidence_score': most_likely.confidence_score,
                'reasoning': most_likely.reasoning,
                'relevant_changes': most_likely.relevant_changes,
                'impact_assessment': most_likely.impact_assessment,
                'suggested_fixes': most_likely.suggested_fixes,
                'model_used': most_likely.model_used,
                # Add original commit metadata for most likely commit
                'author': next((c.get('author', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'message': next((c.get('message', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'date': next((c.get('date', 'Unknown') for c in commits if c.get('sha') == most_likely.commit_sha), 'Unknown'),
                'files_changed': next((c.get('files_changed', []) for c in commits if c.get('sha') == most_likely.commit_sha), []),
                'additions': next((c.get('additions', 0) for c in commits if c.get('sha') == most_likely.commit_sha), 0),
                'deletions': next((c.get('deletions', 0) for c in commits if c.get('sha') == most_likely.commit_sha), 0)
            } if most_likely else None,
            'model_used': self.model_name,
            'analysis_timestamp': datetime.now().isoformat(),
            'analyzed_commit_shas': commit_shas
        }
        
        return results
    
    def _get_commits_by_shas(self, github_client, repo_url: str, commit_shas: List[str]) -> List[Dict]:
        """Get specific commits by their SHAs."""
        commits = []
        
        for sha in commit_shas:
            try:
                commit_info = github_client.get_commit_details(repo_url, sha)
                if commit_info:
                    commits.append(self._commit_to_dict(commit_info))
            except Exception as e:
                print(f"Error fetching commit {sha}: {e}")
                continue
        
        return commits

    def _get_relevant_commits(self, github_client, repo_url: str, 
                            stack_trace_info: Dict, branch: str, 
                            lookback_days: int, max_commits: int) -> List[Dict]:
        """Get relevant commits for analysis."""
        commits = []
        
        # Get commits by affected files
        affected_files = stack_trace_info.get('affected_files', [])
        if affected_files:
            file_commits = github_client.get_commits_by_files(
                repo_url, affected_files, branch, max_commits
            )
            commits.extend([self._commit_to_dict(c) for c in file_commits])
        
        # Get recent commits
        recent_commits = github_client.get_recent_commits(
            repo_url, lookback_days, branch, max_commits
        )
        commits.extend([self._commit_to_dict(c) for c in recent_commits])
        
        # Remove duplicates and sort by date
        unique_commits = {}
        for commit in commits:
            if commit['sha'] not in unique_commits:
                unique_commits[commit['sha']] = commit
        
        sorted_commits = sorted(
            unique_commits.values(), 
            key=lambda x: x['date'], 
            reverse=True
        )
        
        return sorted_commits[:max_commits]
    
    def _commit_to_dict(self, commit) -> Dict:
        """Convert commit object to dictionary."""
        return {
            'sha': commit.sha,
            'message': commit.message,
            'author': commit.author,
            'date': commit.date.isoformat(),
            'files_changed': commit.files_changed,
            'additions': commit.additions,
            'deletions': commit.deletions,
            'diff': commit.diff,
            'branch': commit.branch,
            'url': commit.url,
            'parent_sha': commit.parent_sha
        } 