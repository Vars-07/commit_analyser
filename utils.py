"""
Utility Module for Commit Analyzer Agent

This module provides utility functions and helper classes for the commit analyzer agent.
"""

import os
import json
import csv
import re
from typing import Dict, List, Optional, Any, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@dataclass
class AnalysisConfig:
    """Configuration for commit analysis."""
    model_name: str = "gemini"
    lookback_days: int = 30
    max_commits: int = 50
    branch: str = "main"
    confidence_threshold: float = 0.3
    include_suggested_fixes: bool = True
    export_format: str = "json"


class ResultExporter:
    """Utility class for exporting analysis results."""
    
    @staticmethod
    def to_json(results: Dict[str, Any], filepath: Optional[str] = None) -> str:
        """Export results to JSON format."""
        json_data = json.dumps(results, indent=2, default=str)
        
        if filepath:
            with open(filepath, 'w') as f:
                f.write(json_data)
            logger.info(f"Results exported to {filepath}")
        
        return json_data
    
    @staticmethod
    def to_csv(results: Dict[str, Any], filepath: Optional[str] = None) -> str:
        """Export results to CSV format."""
        analysis_results = results.get('analysis_results', [])
        
        if not analysis_results:
            return ""
        
        # Prepare CSV data
        csv_data = []
        for result in analysis_results:
            csv_data.append({
                'Commit SHA': result.get('commit_sha', ''),
                'Confidence Score': result.get('confidence_score', 0),
                'Reasoning': result.get('reasoning', ''),
                'Relevant Changes': '; '.join(result.get('relevant_changes', [])),
                'Impact Assessment': result.get('impact_assessment', ''),
                'Suggested Fixes': '; '.join(result.get('suggested_fixes', [])),
                'Model Used': result.get('model_used', ''),
                'Author': result.get('author', ''),
                'Date': result.get('date', ''),
                'Files Changed': len(result.get('files_changed', []))
            })
        
        # Convert to CSV string
        output = []
        if csv_data:
            fieldnames = csv_data[0].keys()
            writer = csv.DictWriter(output, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_data)
        
        csv_string = '\n'.join(output)
        
        if filepath:
            with open(filepath, 'w', newline='') as f:
                f.write(csv_string)
            logger.info(f"Results exported to {filepath}")
        
        return csv_string
    
    @staticmethod
    def to_markdown(results: Dict[str, Any], filepath: Optional[str] = None) -> str:
        """Export results to Markdown format."""
        md_lines = []
        
        # Header
        md_lines.append("# Commit Analysis Results")
        md_lines.append(f"**Analysis Date:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        md_lines.append(f"**Model Used:** {results.get('model_used', 'Unknown')}")
        md_lines.append(f"**Commits Analyzed:** {results.get('commits_analyzed', 0)}")
        md_lines.append("")
        
        # Stack trace summary
        stack_info = results.get('stack_trace_analysis', {})
        md_lines.append("## Stack Trace Summary")
        md_lines.append(f"- **Error Type:** {stack_info.get('error_type', 'Unknown')}")
        md_lines.append(f"- **Language:** {stack_info.get('language', 'Unknown')}")
        md_lines.append(f"- **Framework:** {stack_info.get('framework', 'Unknown')}")
        md_lines.append(f"- **Files Affected:** {', '.join(stack_info.get('affected_files', []))}")
        md_lines.append("")
        
        # Most likely commit
        most_likely = results.get('most_likely_commit')
        if most_likely:
            md_lines.append("## Most Likely Root Cause")
            md_lines.append(f"**Commit:** `{most_likely.get('commit_sha', 'Unknown')}`")
            md_lines.append(f"**Confidence:** {most_likely.get('confidence_score', 0):.2%}")
            md_lines.append(f"**Reasoning:** {most_likely.get('reasoning', 'No reasoning provided')}")
            md_lines.append(f"**Impact Assessment:** {most_likely.get('impact_assessment', 'No impact assessment')}")
            md_lines.append("")
            
            if most_likely.get('suggested_fixes'):
                md_lines.append("### Suggested Fixes")
                for i, fix in enumerate(most_likely.get('suggested_fixes', []), 1):
                    md_lines.append(f"{i}. {fix}")
                md_lines.append("")
        
        # All results table
        analysis_results = results.get('analysis_results', [])
        if analysis_results:
            md_lines.append("## All Analysis Results")
            md_lines.append("")
            md_lines.append("| Commit SHA | Confidence | Author | Message | Files Changed |")
            md_lines.append("|------------|------------|--------|---------|---------------|")
            
            for result in analysis_results:
                sha = result.get('commit_sha', '')[:8]
                confidence = f"{result.get('confidence_score', 0):.2%}"
                author = result.get('author', 'Unknown')
                message = result.get('message', '')[:50] + '...' if len(result.get('message', '')) > 50 else result.get('message', '')
                files_changed = len(result.get('files_changed', []))
                
                md_lines.append(f"| {sha} | {confidence} | {author} | {message} | {files_changed} |")
        
        markdown_content = '\n'.join(md_lines)
        
        if filepath:
            with open(filepath, 'w') as f:
                f.write(markdown_content)
            logger.info(f"Results exported to {filepath}")
        
        return markdown_content


class StackTraceValidator:
    """Utility class for validating stack traces."""
    
    @staticmethod
    def is_valid_stack_trace(stack_trace: str) -> bool:
        """Check if the stack trace is valid."""
        if not stack_trace or not stack_trace.strip():
            return False
        
        # Check for common stack trace patterns
        patterns = [
            r'Traceback \(most recent call last\):',
            r'Exception in thread',
            r'Error:',
            r'at ',
            r'File "',
            r'\.java:',
            r'\.js:',
            r'\.py:',
            r'\.cs:'
        ]
        
        stack_trace_lower = stack_trace.lower()
        return any(re.search(pattern, stack_trace_lower) for pattern in patterns)
    
    @staticmethod
    def clean_stack_trace(stack_trace: str) -> str:
        """Clean and normalize stack trace."""
        # Remove extra whitespace
        cleaned = re.sub(r'\n\s*\n', '\n', stack_trace.strip())
        
        # Normalize line endings
        cleaned = cleaned.replace('\r\n', '\n').replace('\r', '\n')
        
        return cleaned
    
    @staticmethod
    def extract_error_type(stack_trace: str) -> Optional[str]:
        """Extract error type from stack trace."""
        error_patterns = [
            r'(\w+Error):',
            r'(\w+Exception):',
            r'Error: (.+)',
            r'Exception: (.+)'
        ]
        
        for pattern in error_patterns:
            match = re.search(pattern, stack_trace)
            if match:
                return match.group(1)
        
        return None


class CommitAnalyzer:
    """Utility class for commit analysis operations."""
    
    @staticmethod
    def filter_by_confidence(results: List[Dict], threshold: float = 0.3) -> List[Dict]:
        """Filter results by confidence threshold."""
        return [result for result in results if result.get('confidence_score', 0) >= threshold]
    
    @staticmethod
    def sort_by_confidence(results: List[Dict], reverse: bool = True) -> List[Dict]:
        """Sort results by confidence score."""
        return sorted(results, key=lambda x: x.get('confidence_score', 0), reverse=reverse)
    
    @staticmethod
    def group_by_author(results: List[Dict]) -> Dict[str, List[Dict]]:
        """Group results by commit author."""
        grouped = {}
        for result in results:
            author = result.get('author', 'Unknown')
            if author not in grouped:
                grouped[author] = []
            grouped[author].append(result)
        return grouped
    
    @staticmethod
    def get_top_commits(results: List[Dict], top_n: int = 5) -> List[Dict]:
        """Get top N commits by confidence score."""
        sorted_results = CommitAnalyzer.sort_by_confidence(results)
        return sorted_results[:top_n]
    
    @staticmethod
    def calculate_statistics(results: List[Dict]) -> Dict[str, Any]:
        """Calculate statistics from analysis results."""
        if not results:
            return {}
        
        confidence_scores = [r.get('confidence_score', 0) for r in results]
        
        return {
            'total_commits': len(results),
            'average_confidence': sum(confidence_scores) / len(confidence_scores),
            'max_confidence': max(confidence_scores),
            'min_confidence': min(confidence_scores),
            'high_confidence_count': len([s for s in confidence_scores if s > 0.7]),
            'medium_confidence_count': len([s for s in confidence_scores if 0.4 <= s <= 0.7]),
            'low_confidence_count': len([s for s in confidence_scores if s < 0.4])
        }


class GitHubURLParser:
    """Utility class for parsing GitHub URLs."""
    
    @staticmethod
    def parse_repo_url(url: str) -> Tuple[Optional[str], Optional[str]]:
        """Parse GitHub repository URL to extract owner and repo name."""
        patterns = [
            r'github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$',
            r'github\.com[:/]([^/]+)/([^/]+?)/?$'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, url)
            if match:
                return match.group(1), match.group(2)
        
        return None, None
    
    @staticmethod
    def is_valid_github_url(url: str) -> bool:
        """Check if URL is a valid GitHub repository URL."""
        owner, repo = GitHubURLParser.parse_repo_url(url)
        return owner is not None and repo is not None
    
    @staticmethod
    def normalize_url(url: str) -> str:
        """Normalize GitHub URL to standard format."""
        if not url.startswith('http'):
            url = 'https://' + url
        
        # Remove trailing slash and .git
        url = url.rstrip('/')
        if url.endswith('.git'):
            url = url[:-4]
        
        return url


class PerformanceMonitor:
    """Utility class for monitoring analysis performance."""
    
    def __init__(self):
        self.start_time = None
        self.end_time = None
        self.metrics = {}
    
    def start(self):
        """Start performance monitoring."""
        self.start_time = datetime.now()
    
    def end(self):
        """End performance monitoring."""
        self.end_time = datetime.now()
    
    def add_metric(self, name: str, value: Any):
        """Add a custom metric."""
        self.metrics[name] = value
    
    def get_duration(self) -> Optional[timedelta]:
        """Get analysis duration."""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return None
    
    def get_summary(self) -> Dict[str, Any]:
        """Get performance summary."""
        duration = self.get_duration()
        return {
            'duration_seconds': duration.total_seconds() if duration else None,
            'start_time': self.start_time.isoformat() if self.start_time else None,
            'end_time': self.end_time.isoformat() if self.end_time else None,
            'metrics': self.metrics
        }


def setup_logging(log_level: str = "INFO", log_file: Optional[str] = None):
    """Setup logging configuration."""
    level = getattr(logging, log_level.upper(), logging.INFO)
    
    config = {
        'level': level,
        'format': '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    }
    
    if log_file:
        config['filename'] = log_file
    
    logging.basicConfig(**config)


def load_config(config_file: str) -> Dict[str, Any]:
    """Load configuration from file."""
    try:
        with open(config_file, 'r') as f:
            return json.load(f)
    except Exception as e:
        logger.error(f"Error loading config file {config_file}: {e}")
        return {}


def save_config(config: Dict[str, Any], config_file: str):
    """Save configuration to file."""
    try:
        with open(config_file, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Configuration saved to {config_file}")
    except Exception as e:
        logger.error(f"Error saving config file {config_file}: {e}")


def create_example_config() -> Dict[str, Any]:
    """Create example configuration."""
    return {
        "default_model": "gemini",
        "github_token": "your_github_token_here",
        "gemini_api_key": "your_gemini_api_key_here",
        "anthropic_api_key": "your_anthropic_api_key_here",
        "analysis": {
            "default_lookback_days": 30,
            "default_max_commits": 50,
            "default_branch": "main",
            "confidence_threshold": 0.3
        },
        "export": {
            "default_format": "json",
            "include_timestamps": True,
            "include_metadata": True
        },
        "logging": {
            "level": "INFO",
            "file": None
        }
    } 