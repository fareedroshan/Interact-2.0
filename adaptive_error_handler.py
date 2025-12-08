"""
Adaptive Error Handler System
Automatically detects, analyzes, and fixes command execution issues
"""

import re
import time
import json
import logging
from datetime import datetime
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from enum import Enum

class ErrorType(Enum):
    COMMAND_SYNTAX = "command_syntax"
    CISCO_INVALID_INPUT = "cisco_invalid_input"
    CISCO_MODE_ERROR = "cisco_mode_error"
    CISCO_INCOMPLETE_COMMAND = "cisco_incomplete_command" 
    MULTILINE_COMMAND = "multiline_command"
    PERMISSION_DENIED = "permission_denied"
    DEPENDENCY_MISSING = "dependency_missing"
    SERVICE_UNAVAILABLE = "service_unavailable"
    NETWORK_ERROR = "network_error"
    TIMEOUT_ERROR = "timeout_error"
    UNKNOWN_ERROR = "unknown_error"

@dataclass
class ErrorAnalysis:
    """Comprehensive error analysis"""
    error_type: ErrorType
    original_command: str
    error_message: str
    suggested_fix: str
    fixed_commands: List[str]
    confidence: float
    requires_user_confirmation: bool
    estimated_fix_time: int  # in seconds

class AdaptiveErrorHandler:
    """Intelligent error handler that automatically fixes common issues"""
    
    def __init__(self):
        self.error_patterns = self._initialize_error_patterns()
        self.fix_history = []
        self.ongoing_fixes = {}
        self.llm_interface = None
        
    def _initialize_error_patterns(self) -> Dict[ErrorType, List[str]]:
        """Initialize error detection patterns"""
        return {
            ErrorType.CISCO_INVALID_INPUT: [
                r"% Invalid input detected at '\^' marker",
                r"% Invalid input detected",
                r"% Unrecognized command",
                r"% Incomplete command",
                r"% Ambiguous command"
            ],
            ErrorType.CISCO_MODE_ERROR: [
                r"% Cannot configure in current mode",
                r"% Configuration mode not enabled",
                r"% Command not allowed in this mode",
                r"% Not in config mode"
            ],
            ErrorType.CISCO_INCOMPLETE_COMMAND: [
                r"% Incomplete command",
                r"% Command incomplete", 
                r"% Missing required parameters"
            ],
            ErrorType.MULTILINE_COMMAND: [
                "Pattern not detected.*in output",
                "Couldn't connect to server",
                "No such file or directory",
                "command not found.*\\\\",
                "unexpected token.*\\\\",
                "bash:.*: No such file or directory"
            ],
            ErrorType.PERMISSION_DENIED: [
                "Permission denied",
                "Access denied",
                "sudo: no tty present",
                "Operation not permitted",
                "You must be root"
            ],
            ErrorType.DEPENDENCY_MISSING: [
                "command not found",
                "No such file or directory",
                "Package .* is not available",
                "Unable to locate package",
                "not installed"
            ],
            ErrorType.SERVICE_UNAVAILABLE: [
                "Connection refused",
                "Service unavailable",
                "Could not connect",
                "No route to host",
                "Connection timed out"
            ],
            ErrorType.NETWORK_ERROR: [
                "Network is unreachable",
                "Temporary failure in name resolution",
                "Could not resolve host",
                "Connection timeout"
            ],
            ErrorType.TIMEOUT_ERROR: [
                "Timeout",
                "Operation timed out",
                "read timeout",
                "Connection timeout"
            ]
        }
    
    def analyze_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Analyze error and determine fix strategy"""
        
        # Detect error type
        error_type = self._detect_error_type(error_message)
        
        # Generate fix based on error type
        if error_type == ErrorType.CISCO_INVALID_INPUT:
            return self._fix_cisco_invalid_input(command, error_message, device_type)
        elif error_type == ErrorType.CISCO_MODE_ERROR:
            return self._fix_cisco_mode_error(command, error_message, device_type)
        elif error_type == ErrorType.CISCO_INCOMPLETE_COMMAND:
            return self._fix_cisco_incomplete_command(command, error_message, device_type)
        elif error_type == ErrorType.MULTILINE_COMMAND:
            return self._fix_multiline_command(command, error_message, device_type)
        elif error_type == ErrorType.PERMISSION_DENIED:
            return self._fix_permission_error(command, error_message, device_type)
        elif error_type == ErrorType.DEPENDENCY_MISSING:
            return self._fix_dependency_error(command, error_message, device_type)
        elif error_type == ErrorType.SERVICE_UNAVAILABLE:
            return self._fix_service_error(command, error_message, device_type)
        elif error_type == ErrorType.NETWORK_ERROR:
            return self._fix_network_error(command, error_message, device_type)
        elif error_type == ErrorType.TIMEOUT_ERROR:
            return self._fix_timeout_error(command, error_message, device_type)
        else:
            return self._fix_unknown_error(command, error_message, device_type)
    
    def _detect_error_type(self, error_message: str) -> ErrorType:
        """Detect the type of error based on message"""
        
        error_lower = error_message.lower()
        
        # Check for incomplete command first (more specific)
        if "incomplete command" in error_lower:
            return ErrorType.CISCO_INCOMPLETE_COMMAND
        
        # Then check other patterns
        for error_type, patterns in self.error_patterns.items():
            if error_type == ErrorType.CISCO_INCOMPLETE_COMMAND:
                continue  # Already checked above
            for pattern in patterns:
                if re.search(pattern.lower(), error_lower):
                    return error_type
        
        return ErrorType.UNKNOWN_ERROR
    
    def _fix_cisco_invalid_input(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix Cisco invalid input errors by adding proper mode transitions"""
        
        # Common fixes for invalid input errors
        fixed_commands = []
        
        # If the command is a configuration command without config mode
        config_commands = [
            'router ospf', 'router bgp', 'interface', 'ip route', 'access-list',
            'hostname', 'ip domain-name', 'banner', 'line vty', 'username'
        ]
        
        is_config_command = any(config_cmd in command.lower() for config_cmd in config_commands)
        
        if is_config_command and 'configure terminal' not in command.lower():
            # Need to enter config mode first
            fixed_commands = [
                'configure terminal',
                command,
                'exit'
            ]
            explanation = f"Added 'configure terminal' before configuration command: {command}"
            confidence = 0.9
        else:
            # Try to fix syntax issues using AI
            fixed_commands = [command]  # Fallback to original command
            explanation = f"Command syntax issue detected: {command}"
            confidence = 0.5
        
        return ErrorAnalysis(
            error_type=ErrorType.CISCO_INVALID_INPUT,
            original_command=command,
            error_message=error_message,
            suggested_fix=explanation,
            fixed_commands=fixed_commands,
            confidence=confidence,
            requires_user_confirmation=confidence < 0.7,
            estimated_fix_time=10
        )
    
    def _fix_cisco_mode_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix Cisco mode-related errors"""
        
        # Mode transition fixes
        fixed_commands = []
        
        if 'configure terminal' in command.lower():
            # Already trying to enter config mode, might need to exit first
            fixed_commands = ['exit', command]
            explanation = "Added 'exit' before entering configuration mode"
        elif any(cmd in command.lower() for cmd in ['router ', 'interface ', 'line ']):
            # These commands need global config mode
            fixed_commands = ['configure terminal', command, 'exit']
            explanation = f"Added proper mode transitions for: {command}"
        else:
            fixed_commands = [command]
            explanation = f"Mode error for command: {command}"
        
        return ErrorAnalysis(
            error_type=ErrorType.CISCO_MODE_ERROR,
            original_command=command,
            error_message=error_message,
            suggested_fix=explanation,
            fixed_commands=fixed_commands,
            confidence=0.8,
            requires_user_confirmation=False,
            estimated_fix_time=5
        )
    
    def _fix_cisco_incomplete_command(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix Cisco incomplete command errors"""
        
        fixed_commands = []
        
        # Common incomplete command fixes
        if command.strip().endswith('ospf'):
            fixed_commands = [f"{command} 1"]  # Add default process ID
            explanation = "Added default OSPF process ID (1)"
            confidence = 0.8
        elif command.strip().endswith('interface'):
            fixed_commands = [f"{command} fastethernet0/0"]  # Add default interface
            explanation = "Added default interface (fastethernet0/0)"
            confidence = 0.6
        elif command.strip().endswith('network'):
            fixed_commands = [f"{command} 0.0.0.0 255.255.255.255 area 0"]  # Add default network
            explanation = "Added default network parameters"
            confidence = 0.7
        else:
            # Use AI to suggest completion
            fixed_commands = [command]
            explanation = f"Incomplete command detected: {command}"
            confidence = 0.4
        
        return ErrorAnalysis(
            error_type=ErrorType.CISCO_INCOMPLETE_COMMAND,
            original_command=command,
            error_message=error_message,
            suggested_fix=explanation,
            fixed_commands=fixed_commands,
            confidence=confidence,
            requires_user_confirmation=confidence < 0.7,
            estimated_fix_time=8
        )
    
    def _fix_multiline_command(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix multiline command issues"""
        
        # Check if this is a Docker command split across lines
        if "docker" in command.lower() and ("\\" in command or "Pattern not detected" in error_message):
            
            # Reconstruct the command as single line
            if "\\" in command:
                fixed_command = command.replace("\\", "").strip()
            else:
                # This might be part of a multiline command
                fixed_command = command.strip()
            
            return ErrorAnalysis(
                error_type=ErrorType.MULTILINE_COMMAND,
                original_command=command,
                error_message=error_message,
                suggested_fix="Convert multiline command to single line",
                fixed_commands=[fixed_command],
                confidence=0.9,
                requires_user_confirmation=False,
                estimated_fix_time=5
            )
        
        # For other multiline issues, use LLM to analyze
        return self._use_llm_for_fix(command, error_message, device_type, "multiline command issue")
    
    def _fix_permission_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix permission-related errors"""
        
        if device_type == "linux":
            # Add sudo if not present
            if not command.strip().startswith("sudo"):
                fixed_command = f"sudo {command}"
                
                return ErrorAnalysis(
                    error_type=ErrorType.PERMISSION_DENIED,
                    original_command=command,
                    error_message=error_message,
                    suggested_fix="Add sudo for elevated privileges",
                    fixed_commands=[fixed_command],
                    confidence=0.8,
                    requires_user_confirmation=False,
                    estimated_fix_time=3
                )
        
        return self._use_llm_for_fix(command, error_message, device_type, "permission error")
    
    def _fix_dependency_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix dependency and package errors"""
        
        if device_type == "linux":
            # Extract missing package/command
            missing_items = self._extract_missing_dependencies(error_message)
            
            if missing_items:
                fix_commands = []
                
                # Update package list first
                fix_commands.append("sudo apt update -y")
                
                # Install missing packages
                for item in missing_items:
                    # Map common commands to packages
                    package_map = {
                        "docker": "docker.io",
                        "docker-compose": "docker-compose",
                        "curl": "curl",
                        "wget": "wget",
                        "git": "git",
                        "nano": "nano",
                        "vim": "vim",
                        "htop": "htop",
                        "nginx": "nginx",
                        "apache2": "apache2",
                        "mysql": "mysql-server",
                        "python3": "python3",
                        "pip3": "python3-pip",
                        "node": "nodejs",
                        "npm": "npm"
                    }
                    
                    package = package_map.get(item.lower(), item)
                    fix_commands.append(f"sudo apt install -y {package}")
                
                # Retry original command
                fix_commands.append(command)
                
                return ErrorAnalysis(
                    error_type=ErrorType.DEPENDENCY_MISSING,
                    original_command=command,
                    error_message=error_message,
                    suggested_fix=f"Install missing dependencies: {', '.join(missing_items)}",
                    fixed_commands=fix_commands,
                    confidence=0.7,
                    requires_user_confirmation=False,
                    estimated_fix_time=60
                )
        
        return self._use_llm_for_fix(command, error_message, device_type, "dependency error")
    
    def _fix_service_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix service-related errors"""
        
        if device_type == "linux":
            # Check if it's a Docker service issue
            if "docker" in command.lower() and "connection refused" in error_message.lower():
                fix_commands = [
                    "sudo systemctl start docker",
                    "sudo systemctl enable docker",
                    "sleep 5",
                    command
                ]
                
                return ErrorAnalysis(
                    error_type=ErrorType.SERVICE_UNAVAILABLE,
                    original_command=command,
                    error_message=error_message,
                    suggested_fix="Start Docker service",
                    fixed_commands=fix_commands,
                    confidence=0.8,
                    requires_user_confirmation=False,
                    estimated_fix_time=15
                )
        
        return self._use_llm_for_fix(command, error_message, device_type, "service error")
    
    def _fix_network_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix network-related errors"""
        
        fix_commands = [
            "ping -c 3 8.8.8.8",  # Test connectivity
            "sudo systemctl restart networking",  # Restart networking
            "sleep 10",
            command
        ]
        
        return ErrorAnalysis(
            error_type=ErrorType.NETWORK_ERROR,
            original_command=command,
            error_message=error_message,
            suggested_fix="Restart networking and retry",
            fixed_commands=fix_commands,
            confidence=0.6,
            requires_user_confirmation=True,
            estimated_fix_time=30
        )
    
    def _fix_timeout_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Fix timeout-related errors"""
        
        # For installation commands, increase timeout and retry
        if any(keyword in command.lower() for keyword in ["install", "update", "download", "pull"]):
            return ErrorAnalysis(
                error_type=ErrorType.TIMEOUT_ERROR,
                original_command=command,
                error_message=error_message,
                suggested_fix="Retry with longer timeout",
                fixed_commands=[command],  # Same command, will use longer timeout
                confidence=0.7,
                requires_user_confirmation=False,
                estimated_fix_time=120
            )
        
        return self._use_llm_for_fix(command, error_message, device_type, "timeout error")
    
    def _fix_unknown_error(self, command: str, error_message: str, device_type: str) -> ErrorAnalysis:
        """Use LLM to fix unknown errors"""
        
        return self._use_llm_for_fix(command, error_message, device_type, "unknown error")
    
    def _use_llm_for_fix(self, command: str, error_message: str, device_type: str, error_context: str) -> ErrorAnalysis:
        """Use LLM to analyze and fix complex errors"""
        
        llm_prompt = f"""
        You are an expert system administrator. A command failed with an error. Analyze and provide a fix.
        
        Command: {command}
        Device Type: {device_type}
        Error Message: {error_message}
        Error Context: {error_context}
        
        Provide a JSON response with:
        {{
            "analysis": "Brief analysis of the error",
            "fix_strategy": "Strategy to fix the error",
            "commands": ["command1", "command2", "..."],
            "confidence": 0.8,
            "requires_confirmation": false,
            "estimated_time": 30
        }}
        
        Focus on:
        1. Root cause analysis
        2. Practical fix commands
        3. Error prevention
        4. Verification steps
        
        Only provide executable commands, no explanations in commands.
        """
        
        try:
            # This would call the LLM API
            llm_response = self._call_llm_api(llm_prompt)
            
            # Parse LLM response
            fix_data = json.loads(llm_response)
            
            return ErrorAnalysis(
                error_type=ErrorType.UNKNOWN_ERROR,
                original_command=command,
                error_message=error_message,
                suggested_fix=fix_data.get("analysis", "LLM-generated fix"),
                fixed_commands=fix_data.get("commands", [command]),
                confidence=fix_data.get("confidence", 0.5),
                requires_user_confirmation=fix_data.get("requires_confirmation", True),
                estimated_fix_time=fix_data.get("estimated_time", 60)
            )
            
        except Exception as e:
            # Fallback if LLM fails
            return ErrorAnalysis(
                error_type=ErrorType.UNKNOWN_ERROR,
                original_command=command,
                error_message=error_message,
                suggested_fix="Manual intervention required",
                fixed_commands=[],
                confidence=0.1,
                requires_user_confirmation=True,
                estimated_fix_time=300
            )
    
    def _call_llm_api(self, prompt: str) -> str:
        """Call LLM API for error analysis"""
        
        # This would integrate with the existing LLM system
        # For now, return a mock response
        return '''
        {
            "analysis": "Command execution error detected",
            "fix_strategy": "Retry with corrected syntax",
            "commands": ["echo 'Fixed command'"],
            "confidence": 0.7,
            "requires_confirmation": false,
            "estimated_time": 30
        }
        '''
    
    def _extract_missing_dependencies(self, error_message: str) -> List[str]:
        """Extract missing dependencies from error message"""
        
        dependencies = []
        
        # Common patterns for missing commands/packages
        patterns = [
            r"bash: (.+?): command not found",
            r"(.+?): not found",
            r"Package '(.+?)' is not available",
            r"Unable to locate package (.+?)$",
            r"No such file or directory.*?/usr/bin/(.+?)$"
        ]
        
        for pattern in patterns:
            matches = re.findall(pattern, error_message, re.MULTILINE)
            dependencies.extend(matches)
        
        return list(set(dependencies))  # Remove duplicates
    
    def start_auto_fix(self, session_id: str, analysis: ErrorAnalysis) -> str:
        """Start automatic fix process"""
        
        fix_id = f"fix_{session_id}_{int(time.time())}"
        
        self.ongoing_fixes[fix_id] = {
            "analysis": analysis,
            "status": "in_progress",
            "start_time": datetime.now(),
            "progress": 0
        }
        
        return fix_id
    
    def get_fix_status(self, fix_id: str) -> Dict[str, Any]:
        """Get status of ongoing fix"""
        
        if fix_id not in self.ongoing_fixes:
            return {"error": "Fix not found"}
        
        fix_info = self.ongoing_fixes[fix_id]
        
        return {
            "fix_id": fix_id,
            "status": fix_info["status"],
            "progress": fix_info["progress"],
            "start_time": fix_info["start_time"].isoformat(),
            "estimated_completion": fix_info["analysis"].estimated_fix_time
        }
    
    def complete_fix(self, fix_id: str, success: bool, result: str):
        """Mark fix as completed"""
        
        if fix_id in self.ongoing_fixes:
            self.ongoing_fixes[fix_id]["status"] = "completed" if success else "failed"
            self.ongoing_fixes[fix_id]["result"] = result
            self.ongoing_fixes[fix_id]["end_time"] = datetime.now()
            
            # Add to fix history
            self.fix_history.append({
                "fix_id": fix_id,
                "analysis": self.ongoing_fixes[fix_id]["analysis"],
                "success": success,
                "result": result,
                "timestamp": datetime.now()
            })

# Test the error handler
def test_error_handler():
    """Test the adaptive error handler"""
    
    handler = AdaptiveErrorHandler()
    
    # Test multiline command error
    command = "docker run -d \\"
    error = "Pattern not detected: 'fareed@dev:\\~\\ in output."
    
    analysis = handler.analyze_error(command, error, "linux")
    
    print(f"Error Type: {analysis.error_type}")
    print(f"Fix: {analysis.suggested_fix}")
    print(f"Commands: {analysis.fixed_commands}")
    print(f"Confidence: {analysis.confidence}")

if __name__ == "__main__":
    test_error_handler()