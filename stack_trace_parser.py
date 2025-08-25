"""
Stack Trace Parser Module

This module provides utilities to parse and analyze stack traces from various programming languages
and frameworks, extracting meaningful information for commit analysis.
"""

import re
import json
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime


@dataclass
class StackFrame:
    """Represents a single stack frame in a stack trace."""
    function_name: str
    file_path: str
    line_number: Optional[int]
    column_number: Optional[int]
    module_name: Optional[str] = None
    error_message: Optional[str] = None
    additional_info: Optional[Dict] = None
    log_level: Optional[str] = None
    timestamp: Optional[datetime] = None


@dataclass
class LogMessage:
    """Represents a log message with metadata."""
    timestamp: Optional[datetime]
    level: str
    message: str
    source: Optional[str] = None
    thread_id: Optional[str] = None
    additional_data: Optional[Dict] = None


@dataclass
class ParsedStackTrace:
    """Represents a parsed stack trace with metadata."""
    frames: List[StackFrame]
    error_type: Optional[str]
    error_message: Optional[str]
    language: str
    framework: Optional[str]
    timestamp: Optional[datetime]
    raw_trace: str
    log_messages: List[LogMessage] = None
    additional_errors: List[Dict] = None
    context_info: Dict = None


class StackTraceParser:
    """Parser for various stack trace formats."""
    
    def __init__(self):
        # Enhanced patterns for Python, Go, and Java with comprehensive log support
        self.patterns = {
            'python': {
                'frame': r'File "(.*?)", line (\d+), in (.+)',
                'error': r'(\w+): (.+)',
                'traceback': r'Traceback \(most recent call last\):',
                'log': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?) - (\w+) - (.+)',
                'python_log': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?) - (\w+) - (.+)',
                'exception': r'(\w+): (.+)',
                'warning': r'Warning: (.+)',
                'info': r'INFO: (.+)',
                'debug': r'DEBUG: (.+)',
                'error_log': r'ERROR: (.+)'
            },
            'java': {
                'frame': r'at (.+)\((.+):(\d+)\)',
                'error': r'(\w+): (.+)',
                'caused_by': r'Caused by: (.+)',
                'log': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?) \[(\w+)\] (\w+) (.+)',
                'java_log': r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2}(?:,\d+)?) \[(\w+)\] (\w+) (.+)',
                'exception': r'(\w+): (.+)',
                'stack_trace': r'Exception in thread "(.+)" (.+)',
                'warning': r'WARN (.+)',
                'info': r'INFO (.+)',
                'debug': r'DEBUG (.+)',
                'error_log': r'ERROR (.+)',
                # Compilation error patterns
                'compilation_error': r'\[error\] (.+):(\d+):(\d+): (.+)',
                'cannot_find_symbol': r'cannot find symbol\s+symbol:\s+(.+)\s+location:\s+(.+)',
                'compilation_failed': r'compilation failed',
                'javac_error': r'javac: (.+)'
            },
            'go': {
                'frame': r'(.+):(\d+) \+0x[0-9a-f]+',
                'error': r'(\w+): (.+)',
                'panic': r'panic: (.+)',
                'log': r'(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}) (\w+) (.+)',
                'go_log': r'(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2}) (\w+) (.+)',
                'goroutine': r'goroutine (\d+) \[(.+)\]:',
                'stack_trace': r'goroutine (\d+) \[(.+)\]:',
                'warning': r'WARN (.+)',
                'info': r'INFO (.+)',
                'debug': r'DEBUG (.+)',
                'error_log': r'ERROR (.+)'
            }
        }
        
        # Log level patterns
        self.log_levels = {
            'python': ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
            'java': ['TRACE', 'DEBUG', 'INFO', 'WARN', 'ERROR', 'FATAL'],
            'go': ['DEBUG', 'INFO', 'WARN', 'ERROR', 'FATAL', 'PANIC']
        }
        
        # Framework detection patterns
        self.frameworks = {
            'python': {
                'django': ['django', 'django.core', 'django.db'],
                'flask': ['flask', 'werkzeug', 'jinja2'],
                'fastapi': ['fastapi', 'uvicorn', 'starlette'],
                'celery': ['celery', 'kombu'],
                'pandas': ['pandas', 'numpy'],
                'tensorflow': ['tensorflow', 'tf'],
                'pytorch': ['torch', 'pytorch']
            },
            'java': {
                'spring': ['spring', 'org.springframework'],
                'hibernate': ['hibernate', 'org.hibernate'],
                'junit': ['junit', 'org.junit'],
                'maven': ['maven', 'org.apache.maven'],
                'gradle': ['gradle', 'org.gradle'],
                'tomcat': ['tomcat', 'org.apache.catalina'],
                'jetty': ['jetty', 'org.eclipse.jetty']
            },
            'go': {
                'gin': ['gin', 'github.com/gin-gonic/gin'],
                'echo': ['echo', 'github.com/labstack/echo'],
                'fiber': ['fiber', 'github.com/gofiber/fiber'],
                'gorilla': ['gorilla', 'github.com/gorilla'],
                'gorm': ['gorm', 'gorm.io'],
                'cobra': ['cobra', 'github.com/spf13/cobra'],
                'viper': ['viper', 'github.com/spf13/viper']
            }
        }
    
    def parse(self, stack_trace: str) -> ParsedStackTrace:
        """Parse a stack trace and return structured data."""
        lines = stack_trace.strip().split('\n')
        
        # Detect language
        language = self._detect_language(lines)
        
        # Extract error information
        error_type, error_message = self._extract_error_info(lines, language)
        
        # Parse stack frames
        frames = self._parse_frames(lines, language)
        
        # Detect framework
        framework = self._detect_framework(lines, language)
        
        # Extract timestamp if available
        timestamp = self._extract_timestamp(lines)
        
        # Extract log messages
        log_messages = self._extract_log_messages(lines, language)
        
        # Extract additional errors
        additional_errors = self._extract_additional_errors(lines, language)
        
        # Extract context information
        context_info = self._extract_context_info(lines, language)
        
        return ParsedStackTrace(
            frames=frames,
            error_type=error_type,
            error_message=error_message,
            language=language,
            framework=framework,
            timestamp=timestamp,
            raw_trace=stack_trace,
            log_messages=log_messages,
            additional_errors=additional_errors,
            context_info=context_info
        )
    
    def _detect_language(self, lines: List[str]) -> str:
        """Detect the programming language from stack trace patterns."""
        text = '\n'.join(lines).lower()
        
        # Python detection
        if ('traceback' in text or 'file "' in text or 
            'python' in text or '.py:' in text or
            'import' in text and 'error' in text):
            return 'python'
        
        # Java detection (including compilation errors)
        elif ('at ' in text and ('.java:' in text or 'exception' in text) or
              'java.lang.' in text or 'caused by:' in text or
              'exception in thread' in text or
              '[error]' in text or 'cannot find symbol' in text or
              'compilation failed' in text or 'javac' in text):
            return 'java'
        
        # Go detection
        elif ('goroutine' in text or 'panic:' in text or
              '.go:' in text or '+0x' in text or
              'runtime.' in text):
            return 'go'
        
        # JavaScript/TypeScript detection
        elif 'at ' in text and ('.js:' in text or '.ts:' in text):
            return 'javascript'
        
        # C# detection
        elif 'at ' in text and '.cs:' in text:
            return 'csharp'
        
        else:
            return 'unknown'
    
    def _extract_error_info(self, lines: List[str], language: str) -> Tuple[Optional[str], Optional[str]]:
        """Extract error type and message from stack trace."""
        patterns = self.patterns.get(language, {})
        
        # Try multiple error patterns
        error_patterns = [
            patterns.get('error'),
            patterns.get('exception'),
            patterns.get('panic'),  # For Go
            patterns.get('compilation_error'),  # For Java compilation errors
            patterns.get('cannot_find_symbol'),  # For Java symbol errors
            patterns.get('javac_error')  # For javac errors
        ]
        
        for line in lines:
            for pattern in error_patterns:
                if pattern:
                    match = re.search(pattern, line)
                    if match:
                        if language == 'go' and 'panic' in pattern:
                            return 'panic', match.group(1)
                        elif language == 'java' and 'compilation_error' in pattern:
                            file_path, line_num, col_num, message = match.groups()
                            return 'compilation_error', f"{message} at {file_path}:{line_num}"
                        elif language == 'java' and 'cannot_find_symbol' in pattern:
                            symbol, location = match.groups()
                            return 'symbol_error', f"cannot find symbol '{symbol}' at {location}"
                        elif language == 'java' and 'javac_error' in pattern:
                            return 'javac_error', match.group(1)
                        else:
                            return match.group(1), match.group(2)
        
        # Fallback: look for common error patterns
        for line in lines:
            # Generic error patterns
            if re.search(r'(\w+Error): (.+)', line):
                match = re.search(r'(\w+Error): (.+)', line)
                return match.group(1), match.group(2)
            elif re.search(r'(\w+Exception): (.+)', line):
                match = re.search(r'(\w+Exception): (.+)', line)
                return match.group(1), match.group(2)
            elif re.search(r'panic: (.+)', line):
                match = re.search(r'panic: (.+)', line)
                return 'panic', match.group(1)
            # Java compilation error fallbacks
            elif '[error]' in line and '.java:' in line:
                # Extract error from [error] line
                match = re.search(r'\[error\] (.+):(\d+):(\d+): (.+)', line)
                if match:
                    file_path, line_num, col_num, message = match.groups()
                    return 'compilation_error', f"{message} at {file_path}:{line_num}"
            elif 'cannot find symbol' in line:
                return 'symbol_error', line.strip()
        
        return None, None
    
    def _parse_frames(self, lines: List[str], language: str) -> List[StackFrame]:
        """Parse stack frames from the trace."""
        frames = []
        patterns = self.patterns.get(language, {})
        frame_pattern = patterns.get('frame')
        
        # Also check for compilation error patterns
        compilation_pattern = patterns.get('compilation_error')
        
        for line in lines:
            # Try regular frame pattern first
            if frame_pattern:
                match = re.search(frame_pattern, line)
                if match:
                    if language == 'python':
                        file_path, line_num, function_name = match.groups()
                        frames.append(StackFrame(
                            function_name=function_name,
                            file_path=file_path,
                            line_number=int(line_num),
                            column_number=None
                        ))
                    elif language == 'java':
                        function_name, file_path, line_num = match.groups()
                        frames.append(StackFrame(
                            function_name=function_name,
                            file_path=file_path,
                            line_number=int(line_num),
                            column_number=None
                        ))
                    elif language == 'go':
                        # Go format: function_name(file_path:line_number +0xhex)
                        function_path, line_num = match.groups()
                        # Extract function name from path
                        function_name = function_path.split('.')[-1] if '.' in function_path else function_path
                        file_path = function_path
                        frames.append(StackFrame(
                            function_name=function_name,
                            file_path=file_path,
                            line_number=int(line_num),
                            column_number=None
                        ))
                    elif language == 'javascript':
                        function_name, file_path, line_num, col_num = match.groups()
                        frames.append(StackFrame(
                            function_name=function_name,
                            file_path=file_path,
                            line_number=int(line_num),
                            column_number=int(col_num)
                        ))
                    elif language == 'csharp':
                        function_name, file_path, line_num = match.groups()
                        frames.append(StackFrame(
                            function_name=function_name,
                            file_path=file_path,
                            line_number=int(line_num),
                            column_number=None
                        ))
            
            # Try compilation error pattern for Java
            if language == 'java' and compilation_pattern:
                match = re.search(compilation_pattern, line)
                if match:
                    file_path, line_num, col_num, message = match.groups()
                    frames.append(StackFrame(
                        function_name='<compilation>',
                        file_path=file_path,
                        line_number=int(line_num),
                        column_number=int(col_num),
                        error_message=message
                    ))
        
        return frames
    
    def _detect_framework(self, lines: List[str], language: str) -> Optional[str]:
        """Detect the framework being used."""
        text = '\n'.join(lines).lower()
        
        # Get framework patterns for the specific language
        language_frameworks = self.frameworks.get(language, {})
        
        for framework, keywords in language_frameworks.items():
            if any(keyword in text for keyword in keywords):
                return framework
        
        # Fallback to general framework detection
        general_frameworks = {
            'django': ['django', 'django.core'],
            'flask': ['flask', 'werkzeug'],
            'spring': ['spring', 'org.springframework'],
            'express': ['express', 'node_modules/express'],
            'react': ['react', 'react-dom'],
            'angular': ['angular', '@angular'],
            'dotnet': ['.net', 'system.', 'microsoft.'],
            'gin': ['gin', 'github.com/gin-gonic/gin'],
            'echo': ['echo', 'github.com/labstack/echo'],
            'fastapi': ['fastapi', 'uvicorn', 'starlette']
        }
        
        for framework, keywords in general_frameworks.items():
            if any(keyword in text for keyword in keywords):
                return framework
        
        return None
    
    def _extract_timestamp(self, lines: List[str]) -> Optional[datetime]:
        """Extract timestamp from stack trace if available."""
        # Common timestamp patterns
        timestamp_patterns = [
            r'(\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2})',
            r'(\d{2}/\d{2}/\d{4} \d{2}:\d{2}:\d{2})',
            r'(\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2})',
            r'(\d{4}/\d{2}/\d{2} \d{2}:\d{2}:\d{2})'  # Go format
        ]
        
        for line in lines:
            for pattern in timestamp_patterns:
                match = re.search(pattern, line)
                if match:
                    try:
                        timestamp_str = match.group(1).replace('T', ' ').replace('/', '-')
                        return datetime.fromisoformat(timestamp_str)
                    except ValueError:
                        continue
        
        return None

    def _extract_log_messages(self, lines: List[str], language: str) -> List[LogMessage]:
        """Extract all log messages from the stack trace."""
        log_messages = []
        patterns = self.patterns.get(language, {})
        
        # Get log patterns for the language
        log_patterns = [
            patterns.get('log'),
            patterns.get(f'{language}_log'),
            patterns.get('warning'),
            patterns.get('info'),
            patterns.get('debug'),
            patterns.get('error_log')
        ]
        
        for line in lines:
            for pattern in log_patterns:
                if pattern:
                    match = re.search(pattern, line)
                    if match:
                        try:
                            if language == 'python':
                                timestamp_str, level, message = match.groups()
                                timestamp = self._parse_timestamp(timestamp_str)
                                log_messages.append(LogMessage(
                                    timestamp=timestamp,
                                    level=level.upper(),
                                    message=message,
                                    source='python'
                                ))
                            elif language == 'java':
                                timestamp_str, thread_id, level, message = match.groups()
                                timestamp = self._parse_timestamp(timestamp_str)
                                log_messages.append(LogMessage(
                                    timestamp=timestamp,
                                    level=level.upper(),
                                    message=message,
                                    source='java',
                                    thread_id=thread_id
                                ))
                            elif language == 'go':
                                timestamp_str, level, message = match.groups()
                                timestamp = self._parse_timestamp(timestamp_str)
                                log_messages.append(LogMessage(
                                    timestamp=timestamp,
                                    level=level.upper(),
                                    message=message,
                                    source='go'
                                ))
                        except Exception as e:
                            # Skip malformed log messages
                            continue
        
        return log_messages

    def _parse_timestamp(self, timestamp_str: str) -> Optional[datetime]:
        """Parse timestamp string to datetime object."""
        try:
            # Handle different timestamp formats
            if ',' in timestamp_str:  # Python format with milliseconds
                timestamp_str = timestamp_str.split(',')[0]
            timestamp_str = timestamp_str.replace('T', ' ').replace('/', '-')
            return datetime.fromisoformat(timestamp_str)
        except ValueError:
            return None

    def _extract_additional_errors(self, lines: List[str], language: str) -> List[Dict]:
        """Extract additional error information like caused by, suppressed, etc."""
        additional_errors = []
        
        for line in lines:
            # Java "Caused by" exceptions
            if language == 'java' and 'caused by:' in line.lower():
                match = re.search(r'caused by: (.+)', line, re.IGNORECASE)
                if match:
                    additional_errors.append({
                        'type': 'caused_by',
                        'message': match.group(1)
                    })
            
            # Go panic details
            elif language == 'go' and 'panic:' in line.lower():
                match = re.search(r'panic: (.+)', line, re.IGNORECASE)
                if match:
                    additional_errors.append({
                        'type': 'panic',
                        'message': match.group(1)
                    })
            
            # Python chained exceptions
            elif language == 'python' and 'during handling of the above exception' in line.lower():
                additional_errors.append({
                    'type': 'chained_exception',
                    'message': line.strip()
                })
        
        return additional_errors

    def _extract_context_info(self, lines: List[str], language: str) -> Dict:
        """Extract contextual information from the stack trace."""
        context = {
            'thread_info': None,
            'process_info': None,
            'environment': None,
            'memory_info': None
        }
        
        for line in lines:
            # Thread information
            if 'thread' in line.lower():
                context['thread_info'] = line.strip()
            
            # Process information
            elif 'process' in line.lower() or 'pid' in line.lower():
                context['process_info'] = line.strip()
            
            # Memory information
            elif 'memory' in line.lower() or 'heap' in line.lower():
                context['memory_info'] = line.strip()
            
            # Environment information
            elif 'environment' in line.lower() or 'env' in line.lower():
                context['environment'] = line.strip()
        
        return context
    
    def extract_key_information(self, parsed_trace: ParsedStackTrace) -> Dict:
        """Extract key information for commit analysis."""
        # Extract log levels and messages
        log_levels = []
        log_messages = []
        if parsed_trace.log_messages:
            log_levels = [msg.level for msg in parsed_trace.log_messages]
            log_messages = [msg.message for msg in parsed_trace.log_messages]
        
        # Extract additional error types
        additional_error_types = []
        if parsed_trace.additional_errors:
            additional_error_types = [err.get('type') for err in parsed_trace.additional_errors]
        
        return {
            'error_type': parsed_trace.error_type,
            'error_message': parsed_trace.error_message,
            'language': parsed_trace.language,
            'framework': parsed_trace.framework,
            'affected_files': [frame.file_path for frame in parsed_trace.frames if frame.file_path],
            'function_names': [frame.function_name for frame in parsed_trace.frames],
            'line_numbers': [frame.line_number for frame in parsed_trace.frames if frame.line_number],
            'module_names': [frame.module_name for frame in parsed_trace.frames if frame.module_name],
            'timestamp': parsed_trace.timestamp.isoformat() if parsed_trace.timestamp else None,
            'log_levels': log_levels,
            'log_messages': log_messages,
            'additional_error_types': additional_error_types,
            'context_info': parsed_trace.context_info or {},
            'total_logs': len(parsed_trace.log_messages) if parsed_trace.log_messages else 0,
            'total_errors': len(parsed_trace.additional_errors) if parsed_trace.additional_errors else 0
        }
    
    def get_most_relevant_frames(self, parsed_trace: ParsedStackTrace, max_frames: int = 5) -> List[StackFrame]:
        """Get the most relevant frames for analysis (usually the top few)."""
        return parsed_trace.frames[:max_frames]
    
    def to_json(self, parsed_trace: ParsedStackTrace) -> str:
        """Convert parsed stack trace to JSON format."""
        data = {
            'error_type': parsed_trace.error_type,
            'error_message': parsed_trace.error_message,
            'language': parsed_trace.language,
            'framework': parsed_trace.framework,
            'timestamp': parsed_trace.timestamp.isoformat() if parsed_trace.timestamp else None,
            'frames': [
                {
                    'function_name': frame.function_name,
                    'file_path': frame.file_path,
                    'line_number': frame.line_number,
                    'column_number': frame.column_number,
                    'module_name': frame.module_name,
                    'error_message': frame.error_message
                }
                for frame in parsed_trace.frames
            ]
        }
        return json.dumps(data, indent=2) 