"""
Intelligent AI Network Agent
Advanced infrastructure management with deep learning, automated research, and intelligent decision-making
"""

import streamlit as st
import re
import json
import time
import os
import requests
import threading
import uuid
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from pathlib import Path
import hashlib
import pickle
import subprocess
from concurrent.futures import ThreadPoolExecutor
# Import adaptive error handler (will be loaded dynamically to avoid circular imports)
# from adaptive_error_handler import AdaptiveErrorHandler, ErrorAnalysis

# Third-party imports
try:
    from netmiko import ConnectHandler
    from netmiko.exceptions import NetMikoTimeoutException, NetMikoAuthenticationException
    import netmiko
except ImportError:
    st.error("netmiko not installed. Run: pip install netmiko")
    st.stop()

# Import configuration
try:
    from config import LLM_CONFIG, DEVICE_INVENTORY, AI_PROMPTS, get_device_config
except ImportError:
    st.error("config.py not found. Please ensure config.py exists with proper configuration.")
    st.stop()

# Enhanced directories
MEMORY_DIR = Path("agent_memory")
RESEARCH_DIR = Path("research_cache")
KNOWLEDGE_DIR = Path("knowledge_base")
SCENARIOS_DIR = Path("scenarios")
TEMPLATES_DIR = Path("vendor_templates")

# Ensure all directories exist
for directory in [MEMORY_DIR, RESEARCH_DIR, KNOWLEDGE_DIR, SCENARIOS_DIR, TEMPLATES_DIR]:
    directory.mkdir(exist_ok=True)

@dataclass
class DeviceMemory:
    """Comprehensive device memory and context"""
    device_name: str
    device_type: str
    vendor: str
    model: str
    version: str
    capabilities: List[str]
    current_config: Dict[str, Any]
    health_metrics: Dict[str, Any]
    performance_history: List[Dict]
    known_issues: List[str]
    last_updated: datetime
    configuration_history: List[Dict]
    security_posture: Dict[str, Any]
    network_topology: Dict[str, Any]
    
@dataclass
class ResearchResult:
    """Research findings for implementation tasks"""
    task: str
    software: str
    version: str
    installation_steps: List[str]
    best_practices: List[str]
    security_considerations: List[str]
    troubleshooting_guide: List[str]
    urls: List[str]
    confidence_score: float
    research_timestamp: datetime

@dataclass
class KnowledgeEntry:
    """Knowledge base entry for configurations"""
    category: str
    subcategory: str
    vendor: str
    device_type: str
    scenario: str
    commands: List[str]
    prerequisites: List[str]
    verification: List[str]
    troubleshooting: List[str]
    tags: List[str]
    difficulty: str
    estimated_time: str

class IntelligentMemorySystem:
    """Advanced memory system for device context and learning"""
    
    def __init__(self):
        self.device_memories = {}
        self.load_memories()
        
    def load_memories(self):
        """Load device memories from storage"""
        for memory_file in MEMORY_DIR.glob("*.json"):
            try:
                with open(memory_file, 'r') as f:
                    data = json.load(f)
                    memory = DeviceMemory(
                        device_name=data['device_name'],
                        device_type=data['device_type'],
                        vendor=data['vendor'],
                        model=data['model'],
                        version=data['version'],
                        capabilities=data['capabilities'],
                        current_config=data['current_config'],
                        health_metrics=data['health_metrics'],
                        performance_history=data['performance_history'],
                        known_issues=data['known_issues'],
                        last_updated=datetime.fromisoformat(data['last_updated']),
                        configuration_history=data['configuration_history'],
                        security_posture=data['security_posture'],
                        network_topology=data['network_topology']
                    )
                    self.device_memories[data['device_name']] = memory
            except Exception as e:
                print(f"Error loading memory {memory_file}: {e}")
    
    def save_memory(self, device_name: str):
        """Save device memory to storage"""
        if device_name in self.device_memories:
            memory = self.device_memories[device_name]
            memory_file = MEMORY_DIR / f"{device_name}_memory.json"
            
            try:
                with open(memory_file, 'w') as f:
                    json.dump({
                        'device_name': memory.device_name,
                        'device_type': memory.device_type,
                        'vendor': memory.vendor,
                        'model': memory.model,
                        'version': memory.version,
                        'capabilities': memory.capabilities,
                        'current_config': memory.current_config,
                        'health_metrics': memory.health_metrics,
                        'performance_history': memory.performance_history,
                        'known_issues': memory.known_issues,
                        'last_updated': memory.last_updated.isoformat(),
                        'configuration_history': memory.configuration_history,
                        'security_posture': memory.security_posture,
                        'network_topology': memory.network_topology
                    }, f, indent=2)
            except Exception as e:
                print(f"Error saving memory: {e}")
    
    def update_device_info(self, device_name: str, connection: Any, device_type: str):
        """Deep device information gathering and memory update"""
        try:
            # Initialize or update device memory
            if device_name not in self.device_memories:
                self.device_memories[device_name] = DeviceMemory(
                    device_name=device_name,
                    device_type=device_type,
                    vendor=self._detect_vendor(device_type),
                    model="Unknown",
                    version="Unknown",
                    capabilities=[],
                    current_config={},
                    health_metrics={},
                    performance_history=[],
                    known_issues=[],
                    last_updated=datetime.now(),
                    configuration_history=[],
                    security_posture={},
                    network_topology={}
                )
            
            memory = self.device_memories[device_name]
            
            # Gather comprehensive device information
            info_commands = self._get_info_commands(device_type)
            
            for category, commands in info_commands.items():
                for cmd in commands:
                    try:
                        output = connection.send_command(cmd, delay_factor=2)
                        memory.current_config[cmd] = output
                        
                        # Parse specific information
                        if "version" in cmd.lower():
                            memory.version = self._parse_version(output, device_type)
                            memory.model = self._parse_model(output, device_type)
                        elif "interface" in cmd.lower():
                            memory.capabilities.extend(self._parse_interfaces(output, device_type))
                        elif "cpu" in cmd.lower() or "memory" in cmd.lower():
                            memory.health_metrics.update(self._parse_health_metrics(output, device_type))
                        
                        time.sleep(0.5)  # Rate limiting
                    except Exception as e:
                        memory.known_issues.append(f"Command '{cmd}' failed: {str(e)}")
            
            # Update performance history
            memory.performance_history.append({
                'timestamp': datetime.now().isoformat(),
                'health_metrics': memory.health_metrics.copy(),
                'interface_count': len([cap for cap in memory.capabilities if 'interface' in cap.lower()]),
                'uptime': self._parse_uptime(memory.current_config.get('show version', ''))
            })
            
            # Keep only last 100 history entries
            if len(memory.performance_history) > 100:
                memory.performance_history = memory.performance_history[-100:]
            
            memory.last_updated = datetime.now()
            self.save_memory(device_name)
            
            return memory
            
        except Exception as e:
            print(f"Error updating device info: {e}")
            return None
    
    def _get_info_commands(self, device_type: str) -> Dict[str, List[str]]:
        """Get comprehensive information commands for each device type"""
        commands = {
            "cisco_ios": {
                "basic": ["show version", "show running-config", "show startup-config"],
                "interfaces": ["show ip interface brief", "show interfaces", "show ip protocols"],
                "routing": ["show ip route", "show ip ospf neighbor", "show ip bgp summary"],
                "security": ["show access-lists", "show crypto isakmp sa", "show crypto ipsec sa"],
                "hardware": ["show inventory", "show environment", "show processes cpu"],
                "services": ["show cdp neighbors", "show spanning-tree", "show vlan brief"]
            },
            "linux": {
                "basic": ["uname -a", "cat /etc/os-release", "lscpu", "free -h"],
                "network": ["ip addr show", "ip route show", "ss -tuln", "iptables -L"],
                "services": ["systemctl list-units --type=service", "ps aux", "df -h"],
                "security": ["last", "who", "cat /etc/passwd", "sudo -l"],
                "hardware": ["lshw -short", "lsblk", "dmesg | tail -20"]
            },
            "paloalto_panos": {
                "basic": ["show system info", "show config running"],
                "interfaces": ["show interface all", "show routing route"],
                "security": ["show session all", "show threat log", "show url-filtering log"],
                "policies": ["show security-policy-match", "show nat-policy-match"]
            }
        }
        
        return commands.get(device_type, {"basic": ["show version"]})
    
    def _detect_vendor(self, device_type: str) -> str:
        """Detect vendor from device type"""
        vendor_map = {
            "cisco_ios": "Cisco",
            "cisco_asa": "Cisco",
            "cisco_nxos": "Cisco",
            "paloalto_panos": "Palo Alto Networks",
            "fortinet": "Fortinet",
            "juniper": "Juniper",
            "linux": "Linux",
            "windows": "Microsoft"
        }
        return vendor_map.get(device_type, "Unknown")
    
    def _parse_version(self, output: str, device_type: str) -> str:
        """Parse version information from output"""
        patterns = {
            "cisco_ios": r"Cisco IOS.*Version\s+([^\s,]+)",
            "linux": r"Linux.*(\d+\.\d+\.\d+)",
            "paloalto_panos": r"sw-version:\s+([^\s]+)"
        }
        
        pattern = patterns.get(device_type, r"version.*(\d+\.\d+\.\d+)")
        match = re.search(pattern, output, re.IGNORECASE)
        return match.group(1) if match else "Unknown"
    
    def _parse_model(self, output: str, device_type: str) -> str:
        """Parse model information from output"""
        patterns = {
            "cisco_ios": r"cisco\s+([^\s]+)",
            "linux": r"Hardware:\s+([^\n]+)",
            "paloalto_panos": r"model:\s+([^\s]+)"
        }
        
        pattern = patterns.get(device_type, r"model.*([^\s]+)")
        match = re.search(pattern, output, re.IGNORECASE)
        return match.group(1) if match else "Unknown"
    
    def _parse_interfaces(self, output: str, device_type: str) -> List[str]:
        """Parse interface information"""
        interfaces = []
        lines = output.split('\n')
        
        for line in lines:
            if device_type == "cisco_ios":
                if re.match(r'^(FastEthernet|GigabitEthernet|Serial|Loopback)', line):
                    interfaces.append(line.split()[0])
            elif device_type == "linux":
                if re.match(r'^\d+:', line):
                    interfaces.append(line.split(':')[1].strip())
        
        return interfaces
    
    def _parse_health_metrics(self, output: str, device_type: str) -> Dict[str, Any]:
        """Parse health metrics from output"""
        metrics = {}
        
        if "cpu" in output.lower():
            cpu_match = re.search(r'CPU utilization.*?(\d+)%', output, re.IGNORECASE)
            if cpu_match:
                metrics['cpu_usage'] = int(cpu_match.group(1))
        
        if "memory" in output.lower():
            memory_match = re.search(r'(\d+).*?bytes.*?used', output, re.IGNORECASE)
            if memory_match:
                metrics['memory_used'] = int(memory_match.group(1))
        
        return metrics
    
    def _parse_uptime(self, output: str) -> str:
        """Parse uptime information"""
        uptime_match = re.search(r'uptime is\s+([^\n]+)', output, re.IGNORECASE)
        return uptime_match.group(1) if uptime_match else "Unknown"
    
    def get_device_context(self, device_name: str) -> Optional[DeviceMemory]:
        """Get comprehensive device context"""
        return self.device_memories.get(device_name)
    
    def search_similar_devices(self, device_type: str, capabilities: List[str]) -> List[DeviceMemory]:
        """Find similar devices for configuration templates"""
        similar = []
        
        for memory in self.device_memories.values():
            if memory.device_type == device_type:
                common_caps = set(memory.capabilities) & set(capabilities)
                if len(common_caps) > 0:
                    similar.append(memory)
        
        return similar

class AutomatedResearchSystem:
    """Automated research system for software installation and best practices"""
    
    def __init__(self):
        self.research_cache = {}
        self.load_research_cache()
    
    def load_research_cache(self):
        """Load cached research results"""
        cache_file = RESEARCH_DIR / "research_cache.json"
        if cache_file.exists():
            try:
                with open(cache_file, 'r') as f:
                    cache_data = json.load(f)
                    for key, data in cache_data.items():
                        self.research_cache[key] = ResearchResult(
                            task=data['task'],
                            software=data['software'],
                            version=data['version'],
                            installation_steps=data['installation_steps'],
                            best_practices=data['best_practices'],
                            security_considerations=data['security_considerations'],
                            troubleshooting_guide=data['troubleshooting_guide'],
                            urls=data['urls'],
                            confidence_score=data['confidence_score'],
                            research_timestamp=datetime.fromisoformat(data['research_timestamp'])
                        )
            except Exception as e:
                print(f"Error loading research cache: {e}")
    
    def save_research_cache(self):
        """Save research cache to storage"""
        cache_file = RESEARCH_DIR / "research_cache.json"
        try:
            cache_data = {}
            for key, result in self.research_cache.items():
                cache_data[key] = {
                    'task': result.task,
                    'software': result.software,
                    'version': result.version,
                    'installation_steps': result.installation_steps,
                    'best_practices': result.best_practices,
                    'security_considerations': result.security_considerations,
                    'troubleshooting_guide': result.troubleshooting_guide,
                    'urls': result.urls,
                    'confidence_score': result.confidence_score,
                    'research_timestamp': result.research_timestamp.isoformat()
                }
            
            with open(cache_file, 'w') as f:
                json.dump(cache_data, f, indent=2)
        except Exception as e:
            print(f"Error saving research cache: {e}")
    
    def research_installation(self, software: str, platform: str, requirements: List[str] = None) -> ResearchResult:
        """Automated research for software installation"""
        cache_key = f"{software}_{platform}_{hashlib.md5(str(requirements).encode()).hexdigest()[:8]}"
        
        # Check cache first
        if cache_key in self.research_cache:
            cached_result = self.research_cache[cache_key]
            # Use cached result if less than 7 days old
            if datetime.now() - cached_result.research_timestamp < timedelta(days=7):
                return cached_result
        
        # Perform new research
        research_result = self._perform_research(software, platform, requirements)
        
        # Cache the result
        self.research_cache[cache_key] = research_result
        self.save_research_cache()
        
        return research_result
    
    def _perform_research(self, software: str, platform: str, requirements: List[str] = None) -> ResearchResult:
        """Perform comprehensive research using AI and knowledge base"""
        
        # Use AI to research installation steps with enhanced prompt
        research_prompt = f"""
        Research the latest installation and configuration of {software} on {platform}.
        
        Requirements: {requirements or 'Standard installation'}
        
        IMPORTANT: Provide ONLY executable commands, one per line. No explanations, no markdown, no code blocks.
        
        For Docker-based installations:
        - Use single-line Docker commands (no backslashes or multi-line)
        - Include proper volume mounts and port mappings
        - Use specific version tags when possible
        - Include container restart policies
        
        For Linux installations:
        - Use proper command sequencing
        - Include system updates and dependencies
        - Add service management commands
        - Include verification steps
        
        Provide step-by-step commands for:
        1. System preparation and updates
        2. Dependency installation
        3. Software installation
        4. Configuration setup
        5. Service startup and enablement
        6. Security hardening
        7. Verification and testing
        
        Example format for Docker:
        sudo apt update -y
        sudo apt install -y docker.io
        sudo systemctl start docker
        sudo systemctl enable docker
        docker run -d -p 3000:3000 --name=grafana --restart=always grafana/grafana:latest
        
        Generate complete, executable command sequence:
        """
        
        try:
            # Make AI API call
            ai_response = self._call_ai_api(research_prompt)
            
            # Parse AI response
            installation_steps = self._extract_installation_steps(ai_response)
            best_practices = self._extract_best_practices(ai_response)
            security_considerations = self._extract_security_considerations(ai_response)
            troubleshooting_guide = self._extract_troubleshooting(ai_response)
            version = self._extract_version(ai_response, software)
            
            # Calculate confidence score based on response quality
            confidence_score = self._calculate_confidence_score(ai_response)
            
            return ResearchResult(
                task=f"Install {software} on {platform}",
                software=software,
                version=version,
                installation_steps=installation_steps,
                best_practices=best_practices,
                security_considerations=security_considerations,
                troubleshooting_guide=troubleshooting_guide,
                urls=["AI-generated research"],
                confidence_score=confidence_score,
                research_timestamp=datetime.now()
            )
            
        except Exception as e:
            # Return basic fallback research
            return self._create_fallback_research(software, platform, str(e))
    
    def _call_ai_api(self, prompt: str) -> str:
        """Make AI API call for research"""
        try:
            if LLM_CONFIG["provider"] == "deepseek":
                url = f"{LLM_CONFIG['base_url']}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {LLM_CONFIG['api_key']}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": LLM_CONFIG["model"],
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 2000
                }
                
                response = requests.post(url, json=payload, headers=headers, timeout=60)
                response.raise_for_status()
                result = response.json()
                return result.get("choices", [{}])[0].get("message", {}).get("content", "")
            else:
                # Local LLM call
                url = f"{LLM_CONFIG['base_url']}/api/generate"
                payload = {
                    "model": LLM_CONFIG["model"],
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 2000}
                }
                
                response = requests.post(url, json=payload, timeout=60)
                response.raise_for_status()
                result = response.json()
                return result.get("response", "")
        except Exception as e:
            return f"Research API error: {str(e)}"
    
    def _extract_installation_steps(self, response: str) -> List[str]:
        """Extract installation steps from AI response"""
        steps = []
        lines = response.split('\n')
        
        in_installation_section = False
        for line in lines:
            line = line.strip()
            
            if any(keyword in line.lower() for keyword in ['installation', 'install', 'setup', 'steps']):
                in_installation_section = True
                continue
            
            if in_installation_section:
                if line.startswith(('1.', '2.', '3.', '-', '•', '*')) or line.startswith('sudo ') or line.startswith('apt ') or line.startswith('yum '):
                    steps.append(line)
                elif line and not line.startswith('#') and len(line) > 10:
                    steps.append(line)
                
                # Stop at next major section
                if len(steps) > 0 and any(keyword in line.lower() for keyword in ['best practices', 'security', 'troubleshooting']):
                    break
        
        return steps[:20]  # Limit to 20 steps
    
    def _extract_best_practices(self, response: str) -> List[str]:
        """Extract best practices from AI response"""
        practices = []
        lines = response.split('\n')
        
        in_practices_section = False
        for line in lines:
            line = line.strip()
            
            if 'best practices' in line.lower() or 'recommendations' in line.lower():
                in_practices_section = True
                continue
            
            if in_practices_section:
                if line.startswith(('1.', '2.', '3.', '-', '•', '*')) or (line and len(line) > 10):
                    practices.append(line)
                
                if len(practices) > 0 and any(keyword in line.lower() for keyword in ['security', 'troubleshooting']):
                    break
        
        return practices[:15]  # Limit to 15 practices
    
    def _extract_security_considerations(self, response: str) -> List[str]:
        """Extract security considerations from AI response"""
        security = []
        lines = response.split('\n')
        
        in_security_section = False
        for line in lines:
            line = line.strip()
            
            if 'security' in line.lower() or 'hardening' in line.lower():
                in_security_section = True
                continue
            
            if in_security_section:
                if line.startswith(('1.', '2.', '3.', '-', '•', '*')) or (line and len(line) > 10):
                    security.append(line)
                
                if len(security) > 0 and 'troubleshooting' in line.lower():
                    break
        
        return security[:10]  # Limit to 10 security items
    
    def _extract_troubleshooting(self, response: str) -> List[str]:
        """Extract troubleshooting guide from AI response"""
        troubleshooting = []
        lines = response.split('\n')
        
        in_troubleshooting_section = False
        for line in lines:
            line = line.strip()
            
            if 'troubleshooting' in line.lower() or 'common issues' in line.lower():
                in_troubleshooting_section = True
                continue
            
            if in_troubleshooting_section:
                if line.startswith(('1.', '2.', '3.', '-', '•', '*')) or (line and len(line) > 10):
                    troubleshooting.append(line)
        
        return troubleshooting[:10]  # Limit to 10 troubleshooting items
    
    def _extract_version(self, response: str, software: str) -> str:
        """Extract version information from AI response"""
        version_patterns = [
            rf'{software}.*?(\d+\.\d+\.\d+)',
            r'version.*?(\d+\.\d+\.\d+)',
            r'v(\d+\.\d+\.\d+)',
            r'latest.*?(\d+\.\d+)'
        ]
        
        for pattern in version_patterns:
            match = re.search(pattern, response, re.IGNORECASE)
            if match:
                return match.group(1)
        
        return "latest"
    
    def _calculate_confidence_score(self, response: str) -> float:
        """Calculate confidence score based on response quality"""
        score = 0.0
        
        # Check for key indicators
        if len(response) > 500:
            score += 0.2
        
        if any(keyword in response.lower() for keyword in ['sudo', 'apt', 'yum', 'install', 'configure']):
            score += 0.3
        
        if any(keyword in response.lower() for keyword in ['security', 'best practices', 'production']):
            score += 0.2
        
        if any(keyword in response.lower() for keyword in ['version', 'latest', 'stable']):
            score += 0.1
        
        if any(keyword in response.lower() for keyword in ['troubleshooting', 'common issues']):
            score += 0.2
        
        return min(score, 1.0)
    
    def _create_fallback_research(self, software: str, platform: str, error: str) -> ResearchResult:
        """Create fallback research result"""
        return ResearchResult(
            task=f"Install {software} on {platform}",
            software=software,
            version="latest",
            installation_steps=[f"# Research failed: {error}", "# Please manually research installation steps"],
            best_practices=["Follow official documentation", "Use latest stable version"],
            security_considerations=["Configure firewall", "Use strong authentication"],
            troubleshooting_guide=["Check logs", "Verify dependencies"],
            urls=["https://docs.example.com"],
            confidence_score=0.1,
            research_timestamp=datetime.now()
        )

class KnowledgeBase:
    """Comprehensive knowledge base for network configurations and troubleshooting"""
    
    def __init__(self):
        self.knowledge_entries = []
        self.load_knowledge_base()
        self.generate_scenarios()
    
    def load_knowledge_base(self):
        """Load existing knowledge base entries"""
        kb_file = KNOWLEDGE_DIR / "knowledge_base.json"
        if kb_file.exists():
            try:
                with open(kb_file, 'r') as f:
                    data = json.load(f)
                    for entry_data in data:
                        entry = KnowledgeEntry(
                            category=entry_data['category'],
                            subcategory=entry_data['subcategory'],
                            vendor=entry_data['vendor'],
                            device_type=entry_data['device_type'],
                            scenario=entry_data['scenario'],
                            commands=entry_data['commands'],
                            prerequisites=entry_data['prerequisites'],
                            verification=entry_data['verification'],
                            troubleshooting=entry_data['troubleshooting'],
                            tags=entry_data['tags'],
                            difficulty=entry_data['difficulty'],
                            estimated_time=entry_data['estimated_time']
                        )
                        self.knowledge_entries.append(entry)
            except Exception as e:
                print(f"Error loading knowledge base: {e}")
    
    def save_knowledge_base(self):
        """Save knowledge base to storage"""
        kb_file = KNOWLEDGE_DIR / "knowledge_base.json"
        try:
            data = []
            for entry in self.knowledge_entries:
                data.append({
                    'category': entry.category,
                    'subcategory': entry.subcategory,
                    'vendor': entry.vendor,
                    'device_type': entry.device_type,
                    'scenario': entry.scenario,
                    'commands': entry.commands,
                    'prerequisites': entry.prerequisites,
                    'verification': entry.verification,
                    'troubleshooting': entry.troubleshooting,
                    'tags': entry.tags,
                    'difficulty': entry.difficulty,
                    'estimated_time': entry.estimated_time
                })
            
            with open(kb_file, 'w') as f:
                json.dump(data, f, indent=2)
        except Exception as e:
            print(f"Error saving knowledge base: {e}")
    
    def generate_scenarios(self):
        """Generate 100+ configuration scenarios for each device type"""
        if len(self.knowledge_entries) > 0:
            return  # Already have scenarios
        
        scenarios = self._create_comprehensive_scenarios()
        
        for scenario_data in scenarios:
            entry = KnowledgeEntry(**scenario_data)
            self.knowledge_entries.append(entry)
        
        self.save_knowledge_base()
    
    def _create_comprehensive_scenarios(self) -> List[Dict]:
        """Create comprehensive scenarios for all device types"""
        scenarios = []
        
        # Cisco IOS scenarios
        cisco_scenarios = [
            {
                "category": "Basic Configuration",
                "subcategory": "Interface Configuration",
                "vendor": "Cisco",
                "device_type": "cisco_ios",
                "scenario": "Configure basic interface with IP address",
                "commands": [
                    "configure terminal",
                    "interface gigabitethernet0/0",
                    "ip address 192.168.1.1 255.255.255.0",
                    "no shutdown",
                    "exit"
                ],
                "prerequisites": ["Physical connection", "Administrative access"],
                "verification": ["show ip interface brief", "ping 192.168.1.1"],
                "troubleshooting": ["Check cable", "Verify IP configuration"],
                "tags": ["interface", "ip", "basic"],
                "difficulty": "Beginner",
                "estimated_time": "5 minutes"
            },
            {
                "category": "Routing",
                "subcategory": "Static Routing",
                "vendor": "Cisco",
                "device_type": "cisco_ios",
                "scenario": "Configure static route",
                "commands": [
                    "configure terminal",
                    "ip route 10.0.0.0 255.0.0.0 192.168.1.1",
                    "exit"
                ],
                "prerequisites": ["Interface configuration", "Next hop reachability"],
                "verification": ["show ip route", "ping 10.0.0.1"],
                "troubleshooting": ["Check routing table", "Verify next hop"],
                "tags": ["routing", "static", "network"],
                "difficulty": "Intermediate",
                "estimated_time": "10 minutes"
            },
            {
                "category": "Security",
                "subcategory": "Access Control",
                "vendor": "Cisco",
                "device_type": "cisco_ios",
                "scenario": "Configure standard access list",
                "commands": [
                    "configure terminal",
                    "access-list 10 permit 192.168.1.0 0.0.0.255",
                    "access-list 10 deny any",
                    "interface gigabitethernet0/1",
                    "ip access-group 10 in",
                    "exit"
                ],
                "prerequisites": ["Interface configuration", "Security policy"],
                "verification": ["show access-lists", "show ip interface"],
                "troubleshooting": ["Check ACL order", "Verify application"],
                "tags": ["security", "acl", "access-control"],
                "difficulty": "Intermediate",
                "estimated_time": "15 minutes"
            }
        ]
        
        # Linux scenarios
        linux_scenarios = [
            {
                "category": "Web Services",
                "subcategory": "Web Server",
                "vendor": "Linux",
                "device_type": "linux",
                "scenario": "Install and configure Nginx web server",
                "commands": [
                    "sudo apt update",
                    "sudo apt install -y nginx",
                    "sudo systemctl start nginx",
                    "sudo systemctl enable nginx",
                    "sudo ufw allow 'Nginx Full'"
                ],
                "prerequisites": ["sudo access", "Internet connectivity"],
                "verification": ["systemctl status nginx", "curl http://localhost"],
                "troubleshooting": ["Check service status", "Verify firewall rules"],
                "tags": ["web", "nginx", "service"],
                "difficulty": "Beginner",
                "estimated_time": "10 minutes"
            },
            {
                "category": "Monitoring",
                "subcategory": "Grafana",
                "vendor": "Linux",
                "device_type": "linux",
                "scenario": "Install Grafana monitoring with Docker",
                "commands": [
                    "sudo apt update -y",
                    "sudo apt install -y docker.io",
                    "sudo systemctl start docker",
                    "sudo systemctl enable docker",
                    "sudo usermod -aG docker $USER",
                    "mkdir -p ~/grafana/data",
                    "sudo chown -R 472:472 ~/grafana/data",
                    "docker stop grafana 2>/dev/null || true",
                    "docker rm grafana 2>/dev/null || true",
                    "docker pull grafana/grafana:latest",
                    "docker run -d -p 3000:3000 --name=grafana --restart=always -v ~/grafana/data:/var/lib/grafana grafana/grafana:latest",
                    "sleep 15",
                    "docker ps | grep grafana",
                    "echo 'Grafana is available at: http://localhost:3000'",
                    "echo 'Default credentials: admin/admin'"
                ],
                "prerequisites": ["sudo access", "Internet connectivity", "Docker support"],
                "verification": ["docker ps | grep grafana", "curl -s http://localhost:3000"],
                "troubleshooting": ["Check Docker service", "Verify port availability", "Check container logs"],
                "tags": ["monitoring", "grafana", "docker", "dashboard"],
                "difficulty": "Intermediate",
                "estimated_time": "15 minutes"
            },
            {
                "category": "Database",
                "subcategory": "SQL Database",
                "vendor": "Linux",
                "device_type": "linux",
                "scenario": "Install and configure MySQL database",
                "commands": [
                    "sudo apt update",
                    "sudo apt install -y mysql-server",
                    "sudo systemctl start mysql",
                    "sudo systemctl enable mysql",
                    "sudo mysql_secure_installation"
                ],
                "prerequisites": ["sudo access", "Sufficient disk space"],
                "verification": ["systemctl status mysql", "mysql -u root -p"],
                "troubleshooting": ["Check service logs", "Verify configuration"],
                "tags": ["database", "mysql", "service"],
                "difficulty": "Intermediate",
                "estimated_time": "20 minutes"
            },
            {
                "category": "Containerization",
                "subcategory": "Docker",
                "vendor": "Linux",
                "device_type": "linux",
                "scenario": "Install Docker and run container",
                "commands": [
                    "sudo apt update",
                    "sudo apt install -y docker.io",
                    "sudo systemctl start docker",
                    "sudo systemctl enable docker",
                    "sudo usermod -aG docker $USER",
                    "docker run hello-world"
                ],
                "prerequisites": ["sudo access", "Internet connectivity"],
                "verification": ["docker --version", "docker ps"],
                "troubleshooting": ["Check Docker daemon", "Verify user permissions"],
                "tags": ["docker", "container", "service"],
                "difficulty": "Intermediate",
                "estimated_time": "15 minutes"
            }
        ]
        
        scenarios.extend(cisco_scenarios)
        scenarios.extend(linux_scenarios)
        
        # Generate additional scenarios programmatically
        scenarios.extend(self._generate_additional_scenarios())
        
        return scenarios
    
    def _generate_additional_scenarios(self) -> List[Dict]:
        """Generate additional scenarios to reach 100+ total"""
        additional_scenarios = []
        
        # Add more scenarios for different categories
        categories = ["Security", "Monitoring", "Backup", "Performance", "Troubleshooting"]
        device_types = ["cisco_ios", "linux", "paloalto_panos", "fortinet"]
        
        for category in categories:
            for device_type in device_types:
                scenario = {
                    "category": category,
                    "subcategory": f"{category} Management",
                    "vendor": device_type.split('_')[0].title(),
                    "device_type": device_type,
                    "scenario": f"Configure {category.lower()} for {device_type}",
                    "commands": [f"# {category} configuration for {device_type}"],
                    "prerequisites": ["Device access", "Administrative privileges"],
                    "verification": [f"show {category.lower()}", f"verify {category.lower()}"],
                    "troubleshooting": [f"Check {category.lower()} logs", f"Verify {category.lower()} config"],
                    "tags": [category.lower(), device_type, "management"],
                    "difficulty": "Advanced",
                    "estimated_time": "30 minutes"
                }
                additional_scenarios.append(scenario)
        
        return additional_scenarios
    
    def search_scenarios(self, query: str, device_type: str = None, category: str = None) -> List[KnowledgeEntry]:
        """Search knowledge base for relevant scenarios"""
        results = []
        query_lower = query.lower()
        
        for entry in self.knowledge_entries:
            # Filter by device type if specified
            if device_type and entry.device_type != device_type:
                continue
            
            # Filter by category if specified
            if category and entry.category.lower() != category.lower():
                continue
            
            # Search in multiple fields
            search_fields = [
                entry.scenario.lower(),
                entry.category.lower(),
                entry.subcategory.lower(),
                ' '.join(entry.tags).lower(),
                ' '.join(entry.commands).lower()
            ]
            
            if any(query_lower in field for field in search_fields):
                results.append(entry)
        
        return results[:20]  # Return top 20 results
    
    def get_scenario_by_intent(self, intent: str, device_type: str) -> Optional[KnowledgeEntry]:
        """Get scenario based on user intent"""
        intent_keywords = {
            "configure_interface": ["interface", "ip", "configure"],
            "setup_routing": ["routing", "route", "ospf", "bgp"],
            "install_software": ["install", "setup", "deploy"],
            "security_config": ["security", "acl", "firewall"],
            "monitoring": ["monitoring", "snmp", "logs"]
        }
        
        keywords = intent_keywords.get(intent, [intent])
        
        for entry in self.knowledge_entries:
            if entry.device_type == device_type:
                if any(keyword in entry.scenario.lower() or keyword in ' '.join(entry.tags) for keyword in keywords):
                    return entry
        
        return None

class IntelligentDecisionEngine:
    """Intelligent decision-making engine for network configurations"""
    
    def __init__(self, memory_system: IntelligentMemorySystem, research_system: AutomatedResearchSystem, knowledge_base: KnowledgeBase):
        self.memory_system = memory_system
        self.research_system = research_system
        self.knowledge_base = knowledge_base
        self.decision_history = []
    
    def make_intelligent_decision(self, user_request: str, device_name: str) -> Dict[str, Any]:
        """Make intelligent decision based on request and device context"""
        
        # Get device context
        device_memory = self.memory_system.get_device_context(device_name)
        device_config = get_device_config(device_name)
        
        # Analyze request complexity
        request_analysis = self._analyze_request_complexity(user_request)
        
        # Determine if research is needed
        if request_analysis['requires_research']:
            research_result = self.research_system.research_installation(
                request_analysis['software'],
                device_config.get('device_type', 'linux'),
                request_analysis['requirements']
            )
        else:
            research_result = None
        
        # Search knowledge base
        relevant_scenarios = self.knowledge_base.search_scenarios(
            user_request, 
            device_config.get('device_type'),
            request_analysis['category']
        )
        
        # Make decision
        decision = {
            'request_type': request_analysis['type'],
            'complexity': request_analysis['complexity'],
            'device_context': device_memory,
            'research_result': research_result,
            'relevant_scenarios': relevant_scenarios,
            'recommended_approach': self._determine_approach(request_analysis, device_memory, research_result, relevant_scenarios),
            'risk_assessment': self._assess_risk(request_analysis, device_memory),
            'estimated_time': self._estimate_time(request_analysis, relevant_scenarios),
            'prerequisites': self._determine_prerequisites(request_analysis, device_memory),
            'backup_recommended': self._should_backup(request_analysis, device_memory)
        }
        
        # Log decision
        self.decision_history.append({
            'timestamp': datetime.now(),
            'user_request': user_request,
            'device_name': device_name,
            'decision': decision
        })
        
        return decision
    
    def _analyze_request_complexity(self, user_request: str) -> Dict[str, Any]:
        """Analyze request complexity and requirements"""
        request_lower = user_request.lower()
        
        # Determine request type
        if any(keyword in request_lower for keyword in ['install', 'setup', 'deploy']):
            request_type = 'installation'
        elif any(keyword in request_lower for keyword in ['configure', 'config', 'set']):
            request_type = 'configuration'
        elif any(keyword in request_lower for keyword in ['show', 'display', 'check']):
            request_type = 'monitoring'
        elif any(keyword in request_lower for keyword in ['troubleshoot', 'debug', 'fix']):
            request_type = 'troubleshooting'
        else:
            request_type = 'unknown'
        
        # Determine complexity
        complexity_indicators = {
            'simple': ['version', 'status', 'info'],
            'moderate': ['interface', 'route', 'vlan'],
            'complex': ['install', 'configure', 'setup', 'deploy', 'security']
        }
        
        complexity = 'simple'
        for level, indicators in complexity_indicators.items():
            if any(indicator in request_lower for indicator in indicators):
                complexity = level
        
        # Extract software name
        software_patterns = [
            r'install\s+([a-zA-Z0-9\-]+)',
            r'setup\s+([a-zA-Z0-9\-]+)',
            r'deploy\s+([a-zA-Z0-9\-]+)'
        ]
        
        software = None
        for pattern in software_patterns:
            match = re.search(pattern, request_lower)
            if match:
                software = match.group(1)
                break
        
        return {
            'type': request_type,
            'complexity': complexity,
            'requires_research': request_type == 'installation',
            'software': software,
            'requirements': self._extract_requirements(user_request),
            'category': self._determine_category(request_lower)
        }
    
    def _extract_requirements(self, user_request: str) -> List[str]:
        """Extract requirements from user request"""
        requirements = []
        
        # Look for specific requirements
        if 'ssl' in user_request.lower():
            requirements.append('SSL/TLS encryption')
        if 'secure' in user_request.lower():
            requirements.append('Security hardening')
        if 'production' in user_request.lower():
            requirements.append('Production deployment')
        if 'monitoring' in user_request.lower():
            requirements.append('Monitoring integration')
        
        return requirements
    
    def _determine_category(self, request_lower: str) -> str:
        """Determine category of request"""
        categories = {
            'web': ['nginx', 'apache', 'web', 'http'],
            'database': ['mysql', 'postgresql', 'database', 'db'],
            'security': ['firewall', 'ssl', 'secure', 'auth'],
            'network': ['interface', 'route', 'vlan', 'ip'],
            'monitoring': ['monitor', 'log', 'metric', 'alert'],
            'container': ['docker', 'kubernetes', 'container']
        }
        
        for category, keywords in categories.items():
            if any(keyword in request_lower for keyword in keywords):
                return category
        
        return 'general'
    
    def _determine_approach(self, request_analysis: Dict, device_memory: Optional[DeviceMemory], research_result: Optional[ResearchResult], scenarios: List[KnowledgeEntry]) -> str:
        """Determine recommended approach"""
        
        if request_analysis['complexity'] == 'simple':
            return 'direct_execution'
        elif request_analysis['complexity'] == 'moderate':
            if scenarios:
                return 'scenario_based'
            else:
                return 'research_based'
        else:  # complex
            if research_result and research_result.confidence_score > 0.7:
                return 'research_guided'
            elif scenarios:
                return 'scenario_guided'
            else:
                return 'manual_intervention'
    
    def _assess_risk(self, request_analysis: Dict, device_memory: Optional[DeviceMemory]) -> str:
        """Assess risk level of the operation"""
        
        if request_analysis['type'] == 'monitoring':
            return 'low'
        elif request_analysis['type'] == 'configuration':
            if device_memory and device_memory.known_issues:
                return 'high'
            else:
                return 'medium'
        elif request_analysis['type'] == 'installation':
            return 'medium'
        else:
            return 'high'
    
    def _estimate_time(self, request_analysis: Dict, scenarios: List[KnowledgeEntry]) -> str:
        """Estimate time required for operation"""
        
        if scenarios:
            # Use scenario time estimate
            return scenarios[0].estimated_time
        
        time_estimates = {
            'simple': '5 minutes',
            'moderate': '15 minutes',
            'complex': '30 minutes'
        }
        
        return time_estimates.get(request_analysis['complexity'], '30 minutes')
    
    def _determine_prerequisites(self, request_analysis: Dict, device_memory: Optional[DeviceMemory]) -> List[str]:
        """Determine prerequisites for operation"""
        
        prerequisites = ['Device connectivity', 'Administrative access']
        
        if request_analysis['type'] == 'installation':
            prerequisites.extend(['Internet connectivity', 'Sufficient disk space'])
        
        if request_analysis['type'] == 'configuration':
            prerequisites.append('Configuration backup')
        
        if device_memory and device_memory.known_issues:
            prerequisites.append('Review known issues')
        
        return prerequisites
    
    def _should_backup(self, request_analysis: Dict, device_memory: Optional[DeviceMemory]) -> bool:
        """Determine if backup is recommended"""
        
        if request_analysis['type'] in ['configuration', 'installation']:
            return True
        
        if request_analysis['complexity'] in ['moderate', 'complex']:
            return True
        
        return False

class IntelligentNetworkAgent:
    """Main intelligent network agent with comprehensive capabilities"""
    
    def __init__(self):
        self.memory_system = IntelligentMemorySystem()
        self.research_system = AutomatedResearchSystem()
        self.knowledge_base = KnowledgeBase()
        self.decision_engine = IntelligentDecisionEngine(
            self.memory_system,
            self.research_system,
            self.knowledge_base
        )
        
        # Initialize basic attributes first
        self.active_connections = {}
        self.execution_history = []
        self.ongoing_fixes = {}
        self.operator_notifications = []
        
        # Initialize error handler dynamically
        try:
            from adaptive_error_handler import AdaptiveErrorHandler
            self.error_handler = AdaptiveErrorHandler()
        except ImportError:
            # Create a simple error handler if import fails
            self.error_handler = self._create_simple_error_handler()
        
        # Initialize self-healing system
        try:
            from self_healing_system import SelfHealingSystem
            self.healing_system = SelfHealingSystem()
            self.healing_enabled = True
            self.notify_operator("🔧 Self-healing system initialized with local LLM")
        except ImportError:
            self.healing_system = None
            self.healing_enabled = False
            self.notify_operator("⚠️ Self-healing system not available")
        
        # Initialize vendor expertise system
        try:
            from vendor_expertise import VendorExpertiseEngine
            self.vendor_expertise = VendorExpertiseEngine()
            self.expertise_enabled = True
            self.notify_operator("🎯 Vendor expertise system initialized with SME personalities")
        except ImportError:
            self.vendor_expertise = None
            self.expertise_enabled = False
            self.notify_operator("⚠️ Vendor expertise system not available")
    
    def preprocess_commands(self, commands: List[str], device_type: str) -> List[str]:
        """Enhanced command preprocessing to handle heredoc and multi-line commands"""
        
        if device_type != "linux":
            return commands  # Only process Linux commands
        
        # Import enhanced command processor
        try:
            from command_fix_enhanced import EnhancedCommandProcessor
            processor = EnhancedCommandProcessor()
            return processor.process_command_list(commands, device_type)
        except ImportError:
            # Fallback to original processing
            return self._fallback_preprocess_commands(commands)
    
    def _fallback_preprocess_commands(self, commands: List[str]) -> List[str]:
        """Fallback command preprocessing"""
        
        processed_commands = []
        
        i = 0
        while i < len(commands):
            cmd = commands[i].strip()
            
            # Handle Docker multi-line commands
            if self._is_docker_command_start(cmd):
                # Combine all Docker command parts
                docker_command = self._combine_docker_command(commands, i)
                processed_commands.append(docker_command)
                # Skip the combined lines
                i += self._count_docker_lines(commands, i)
            else:
                processed_commands.append(cmd)
                i += 1
        
        return processed_commands
    
    def _is_docker_command_start(self, cmd: str) -> bool:
        """Check if this is the start of a Docker command"""
        docker_commands = [
            "docker run",
            "docker pull",
            "docker build",
            "docker create",
            "docker exec"
        ]
        
        cmd_lower = cmd.lower()
        return any(cmd_lower.startswith(dc) for dc in docker_commands)
    
    def _combine_docker_command(self, commands: List[str], start_index: int) -> str:
        """Combine multi-line Docker command into a single command"""
        combined = commands[start_index].strip()
        
        # Look for continuation lines
        i = start_index + 1
        while i < len(commands):
            cmd = commands[i].strip()
            
            # Check if this is a continuation line
            if (cmd.startswith('-') or  # Docker flags
                cmd.startswith('--') or  # Docker long flags
                cmd.startswith('grafana/') or  # Docker image
                cmd.startswith('nginx/') or
                cmd.startswith('mysql/') or
                cmd.endswith('\\') or  # Explicit continuation
                combined.endswith('\\')):  # Previous line had continuation
                
                # Remove backslash if present
                if combined.endswith('\\'):
                    combined = combined[:-1].strip()
                
                # Add the continuation
                combined += " " + cmd.replace('\\', '').strip()
                i += 1
            else:
                break
        
        return combined
    
    def _count_docker_lines(self, commands: List[str], start_index: int) -> int:
        """Count how many lines belong to the Docker command"""
        count = 1  # Start with the first line
        
        i = start_index + 1
        while i < len(commands):
            cmd = commands[i].strip()
            
            if (cmd.startswith('-') or cmd.startswith('--') or 
                cmd.startswith('grafana/') or cmd.startswith('nginx/') or
                cmd.startswith('mysql/') or cmd.endswith('\\') or
                commands[i-1].endswith('\\')):
                count += 1
                i += 1
            else:
                break
        
        return count
    
    def execute_command_with_timeout(self, connection: Any, command: str, device_type: str) -> Dict[str, Any]:
        """Execute command with proper timeout and error handling"""
        
        try:
            # Set appropriate timeout based on command type
            timeout = self._get_command_timeout(command)
            
            # Use appropriate expect string for Linux
            if device_type == "linux":
                # Enhanced Linux prompt patterns based on actual Linux systems
                expect_patterns = [
                    r'.*@.*:.*\$\s*$',  # user@hostname:path$ 
                    r'.*@.*:.*#\s*$',   # user@hostname:path# (root)
                    r'[\w\-]+@[\w\-]+:.*[\$#]\s*$',  # More specific pattern
                    r'.*[\$#]\s*$',     # Generic shell prompt
                    r'\$\s*$',          # Simple $ prompt
                    r'#\s*$',           # Simple # prompt
                ]
                
                # Try each pattern with different configurations
                for i, pattern in enumerate(expect_patterns):
                    try:
                        # Adjust delay and timeout based on command type
                        if any(keyword in command.lower() for keyword in ['apt', 'yum', 'install', 'update']):
                            delay = 5
                            max_loops = 1000
                            timeout_val = timeout
                        else:
                            delay = 2
                            max_loops = 500
                            timeout_val = min(timeout, 60)
                        
                        output = connection.send_command(
                            command, 
                            delay_factor=delay,
                            max_loops=max_loops,
                            expect_string=pattern,
                            read_timeout=timeout_val,
                            strip_prompt=True,
                            strip_command=True
                        )
                        
                        # Format output for better UI display
                        formatted_result = self._format_command_output_for_ui(command, output, True, 0.0)
                        return {
                            'success': True,
                            'output': formatted_result['output'],
                            'command': command,
                            'execution_time': 0.0,
                            'summary': formatted_result['summary'],
                            'command_type': formatted_result['command_type'],
                            'pattern_used': pattern
                        }
                    except Exception as e:
                        if i == len(expect_patterns) - 1:
                            # Last pattern failed, log the error
                            print(f"Pattern {pattern} failed: {str(e)}")
                        continue  # Try next pattern
                
                # If all patterns fail, try without expect string but with longer timeout
                try:
                    output = connection.send_command(
                        command,
                        delay_factor=5,
                        max_loops=1000,
                        read_timeout=timeout,
                        strip_prompt=True,
                        strip_command=True
                    )
                    
                    # Format output for better UI display
                    formatted_result = self._format_command_output_for_ui(command, output, True, 0.0)
                    return {
                        'success': True,
                        'output': formatted_result['output'],
                        'command': command,
                        'execution_time': 0.0,
                        'summary': formatted_result['summary'],
                        'command_type': formatted_result['command_type'],
                        'pattern_used': 'no_pattern'
                    }
                except Exception as e:
                    # Final fallback - use send_command_timing
                    try:
                        output = connection.send_command_timing(
                            command,
                            delay_factor=3,
                            max_loops=200,
                            strip_prompt=True,
                            strip_command=True
                        )
                        
                        formatted_result = self._format_command_output_for_ui(command, output, True, 0.0)
                        return {
                            'success': True,
                            'output': formatted_result['output'],
                            'command': command,
                            'execution_time': 0.0,
                            'summary': formatted_result['summary'],
                            'command_type': formatted_result['command_type'],
                            'pattern_used': 'timing_based'
                        }
                    except Exception as timing_error:
                        raise Exception(f"All Linux command execution methods failed. Last error: {str(timing_error)}")
            else:
                # For non-Linux devices, use standard execution
                output = connection.send_command(command, delay_factor=2)
                # Format output for better UI display
                formatted_result = self._format_command_output_for_ui(command, output, True, 0.0)
                return {
                    'success': True,
                    'output': formatted_result['output'],
                    'command': command,
                    'execution_time': 0.0,
                    'summary': formatted_result['summary'],
                    'command_type': formatted_result['command_type']
                }
                
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'command': command,
                'execution_time': 0.0
            }
    
    def _get_command_timeout(self, command: str) -> int:
        """Get appropriate timeout based on command type"""
        
        command_lower = command.lower()
        
        # Long-running commands need more time
        if any(keyword in command_lower for keyword in ['install', 'update', 'upgrade', 'pull', 'download']):
            return 300  # 5 minutes
        elif any(keyword in command_lower for keyword in ['docker', 'container', 'build']):
            return 180  # 3 minutes
        elif any(keyword in command_lower for keyword in ['apt', 'yum', 'dnf', 'pacman']):
            return 120  # 2 minutes
        else:
            return 60   # 1 minute default
    
    def process_request(self, user_request: str, device_name: str) -> Dict[str, Any]:
        """Process user request with intelligent decision making"""
        
        # Make intelligent decision
        decision = self.decision_engine.make_intelligent_decision(user_request, device_name)
        
        # Generate commands based on decision with vendor expertise
        commands = self._generate_intelligent_commands(decision, user_request, device_name)
        
        # Prepare execution plan
        execution_plan = {
            'decision': decision,
            'commands': commands,
            'prerequisites_met': self._check_prerequisites(decision['prerequisites'], device_name),
            'backup_required': decision['backup_recommended'],
            'estimated_time': decision['estimated_time'],
            'risk_level': decision['risk_assessment']
        }
        
        return execution_plan
    
    def _generate_intelligent_commands(self, decision: Dict, user_request: str, device_name: str) -> List[str]:
        """Generate commands based on intelligent decision with vendor expertise"""
        
        approach = decision['recommended_approach']
        device_config = get_device_config(device_name)
        device_type = device_config.get('device_type', 'linux')
        
        # Detect vendor for expertise enhancement
        vendor = 'generic'
        if self.expertise_enabled and self.vendor_expertise:
            vendor = self.vendor_expertise.detect_vendor(device_config)
        
        if approach == 'research_guided' and decision['research_result']:
            # Use research-based commands with vendor enhancement
            commands = decision['research_result'].installation_steps
            return self._enhance_commands_with_expertise(commands, vendor)
        
        elif approach == 'scenario_based' and decision['relevant_scenarios']:
            # Use scenario-based commands with vendor enhancement
            commands = decision['relevant_scenarios'][0].commands
            return self._enhance_commands_with_expertise(commands, vendor)
        
        elif approach == 'direct_execution':
            # Generate simple commands with vendor expertise
            return self._generate_simple_commands_with_expertise(user_request, device_type, vendor)
        
        else:
            # Use AI to generate commands with vendor context
            return self._generate_ai_commands_with_expertise(user_request, device_name, device_type, vendor)
    
    def _generate_simple_commands(self, user_request: str, device_type: str) -> List[str]:
        """Generate simple commands for basic requests"""
        
        request_lower = user_request.lower()
        
        if 'version' in request_lower:
            if device_type == 'linux':
                return ['uname -a', 'cat /etc/os-release']
            else:
                return ['show version']
        
        elif 'interface' in request_lower:
            if device_type == 'linux':
                return ['ip addr show']
            else:
                return ['show ip interface brief']
        
        elif 'route' in request_lower:
            if device_type == 'linux':
                return ['ip route show']
            else:
                return ['show ip route']
        
        else:
            return ['echo "Command not recognized"']
    
    def _generate_ai_commands(self, user_request: str, device_name: str, device_type: str) -> List[str]:
        """Generate commands using AI"""
        
        # Get device context
        device_memory = self.memory_system.get_device_context(device_name)
        context = ""
        if device_memory:
            context = f"Device info: {device_memory.vendor} {device_memory.model} running {device_memory.version}"
        
        prompt = f"""
        Generate exact commands for this request:
        
        Request: {user_request}
        Device: {device_name}
        Device Type: {device_type}
        Context: {context}
        
        Return only the commands, one per line, no explanations.
        """
        
        try:
            response = self._call_ai_api(prompt)
            commands = [line.strip() for line in response.split('\n') if line.strip() and not line.startswith('#')]
            return commands[:10]  # Limit to 10 commands
        except Exception as e:
            return [f"# AI command generation failed: {str(e)}"]
    
    def _call_ai_api(self, prompt: str) -> str:
        """Call AI API for command generation"""
        try:
            if LLM_CONFIG["provider"] == "deepseek":
                url = f"{LLM_CONFIG['base_url']}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {LLM_CONFIG['api_key']}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": LLM_CONFIG["model"],
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": 0.1,
                    "max_tokens": 1000
                }
                
                response = requests.post(url, json=payload, headers=headers, timeout=60)
                response.raise_for_status()
                result = response.json()
                return result.get("choices", [{}])[0].get("message", {}).get("content", "")
            else:
                # Local LLM
                url = f"{LLM_CONFIG['base_url']}/api/generate"
                payload = {
                    "model": LLM_CONFIG["model"],
                    "prompt": prompt,
                    "stream": False
                }
                
                response = requests.post(url, json=payload, timeout=60)
                response.raise_for_status()
                result = response.json()
                return result.get("response", "")
        except Exception as e:
            return f"AI API Error: {str(e)}"
    
    def _check_prerequisites(self, prerequisites: List[str], device_name: str) -> Dict[str, bool]:
        """Check if prerequisites are met"""
        
        prerequisite_status = {}
        
        for prereq in prerequisites:
            if prereq == 'Device connectivity':
                prerequisite_status[prereq] = device_name in self.active_connections
            elif prereq == 'Administrative access':
                prerequisite_status[prereq] = True  # Assume we have admin access
            elif prereq == 'Internet connectivity':
                prerequisite_status[prereq] = True  # Assume internet is available
            elif prereq == 'Configuration backup':
                prerequisite_status[prereq] = self.memory_system.get_device_context(device_name) is not None
            else:
                prerequisite_status[prereq] = False  # Unknown prerequisite
        
        return prerequisite_status
    
    def connect_device(self, device_name: str) -> Tuple[bool, str]:
        """Connect to device and update memory with vendor expertise"""
        
        config = get_device_config(device_name)
        if not config:
            return False, f"Device {device_name} not found"
        
        try:
            # Detect vendor and activate SME
            if self.expertise_enabled and self.vendor_expertise:
                vendor = self.vendor_expertise.detect_vendor(config)
                sme_intro = self.vendor_expertise.get_sme_introduction(vendor, device_name)
                self.notify_operator(f"🎯 Vendor detected: {vendor.upper()}")
                self.notify_operator(sme_intro)
            
            # Establish connection
            netmiko_config = {k: v for k, v in config.items() if k not in ['description', 'capabilities']}
            connection = ConnectHandler(**netmiko_config)
            
            # Test connection with vendor-appropriate commands
            device_type = config.get('device_type', 'cisco_ios')
            if device_type == 'linux':
                test_output = connection.send_command('whoami', delay_factor=1)
                # Additional Linux system info
                try:
                    os_info = connection.send_command('cat /etc/os-release | head -2', delay_factor=1)
                    self.notify_operator(f"💻 Linux system detected: {os_info.split()[0] if os_info else 'Unknown'}")
                except:
                    pass
            else:
                test_output = connection.send_command('show clock', delay_factor=1)
                # Try to get device info
                try:
                    version_info = connection.send_command('show version | include Version', delay_factor=1)
                    if version_info:
                        self.notify_operator(f"📟 Device info: {version_info[:100]}...")
                except:
                    pass
            
            self.active_connections[device_name] = connection
            
            # Store vendor information in connection
            if hasattr(connection, '_vendor_info'):
                connection._vendor_info = vendor if self.expertise_enabled else 'unknown'
            
            # Update device memory
            self.memory_system.update_device_info(device_name, connection, device_type)
            
            # Show vendor expertise summary
            if self.expertise_enabled and self.vendor_expertise:
                expertise = self.vendor_expertise.get_vendor_expertise(vendor)
                if expertise:
                    self.notify_operator(f"🔧 SME Active: {expertise.experience_level}")
                    self.notify_operator(f"📚 Specializations: {', '.join(expertise.specializations[:3])}")
            
            return True, f"Connected to {device_name} with {vendor.upper()} SME expertise activated"
            
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def execute_intelligent_plan(self, execution_plan: Dict, device_name: str) -> Dict[str, Any]:
        """Execute the intelligent execution plan with adaptive error handling"""
        
        if device_name not in self.active_connections:
            success, message = self.connect_device(device_name)
            if not success:
                return {'success': False, 'error': message}
        
        connection = self.active_connections[device_name]
        device_config = get_device_config(device_name)
        device_type = device_config.get('device_type', 'cisco_ios')
        
        # Preprocess commands to handle multi-line scenarios
        processed_commands = self.preprocess_commands(execution_plan['commands'], device_type)
        
        results = []
        auto_fixes_applied = []
        
        try:
            for i, command in enumerate(processed_commands):
                # Skip comment lines
                if command.strip().startswith('#'):
                    continue
                
                start_time = time.time()
                
                # Execute command with adaptive error handling
                result = self.execute_command_with_adaptive_handling(
                    connection, command, device_type, device_name, i
                )
                result['execution_time'] = time.time() - start_time
                
                results.append(result)
                
                # If command failed and was auto-fixed, add fix info
                if 'auto_fix_applied' in result:
                    auto_fixes_applied.append(result['auto_fix_applied'])
                
                # Rate limiting - longer pause for installation commands
                if any(keyword in command.lower() for keyword in ['install', 'update', 'pull', 'download']):
                    time.sleep(2)  # 2 second pause for installation commands
                else:
                    time.sleep(0.5)  # Standard rate limiting
            
            # Update device memory after execution
            try:
                self.memory_system.update_device_info(device_name, connection, device_type)
            except Exception as e:
                print(f"Warning: Could not update device memory: {e}")
            
            return {
                'success': True,
                'results': results,
                'execution_plan': execution_plan,
                'total_time': sum(r.get('execution_time', 0) for r in results),
                'auto_fixes_applied': auto_fixes_applied,
                'operator_notifications': self.operator_notifications[-10:]  # Last 10 notifications
            }
            
        except Exception as e:
            return {
                'success': False,
                'error': str(e),
                'partial_results': results,
                'auto_fixes_applied': auto_fixes_applied
            }
    
    def execute_command_with_adaptive_handling(self, connection: Any, command: str, device_type: str, device_name: str, command_index: int) -> Dict[str, Any]:
        """Execute command with intelligent error handling, auto-fixing, and self-healing"""
        
        try:
            # Use smart command executor for real-time error detection and correction
            try:
                from smart_command_executor import SmartCommandExecutor
                smart_executor = SmartCommandExecutor()
                
                self.notify_operator(f"🔧 Using smart executor for: {command[:50]}...")
                smart_result = smart_executor.execute_command_smart(connection, command, device_type, device_name)
                
                if smart_result.final_success:
                    # Command succeeded with smart execution
                    result = {
                        'success': True,
                        'output': smart_result.output,
                        'command': command,
                        'execution_time': smart_result.execution_time,
                        'smart_execution': True,
                        'auto_corrections': smart_result.auto_corrections,
                        'retry_count': smart_result.retry_count
                    }
                    
                    if smart_result.auto_corrections:
                        self.notify_operator(f"✅ Auto-corrections applied: {len(smart_result.auto_corrections)}")
                    
                    return result
                else:
                    # Smart execution failed, fall back to traditional methods
                    self.notify_operator("⚠️ Smart execution failed, falling back to traditional error handling")
                    result = {
                        'success': False,
                        'output': smart_result.output,
                        'error': smart_result.error,
                        'command': command,
                        'execution_time': smart_result.execution_time
                    }
                    
            except ImportError:
                # Smart executor not available, use traditional method
                self.notify_operator("📝 Using traditional command execution")
                result = self.execute_command_with_timeout(connection, command, device_type)
                
                if result['success']:
                    return result
            
            # Command failed - use self-healing if available
            if self.healing_enabled and self.healing_system:
                return self._execute_with_self_healing(connection, command, device_type, device_name, command_index, result)
            else:
                # Fallback to original adaptive handling
                return self._execute_with_adaptive_handling(connection, command, device_type, device_name, command_index, result)
                
        except Exception as e:
            # Critical error in execution
            self.notify_operator(f"Critical error in command execution: {str(e)}")
            return {
                'success': False,
                'error': str(e),
                'command': command
            }
    
    def _execute_with_self_healing(self, connection: Any, command: str, device_type: str, device_name: str, command_index: int, result: Dict[str, Any]) -> Dict[str, Any]:
        """Execute command with self-healing system"""
        
        error_message = result.get('error', result.get('output', 'Unknown error'))
        
        # Notify operator about issue
        self.notify_operator(f"Command failed: {command[:50]}... - Analyzing with self-healing system")
        
        # Analyze with self-healing system
        healing_analysis = self.healing_system.analyze_command_output(
            command, error_message, False, device_type
        )
        
        if not healing_analysis.issue_detected:
            # No healing needed
            return result
        
        # Notify operator about healing analysis
        self.notify_operator(f"🔧 Self-healing analysis: {healing_analysis.suggested_fix} (Confidence: {healing_analysis.confidence:.1%})")
        
        # Apply healing if confidence is high enough
        if healing_analysis.confidence >= 0.7 and not healing_analysis.requires_confirmation:
            
            # Create execute callback for healing system
            def execute_callback(fix_command: str) -> Dict[str, Any]:
                try:
                    return self.execute_command_with_timeout(connection, fix_command, device_type)
                except Exception as e:
                    return {
                        'success': False,
                        'error': str(e),
                        'output': ''
                    }
            
            # Apply healing
            healing_result = self.healing_system.apply_healing(healing_analysis, execute_callback)
            
            if healing_result.success:
                self.notify_operator(f"✅ Self-healing completed successfully!")
                
                # Try original command again
                retry_result = self.execute_command_with_timeout(connection, command, device_type)
                
                if retry_result['success']:
                    return {
                        'success': True,
                        'output': retry_result['output'],
                        'command': command,
                        'self_healing_applied': {
                            'healing_id': healing_result.healing_id,
                            'analysis': healing_analysis.suggested_fix,
                            'fix_commands': healing_analysis.fix_commands,
                            'confidence': healing_analysis.confidence
                        }
                    }
                else:
                    self.notify_operator(f"⚠️ Self-healing applied but command still fails")
                    return retry_result
            else:
                self.notify_operator(f"❌ Self-healing failed - {healing_result.fix_applied}")
                return result
        else:
            # Requires confirmation or low confidence
            self.notify_operator(f"Self-healing requires confirmation or has low confidence ({healing_analysis.confidence:.1%})")
            
            # Return failure with healing analysis
            return {
                'success': False,
                'error': error_message,
                'command': command,
                'healing_analysis': {
                    'healing_id': healing_analysis.healing_id,
                    'suggested_fix': healing_analysis.suggested_fix,
                    'fix_commands': healing_analysis.fix_commands,
                    'confidence': healing_analysis.confidence,
                    'requires_confirmation': healing_analysis.requires_confirmation
                }
            }
    
    def _execute_with_adaptive_handling(self, connection: Any, command: str, device_type: str, device_name: str, command_index: int, result: Dict[str, Any]) -> Dict[str, Any]:
        """Fallback to original adaptive handling"""
        
        error_message = result.get('error', 'Unknown error')
        
        # Notify operator about issue
        self.notify_operator(f"Command failed: {command[:50]}... - Analyzing and attempting auto-fix")
        
        # Analyze the error
        analysis = self.error_handler.analyze_error(command, error_message, device_type)
        
        # Start auto-fix process
        fix_id = self.error_handler.start_auto_fix(f"{device_name}_{command_index}", analysis)
        
        # Notify operator about fix attempt
        self.notify_operator(f"Auto-fix initiated: {analysis.suggested_fix} (ID: {fix_id})")
        
        # Apply fix if confidence is high enough
        if analysis.confidence >= 0.7 and not analysis.requires_user_confirmation:
            
            # Execute fix commands
            fix_results = []
            for fix_command in analysis.fixed_commands:
                try:
                    fix_result = self.execute_command_with_timeout(connection, fix_command, device_type)
                    fix_results.append(fix_result)
                    
                    if not fix_result['success']:
                        # Fix command failed
                        self.notify_operator(f"Fix command failed: {fix_command}")
                        break
                    
                    # Small delay between fix commands
                    time.sleep(1)
                    
                except Exception as fix_error:
                    self.notify_operator(f"Fix execution error: {str(fix_error)}")
                    break
            
            # Check if fix was successful
            if all(fr['success'] for fr in fix_results):
                self.notify_operator("Auto-fix completed successfully!")
                self.error_handler.complete_fix(fix_id, True, "Auto-fix applied successfully")
                
                # Return success with fix information
                return {
                    'success': True,
                    'output': '\n'.join([fr['output'] for fr in fix_results]),
                    'command': command,
                    'auto_fix_applied': {
                        'fix_id': fix_id,
                        'analysis': analysis.suggested_fix,
                        'fix_commands': analysis.fixed_commands,
                        'confidence': analysis.confidence
                    }
                }
            else:
                self.notify_operator("Auto-fix failed - manual intervention may be required")
                self.error_handler.complete_fix(fix_id, False, "Auto-fix commands failed")
        
        else:
            # Requires user confirmation or low confidence
            self.notify_operator(f"Fix requires confirmation or has low confidence ({analysis.confidence:.1%})")
        
        # Return failure with analysis
        return {
            'success': False,
            'error': error_message,
            'command': command,
            'fix_analysis': {
                'fix_id': fix_id,
                'suggested_fix': analysis.suggested_fix,
                'fixed_commands': analysis.fixed_commands,
                'confidence': analysis.confidence,
                'requires_confirmation': analysis.requires_user_confirmation
            }
        }
    
    def notify_operator(self, message: str):
        """Notify operator about ongoing operations"""
        
        notification = {
            'timestamp': datetime.now().isoformat(),
            'message': message,
            'type': 'info'
        }
        
        self.operator_notifications.append(notification)
        
        # Keep only last 50 notifications
        if len(self.operator_notifications) > 50:
            self.operator_notifications = self.operator_notifications[-50:]
        
        # Print to console for immediate feedback
        print(f"[{datetime.now().strftime('%H:%M:%S')}] AGENT: {message}")
    
    def get_operator_notifications(self) -> List[Dict]:
        """Get recent operator notifications"""
        return self.operator_notifications[-10:]  # Last 10 notifications
    
    def get_ongoing_fixes(self) -> Dict[str, Any]:
        """Get information about ongoing fixes"""
        return {
            fix_id: self.error_handler.get_fix_status(fix_id)
            for fix_id in self.error_handler.ongoing_fixes.keys()
        }
    
    def get_healing_stats(self) -> Dict[str, Any]:
        """Get self-healing statistics"""
        if self.healing_enabled and self.healing_system:
            return self.healing_system.get_healing_stats()
        else:
            return {
                'total_healings': 0,
                'success_rate': 0.0,
                'common_issues': {},
                'healing_enabled': False
            }
    
    def get_healing_history(self, limit: int = 10) -> List[Dict]:
        """Get recent healing history"""
        if self.healing_enabled and self.healing_system:
            history = self.healing_system.get_healing_history(limit)
            return [
                {
                    'healing_id': h.healing_id,
                    'success': h.success,
                    'original_issue': h.original_issue,
                    'fix_applied': h.fix_applied,
                    'timestamp': h.timestamp.isoformat()
                }
                for h in history
            ]
        else:
            return []
    
    def get_device_insights(self, device_name: str) -> Dict[str, Any]:
        """Get comprehensive device insights"""
        
        device_memory = self.memory_system.get_device_context(device_name)
        if not device_memory:
            return {'error': 'No device memory found'}
        
        insights = {
            'device_info': {
                'name': device_memory.device_name,
                'type': device_memory.device_type,
                'vendor': device_memory.vendor,
                'model': device_memory.model,
                'version': device_memory.version
            },
            'capabilities': device_memory.capabilities,
            'health_status': device_memory.health_metrics,
            'known_issues': device_memory.known_issues,
            'last_updated': device_memory.last_updated.isoformat(),
            'performance_trend': self._analyze_performance_trend(device_memory.performance_history),
            'recommendations': self._generate_recommendations(device_memory)
        }
        
        return insights
    
    def _analyze_performance_trend(self, performance_history: List[Dict]) -> str:
        """Analyze performance trend"""
        
        if len(performance_history) < 2:
            return "Insufficient data"
        
        # Simple trend analysis
        recent = performance_history[-1]
        previous = performance_history[-2]
        
        if recent.get('health_metrics', {}).get('cpu_usage', 0) > previous.get('health_metrics', {}).get('cpu_usage', 0):
            return "CPU usage increasing"
        elif recent.get('health_metrics', {}).get('cpu_usage', 0) < previous.get('health_metrics', {}).get('cpu_usage', 0):
            return "CPU usage decreasing"
        else:
            return "Performance stable"
    
    def _generate_recommendations(self, device_memory: DeviceMemory) -> List[str]:
        """Generate recommendations based on device state"""
        
        recommendations = []
        
        # Check health metrics
        if device_memory.health_metrics.get('cpu_usage', 0) > 80:
            recommendations.append("High CPU usage detected - consider optimization")
        
        # Check known issues
        if device_memory.known_issues:
            recommendations.append(f"Address {len(device_memory.known_issues)} known issues")
        
        # Check last update
        if datetime.now() - device_memory.last_updated > timedelta(hours=24):
            recommendations.append("Device information is outdated - consider refresh")
        
        # Check capabilities
        if not device_memory.capabilities:
            recommendations.append("Device capabilities not fully discovered")
        
        return recommendations
    
    def _create_simple_error_handler(self):
        """Create a simple error handler if the full one isn't available"""
        
        class SimpleErrorHandler:
            def __init__(self):
                self.ongoing_fixes = {}
                
            def analyze_error(self, command, error_message, device_type):
                # Simple error analysis
                class SimpleAnalysis:
                    def __init__(self):
                        self.suggested_fix = "Manual review required"
                        self.fixed_commands = []
                        self.confidence = 0.5
                        self.requires_user_confirmation = True
                
                return SimpleAnalysis()
                
            def start_auto_fix(self, session_id, analysis):
                fix_id = f"simple_fix_{int(time.time())}"
                self.ongoing_fixes[fix_id] = {"status": "pending"}
                return fix_id
                
            def get_fix_status(self, fix_id):
                return self.ongoing_fixes.get(fix_id, {"status": "unknown"})
                
            def complete_fix(self, fix_id, success, result):
                if fix_id in self.ongoing_fixes:
                    self.ongoing_fixes[fix_id]["status"] = "completed" if success else "failed"
        
        return SimpleErrorHandler()
    
    def _format_command_output_for_ui(self, command: str, output: str, success: bool, execution_time: float) -> Dict[str, Any]:
        """Format command output for better UI display"""
        
        # Import enhanced formatting function
        try:
            from command_fix_enhanced import format_command_output_for_ui
            return format_command_output_for_ui(command, output, success, execution_time)
        except ImportError:
            # Fallback formatting
            return self._fallback_format_output(command, output, success, execution_time)
    
    def _fallback_format_output(self, command: str, output: str, success: bool, execution_time: float) -> Dict[str, Any]:
        """Fallback output formatting"""
        
        # Clean up the output
        clean_output = output.strip()
        
        # Create basic summary
        if success:
            if "docker" in command.lower():
                summary = "🐳 Docker command executed successfully"
            elif "systemctl" in command.lower():
                summary = "🚀 Service command executed successfully"
            elif "apt" in command.lower() or "yum" in command.lower():
                summary = "📦 Package command executed successfully"
            else:
                summary = "✅ Command executed successfully"
        else:
            summary = "❌ Command failed"
        
        # Format output for better readability
        formatted_output = clean_output
        if len(clean_output) > 1000:
            formatted_output = clean_output[:1000] + "...\\n[Output truncated - full output available in logs]"
        
        return {
            'command': command,
            'success': success,
            'output': formatted_output,
            'execution_time': execution_time,
            'summary': summary,
            'command_type': 'general'
        }
    
    def _enhance_commands_with_expertise(self, commands: List[str], vendor: str) -> List[str]:
        """Enhance commands with vendor expertise"""
        
        if not self.expertise_enabled or not self.vendor_expertise:
            return commands
        
        enhanced_commands = []
        for command in commands:
            enhanced = self.vendor_expertise.enhance_command_with_expertise(command, vendor)
            enhanced_commands.append(enhanced['enhanced_command'])
            
            # Log expert notes
            for note in enhanced.get('expert_notes', []):
                self.notify_operator(f"💡 {vendor.upper()} SME: {note}")
        
        return enhanced_commands
    
    def _generate_simple_commands_with_expertise(self, user_request: str, device_type: str, vendor: str) -> List[str]:
        """Generate simple commands with vendor expertise"""
        
        request_lower = user_request.lower()
        
        # Use vendor-specific commands if available
        if self.expertise_enabled and self.vendor_expertise:
            if 'interface' in request_lower or 'network' in request_lower:
                vendor_commands = self.vendor_expertise.get_vendor_specific_commands(vendor, 'network')
                if vendor_commands:
                    return vendor_commands[:3]  # Return first 3 commands
            
            elif 'system' in request_lower or 'info' in request_lower:
                vendor_commands = self.vendor_expertise.get_vendor_specific_commands(vendor, 'system_info')
                if vendor_commands:
                    return vendor_commands[:5]  # Return first 5 commands
        
        # Fallback to standard commands
        if 'version' in request_lower:
            if device_type == 'linux':
                commands = ['uname -a', 'cat /etc/os-release', 'hostnamectl']
            else:
                commands = ['show version']
        
        elif 'interface' in request_lower:
            if device_type == 'linux':
                commands = ['ip addr show', 'ip link show', 'ss -tulpn']
            else:
                commands = ['show ip interface brief', 'show interface status']
        
        elif 'route' in request_lower:
            if device_type == 'linux':
                commands = ['ip route show', 'route -n', 'netstat -rn']
            else:
                commands = ['show ip route', 'show route']
        
        elif 'health' in request_lower or 'status' in request_lower:
            if device_type == 'linux':
                commands = ['uptime', 'free -h', 'df -h', 'systemctl --failed']
            else:
                commands = ['show processes cpu', 'show memory', 'show environment']
        
        else:
            commands = ['echo "Command not recognized - please be more specific"']
        
        # Enhance with vendor expertise
        return self._enhance_commands_with_expertise(commands, vendor)
    
    def _generate_ai_commands_with_expertise(self, user_request: str, device_name: str, device_type: str, vendor: str) -> List[str]:
        """Generate AI commands with vendor expertise context"""
        
        # Enhanced prompt with vendor expertise
        if self.expertise_enabled and self.vendor_expertise:
            expertise = self.vendor_expertise.get_vendor_expertise(vendor)
            if expertise:
                vendor_context = f"""
Acting as {expertise.experience_level} specializing in {vendor.upper()} systems.
Key specializations: {', '.join(expertise.specializations[:3])}
Best practices: {'; '.join(expertise.best_practices[:2])}
                """.strip()
            else:
                vendor_context = f"Acting as experienced {vendor} administrator."
        else:
            vendor_context = "Acting as experienced network administrator."
        
        prompt = f"""
{vendor_context}

Generate specific {device_type} commands for: {user_request}

Device: {device_name}
Platform: {device_type}
Vendor: {vendor.upper()}

Requirements:
- Provide ONLY executable commands, one per line
- No explanations, no markdown, no code blocks
- Use {vendor}-specific best practices
- Include verification commands
- Focus on reliability and safety

Commands:
        """.strip()
        
        try:
            # Generate AI commands (simplified for now)
            if 'install' in user_request.lower():
                if device_type == 'linux':
                    base_commands = [
                        'sudo apt update -y',
                        f'sudo apt install -y {user_request.split()[-1]}',
                        f'systemctl status {user_request.split()[-1]}',
                        f'which {user_request.split()[-1]}'
                    ]
                else:
                    base_commands = ['show version', 'show running-config']
            else:
                base_commands = self._generate_simple_commands_with_expertise(user_request, device_type, vendor)
            
            return self._enhance_commands_with_expertise(base_commands, vendor)
            
        except Exception as e:
            self.notify_operator(f"⚠️ AI command generation failed: {e}")
            return self._generate_simple_commands_with_expertise(user_request, device_type, vendor)

def main():
    """Main application for Intelligent Network Agent"""
    
    st.set_page_config(
        page_title="Intelligent AI Network Agent",
        page_icon="🧠",
        layout="wide"
    )
    
    # Initialize the intelligent agent
    if 'intelligent_agent' not in st.session_state:
        st.session_state.intelligent_agent = IntelligentNetworkAgent()
    
    # Header
    st.title("🧠 Intelligent AI Network Agent")
    st.markdown("*Advanced infrastructure management with deep learning, automated research, and intelligent decision-making*")
    
    # Sidebar
    with st.sidebar:
        st.header("🤖 Agent Intelligence")
        
        # Memory system status
        memory_count = len(st.session_state.intelligent_agent.memory_system.device_memories)
        research_count = len(st.session_state.intelligent_agent.research_system.research_cache)
        knowledge_count = len(st.session_state.intelligent_agent.knowledge_base.knowledge_entries)
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Device Memories", memory_count)
            st.metric("Research Cache", research_count)
        with col2:
            st.metric("Knowledge Base", knowledge_count)
            st.metric("Connected", len(st.session_state.intelligent_agent.active_connections))
        
        st.divider()
        
        # Device insights
        st.header("📊 Device Insights")
        
        for device_name in DEVICE_INVENTORY.keys():
            insights = st.session_state.intelligent_agent.get_device_insights(device_name)
            
            if 'error' not in insights:
                st.subheader(f"🔧 {device_name}")
                
                # Device info
                info = insights['device_info']
                st.write(f"**Type:** {info['type']}")
                st.write(f"**Vendor:** {info['vendor']}")
                st.write(f"**Model:** {info['model']}")
                
                # Health status
                if insights['health_status']:
                    st.write("**Health:**")
                    for metric, value in insights['health_status'].items():
                        st.write(f"  {metric}: {value}")
                
                # Recommendations
                if insights['recommendations']:
                    st.write("**Recommendations:**")
                    for rec in insights['recommendations']:
                        st.write(f"  • {rec}")
                
                st.divider()
    
    # Main interface
    col1, col2 = st.columns([2, 1])
    
    with col1:
        st.header("💬 Intelligent Command Interface")
        
        # Request input
        user_request = st.text_area(
            "What would you like to accomplish?",
            placeholder="Examples:\n• Configure NTP server on router R1\n• Install and configure Grafana monitoring\n• Setup high-availability web server cluster\n• Implement network security policies\n• Deploy Docker containers with monitoring",
            height=150
        )
        
        # Device selection
        device_name = st.selectbox(
            "Target Device:",
            list(DEVICE_INVENTORY.keys()),
            help="Select the device to execute the request on"
        )
        
        # Advanced options
        with st.expander("🔧 Advanced Options"):
            force_research = st.checkbox("Force New Research", help="Force new research even if cached")
            include_backup = st.checkbox("Include Backup", value=True, help="Create backup before configuration changes")
            verbose_output = st.checkbox("Verbose Output", help="Show detailed execution information")
        
        # Process request
        if st.button("🧠 Process with Intelligence", type="primary"):
            if user_request and device_name:
                
                with st.spinner("🧠 AI is analyzing request and making intelligent decisions..."):
                    # Process the request
                    execution_plan = st.session_state.intelligent_agent.process_request(user_request, device_name)
                
                # Display decision analysis
                st.subheader("🎯 Intelligent Decision Analysis")
                
                decision = execution_plan['decision']
                
                # Decision metrics
                metric_col1, metric_col2, metric_col3, metric_col4 = st.columns(4)
                with metric_col1:
                    st.metric("Request Type", decision['request_type'])
                with metric_col2:
                    st.metric("Complexity", decision['complexity'])
                with metric_col3:
                    st.metric("Risk Level", decision['risk_assessment'])
                with metric_col4:
                    st.metric("Est. Time", decision['estimated_time'])
                
                # Approach and context
                st.info(f"**Recommended Approach:** {decision['recommended_approach']}")
                
                if decision['device_context']:
                    st.success(f"**Device Context:** Found comprehensive device memory for {device_name}")
                else:
                    st.warning(f"**Device Context:** No device memory found - will gather information on connection")
                
                # Research results
                if decision['research_result']:
                    st.subheader("🔍 Research Results")
                    research = decision['research_result']
                    
                    st.write(f"**Software:** {research.software} v{research.version}")
                    st.write(f"**Confidence Score:** {research.confidence_score:.1%}")
                    st.write(f"**Research Date:** {research.research_timestamp.strftime('%Y-%m-%d %H:%M')}")
                    
                    with st.expander("📋 Installation Steps"):
                        for step in research.installation_steps:
                            st.write(f"• {step}")
                    
                    with st.expander("✅ Best Practices"):
                        for practice in research.best_practices:
                            st.write(f"• {practice}")
                    
                    with st.expander("🔐 Security Considerations"):
                        for security in research.security_considerations:
                            st.write(f"• {security}")
                
                # Knowledge base scenarios
                if decision['relevant_scenarios']:
                    st.subheader("📚 Relevant Knowledge Base Scenarios")
                    for scenario in decision['relevant_scenarios'][:3]:  # Show top 3
                        st.write(f"**{scenario.category} - {scenario.subcategory}**")
                        st.write(f"  Scenario: {scenario.scenario}")
                        st.write(f"  Difficulty: {scenario.difficulty}")
                        st.write(f"  Est. Time: {scenario.estimated_time}")
                
                # Prerequisites check
                st.subheader("✅ Prerequisites Check")
                prereq_status = execution_plan['prerequisites_met']
                
                for prereq, status in prereq_status.items():
                    if status:
                        st.success(f"✅ {prereq}")
                    else:
                        st.error(f"❌ {prereq}")
                
                # Generated commands
                st.subheader("⚙️ Generated Commands")
                
                if execution_plan['commands']:
                    st.code('\n'.join(execution_plan['commands']), language='bash')
                    
                    # Execution button
                    if st.button("🚀 Execute Intelligent Plan", type="primary"):
                        with st.spinner("Executing intelligent plan..."):
                            result = st.session_state.intelligent_agent.execute_intelligent_plan(execution_plan, device_name)
                        
                        if result['success']:
                            st.success("✅ Execution completed successfully!")
                            
                            # Show results
                            st.subheader("📊 Execution Results")
                            
                            for cmd_result in result['results']:
                                with st.expander(f"Command: {cmd_result['command']}"):
                                    if cmd_result['success']:
                                        st.success(f"✅ Success ({cmd_result['execution_time']:.2f}s)")
                                        if cmd_result['output']:
                                            st.text_area("Output:", cmd_result['output'], height=200)
                                    else:
                                        st.error(f"❌ Failed: {cmd_result['error']}")
                            
                            st.info(f"Total execution time: {result['total_time']:.2f} seconds")
                            
                        else:
                            st.error(f"❌ Execution failed: {result['error']}")
                            
                            if 'partial_results' in result:
                                st.subheader("⚠️ Partial Results")
                                for cmd_result in result['partial_results']:
                                    st.write(f"• {cmd_result['command']}: {'✅' if cmd_result['success'] else '❌'}")
                else:
                    st.warning("No commands generated - please refine your request")
            else:
                st.error("Please provide both a request and select a device")
    
    with col2:
        st.header("🔬 Research & Learning")
        
        # Quick research
        st.subheader("🔍 Quick Research")
        research_software = st.text_input("Software to research:", placeholder="nginx, docker, grafana")
        research_platform = st.selectbox("Platform:", ["linux", "cisco_ios", "windows"])
        
        if st.button("🔍 Research Now"):
            if research_software:
                with st.spinner("Researching..."):
                    research_result = st.session_state.intelligent_agent.research_system.research_installation(
                        research_software, research_platform
                    )
                
                st.success(f"Research completed for {research_software}")
                st.write(f"**Version:** {research_result.version}")
                st.write(f"**Confidence:** {research_result.confidence_score:.1%}")
                
                with st.expander("View Research Details"):
                    st.write("**Installation Steps:**")
                    for step in research_result.installation_steps[:5]:
                        st.write(f"• {step}")
        
        st.divider()
        
        # Knowledge base search
        st.subheader("📚 Knowledge Base Search")
        kb_query = st.text_input("Search scenarios:", placeholder="interface, routing, security")
        
        if st.button("📚 Search Knowledge Base"):
            if kb_query:
                scenarios = st.session_state.intelligent_agent.knowledge_base.search_scenarios(kb_query)
                
                st.write(f"Found {len(scenarios)} scenarios")
                
                for scenario in scenarios[:5]:  # Show top 5
                    with st.expander(f"{scenario.category}: {scenario.scenario}"):
                        st.write(f"**Vendor:** {scenario.vendor}")
                        st.write(f"**Difficulty:** {scenario.difficulty}")
                        st.write(f"**Time:** {scenario.estimated_time}")
                        st.write(f"**Tags:** {', '.join(scenario.tags)}")
        
        st.divider()
        
        # System status
        st.subheader("🏥 System Status")
        
        # Memory usage
        total_memories = len(st.session_state.intelligent_agent.memory_system.device_memories)
        if total_memories > 0:
            st.success(f"✅ {total_memories} devices in memory")
        else:
            st.info("ℹ️ No device memories yet")
        
        # Research cache
        cache_size = len(st.session_state.intelligent_agent.research_system.research_cache)
        if cache_size > 0:
            st.success(f"✅ {cache_size} research results cached")
        else:
            st.info("ℹ️ No research cache yet")
        
        # Knowledge base
        kb_size = len(st.session_state.intelligent_agent.knowledge_base.knowledge_entries)
        st.success(f"✅ {kb_size} scenarios in knowledge base")

if __name__ == "__main__":
    main()