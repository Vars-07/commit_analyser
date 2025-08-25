"""
Main Commit Analyzer Module

This module provides the main interface for analyzing stack traces and identifying
potential root cause commits using AI models.
"""

import os
from typing import Dict, List, Optional, Any
from datetime import datetime
from dotenv import load_dotenv

from stack_trace_parser import StackTraceParser
from github_client import GitHubClient
from ai_models import CommitAnalyzerAgent

load_dotenv()


class CommitAnalyzer:
    """Main class for commit analysis functionality."""
    
    def __init__(self, model_name: str = None):
        """Initialize the commit analyzer."""
        self.model_name = model_name or os.getenv('DEFAULT_MODEL', 'gemini')
        self.agent = CommitAnalyzerAgent(self.model_name)
        self.parser = StackTraceParser()
        self.github_client = GitHubClient()
    
    def analyze_stack_trace(self, 
                           stack_trace: str,
                           repo_url: str,
                           branch: str = "main",
                           lookback_days: int = 30,
                           max_commits: int = 50) -> Dict[str, Any]:
        """Analyze a stack trace and find potential root cause commits."""
        
        try:
            # Validate inputs
            if not stack_trace.strip():
                raise ValueError("Stack trace cannot be empty")
            
            if not repo_url.strip():
                raise ValueError("Repository URL cannot be empty")
            
            # Perform analysis
            results = self.agent.analyze_stack_trace(
                stack_trace=stack_trace,
                repo_url=repo_url,
                branch=branch,
                lookback_days=lookback_days,
                max_commits=max_commits
            )
            
            # Add metadata
            results['analysis_metadata'] = {
                'model_used': self.model_name,
                'analysis_duration': datetime.now().isoformat(),
                'parameters': {
                    'branch': branch,
                    'lookback_days': lookback_days,
                    'max_commits': max_commits
                }
            }
            
            return results
            
        except Exception as e:
            return {
                'error': str(e),
                'analysis_metadata': {
                    'model_used': self.model_name,
                    'analysis_duration': datetime.now().isoformat(),
                    'error_timestamp': datetime.now().isoformat()
                }
            }

    def analyze_stack_trace_with_specific_commits(self, 
                                                stack_trace: str,
                                                repo_url: str,
                                                commit_shas: List[str],
                                                branch: str = "main") -> Dict[str, Any]:
        """Analyze a stack trace against specific commit SHAs to find the most likely root cause."""
        
        try:
            # Validate inputs
            if not stack_trace.strip():
                raise ValueError("Stack trace cannot be empty")
            
            if not repo_url.strip():
                raise ValueError("Repository URL cannot be empty")
            
            if not commit_shas:
                raise ValueError("At least one commit SHA must be provided")
            
            # Clean and validate commit SHAs
            cleaned_shas = []
            for sha in commit_shas:
                sha = sha.strip()
                if sha and len(sha) >= 7:  # Minimum SHA length
                    cleaned_shas.append(sha)
            
            if not cleaned_shas:
                raise ValueError("No valid commit SHAs provided")
            
            # Perform analysis
            results = self.agent.analyze_stack_trace_with_specific_commits(
                stack_trace=stack_trace,
                repo_url=repo_url,
                commit_shas=cleaned_shas,
                branch=branch
            )
            
            # Add metadata
            results['analysis_metadata'] = {
                'model_used': self.model_name,
                'analysis_duration': datetime.now().isoformat(),
                'parameters': {
                    'branch': branch,
                    'commit_shas': cleaned_shas,
                    'analysis_type': 'specific_commits'
                }
            }
            
            return results
            
        except Exception as e:
            return {
                'error': str(e),
                'analysis_metadata': {
                    'model_used': self.model_name,
                    'analysis_duration': datetime.now().isoformat(),
                    'error_timestamp': datetime.now().isoformat()
                }
            }
    
    def get_commit_details(self, repo_url: str, commit_sha: str) -> Optional[Dict]:
        """Get detailed information about a specific commit."""
        try:
            commit_info = self.github_client.get_commit_details(repo_url, commit_sha)
            if commit_info:
                return {
                    'sha': commit_info.sha,
                    'message': commit_info.message,
                    'author': commit_info.author,
                    'date': commit_info.date.isoformat(),
                    'files_changed': commit_info.files_changed,
                    'additions': commit_info.additions,
                    'deletions': commit_info.deletions,
                    'diff': commit_info.diff,
                    'url': commit_info.url,
                    'parent_sha': commit_info.parent_sha
                }
        except Exception as e:
            print(f"Error getting commit details: {e}")
        
        return None
    
    def get_file_changes(self, repo_url: str, commit_sha: str) -> List[Dict]:
        """Get detailed file changes for a commit."""
        try:
            file_changes = self.github_client.get_file_changes(repo_url, commit_sha)
            return [
                {
                    'filename': fc.filename,
                    'status': fc.status,
                    'additions': fc.additions,
                    'deletions': fc.deletions,
                    'patch': fc.patch if hasattr(fc, 'patch') else None,
                    'raw_url': fc.raw_url if hasattr(fc, 'raw_url') else None
                }
                for fc in file_changes
            ]
        except Exception as e:
            print(f"Error getting file changes: {e}")
            return []
    
    def search_commits(self, repo_url: str, query: str, 
                      branch: str = "main", max_commits: int = 50) -> List[Dict]:
        """Search commits by message content."""
        try:
            commits = self.github_client.search_commits(repo_url, query, branch, max_commits)
            return [
                {
                    'sha': commit.sha,
                    'message': commit.message,
                    'author': commit.author,
                    'date': commit.date.isoformat(),
                    'files_changed': commit.files_changed,
                    'additions': commit.additions,
                    'deletions': commit.deletions,
                    'url': commit.url
                }
                for commit in commits
            ]
        except Exception as e:
            print(f"Error searching commits: {e}")
            return []
    
    def get_recent_commits(self, repo_url: str, days: int = 30, 
                          branch: str = "main", max_commits: int = 50) -> List[Dict]:
        """Get recent commits from the repository."""
        try:
            commits = self.github_client.get_recent_commits(repo_url, days, branch, max_commits)
            return [
                {
                    'sha': commit.sha,
                    'message': commit.message,
                    'author': commit.author,
                    'date': commit.date.isoformat(),
                    'files_changed': commit.files_changed,
                    'additions': commit.additions,
                    'deletions': commit.deletions,
                    'url': commit.url
                }
                for commit in commits
            ]
        except Exception as e:
            print(f"Error getting recent commits: {e}")
            return []
    
    def parse_stack_trace_only(self, stack_trace: str) -> Dict:
        """Parse stack trace without performing commit analysis."""
        try:
            parsed_trace = self.parser.parse(stack_trace)
            return {
                'parsed_trace': self.parser.to_json(parsed_trace),
                'key_information': self.parser.extract_key_information(parsed_trace),
                'most_relevant_frames': [
                    {
                        'function_name': frame.function_name,
                        'file_path': frame.file_path,
                        'line_number': frame.line_number,
                        'column_number': frame.column_number
                    }
                    for frame in self.parser.get_most_relevant_frames(parsed_trace)
                ]
            }
        except Exception as e:
            return {'error': str(e)}
    
    def get_commit_statistics(self, repo_url: str, days: int = 30, 
                            branch: str = "main", max_commits: int = 50) -> Dict:
        """Get statistics about recent commits."""
        try:
            commits = self.github_client.get_recent_commits(repo_url, days, branch, max_commits)
            return self.github_client.get_commit_statistics(commits)
        except Exception as e:
            print(f"Error getting commit statistics: {e}")
            return {}
    
    def filter_commits_by_relevance(self, commits: List[Dict], 
                                  keywords: List[str]) -> List[Dict]:
        """Filter commits by relevance to given keywords."""
        try:
            # Convert dict commits to CommitInfo objects for filtering
            commit_objects = []
            for commit_dict in commits:
                # Create a simple object with the required attributes
                class CommitObj:
                    def __init__(self, data):
                        self.sha = data['sha']
                        self.message = data['message']
                        self.files_changed = data.get('files_changed', [])
                
                commit_objects.append(CommitObj(commit_dict))
            
            filtered_objects = self.github_client.filter_commits_by_relevance(
                commit_objects, keywords
            )
            
            return [
                {
                    'sha': commit.sha,
                    'message': commit.message,
                    'files_changed': commit.files_changed
                }
                for commit in filtered_objects
            ]
        except Exception as e:
            print(f"Error filtering commits: {e}")
            return commits
    
    def batch_analyze(self, stack_traces: List[str], repo_url: str, 
                     branch: str = "main", lookback_days: int = 30, 
                     max_commits: int = 50) -> List[Dict]:
        """Analyze multiple stack traces in batch."""
        results = []
        
        for i, stack_trace in enumerate(stack_traces):
            print(f"Analyzing stack trace {i+1}/{len(stack_traces)}")
            
            result = self.analyze_stack_trace(
                stack_trace=stack_trace,
                repo_url=repo_url,
                branch=branch,
                lookback_days=lookback_days,
                max_commits=max_commits
            )
            
            result['stack_trace_index'] = i
            results.append(result)
        
        return results
    
    def export_results(self, results: Dict, format: str = "json") -> str:
        """Export analysis results in various formats."""
        if format.lower() == "json":
            import json
            return json.dumps(results, indent=2)
        elif format.lower() == "csv":
            import csv
            import io
            
            output = io.StringIO()
            writer = csv.writer(output)
            
            # Write header
            writer.writerow([
                'Commit SHA', 'Confidence Score', 'Reasoning', 
                'Relevant Changes', 'Impact Assessment', 'Model Used'
            ])
            
            # Write data
            for result in results.get('analysis_results', []):
                writer.writerow([
                    result.get('commit_sha', ''),
                    result.get('confidence_score', 0),
                    result.get('reasoning', ''),
                    '; '.join(result.get('relevant_changes', [])),
                    result.get('impact_assessment', ''),
                    result.get('model_used', '')
                ])
            
            return output.getvalue()
        else:
            raise ValueError(f"Unsupported export format: {format}")


# Convenience function for quick analysis
def quick_analyze(stack_trace: str, repo_url: str, model: str = "gemini") -> Dict:
    """Quick analysis function for simple use cases."""
    analyzer = CommitAnalyzer(model)
    return analyzer.analyze_stack_trace(stack_trace, repo_url)


if __name__ == "__main__":
    # Example usage
    example_stack_trace = """
Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['value'] / data['count']
KeyError: 'count'
    """
    
    example_repo = "https://github.com/example/repo"
    
    analyzer = CommitAnalyzer()
    results = analyzer.analyze_stack_trace(example_stack_trace, example_repo)
    print("Analysis Results:", results) 