"""
FastAPI Backend for Commit Analyzer Agent

This module provides a REST API for analyzing stack traces and identifying
potential root cause commits using AI models.
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional, Dict, Any
import uvicorn
import json
from datetime import datetime
import asyncio
from concurrent.futures import ThreadPoolExecutor

from ai_models import CommitAnalyzerAgent


# Pydantic models for request/response
class AnalysisRequest(BaseModel):
    stack_trace: str = Field(..., description="The stack trace to analyze")
    repo_url: str = Field(..., description="GitHub repository URL")
    branch: str = Field("main", description="Repository branch")
    lookback_days: int = Field(30, ge=1, le=90, description="Days to look back for commits")
    max_commits: int = Field(50, ge=10, le=100, description="Maximum commits to analyze")
    model: str = Field("gemini", description="AI model to use (gemini, claude, or bedrock)")


class SpecificCommitsAnalysisRequest(BaseModel):
    stack_trace: str = Field(..., description="The stack trace to analyze")
    repo_url: str = Field(..., description="GitHub repository URL")
    branch: str = Field("main", description="Repository branch")
    commit_shas: List[str] = Field(..., description="List of specific commit SHAs to analyze")
    model: str = Field("gemini", description="AI model to use (gemini, claude, or bedrock)")


class CommitAnalysisResult(BaseModel):
    commit_sha: str
    confidence_score: float
    reasoning: str
    relevant_changes: List[str]
    impact_assessment: str
    suggested_fixes: List[str]
    model_used: str


class AnalysisResponse(BaseModel):
    stack_trace_analysis: Dict[str, Any]
    commits_analyzed: int
    analysis_results: List[CommitAnalysisResult]
    most_likely_commit: Optional[CommitAnalysisResult]
    model_used: str
    analysis_timestamp: str
    analysis_metadata: Dict[str, Any]


class BatchAnalysisRequest(BaseModel):
    stack_traces: List[str] = Field(..., description="List of stack traces to analyze")
    repo_url: str = Field(..., description="GitHub repository URL")
    branch: str = Field("main", description="Repository branch")
    lookback_days: int = Field(30, ge=1, le=90, description="Days to look back for commits")
    max_commits: int = Field(50, ge=10, le=100, description="Maximum commits to analyze")
    model: str = Field("gemini", description="AI model to use (gemini, claude, or bedrock)")


class BatchAnalysisResponse(BaseModel):
    results: List[AnalysisResponse]
    total_analyses: int
    successful_analyses: int
    failed_analyses: int
    batch_timestamp: str


class CommitSearchRequest(BaseModel):
    repo_url: str = Field(..., description="GitHub repository URL")
    query: str = Field(..., description="Search query for commits")
    branch: str = Field("main", description="Repository branch")
    max_commits: int = Field(50, ge=10, le=100, description="Maximum commits to return")


class CommitInfo(BaseModel):
    sha: str
    message: str
    author: str
    date: str
    files_changed: List[str]
    additions: int
    deletions: int
    url: str


class RepositoryStats(BaseModel):
    total_commits: int
    total_additions: int
    total_deletions: int
    unique_files_changed: int
    date_range: Dict[str, str]
    most_active_author: Optional[str]


class CommitData(BaseModel):
    """Represents a commit for analysis."""
    sha: str = Field(..., description="Commit SHA")
    message: str = Field(..., description="Commit message")
    author: str = Field(..., description="Commit author")
    date: str = Field(..., description="Commit date (ISO format)")
    files_changed: List[str] = Field(default=[], description="List of files changed")
    additions: int = Field(default=0, description="Number of additions")
    deletions: int = Field(default=0, description="Number of deletions")
    branch: str = Field(default="main", description="Branch name")
    repo_url: Optional[str] = Field(None, description="Repository URL")


class CommitStacktraceAnalysisRequest(BaseModel):
    """Request model for analyzing commits with a stacktrace."""
    stack_trace: str = Field(..., description="The stack trace to analyze")
    commits: List[CommitData] = Field(..., description="List of commits to analyze")
    model: str = Field("gemini", description="AI model to use (gemini, claude, or bedrock)")
    include_reasoning: bool = Field(True, description="Include detailed reasoning in response")
    include_suggestions: bool = Field(True, description="Include suggested fixes in response")


class CommitStacktraceAnalysisResponse(BaseModel):
    """Response model for commit-stacktrace analysis."""
    stack_trace_summary: Dict[str, Any]
    commits_analyzed: int
    ranked_commits: List[CommitAnalysisResult]
    analysis_timestamp: str
    model_used: str
    analysis_metadata: Dict[str, Any]


# Initialize FastAPI app
app = FastAPI(
    title="Commit Analyzer Agent API",
    description="AI-powered API for analyzing stack traces and identifying potential root cause commits",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc"
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global executor for background tasks
executor = ThreadPoolExecutor(max_workers=4)

# In-memory storage for background tasks (in production, use Redis or database)
background_tasks = {}


@app.get("/")
async def root():
    """Root endpoint with API information."""
    return {
        "message": "Commit Analyzer Agent API",
        "version": "1.0.0",
        "docs": "/docs",
        "endpoints": {
            "analyze": "/analyze",
            "batch_analyze": "/batch-analyze",
            "search_commits": "/search-commits",
            "repository_stats": "/repository-stats",
            "health": "/health"
        }
    }


@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "version": "1.0.0"
    }


@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_stack_trace(request: AnalysisRequest):
    """Analyze a single stack trace and identify potential root cause commits."""
    try:
        agent = CommitAnalyzerAgent(model_name=request.model)
        results = agent.analyze_stack_trace(
            stack_trace=request.stack_trace,
            repo_url=request.repo_url,
            branch=request.branch,
            lookback_days=request.lookback_days,
            max_commits=request.max_commits
        )
        
        # Check for errors
        if 'error' in results:
            raise HTTPException(status_code=400, detail=results['error'])
        
        return AnalysisResponse(**results)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/analyze-specific-commits", response_model=AnalysisResponse)
async def analyze_stack_trace_with_specific_commits(request: SpecificCommitsAnalysisRequest):
    """Analyze a stack trace against specific commit SHAs to find the most likely root cause."""
    try:
        agent = CommitAnalyzerAgent(model_name=request.model)
        results = agent.analyze_stack_trace_with_specific_commits(
            stack_trace=request.stack_trace,
            repo_url=request.repo_url,
            commit_shas=request.commit_shas,
            branch=request.branch
        )
        
        # Check for errors
        if 'error' in results:
            raise HTTPException(status_code=400, detail=results['error'])
        
        return AnalysisResponse(**results)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/batch-analyze", response_model=BatchAnalysisResponse)
async def batch_analyze_stack_traces(request: BatchAnalysisRequest):
    """Analyze multiple stack traces in batch."""
    try:
        agent = CommitAnalyzerAgent(model_name=request.model)
        results = []
        successful = 0
        failed = 0
        
        for i, stack_trace in enumerate(request.stack_traces):
            try:
                result = agent.analyze_stack_trace(
                    stack_trace=stack_trace,
                    repo_url=request.repo_url,
                    branch=request.branch,
                    lookback_days=request.lookback_days,
                    max_commits=request.max_commits
                )
                
                if 'error' not in result:
                    results.append(AnalysisResponse(**result))
                    successful += 1
                else:
                    failed += 1
                    
            except Exception as e:
                failed += 1
                print(f"Error analyzing stack trace {i}: {e}")
        
        return BatchAnalysisResponse(
            results=results,
            total_analyses=len(request.stack_traces),
            successful_analyses=successful,
            failed_analyses=failed,
            batch_timestamp=datetime.now().isoformat()
        )
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Batch analysis failed: {str(e)}")


@app.post("/search-commits", response_model=List[CommitInfo])
async def search_commits(request: CommitSearchRequest):
    """Search commits by message content."""
    try:
        analyzer = CommitAnalyzer()
        commits = analyzer.search_commits(
            repo_url=request.repo_url,
            query=request.query,
            branch=request.branch,
            max_commits=request.max_commits
        )
        
        return [CommitInfo(**commit) for commit in commits]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Commit search failed: {str(e)}")


@app.get("/repository-stats/{repo_owner}/{repo_name}", response_model=RepositoryStats)
async def get_repository_stats(
    repo_owner: str,
    repo_name: str,
    days: int = 30,
    branch: str = "main",
    max_commits: int = 50
):
    """Get repository statistics."""
    try:
        repo_url = f"https://github.com/{repo_owner}/{repo_name}"
        analyzer = CommitAnalyzer()
        stats = analyzer.get_commit_statistics(
            repo_url=repo_url,
            days=days,
            branch=branch,
            max_commits=max_commits
        )
        
        if not stats:
            raise HTTPException(status_code=404, detail="Repository not found or no commits")
        
        return RepositoryStats(**stats)
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get repository stats: {str(e)}")


@app.get("/recent-commits/{repo_owner}/{repo_name}", response_model=List[CommitInfo])
async def get_recent_commits(
    repo_owner: str,
    repo_name: str,
    days: int = 30,
    branch: str = "main",
    max_commits: int = 50
):
    """Get recent commits from repository."""
    try:
        repo_url = f"https://github.com/{repo_owner}/{repo_name}"
        analyzer = CommitAnalyzer()
        commits = analyzer.get_recent_commits(
            repo_url=repo_url,
            days=days,
            branch=branch,
            max_commits=max_commits
        )
        
        return [CommitInfo(**commit) for commit in commits]
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get recent commits: {str(e)}")


@app.get("/commit-details/{repo_owner}/{repo_name}/{commit_sha}")
async def get_commit_details(repo_owner: str, repo_name: str, commit_sha: str):
    """Get detailed information about a specific commit."""
    try:
        repo_url = f"https://github.com/{repo_owner}/{repo_name}"
        analyzer = CommitAnalyzer()
        commit_details = analyzer.get_commit_details(repo_url, commit_sha)
        
        if not commit_details:
            raise HTTPException(status_code=404, detail="Commit not found")
        
        return commit_details
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get commit details: {str(e)}")


@app.get("/file-changes/{repo_owner}/{repo_name}/{commit_sha}")
async def get_file_changes(repo_owner: str, repo_name: str, commit_sha: str):
    """Get detailed file changes for a commit."""
    try:
        repo_url = f"https://github.com/{repo_owner}/{repo_name}"
        analyzer = CommitAnalyzer()
        file_changes = analyzer.get_file_changes(repo_url, commit_sha)
        
        return {"file_changes": file_changes}
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to get file changes: {str(e)}")


@app.post("/parse-stack-trace")
async def parse_stack_trace_only(stack_trace: str):
    """Parse stack trace without performing commit analysis."""
    try:
        analyzer = CommitAnalyzer()
        result = analyzer.parse_stack_trace_only(stack_trace)
        
        if 'error' in result:
            raise HTTPException(status_code=400, detail=result['error'])
        
        return result
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Stack trace parsing failed: {str(e)}")


@app.post("/analyze-commits-with-stacktrace", response_model=CommitStacktraceAnalysisResponse)
async def analyze_commits_with_stacktrace(request: CommitStacktraceAnalysisRequest):
    """Analyze a list of commits against a stacktrace and return ranked results by confidence."""
    try:
        from github_client import CommitInfo
        from stack_trace_parser import StackTraceParser
        
        # Parse the stacktrace
        parser = StackTraceParser()
        parsed_trace = parser.parse(request.stack_trace)
        
        # Convert CommitData to CommitInfo objects
        commit_infos = []
        for commit_data in request.commits:
            commit_info = CommitInfo(
                sha=commit_data.sha,
                message=commit_data.message,
                author=commit_data.author,
                date=datetime.fromisoformat(commit_data.date),
                files_changed=commit_data.files_changed,
                additions=commit_data.additions,
                deletions=commit_data.deletions,
                diff="",  # Not available from request
                branch=commit_data.branch,
                url=f"{commit_data.repo_url}/commit/{commit_data.sha}" if commit_data.repo_url else ""
            )
            commit_infos.append(commit_info)
        
        # Create analyzer agent
        agent = CommitAnalyzerAgent(model_name=request.model)
        
        # Convert commits to the format expected by the analyzer
        commits_data = []
        for commit_info in commit_infos:
            commits_data.append({
                'sha': commit_info.sha,
                'message': commit_info.message,
                'author': commit_info.author,
                'date': commit_info.date.isoformat() if hasattr(commit_info.date, 'isoformat') else str(commit_info.date),
                'files_changed': commit_info.files_changed,
                'additions': commit_info.additions,
                'deletions': commit_info.deletions,
                'diff': getattr(commit_info, 'diff', ''),
                'branch': getattr(commit_info, 'branch', 'main'),
                'url': commit_info.url
            })
        
        # Parse stack trace to get stack trace info
        from stack_trace_parser import StackTraceParser
        parser = StackTraceParser()
        parsed_trace = parser.parse(request.stack_trace)
        stack_trace_info = parser.extract_key_information(parsed_trace)
        
        # Analyze all commits against the stacktrace
        try:
            analysis_results = agent.ai_analyzer.analyze_commit_stack_trace_relationship(
                stack_trace_info, commits_data, request.commits[0].repo_url if request.commits else ""
            )
            
            # Convert AnalysisResult objects to CommitAnalysisResult
            ranked_commits = []
            for result in analysis_results:
                commit_result = CommitAnalysisResult(
                    commit_sha=result.commit_sha,
                    confidence_score=result.confidence_score,
                    reasoning=result.reasoning if request.include_reasoning else '',
                    relevant_changes=result.relevant_changes,
                    impact_assessment=result.impact_assessment,
                    suggested_fixes=result.suggested_fixes if request.include_suggestions else [],
                    model_used=result.model_used
                )
                ranked_commits.append(commit_result)
            
            # Sort by confidence score (highest first)
            ranked_commits = sorted(ranked_commits, key=lambda x: x.confidence_score, reverse=True)
            
        except Exception as e:
            # If analysis fails, create empty results
            ranked_commits = []
            for commit_info in commit_infos:
                result = CommitAnalysisResult(
                    commit_sha=commit_info.sha,
                    confidence_score=0.0,
                    reasoning=f"Analysis failed: {str(e)}" if request.include_reasoning else '',
                    relevant_changes=[],
                    impact_assessment="Analysis failed",
                    suggested_fixes=[],
                    model_used=request.model
                )
                ranked_commits.append(result)
        
        # Create response
        response = CommitStacktraceAnalysisResponse(
            stack_trace_summary={
                "error_type": parsed_trace.error_type,
                "error_message": parsed_trace.error_message,
                "language": parsed_trace.language,
                "framework": parsed_trace.framework,
                "total_frames": len(parsed_trace.frames),
                "key_files": [frame.file_path for frame in parsed_trace.frames if frame.file_path]
            },
            commits_analyzed=len(commit_infos),
            ranked_commits=ranked_commits,
            analysis_timestamp=datetime.now().isoformat(),
            model_used=request.model,
            analysis_metadata={
                "total_commits": len(commit_infos),
                "successful_analyses": len([r for r in analysis_results if r.confidence_score > 0]),
                "failed_analyses": len([r for r in analysis_results if r.confidence_score == 0]),
                "include_reasoning": request.include_reasoning,
                "include_suggestions": request.include_suggestions
            }
        )
        
        return response
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Analysis failed: {str(e)}")


@app.post("/background-analyze")
async def start_background_analysis(
    request: AnalysisRequest,
    background_tasks: BackgroundTasks
):
    """Start a background analysis task."""
    try:
        task_id = f"task_{datetime.now().strftime('%Y%m%d_%H%M%S_%f')}"
        
        # Store task info
        background_tasks[task_id] = {
            "status": "running",
            "started_at": datetime.now().isoformat(),
            "request": request.dict(),
            "result": None,
            "error": None
        }
        
        # Start background task
        background_tasks.add_task(
            run_background_analysis,
            task_id,
            request
        )
        
        return {
            "task_id": task_id,
            "status": "started",
            "message": "Analysis started in background"
        }
    
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to start background analysis: {str(e)}")


async def run_background_analysis(task_id: str, request: AnalysisRequest):
    """Run analysis in background."""
    try:
        loop = asyncio.get_event_loop()
        
        # Run analysis in thread pool
        result = await loop.run_in_executor(
            executor,
            lambda: CommitAnalyzer(request.model).analyze_stack_trace(
                stack_trace=request.stack_trace,
                repo_url=request.repo_url,
                branch=request.branch,
                lookback_days=request.lookback_days,
                max_commits=request.max_commits
            )
        )
        
        # Update task status
        background_tasks[task_id].update({
            "status": "completed",
            "completed_at": datetime.now().isoformat(),
            "result": result
        })
        
    except Exception as e:
        background_tasks[task_id].update({
            "status": "failed",
            "completed_at": datetime.now().isoformat(),
            "error": str(e)
        })


@app.get("/background-task/{task_id}")
async def get_background_task_status(task_id: str):
    """Get status of a background analysis task."""
    if task_id not in background_tasks:
        raise HTTPException(status_code=404, detail="Task not found")
    
    task = background_tasks[task_id]
    
    return {
        "task_id": task_id,
        "status": task["status"],
        "started_at": task["started_at"],
        "completed_at": task.get("completed_at"),
        "result": task.get("result"),
        "error": task.get("error")
    }


@app.get("/background-tasks")
async def list_background_tasks():
    """List all background tasks."""
    return {
        "tasks": [
            {
                "task_id": task_id,
                "status": task["status"],
                "started_at": task["started_at"],
                "completed_at": task.get("completed_at")
            }
            for task_id, task in background_tasks.items()
        ]
    }


if __name__ == "__main__":
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    ) 