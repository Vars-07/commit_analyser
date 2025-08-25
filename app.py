"""
Streamlit Web Interface for Commit Analyzer Agent

This module provides a web-based interface for analyzing stack traces and identifying
potential root cause commits using AI models.
"""

import streamlit as st
import json
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import time
import requests

from commit_analyzer import CommitAnalyzer


def main():
    """Main Streamlit application."""
    
    # Page configuration
    st.set_page_config(
        page_title="Commit Analyzer Agent",
        page_icon="🔍",
        layout="wide",
        initial_sidebar_state="expanded"
    )
    
    # Custom CSS
    st.markdown("""
    <style>
    .main-header {
        font-size: 3rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .sub-header {
        font-size: 1.5rem;
        color: #666;
        margin-bottom: 1rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .commit-card {
        background-color: #ffffff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e0e0e0;
        margin-bottom: 1rem;
    }
    .confidence-high { color: #d32f2f; }
    .confidence-medium { color: #f57c00; }
    .confidence-low { color: #388e3c; }
    </style>
    """, unsafe_allow_html=True)
    
    # Header
    st.markdown('<h1 class="main-header">🔍 Commit Analyzer Agent</h1>', unsafe_allow_html=True)
    st.markdown('<p class="sub-header">AI-powered analysis to identify potential root cause commits from stack traces</p>', unsafe_allow_html=True)
    
    # Sidebar
    with st.sidebar:
        st.header("⚙️ Configuration")
        
        # Model selection
        model = st.selectbox(
            "AI Model",
            ["gemini", "claude", "bedrock"],
            help="Choose the AI model for analysis"
        )
        
        # Repository settings
        st.subheader("Repository Settings")
        repo_url = st.text_input(
            "GitHub Repository URL",
            placeholder="https://github.com/user/repo",
            help="Enter the GitHub repository URL"
        )
        
        branch = st.text_input(
            "Branch",
            value="main",
            help="Repository branch to analyze"
        )
        
        # Analysis parameters
        st.subheader("Analysis Parameters")
        
        # Analysis mode selection
        analysis_mode = st.radio(
            "Analysis Mode",
            ["Time-based (lookback days)", "Specific Commit SHAs"],
            help="Choose how to select commits for analysis"
        )
        
        if analysis_mode == "Time-based (lookback days)":
            lookback_days = st.slider(
                "Lookback Days",
                min_value=1,
                max_value=90,
                value=30,
                help="Number of days to look back for commits"
            )
            
            max_commits = st.slider(
                "Max Commits to Analyze",
                min_value=10,
                max_value=100,
                value=50,
                help="Maximum number of commits to analyze"
            )
        else:
            # Specific commit SHAs input
            commit_shas_input = st.text_area(
                "Commit SHAs (one per line)",
                height=100,
                placeholder="Enter commit SHAs, one per line:\n\nabc1234\ndef5678\nghi9012",
                help="Enter the specific commit SHAs you want to analyze. One SHA per line."
            )
            
            # Parse commit SHAs
            commit_shas = []
            if commit_shas_input:
                commit_shas = [sha.strip() for sha in commit_shas_input.split('\n') if sha.strip()]
        
        # Example stack traces
        st.subheader("📋 Example Stack Traces")
        example_option = st.selectbox(
            "Choose an example",
            ["None", "Python KeyError", "JavaScript TypeError", "Java NullPointerException"]
        )
        
        if example_option != "None":
            example_traces = {
                "Python KeyError": '''Traceback (most recent call last):
  File "app.py", line 25, in <module>
    result = process_data(data)
  File "utils.py", line 42, in process_data
    return data['value'] / data['count']
KeyError: 'count' ''',
                
                "JavaScript TypeError": '''TypeError: Cannot read property 'length' of undefined
    at processArray (app.js:15:8)
    at main (app.js:8:4)
    at Object.<anonymous> (app.js:25:1)''',
                
                "Java NullPointerException": '''Exception in thread "main" java.lang.NullPointerException
    at com.example.App.processData(App.java:42)
    at com.example.App.main(App.java:15)'''
            }
            st.text_area("Example Stack Trace", example_traces[example_option], height=150)
    
    # Main content
    tab1, tab2, tab3, tab4 = st.tabs(["🔍 Analysis", "📊 Results", "📈 Statistics", "🎯 Commit Analysis"])
    
    with tab1:
        st.header("Stack Trace Analysis")
        
        # Stack trace input
        stack_trace = st.text_area(
            "Enter Stack Trace",
            height=200,
            placeholder="Paste your stack trace here...",
            help="Enter the stack trace you want to analyze"
        )
        
        # Analysis button
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            analyze_button = st.button(
                "🚀 Analyze Stack Trace",
                type="primary",
                use_container_width=True
            )
        
        # Analysis logic
        if analyze_button and stack_trace and repo_url:
            with st.spinner("🔍 Analyzing stack trace and commits..."):
                try:
                    analyzer = CommitAnalyzer(model)
                    
                    if analysis_mode == "Time-based (lookback days)":
                        results = analyzer.analyze_stack_trace(
                            stack_trace=stack_trace,
                            repo_url=repo_url,
                            branch=branch,
                            lookback_days=lookback_days,
                            max_commits=max_commits
                        )
                    else:
                        # Specific commit SHAs mode
                        if not commit_shas:
                            st.error("❌ Please enter at least one commit SHA")
                            return
                        
                        results = analyzer.analyze_stack_trace_with_specific_commits(
                            stack_trace=stack_trace,
                            repo_url=repo_url,
                            commit_shas=commit_shas,
                            branch=branch
                        )
                    
                    # Store results in session state
                    st.session_state.analysis_results = results
                    st.session_state.analyzer = analyzer
                    
                    st.success("✅ Analysis completed successfully!")
                    
                except Exception as e:
                    st.error(f"❌ Analysis failed: {str(e)}")
        
        elif analyze_button:
            if not stack_trace:
                st.warning("⚠️ Please enter a stack trace")
            if not repo_url:
                st.warning("⚠️ Please enter a repository URL")
    
    with tab2:
        st.header("Analysis Results")
        
        # Check for both regular analysis and commit analysis results
        has_regular_results = 'analysis_results' in st.session_state
        has_commit_results = 'commit_analysis_results' in st.session_state
        
        if has_regular_results:
            results = st.session_state.analysis_results
            
            # Check for errors
            if 'error' in results:
                st.error(f"❌ Analysis Error: {results['error']}")
                return
            
            # Analysis metadata
            analysis_metadata = results.get('analysis_metadata', {})
            if analysis_metadata:
                st.subheader("🔍 Analysis Configuration")
                params = analysis_metadata.get('parameters', {})
                
                if params.get('analysis_type') == 'specific_commits':
                    st.info(f"📋 Analysis Mode: Specific Commit SHAs")
                    commit_shas = params.get('commit_shas', [])
                    if commit_shas:
                        st.write(f"**Analyzed Commits:** {len(commit_shas)} commit(s)")
                        st.code('\n'.join(commit_shas), language='text')
                else:
                    st.info(f"📋 Analysis Mode: Time-based (last {params.get('lookback_days', 'N/A')} days)")
                    st.write(f"**Max Commits Analyzed:** {params.get('max_commits', 'N/A')}")
            
            # Stack trace analysis summary
            st.subheader("📋 Stack Trace Summary")
            stack_info = results.get('stack_trace_analysis', {})
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Error Type", stack_info.get('error_type', 'Unknown'))
            with col2:
                st.metric("Language", stack_info.get('language', 'Unknown'))
            with col3:
                st.metric("Framework", stack_info.get('framework', 'Unknown'))
            with col4:
                st.metric("Files Affected", len(stack_info.get('affected_files', [])))
            
            # Most likely commit
            st.subheader("🎯 Most Likely Root Cause")
            most_likely = results.get('most_likely_commit')
            
            if most_likely:
                confidence = most_likely.get('confidence_score', 0)
                confidence_color = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.4 else "confidence-low"
                
                st.markdown(f"""
                <div class="commit-card">
                    <h4>Commit: {most_likely.get('commit_sha', 'Unknown')[:8]}</h4>
                    <p><strong>Author:</strong> {most_likely.get('author', 'Unknown')}</p>
                    <p><strong>Message:</strong> {most_likely.get('message', 'Unknown')}</p>
                    <p><strong>Confidence:</strong> <span class="{confidence_color}">{confidence:.2%}</span></p>
                    <p><strong>Reasoning:</strong> {most_likely.get('reasoning', 'No reasoning provided')}</p>
                    <p><strong>Impact Assessment:</strong> {most_likely.get('impact_assessment', 'No impact assessment')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Suggested fixes
                if most_likely.get('suggested_fixes'):
                    st.subheader("🔧 Suggested Fixes")
                    for i, fix in enumerate(most_likely.get('suggested_fixes', []), 1):
                        st.write(f"{i}. {fix}")
            else:
                st.warning("⚠️ No likely root cause commit identified")
            
            # All analysis results
            st.subheader("📊 All Commit Analysis Results")
            analysis_results = results.get('analysis_results', [])
            
            if analysis_results:
                # Create DataFrame for better display
                df_data = []
                for result in analysis_results:
                    df_data.append({
                        'Commit SHA': result.get('commit_sha', '')[:8],
                        'Confidence': f"{result.get('confidence_score', 0):.2%}",
                        'Author': result.get('author', 'Unknown'),
                        'Message': result.get('message', '')[:100] + '...' if len(result.get('message', '')) > 100 else result.get('message', ''),
                        'Files Changed': len(result.get('files_changed', [])),
                        'Model': result.get('model_used', 'Unknown')
                    })
                
                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True)
                
                # Confidence distribution chart
                st.subheader("📈 Confidence Distribution")
                confidence_scores = [r.get('confidence_score', 0) for r in analysis_results]
                
                fig = px.histogram(
                    x=confidence_scores,
                    nbins=10,
                    title="Distribution of Confidence Scores",
                    labels={'x': 'Confidence Score', 'y': 'Number of Commits'}
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Export results
                st.subheader("💾 Export Results")
                export_format = st.selectbox("Export Format", ["JSON", "CSV"])
                
                if st.button("📥 Export Results"):
                    if export_format == "JSON":
                        st.download_button(
                            label="Download JSON",
                            data=json.dumps(results, indent=2),
                            file_name=f"commit_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                            mime="application/json"
                        )
                    else:
                        analyzer = st.session_state.analyzer
                        csv_data = analyzer.export_results(results, "csv")
                        st.download_button(
                            label="Download CSV",
                            data=csv_data,
                            file_name=f"commit_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                            mime="text/csv"
                        )
            else:
                st.info("ℹ️ No commits analyzed")
        
        # Display commit analysis results if available
        elif has_commit_results:
            st.subheader("🎯 Commit Analysis Results")
            results = st.session_state.commit_analysis_results
            
            # Stack trace summary
            st.subheader("📋 Stack Trace Summary")
            stack_summary = results.get('stack_trace_summary', {})
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric("Error Type", stack_summary.get('error_type', 'Unknown'))
            with col2:
                st.metric("Language", stack_summary.get('language', 'Unknown'))
            with col3:
                st.metric("Framework", stack_summary.get('framework', 'Unknown'))
            with col4:
                st.metric("Total Frames", stack_summary.get('total_frames', 0))
            
            # Most potential commit
            ranked_commits = results.get('ranked_commits', [])
            if ranked_commits:
                st.subheader("🥇 Most Potential Root Cause")
                top_commit = ranked_commits[0]
                
                confidence = top_commit.get('confidence_score', 0)
                confidence_color = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.4 else "confidence-low"
                
                st.markdown(f"""
                <div class="commit-card">
                    <h4>Commit: {top_commit.get('commit_sha', 'Unknown')[:8]}</h4>
                    <p><strong>Author:</strong> {top_commit.get('author', 'Unknown')}</p>
                    <p><strong>Message:</strong> {top_commit.get('message', 'Unknown')}</p>
                    <p><strong>Confidence:</strong> <span class="{confidence_color}">{confidence:.2%}</span></p>
                    <p><strong>Reasoning:</strong> {top_commit.get('reasoning', 'No reasoning provided')}</p>
                    <p><strong>Impact Assessment:</strong> {top_commit.get('impact_assessment', 'No impact assessment')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Suggested fixes
                if top_commit.get('suggested_fixes'):
                    st.subheader("🔧 Suggested Fixes")
                    for i, fix in enumerate(top_commit.get('suggested_fixes', []), 1):
                        st.write(f"{i}. {fix}")
                
                # All ranked commits
                st.subheader("📊 All Ranked Commits")
                df_data = []
                for i, commit in enumerate(ranked_commits, 1):
                    df_data.append({
                        'Rank': i,
                        'Commit SHA': commit.get('commit_sha', '')[:8],
                        'Author': commit.get('author', 'Unknown'),
                        'Message': commit.get('message', '')[:50] + '...' if len(commit.get('message', '')) > 50 else commit.get('message', ''),
                        'Confidence': f"{commit.get('confidence_score', 0):.2%}",
                        'Reasoning': commit.get('reasoning', '')[:100] + '...' if len(commit.get('reasoning', '')) > 100 else commit.get('reasoning', ''),
                        'Model': commit.get('model_used', 'Unknown')
                    })
                
                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True)
                
                # Confidence chart
                st.subheader("📈 Confidence Distribution")
                confidence_scores = [c.get('confidence_score', 0) for c in ranked_commits]
                
                fig = px.bar(
                    x=[f"#{i+1}" for i in range(len(ranked_commits))],
                    y=confidence_scores,
                    title="Confidence Scores by Rank",
                    labels={'x': 'Commit Rank', 'y': 'Confidence Score'}
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # Export results
                st.subheader("💾 Export Results")
                if st.button("📥 Export Analysis Results", key="results_tab_export"):
                    st.download_button(
                        label="Download JSON",
                        data=json.dumps(results, indent=2),
                        file_name=f"commit_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                        mime="application/json"
                    )
            else:
                st.warning("⚠️ No commits analyzed")
        
        else:
            st.info("ℹ️ Run an analysis to see results here")
    
    with tab3:
        st.header("Repository Statistics")
        
        if repo_url:
            if st.button("📊 Load Repository Statistics"):
                with st.spinner("Loading repository statistics..."):
                    try:
                        analyzer = CommitAnalyzer(model)
                        stats = analyzer.get_commit_statistics(
                            repo_url=repo_url,
                            days=lookback_days,
                            branch=branch,
                            max_commits=max_commits
                        )
                        
                        if stats:
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Total Commits", stats.get('total_commits', 0))
                            with col2:
                                st.metric("Total Additions", stats.get('total_additions', 0))
                            with col3:
                                st.metric("Total Deletions", stats.get('total_deletions', 0))
                            with col4:
                                st.metric("Unique Files Changed", stats.get('unique_files_changed', 0))
                            
                            # Date range
                            date_range = stats.get('date_range', {})
                            if date_range:
                                st.write(f"**Date Range:** {date_range.get('earliest', 'Unknown')} to {date_range.get('latest', 'Unknown')}")
                            
                            # Most active author
                            most_active = stats.get('most_active_author')
                            if most_active:
                                st.write(f"**Most Active Author:** {most_active}")
                            
                            # Recent commits table
                            st.subheader("📝 Recent Commits")
                            recent_commits = analyzer.get_recent_commits(
                                repo_url=repo_url,
                                days=lookback_days,
                                branch=branch,
                                max_commits=max_commits
                            )
                            
                            if recent_commits:
                                commits_df = pd.DataFrame(recent_commits)
                                commits_df['date'] = pd.to_datetime(commits_df['date'])
                                commits_df = commits_df.sort_values('date', ascending=False)
                                
                                st.dataframe(
                                    commits_df[['sha', 'message', 'author', 'date', 'additions', 'deletions']],
                                    use_container_width=True
                                )
                            else:
                                st.info("ℹ️ No recent commits found")
                        else:
                            st.warning("⚠️ No statistics available")
                    
                    except Exception as e:
                        st.error(f"❌ Error loading statistics: {str(e)}")
        else:
            st.info("ℹ️ Enter a repository URL to view statistics")
    
    with tab4:
        st.header("🎯 Commit Analysis with Stacktrace")
        st.markdown("Analyze specific commits against a stacktrace to find the most potential root cause.")
        
        # Input section
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.subheader("📝 Stack Trace")
            stack_trace = st.text_area(
                "Enter Stack Trace",
                height=200,
                placeholder="Paste your stack trace here...",
                help="Enter the stack trace you want to analyze",
                key="commit_analysis_stack_trace"
            )
            
            # Model selection for this analysis
            analysis_model = st.selectbox(
                "AI Model for Analysis",
                ["gemini", "claude", "bedrock"],
                index=0,
                help="Choose the AI model for commit analysis",
                key="commit_analysis_model"
            )
            
            # Analysis options
            include_reasoning = st.checkbox("Include Detailed Reasoning", value=True, key="commit_analysis_reasoning")
            include_suggestions = st.checkbox("Include Suggested Fixes", value=True, key="commit_analysis_suggestions")
        
        with col2:
            st.subheader("📋 Commits to Analyze")
            
            # Commit input method
            input_method = st.radio(
                "How to input commits?",
                ["Manual Entry", "JSON Upload", "Repository Fetch"],
                key="commit_analysis_input_method"
            )
            
            commits_data = []
            
            if input_method == "Manual Entry":
                st.markdown("**Add commits manually:**")
                
                # Number of commits to add
                num_commits = st.number_input("Number of commits to add", min_value=1, max_value=20, value=3, key="commit_analysis_num_commits")
                
                for i in range(num_commits):
                    with st.expander(f"Commit {i+1}", expanded=True):
                        sha = st.text_input(f"SHA {i+1}", key=f"commit_analysis_sha_{i}")
                        message = st.text_input(f"Message {i+1}", key=f"commit_analysis_message_{i}")
                        author = st.text_input(f"Author {i+1}", key=f"commit_analysis_author_{i}")
                        date = st.text_input(f"Date {i+1}", value="2024-01-15T10:30:00", key=f"commit_analysis_date_{i}")
                        files_changed = st.text_input(f"Files Changed (comma-separated) {i+1}", key=f"commit_analysis_files_{i}")
                        additions = st.number_input(f"Additions {i+1}", min_value=0, value=10, key=f"commit_analysis_additions_{i}")
                        deletions = st.number_input(f"Deletions {i+1}", min_value=0, value=5, key=f"commit_analysis_deletions_{i}")
                        branch = st.text_input(f"Branch {i+1}", value="main", key=f"commit_analysis_branch_{i}")
                        repo_url = st.text_input(f"Repo URL {i+1}", key=f"commit_analysis_repo_url_{i}")
                        
                        if sha and message and author:
                            commits_data.append({
                                "sha": sha,
                                "message": message,
                                "author": author,
                                "date": date,
                                "files_changed": [f.strip() for f in files_changed.split(",") if f.strip()] if files_changed else [],
                                "additions": additions,
                                "deletions": deletions,
                                "branch": branch,
                                "repo_url": repo_url
                            })
            
            elif input_method == "JSON Upload":
                uploaded_file = st.file_uploader("Upload JSON file with commits", type=['json'], key="commit_analysis_json_upload")
                if uploaded_file:
                    try:
                        commits_json = json.load(uploaded_file)
                        if isinstance(commits_json, list):
                            commits_data = commits_json
                        elif isinstance(commits_json, dict) and 'commits' in commits_json:
                            commits_data = commits_json['commits']
                        else:
                            st.error("Invalid JSON format. Expected a list of commits or object with 'commits' key.")
                    except Exception as e:
                        st.error(f"Error parsing JSON: {str(e)}")
            
            elif input_method == "Repository Fetch":
                if repo_url:
                    st.info("Using commits from repository settings")
                    if st.button("Fetch Recent Commits", key="commit_analysis_fetch_commits"):
                        with st.spinner("Fetching recent commits..."):
                            try:
                                analyzer = CommitAnalyzer(analysis_model)
                                recent_commits = analyzer.get_recent_commits(
                                    repo_url=repo_url,
                                    days=lookback_days,
                                    branch=branch,
                                    max_commits=max_commits
                                )
                                
                                if recent_commits:
                                    commits_data = []
                                    for commit in recent_commits:
                                        commits_data.append({
                                            "sha": commit.get('sha', ''),
                                            "message": commit.get('message', ''),
                                            "author": commit.get('author', ''),
                                            "date": commit.get('date', ''),
                                            "files_changed": commit.get('files_changed', []),
                                            "additions": commit.get('additions', 0),
                                            "deletions": commit.get('deletions', 0),
                                            "branch": branch,
                                            "repo_url": repo_url
                                        })
                                    st.success(f"✅ Fetched {len(commits_data)} commits")
                                else:
                                    st.warning("No commits found")
                            except Exception as e:
                                st.error(f"Error fetching commits: {str(e)}")
                else:
                    st.warning("Please enter a repository URL in the sidebar")
        
        # Display commits summary
        if commits_data:
            st.subheader(f"📋 Commits to Analyze ({len(commits_data)})")
            commits_df = pd.DataFrame(commits_data)
            st.dataframe(commits_df[['sha', 'message', 'author', 'date']], use_container_width=True)
        
                # Analysis button
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            analyze_commits_button = st.button(
                "🚀 Analyze Commits",
                type="primary",
                use_container_width=True,
                key="commit_analysis_button"
            )
        
        # Analysis logic
        if analyze_commits_button and stack_trace and commits_data:
                with st.spinner("🔍 Analyzing commits against stacktrace..."):
                    try:
                        import requests
                        
                        # Prepare request payload
                        payload = {
                            "stack_trace": stack_trace,
                            "commits": commits_data,
                            "model": analysis_model,
                            "include_reasoning": include_reasoning,
                            "include_suggestions": include_suggestions
                        }
                        
                        # Make API call
                        response = requests.post(
                            "http://localhost:8000/analyze-commits-with-stacktrace",
                            json=payload,
                            timeout=300
                        )
                        
                        if response.status_code == 200:
                            results = response.json()
                            
                            # Store results in session state
                            st.session_state.commit_analysis_results = results
                            
                            st.success("✅ Commit analysis completed successfully!")
                            
                            # Display results immediately
                            st.subheader("🎯 Analysis Results")
                            
                            # Stack trace summary
                            stack_summary = results.get('stack_trace_summary', {})
                            col1, col2, col3, col4 = st.columns(4)
                            with col1:
                                st.metric("Error Type", stack_summary.get('error_type', 'Unknown'))
                            with col2:
                                st.metric("Language", stack_summary.get('language', 'Unknown'))
                            with col3:
                                st.metric("Framework", stack_summary.get('framework', 'Unknown'))
                            with col4:
                                st.metric("Total Frames", stack_summary.get('total_frames', 0))
                            
                            # Most potential commit
                            ranked_commits = results.get('ranked_commits', [])
                            if ranked_commits:
                                st.subheader("🥇 Most Potential Root Cause")
                                top_commit = ranked_commits[0]
                                
                                confidence = top_commit.get('confidence_score', 0)
                                confidence_color = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.4 else "confidence-low"
                                
                                st.markdown(f"""
                                <div class="commit-card">
                                    <h4>Commit: {top_commit.get('commit_sha', 'Unknown')[:8]}</h4>
                                    <p><strong>Confidence:</strong> <span class="{confidence_color}">{confidence:.2%}</span></p>
                                    <p><strong>Reasoning:</strong> {top_commit.get('reasoning', 'No reasoning provided')}</p>
                                    <p><strong>Impact Assessment:</strong> {top_commit.get('impact_assessment', 'No impact assessment')}</p>
                                </div>
                                """, unsafe_allow_html=True)
                                
                                # Suggested fixes
                                if top_commit.get('suggested_fixes'):
                                    st.subheader("🔧 Suggested Fixes")
                                    for i, fix in enumerate(top_commit.get('suggested_fixes', []), 1):
                                        st.write(f"{i}. {fix}")
                            
                            # All ranked commits
                            st.subheader("📊 All Ranked Commits")
                            if ranked_commits:
                                # Create DataFrame for better display
                                df_data = []
                                for i, commit in enumerate(ranked_commits, 1):
                                    df_data.append({
                                        'Rank': i,
                                        'Commit SHA': commit.get('commit_sha', '')[:8],
                                        'Confidence': f"{commit.get('confidence_score', 0):.2%}",
                                        'Reasoning': commit.get('reasoning', '')[:100] + '...' if len(commit.get('reasoning', '')) > 100 else commit.get('reasoning', ''),
                                        'Model': commit.get('model_used', 'Unknown')
                                    })
                                
                                df = pd.DataFrame(df_data)
                                st.dataframe(df, use_container_width=True)
                                
                                # Confidence chart
                                st.subheader("📈 Confidence Distribution")
                                confidence_scores = [c.get('confidence_score', 0) for c in ranked_commits]
                                
                                fig = px.bar(
                                    x=[f"#{i+1}" for i in range(len(ranked_commits))],
                                    y=confidence_scores,
                                    title="Confidence Scores by Rank",
                                    labels={'x': 'Commit Rank', 'y': 'Confidence Score'}
                                )
                                st.plotly_chart(fig, use_container_width=True)
                            
                            # Export results
                            st.subheader("💾 Export Results")
                            if st.button("📥 Export Analysis Results", key="commit_analysis_export_button"):
                                st.download_button(
                                    label="Download JSON",
                                    data=json.dumps(results, indent=2),
                                    file_name=f"commit_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                                    mime="application/json"
                                )
                        else:
                            st.error(f"❌ API request failed: {response.status_code} - {response.text}")
                    
                    except Exception as e:
                        st.error(f"❌ Analysis failed: {str(e)}")
        
        elif analyze_commits_button and (not stack_trace or not commits_data):
            if not stack_trace:
                st.warning("⚠️ Please enter a stack trace")
            if not commits_data:
                st.warning("⚠️ Please add commits to analyze")
        
        # Display stored results if available
        elif 'commit_analysis_results' in st.session_state:
            st.subheader("📋 Previous Analysis Results")
            results = st.session_state.commit_analysis_results
            
            # Most potential commit
            ranked_commits = results.get('ranked_commits', [])
            if ranked_commits:
                st.subheader("🥇 Most Potential Root Cause")
                top_commit = ranked_commits[0]
                
                confidence = top_commit.get('confidence_score', 0)
                confidence_color = "confidence-high" if confidence > 0.7 else "confidence-medium" if confidence > 0.4 else "confidence-low"
                
                st.markdown(f"""
                <div class="commit-card">
                    <h4>Commit: {top_commit.get('commit_sha', 'Unknown')[:8]}</h4>
                    <p><strong>Confidence:</strong> <span class="{confidence_color}">{confidence:.2%}</span></p>
                    <p><strong>Reasoning:</strong> {top_commit.get('reasoning', 'No reasoning provided')}</p>
                    <p><strong>Impact Assessment:</strong> {top_commit.get('impact_assessment', 'No impact assessment')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                # Suggested fixes
                if top_commit.get('suggested_fixes'):
                    st.subheader("🔧 Suggested Fixes")
                    for i, fix in enumerate(top_commit.get('suggested_fixes', []), 1):
                        st.write(f"{i}. {fix}")
                
                # All ranked commits table
                st.subheader("📊 All Ranked Commits")
                df_data = []
                for i, commit in enumerate(ranked_commits, 1):
                    df_data.append({
                        'Rank': i,
                        'Commit SHA': commit.get('commit_sha', '')[:8],
                        'Confidence': f"{commit.get('confidence_score', 0):.2%}",
                        'Reasoning': commit.get('reasoning', '')[:100] + '...' if len(commit.get('reasoning', '')) > 100 else commit.get('reasoning', ''),
                        'Model': commit.get('model_used', 'Unknown')
                    })
                
                df = pd.DataFrame(df_data)
                st.dataframe(df, use_container_width=True)


if __name__ == "__main__":
    main() 