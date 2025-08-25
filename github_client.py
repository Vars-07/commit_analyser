"""
GitHub Client Module

This module provides utilities to interact with GitHub API to fetch commit history,
diffs, and metadata for commit analysis.
"""

import os
import re
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from dataclasses import dataclass
from urllib.parse import urlparse

import requests
from github import Github, Repository, Commit, File
from dotenv import load_dotenv

load_dotenv()


@dataclass
class CommitInfo:
    """Represents commit information for analysis."""
    sha: str
    message: str
    author: str
    date: datetime
    files_changed: List[str]
    additions: int
    deletions: int
    diff: str
    branch: str
    url: str
    parent_sha: Optional[str] = None


@dataclass
class FileChange:
    """Represents a file change in a commit."""
    filename: str
    status: str  # added, modified, removed
    additions: int
    deletions: int
    patch: Optional[str] = None
    raw_url: Optional[str] = None


class GitHubClient:
    """Client for interacting with GitHub API."""
    
    def __init__(self, token: Optional[str] = None):
        """Initialize GitHub client with token."""
        self.token = token or os.getenv('GITHUB_TOKEN')
        if not self.token:
            raise ValueError("GitHub token is required. Set GITHUB_TOKEN environment variable.")
        
        # Initialize GitHub client without proxy settings
        self.github = Github(self.token)
        
        # Create a clean session without proxy settings
        self.session = requests.Session()
        # Clear any proxy settings that might be inherited
        self.session.proxies.clear()
        self.session.headers.update({
            'Authorization': f'token {self.token}',
            'Accept': 'application/vnd.github.v3+json'
        })
    
    def extract_repo_info(self, repo_url: str) -> Tuple[str, str]:
        """Extract owner and repo name from GitHub URL."""
        # Handle various GitHub URL formats
        patterns = [
            r'github\.com[:/]([^/]+)/([^/]+?)(?:\.git)?/?$',
            r'github\.com[:/]([^/]+)/([^/]+?)/?$'
        ]
        
        for pattern in patterns:
            match = re.search(pattern, repo_url)
            if match:
                return match.group(1), match.group(2)
        
        raise ValueError(f"Invalid GitHub repository URL: {repo_url}")
    
    def get_repository(self, repo_url: str) -> Repository:
        """Get repository object from URL."""
        owner, repo_name = self.extract_repo_info(repo_url)
        return self.github.get_repo(f"{owner}/{repo_name}")
    
    def get_commits_since(self, repo_url: str, since_date: datetime, 
                         branch: str = "main", max_commits: int = 50) -> List[CommitInfo]:
        """Get commits since a specific date."""
        repo = self.get_repository(repo_url)
        
        try:
            commits = repo.get_commits(since=since_date, sha=branch)
            commit_infos = []
            
            for commit in commits[:max_commits]:
                commit_info = self._convert_to_commit_info(commit, repo_url, branch)
                commit_infos.append(commit_info)
            
            return commit_infos
        except Exception as e:
            print(f"Error fetching commits: {e}")
            return []
    
    def get_commits_by_files(self, repo_url: str, file_paths: List[str], 
                           branch: str = "main", max_commits: int = 2) -> List[CommitInfo]:
        """Get commits that modified specific files."""
        repo = self.get_repository(repo_url)
        commit_infos = []
        
        for file_path in file_paths:
            try:
                # Get file history
                commits = repo.get_commits(path=file_path, sha=branch)
                
                for commit in commits[:max_commits]:
                    commit_info = self._convert_to_commit_info(commit, repo_url, branch)
                    if commit_info not in commit_infos:
                        commit_infos.append(commit_info)
                
            except Exception as e:
                print(f"Error fetching commits for file {file_path}: {e}")
                continue
        
        # Sort by date (newest first)
        commit_infos.sort(key=lambda x: x.date, reverse=True)
        return commit_infos[:max_commits]
    
    def get_commit_details(self, repo_url: str, commit_sha: str) -> Optional[CommitInfo]:
        """Get detailed information about a specific commit."""
        repo = self.get_repository(repo_url)
        
        try:
            commit = repo.get_commit(commit_sha)
            return self._convert_to_commit_info(commit, repo_url)
        except Exception as e:
            print(f"Error fetching commit {commit_sha}: {e}")
            return None
    
    def get_file_content(self, repo_url: str, file_path: str, 
                        ref: str = "main") -> Optional[str]:
        """Get content of a specific file."""
        repo = self.get_repository(repo_url)
        
        try:
            content = repo.get_contents(file_path, ref=ref)
            if isinstance(content, list):
                # Directory
                return None
            return content.decoded_content.decode('utf-8')
        except Exception as e:
            print(f"Error fetching file {file_path}: {e}")
            return None
    
    def search_commits(self, repo_url: str, query: str, 
                      branch: str = "main", max_commits: int = 50) -> List[CommitInfo]:
        """Search commits by message content."""
        repo = self.get_repository(repo_url)
        owner, repo_name = self.extract_repo_info(repo_url)
        
        try:
            # GitHub search API
            search_query = f'repo:{owner}/{repo_name} {query}'
            commits = self.github.search_commits(query=search_query)
            
            commit_infos = []
            for commit in commits[:max_commits]:
                if commit.repository.full_name == f"{owner}/{repo_name}":
                    commit_info = self._convert_to_commit_info(commit, repo_url, branch)
                    commit_infos.append(commit_info)
            
            return commit_infos
        except Exception as e:
            print(f"Error searching commits: {e}")
            return []
    
    def get_commit_diff(self, repo_url: str, commit_sha: str) -> Optional[str]:
        """Get the diff for a specific commit."""
        repo = self.get_repository(repo_url)
        
        try:
            commit = repo.get_commit(commit_sha)
            # Combine patches from all files in the commit
            patches = []
            for file in commit.files:
                if hasattr(file, 'patch') and file.patch:
                    patches.append(f"--- {file.filename}\n+++ {file.filename}\n{file.patch}")
            return "\n\n".join(patches) if patches else None
        except Exception as e:
            print(f"Error fetching diff for commit {commit_sha}: {e}")
            return None
    
    def get_file_changes(self, repo_url: str, commit_sha: str) -> List[FileChange]:
        """Get detailed file changes for a commit."""
        repo = self.get_repository(repo_url)
        
        try:
            commit = repo.get_commit(commit_sha)
            file_changes = []
            
            for file in commit.files:
                file_change = FileChange(
                    filename=file.filename,
                    status=file.status,
                    additions=file.additions,
                    deletions=file.deletions,
                    patch=getattr(file, 'patch', None),
                    raw_url=getattr(file, 'raw_url', None)
                )
                file_changes.append(file_change)
            
            return file_changes
        except Exception as e:
            print(f"Error fetching file changes for commit {commit_sha}: {e}")
            return []
    
    def _convert_to_commit_info(self, commit: Commit, repo_url: str, 
                               branch: str = "main") -> CommitInfo:
        """Convert GitHub commit object to CommitInfo."""
        files_changed = [file.filename for file in commit.files]
        
        # Get parent SHA if available
        parent_sha = None
        if commit.parents:
            parent_sha = commit.parents[0].sha
        
        # Build diff from file patches
        diff_parts = []
        for file in commit.files:
            if hasattr(file, 'patch') and file.patch:
                diff_parts.append(f"--- {file.filename}\n+++ {file.filename}\n{file.patch}")
        diff = "\n\n".join(diff_parts) if diff_parts else ""
        
        return CommitInfo(
            sha=commit.sha,
            message=commit.commit.message,
            author=commit.commit.author.name or commit.author.login,
            date=commit.commit.author.date,
            files_changed=files_changed,
            additions=commit.stats.additions,
            deletions=commit.stats.deletions,
            diff=diff,
            branch=branch,
            url=commit.html_url,
            parent_sha=parent_sha
        )
    
    def get_recent_commits(self, repo_url: str, days: int = 30, 
                          branch: str = "main", max_commits: int = 50) -> List[CommitInfo]:
        """Get recent commits from the last N days."""
        since_date = datetime.now() - timedelta(days=days)
        return self.get_commits_since(repo_url, since_date, branch, max_commits)
    
    def get_commit_statistics(self, commits: List[CommitInfo]) -> Dict:
        """Get statistics about a list of commits."""
        if not commits:
            return {}
        
        total_additions = sum(c.additions for c in commits)
        total_deletions = sum(c.deletions for c in commits)
        unique_files = set()
        for commit in commits:
            unique_files.update(commit.files_changed)
        
        return {
            'total_commits': len(commits),
            'total_additions': total_additions,
            'total_deletions': total_deletions,
            'unique_files_changed': len(unique_files),
            'date_range': {
                'earliest': min(c.date for c in commits).isoformat(),
                'latest': max(c.date for c in commits).isoformat()
            },
            'most_active_author': self._get_most_active_author(commits)
        }
    
    def _get_most_active_author(self, commits: List[CommitInfo]) -> Optional[str]:
        """Get the most active author from a list of commits."""
        author_counts = {}
        for commit in commits:
            author_counts[commit.author] = author_counts.get(commit.author, 0) + 1
        
        if author_counts:
            return max(author_counts.items(), key=lambda x: x[1])[0]
        return None
    
    def filter_commits_by_relevance(self, commits: List[CommitInfo], 
                                  keywords: List[str]) -> List[CommitInfo]:
        """Filter commits by relevance to given keywords."""
        relevant_commits = []
        
        for commit in commits:
            # Check commit message
            message_lower = commit.message.lower()
            if any(keyword.lower() in message_lower for keyword in keywords):
                relevant_commits.append(commit)
                continue
            
            # Check file names
            for file_path in commit.files_changed:
                if any(keyword.lower() in file_path.lower() for keyword in keywords):
                    relevant_commits.append(commit)
                    break
        
        return relevant_commits 