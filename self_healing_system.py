#!/usr/bin/env python3
"""
Self-Healing System with Local LLM Integration
Automatically analyzes command output and fixes issues using Ollama deepseek-coder:6.7b
"""

import json
import time
import requests
import re
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class HealingAnalysis:
    """Analysis result from self-healing system"""
    issue_detected: bool
    issue_type: str
    confidence: float
    suggested_fix: str
    fix_commands: List[str]
    explanation: str
    requires_confirmation: bool
    healing_id: str

@dataclass
class HealingResult:
    """Result of self-healing attempt"""
    healing_id: str
    success: bool
    original_issue: str
    fix_applied: str
    fix_commands: List[str]
    execution_results: List[Dict]
    timestamp: datetime

class SelfHealingSystem:
    """Self-healing system with local LLM integration"""
    
    def __init__(self, ollama_url: str = "http://192.168.178.154:11434", model: str = "deepseek-coder:6.7b"):
        self.ollama_url = ollama_url
        self.model = model
        self.healing_history = []
        self.active_healings = {}
        
        # Test connection to Ollama
        self._test_ollama_connection()
        
        # Common issue patterns
        self.issue_patterns = {
            'permission_denied': [
                r'permission denied',
                r'operation not permitted',
                r'access denied',
                r'insufficient privileges'
            ],
            'command_not_found': [
                r'command not found',
                r'not found',
                r'no such file or directory',
                r'cannot find'
            ],
            'connection_error': [
                r'connection refused',
                r'network unreachable',
                r'timeout',
                r'no route to host'
            ],
            'service_error': [
                r'failed to start',
                r'service unavailable',
                r'unit not found',
                r'systemctl.*failed'
            ],
            'docker_error': [
                r'docker.*error',
                r'container.*failed',
                r'image.*not found',
                r'docker daemon.*not running'
            ],
            'package_error': [
                r'package.*not found',
                r'unable to locate package',
                r'dpkg.*error',
                r'apt.*error'
            ],
            'file_error': [
                r'no such file',
                r'file not found',
                r'cannot open',
                r'cannot create'
            ]
        }
    
    def _test_ollama_connection(self) -> bool:
        """Test connection to Ollama server"""
        try:
            response = requests.get(f"{self.ollama_url}/api/tags", timeout=10)
            if response.status_code == 200:
                logger.info(f"✅ Connected to Ollama at {self.ollama_url}")
                
                # Check if model is available
                models = response.json().get('models', [])
                model_names = [m['name'] for m in models]
                
                if self.model in model_names:
                    logger.info(f"✅ Model {self.model} is available")
                    return True
                else:
                    logger.warning(f"⚠️  Model {self.model} not found. Available models: {model_names}")
                    return False
            else:
                logger.error(f"❌ Failed to connect to Ollama: {response.status_code}")
                return False
        except Exception as e:
            logger.error(f"❌ Ollama connection error: {e}")
            return False
    
    def analyze_command_output(self, command: str, output: str, success: bool, device_type: str = "linux") -> HealingAnalysis:
        """Analyze command output for issues and suggest fixes"""
        
        healing_id = f"heal_{int(time.time())}"
        
        # Quick pattern-based detection
        issue_type = self._detect_issue_type(output)
        
        if not issue_type and success:
            # No issues detected
            return HealingAnalysis(
                issue_detected=False,
                issue_type="none",
                confidence=1.0,
                suggested_fix="No issues detected",
                fix_commands=[],
                explanation="Command executed successfully",
                requires_confirmation=False,
                healing_id=healing_id
            )
        
        # Use LLM for detailed analysis
        llm_analysis = self._analyze_with_llm(command, output, success, device_type, issue_type)
        
        return HealingAnalysis(
            issue_detected=True,
            issue_type=issue_type or "unknown",
            confidence=llm_analysis.get('confidence', 0.5),
            suggested_fix=llm_analysis.get('suggested_fix', 'Manual review required'),
            fix_commands=llm_analysis.get('fix_commands', []),
            explanation=llm_analysis.get('explanation', 'Issue detected but analysis incomplete'),
            requires_confirmation=llm_analysis.get('requires_confirmation', True),
            healing_id=healing_id
        )
    
    def _detect_issue_type(self, output: str) -> Optional[str]:
        """Detect issue type using pattern matching"""
        
        output_lower = output.lower()
        
        for issue_type, patterns in self.issue_patterns.items():
            for pattern in patterns:
                if re.search(pattern, output_lower, re.IGNORECASE):
                    return issue_type
        
        return None
    
    def _analyze_with_llm(self, command: str, output: str, success: bool, device_type: str, issue_type: str) -> Dict[str, Any]:
        """Analyze issue using local LLM"""
        
        prompt = f"""
You are an expert system administrator analyzing command execution issues. 

Command executed: {command}
Device type: {device_type}
Success: {success}
Issue type detected: {issue_type}

Command output:
{output}

Please analyze this command execution and provide:
1. A clear explanation of what went wrong
2. The confidence level (0.0-1.0) in your analysis
3. Specific fix commands to resolve the issue
4. Whether the fix requires user confirmation
5. A brief explanation of why the fix will work

Respond in JSON format:
{{
    "explanation": "Clear explanation of the issue",
    "confidence": 0.9,
    "suggested_fix": "Brief description of the fix",
    "fix_commands": ["command1", "command2"],
    "requires_confirmation": false,
    "reasoning": "Why this fix will work"
}}

Focus on practical, executable solutions. For {device_type} systems, provide commands that work reliably.
"""
        
        try:
            response = requests.post(
                f"{self.ollama_url}/api/generate",
                json={
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "format": "json"
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()
                llm_response = result.get('response', '{}')
                
                # Parse JSON response
                try:
                    analysis = json.loads(llm_response)
                    return analysis
                except json.JSONDecodeError:
                    logger.warning("LLM response is not valid JSON, using fallback")
                    return self._fallback_analysis(command, output, issue_type)
            else:
                logger.error(f"LLM request failed: {response.status_code}")
                return self._fallback_analysis(command, output, issue_type)
                
        except Exception as e:
            logger.error(f"LLM analysis error: {e}")
            return self._fallback_analysis(command, output, issue_type)
    
    def _fallback_analysis(self, command: str, output: str, issue_type: str) -> Dict[str, Any]:
        """Fallback analysis when LLM is unavailable"""
        
        fallback_fixes = {
            'permission_denied': {
                'explanation': 'Permission denied - command needs elevated privileges',
                'confidence': 0.8,
                'suggested_fix': 'Add sudo prefix to command',
                'fix_commands': [f'sudo {command}'],
                'requires_confirmation': False
            },
            'command_not_found': {
                'explanation': 'Command not found - package may not be installed',
                'confidence': 0.7,
                'suggested_fix': 'Install required package',
                'fix_commands': [f'sudo apt update', f'sudo apt install -y {command.split()[0]}'],
                'requires_confirmation': True
            },
            'docker_error': {
                'explanation': 'Docker error - service may not be running',
                'confidence': 0.6,
                'suggested_fix': 'Start Docker service',
                'fix_commands': ['sudo systemctl start docker', 'sudo systemctl enable docker'],
                'requires_confirmation': False
            },
            'service_error': {
                'explanation': 'Service error - systemctl operation failed',
                'confidence': 0.6,
                'suggested_fix': 'Check service status and restart',
                'fix_commands': ['sudo systemctl status ' + command.split()[-1], 'sudo systemctl restart ' + command.split()[-1]],
                'requires_confirmation': True
            }
        }
        
        if issue_type in fallback_fixes:
            return fallback_fixes[issue_type]
        else:
            return {
                'explanation': 'Unknown issue detected',
                'confidence': 0.3,
                'suggested_fix': 'Manual review required',
                'fix_commands': [],
                'requires_confirmation': True
            }
    
    def apply_healing(self, analysis: HealingAnalysis, execute_callback) -> HealingResult:
        """Apply healing based on analysis"""
        
        self.active_healings[analysis.healing_id] = {
            'status': 'in_progress',
            'analysis': analysis,
            'start_time': datetime.now()
        }
        
        logger.info(f"🔧 Applying healing {analysis.healing_id}: {analysis.suggested_fix}")
        
        execution_results = []
        
        try:
            # Execute fix commands
            for fix_command in analysis.fix_commands:
                logger.info(f"Executing fix command: {fix_command}")
                
                try:
                    # Use the provided callback to execute the command
                    result = execute_callback(fix_command)
                    execution_results.append({
                        'command': fix_command,
                        'success': result.get('success', False),
                        'output': result.get('output', ''),
                        'error': result.get('error', '')
                    })
                    
                    if not result.get('success', False):
                        logger.warning(f"Fix command failed: {fix_command}")
                        break
                        
                except Exception as e:
                    logger.error(f"Error executing fix command: {e}")
                    execution_results.append({
                        'command': fix_command,
                        'success': False,
                        'output': '',
                        'error': str(e)
                    })
                    break
            
            # Determine overall success
            success = all(r['success'] for r in execution_results) if execution_results else False
            
            # Create result
            result = HealingResult(
                healing_id=analysis.healing_id,
                success=success,
                original_issue=analysis.issue_type,
                fix_applied=analysis.suggested_fix,
                fix_commands=analysis.fix_commands,
                execution_results=execution_results,
                timestamp=datetime.now()
            )
            
            # Update active healings
            self.active_healings[analysis.healing_id]['status'] = 'completed' if success else 'failed'
            self.active_healings[analysis.healing_id]['result'] = result
            
            # Add to history
            self.healing_history.append(result)
            
            logger.info(f"{'✅' if success else '❌'} Healing {analysis.healing_id} {'completed' if success else 'failed'}")
            
            return result
            
        except Exception as e:
            logger.error(f"Critical error in healing process: {e}")
            
            result = HealingResult(
                healing_id=analysis.healing_id,
                success=False,
                original_issue=analysis.issue_type,
                fix_applied=analysis.suggested_fix,
                fix_commands=analysis.fix_commands,
                execution_results=execution_results,
                timestamp=datetime.now()
            )
            
            self.active_healings[analysis.healing_id]['status'] = 'error'
            self.healing_history.append(result)
            
            return result
    
    def get_healing_status(self, healing_id: str) -> Dict[str, Any]:
        """Get status of a healing process"""
        return self.active_healings.get(healing_id, {'status': 'not_found'})
    
    def get_healing_history(self, limit: int = 10) -> List[HealingResult]:
        """Get recent healing history"""
        return self.healing_history[-limit:]
    
    def get_healing_stats(self) -> Dict[str, Any]:
        """Get healing statistics"""
        
        if not self.healing_history:
            return {
                'total_healings': 0,
                'success_rate': 0.0,
                'common_issues': {},
                'avg_fix_time': 0.0
            }
        
        total = len(self.healing_history)
        successful = sum(1 for h in self.healing_history if h.success)
        
        # Count common issues
        issue_counts = {}
        for healing in self.healing_history:
            issue = healing.original_issue
            issue_counts[issue] = issue_counts.get(issue, 0) + 1
        
        return {
            'total_healings': total,
            'success_rate': successful / total,
            'common_issues': issue_counts,
            'recent_healings': len([h for h in self.healing_history if (datetime.now() - h.timestamp).days < 1])
        }

def test_self_healing_system():
    """Test the self-healing system"""
    
    print("🧪 Testing Self-Healing System with Local LLM")
    print("=" * 50)
    
    # Initialize system
    healing_system = SelfHealingSystem()
    
    # Test scenarios
    test_cases = [
        {
            'name': 'Permission Denied',
            'command': 'apt install nginx',
            'output': 'E: Could not open lock file /var/lib/dpkg/lock - open (13: Permission denied)',
            'success': False
        },
        {
            'name': 'Command Not Found',
            'command': 'docker --version',
            'output': 'bash: docker: command not found',
            'success': False
        },
        {
            'name': 'Connection Error',
            'command': 'curl http://localhost:3000',
            'output': 'curl: (7) Failed to connect to localhost port 3000: Connection refused',
            'success': False
        },
        {
            'name': 'Service Error',
            'command': 'systemctl start nginx',
            'output': 'Failed to start nginx.service: Unit nginx.service not found.',
            'success': False
        }
    ]
    
    # Mock execute callback
    def mock_execute(command):
        print(f"Mock executing: {command}")
        return {
            'success': True,
            'output': f'Mock output for: {command}',
            'error': ''
        }
    
    results = []
    
    for test_case in test_cases:
        print(f"\n🔍 Testing: {test_case['name']}")
        print(f"Command: {test_case['command']}")
        print(f"Output: {test_case['output']}")
        
        # Analyze
        analysis = healing_system.analyze_command_output(
            test_case['command'],
            test_case['output'],
            test_case['success']
        )
        
        print(f"Analysis:")
        print(f"  Issue detected: {analysis.issue_detected}")
        print(f"  Issue type: {analysis.issue_type}")
        print(f"  Confidence: {analysis.confidence:.1%}")
        print(f"  Suggested fix: {analysis.suggested_fix}")
        print(f"  Fix commands: {analysis.fix_commands}")
        
        # Apply healing if issue detected
        if analysis.issue_detected and analysis.fix_commands:
            print(f"  Applying healing...")
            healing_result = healing_system.apply_healing(analysis, mock_execute)
            print(f"  Healing result: {'✅ Success' if healing_result.success else '❌ Failed'}")
            results.append(healing_result)
        
        print("-" * 30)
    
    # Show statistics
    stats = healing_system.get_healing_stats()
    print(f"\n📊 Healing Statistics:")
    print(f"  Total healings: {stats['total_healings']}")
    print(f"  Success rate: {stats['success_rate']:.1%}")
    print(f"  Common issues: {stats['common_issues']}")
    
    return len(results) > 0

if __name__ == "__main__":
    success = test_self_healing_system()
    print(f"\n{'✅' if success else '❌'} Self-healing system test {'passed' if success else 'failed'}")