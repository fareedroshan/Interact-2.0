"""
Universal AI Network Agent
Comprehensive infrastructure management with automatic backup and intelligent troubleshooting
"""

import streamlit as st
import re
import json
import time
import os
import asyncio
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from datetime import datetime
import requests
import threading
import uuid
from pathlib import Path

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
    from config import LLM_CONFIG, DEVICE_INVENTORY, AI_PROMPTS, get_device_config, RAG_CONFIG, CLAUDE_CONFIG
except ImportError:
    st.error("config.py not found. Please ensure config.py exists with proper configuration.")
    st.stop()

# Import RAG system (optional - gracefully handle if not installed)
try:
    from rag_system.rag_manager import get_rag_manager
    RAG_AVAILABLE = True
except ImportError:
    RAG_AVAILABLE = False
    print("RAG system not available. Install dependencies: pip install chromadb sentence-transformers torch")

# Create directories for backups and analysis
BACKUP_DIR = Path("device_backups")
ANALYSIS_DIR = Path("device_analysis")
CUSTOM_DEVICES_FILE = "universal_devices.json"

# Ensure directories exist
BACKUP_DIR.mkdir(exist_ok=True)
ANALYSIS_DIR.mkdir(exist_ok=True)

@dataclass
class DeviceBackup:
    """Device backup information"""
    device_name: str
    device_type: str
    timestamp: datetime
    config_data: Dict[str, str]
    system_info: Dict[str, Any]
    backup_id: str = field(default_factory=lambda: str(uuid.uuid4()))

@dataclass
class CommandResult:
    """Enhanced command result with backup integration"""
    success: bool
    output: str
    command: str
    device: str
    timestamp: datetime
    error_message: Optional[str] = None
    execution_time: float = 0.0
    backup_used: bool = False
    device_health: str = "unknown"

class UniversalDeviceManager:
    """Universal device manager supporting all infrastructure types"""
    
    # Comprehensive device type mappings
    DEVICE_TYPES = {
        # Cisco devices
        "cisco_ios": {
            "driver": "cisco_ios",
            "backup_commands": ["show running-config", "show startup-config", "show version", "show inventory"],
            "health_commands": ["show processes cpu", "show memory", "show environment"],
            "interface_commands": ["show ip interface brief", "show interfaces status"],
            "routing_commands": ["show ip route", "show ip protocols"],
            "default_port": 22
        },
        "cisco_asa": {
            "driver": "cisco_asa",
            "backup_commands": ["show running-config", "show version", "show inventory"],
            "health_commands": ["show cpu usage", "show memory", "show environment"],
            "interface_commands": ["show interface", "show nameif"],
            "routing_commands": ["show route", "show routing table"],
            "default_port": 22
        },
        "cisco_nxos": {
            "driver": "cisco_nxos",
            "backup_commands": ["show running-config", "show startup-config", "show version"],
            "health_commands": ["show processes cpu", "show system resources"],
            "interface_commands": ["show interface brief", "show interface status"],
            "routing_commands": ["show ip route", "show ip route summary"],
            "default_port": 22
        },
        
        # Palo Alto
        "paloalto_panos": {
            "driver": "paloalto_panos",
            "backup_commands": ["show config running", "show system info"],
            "health_commands": ["show system resources", "show system disk-space"],
            "interface_commands": ["show interface all", "show interface management"],
            "routing_commands": ["show routing route", "show routing protocol"],
            "default_port": 22
        },
        
        # Fortinet
        "fortinet": {
            "driver": "fortinet",
            "backup_commands": ["show full-configuration", "get system status"],
            "health_commands": ["get system performance status", "get system resource usage"],
            "interface_commands": ["get system interface", "show system interface"],
            "routing_commands": ["get router info routing-table all"],
            "default_port": 22
        },
        
        # Juniper
        "juniper": {
            "driver": "juniper",
            "backup_commands": ["show configuration", "show version"],
            "health_commands": ["show system alarms", "show chassis environment"],
            "interface_commands": ["show interfaces terse", "show interfaces extensive"],
            "routing_commands": ["show route", "show route summary"],
            "default_port": 22
        },
        
        # Arista
        "arista_eos": {
            "driver": "arista_eos",
            "backup_commands": ["show running-config", "show version"],
            "health_commands": ["show processes top", "show version detail"],
            "interface_commands": ["show interfaces status", "show ip interface brief"],
            "routing_commands": ["show ip route", "show ip route summary"],
            "default_port": 22
        },
        
        # HPE/Aruba
        "hp_procurve": {
            "driver": "hp_procurve",
            "backup_commands": ["show config", "show version"],
            "health_commands": ["show system", "show memory"],
            "interface_commands": ["show interfaces brief", "show interfaces"],
            "routing_commands": ["show ip route", "show ip"],
            "default_port": 22
        },
        
        # Linux systems
        "linux": {
            "driver": "linux",
            "backup_commands": ["cat /etc/passwd", "cat /etc/group", "df -h", "free -h"],
            "health_commands": ["top -bn1", "iostat", "free -h", "df -h"],
            "interface_commands": ["ip addr show", "ip link show"],
            "routing_commands": ["ip route show", "route -n"],
            "default_port": 22
        },
        
        # Windows systems
        "windows": {
            "driver": "windows",
            "backup_commands": ["systeminfo", "ipconfig /all"],
            "health_commands": ["tasklist", "wmic cpu get loadpercentage"],
            "interface_commands": ["ipconfig /all", "netsh interface show interface"],
            "routing_commands": ["route print", "netstat -rn"],
            "default_port": 22
        }
    }
    
    def __init__(self):
        self.active_connections = {}
        self.device_backups = {}
        self.command_history = []
        self.load_custom_devices()
        self.load_device_backups()

        # Initialize RAG system if available and enabled
        self.rag_manager = None
        print(f"DEBUG: RAG_AVAILABLE = {RAG_AVAILABLE}")
        print(f"DEBUG: RAG_CONFIG enabled = {RAG_CONFIG.get('enabled', False)}")

        if RAG_AVAILABLE and RAG_CONFIG.get("enabled", False):
            try:
                print("DEBUG: Attempting to initialize RAG system...")
                rag_config = {
                    "embedding_model": RAG_CONFIG.get("embedding_model"),
                    "chroma_persist_dir": RAG_CONFIG.get("chroma_persist_dir"),
                    "models_cache_dir": RAG_CONFIG.get("models_cache_dir"),
                    "top_k_results": RAG_CONFIG.get("top_k_results"),
                    "similarity_threshold": RAG_CONFIG.get("similarity_threshold"),
                    "use_claude_for_queries": RAG_CONFIG.get("use_claude_for_queries"),
                    "fallback_to_ollama": RAG_CONFIG.get("fallback_to_ollama"),
                    "ollama_url": RAG_CONFIG.get("ollama_url"),
                    "claude_api_key": CLAUDE_CONFIG.get("api_key"),
                    "claude_model": CLAUDE_CONFIG.get("model")
                }
                print(f"DEBUG: RAG config prepared: {list(rag_config.keys())}")
                self.rag_manager = get_rag_manager(rag_config)
                print("✓ RAG System initialized successfully")
            except Exception as e:
                import traceback
                print(f"⚠ Failed to initialize RAG system: {e}")
                traceback.print_exc()
                self.rag_manager = None
        else:
            print(f"DEBUG: RAG not initialized. RAG_AVAILABLE={RAG_AVAILABLE}, enabled={RAG_CONFIG.get('enabled', False)}")
    
    def load_custom_devices(self):
        """Load custom devices from JSON file"""
        if os.path.exists(CUSTOM_DEVICES_FILE):
            try:
                with open(CUSTOM_DEVICES_FILE, 'r') as f:
                    custom_devices = json.load(f)
                    DEVICE_INVENTORY.update(custom_devices)
                    return len(custom_devices)
            except Exception as e:
                st.error(f"Error loading custom devices: {e}")
        return 0
    
    def save_custom_devices(self):
        """Save custom devices to JSON file"""
        try:
            from config import DEVICE_INVENTORY as ORIGINAL_INVENTORY
            custom_devices = {k: v for k, v in DEVICE_INVENTORY.items() 
                            if k not in ORIGINAL_INVENTORY}
            
            with open(CUSTOM_DEVICES_FILE, 'w') as f:
                json.dump(custom_devices, f, indent=2)
            return True
        except Exception as e:
            st.error(f"Error saving custom devices: {e}")
            return False
    
    def load_device_backups(self):
        """Load existing device backups"""
        for backup_file in BACKUP_DIR.glob("*.json"):
            try:
                with open(backup_file, 'r') as f:
                    backup_data = json.load(f)
                    backup = DeviceBackup(
                        device_name=backup_data['device_name'],
                        device_type=backup_data['device_type'],
                        timestamp=datetime.fromisoformat(backup_data['timestamp']),
                        config_data=backup_data['config_data'],
                        system_info=backup_data['system_info'],
                        backup_id=backup_data['backup_id']
                    )
                    self.device_backups[backup_data['device_name']] = backup
            except Exception as e:
                print(f"Error loading backup {backup_file}: {e}")
    
    def detect_device_type(self, host: str, username: str, password: str) -> Tuple[str, Dict]:
        """Automatically detect device type"""
        detection_commands = {
            "cisco_ios": "show version",
            "cisco_asa": "show version",
            "cisco_nxos": "show version",
            "paloalto_panos": "show system info",
            "fortinet": "get system status",
            "juniper": "show version",
            "arista_eos": "show version",
            "hp_procurve": "show version",
            "linux": "uname -a",
            "windows": "systeminfo"
        }
        
        for device_type, test_command in detection_commands.items():
            try:
                config = {
                    "device_type": device_type,
                    "host": host,
                    "username": username,
                    "password": password,
                    "timeout": 10
                }
                
                connection = ConnectHandler(**config)
                output = connection.send_command(test_command, delay_factor=1)
                connection.disconnect()
                
                if output and len(output) > 10:
                    return device_type, {"detection_output": output}
                    
            except Exception:
                continue
        
        return "unknown", {}
    
    def create_device_backup(self, device_name: str, connection: Any, device_type: str) -> DeviceBackup:
        """Create comprehensive device backup"""
        backup_data = {}
        system_info = {}
        
        if device_type in self.DEVICE_TYPES:
            device_config = self.DEVICE_TYPES[device_type]
            
            # Get configuration backup
            for cmd in device_config["backup_commands"]:
                try:
                    output = connection.send_command(cmd, delay_factor=2)
                    backup_data[cmd] = output
                    time.sleep(0.5)  # Rate limiting
                except Exception as e:
                    backup_data[cmd] = f"Error: {str(e)}"
            
            # Get system health information
            for cmd in device_config["health_commands"]:
                try:
                    output = connection.send_command(cmd, delay_factor=2)
                    system_info[cmd] = output
                    time.sleep(0.5)
                except Exception as e:
                    system_info[cmd] = f"Error: {str(e)}"
        
        # Create backup object
        backup = DeviceBackup(
            device_name=device_name,
            device_type=device_type,
            timestamp=datetime.now(),
            config_data=backup_data,
            system_info=system_info
        )
        
        # Save backup to file
        backup_file = BACKUP_DIR / f"{device_name}_{backup.backup_id}.json"
        try:
            with open(backup_file, 'w') as f:
                json.dump({
                    "device_name": backup.device_name,
                    "device_type": backup.device_type,
                    "timestamp": backup.timestamp.isoformat(),
                    "config_data": backup.config_data,
                    "system_info": backup.system_info,
                    "backup_id": backup.backup_id
                }, f, indent=2)
        except Exception as e:
            print(f"Error saving backup: {e}")
        
        self.device_backups[device_name] = backup
        return backup
    
    def connect_device(self, device_name: str, auto_backup: bool = True) -> Tuple[bool, str]:
        """Enhanced device connection with automatic backup"""
        if device_name in self.active_connections:
            return True, f"Already connected to {device_name}"
        
        config = get_device_config(device_name)
        if not config:
            return False, f"Device {device_name} not found in inventory"
        
        try:
            # Prepare netmiko configuration
            netmiko_config = {k: v for k, v in config.items() 
                            if k not in ['description', 'capabilities']}
            
            # Auto-detect device type if not specified
            if config.get('device_type') == 'auto' or not config.get('device_type'):
                detected_type, detection_info = self.detect_device_type(
                    config['host'], config['username'], config['password']
                )
                if detected_type != 'unknown':
                    netmiko_config['device_type'] = detected_type
                    config['device_type'] = detected_type
            
            # Establish connection
            connection = ConnectHandler(**netmiko_config)
            
            # Test connection
            device_type = config.get('device_type', 'cisco_ios')
            if device_type == 'linux':
                test_output = connection.send_command('whoami', delay_factor=1)
            elif device_type == 'windows':
                test_output = connection.send_command('echo %USERNAME%', delay_factor=1)
            else:
                test_output = connection.send_command('show clock', delay_factor=1)
            
            self.active_connections[device_name] = connection
            
            # Create automatic backup
            if auto_backup:
                try:
                    backup = self.create_device_backup(device_name, connection, device_type)

                    # Index device in RAG system if enabled
                    if self.rag_manager and RAG_CONFIG.get("auto_index_on_connect", True):
                        try:
                            vendor = config.get("vendor", "unknown")
                            device_ip = config.get("host", "")

                            index_result = self.rag_manager.index_device(
                                device_name=device_name,
                                device_type=device_type,
                                vendor=vendor,
                                device_output=backup.config_data,
                                device_ip=device_ip
                            )

                            if index_result["success"]:
                                return True, f"Connected to {device_name}, backup created (ID: {backup.backup_id[:8]}), and indexed {index_result['documents_added']} documents in RAG system"
                            else:
                                return True, f"Connected to {device_name} and backup created (ID: {backup.backup_id[:8]}) but RAG indexing failed"

                        except Exception as rag_error:
                            print(f"RAG indexing error: {rag_error}")
                            return True, f"Connected to {device_name} and backup created (ID: {backup.backup_id[:8]}) but RAG indexing failed: {str(rag_error)}"

                    return True, f"Connected to {device_name} and backup created (ID: {backup.backup_id[:8]})"
                except Exception as e:
                    return True, f"Connected to {device_name} but backup failed: {str(e)}"

            return True, f"Successfully connected to {device_name}"
            
        except Exception as e:
            return False, f"Connection error: {str(e)}"
    
    def execute_command(self, device_name: str, command: str, use_backup: bool = False) -> CommandResult:
        """Enhanced command execution with backup integration and configuration support"""
        start_time = time.time()
        
        # Check if we should use backup for troubleshooting
        if use_backup and device_name in self.device_backups:
            backup = self.device_backups[device_name]
            # Try to find relevant information in backup
            for cmd, output in backup.config_data.items():
                if any(word in command.lower() for word in cmd.split()):
                    return CommandResult(
                        success=True,
                        output=f"[FROM BACKUP] {output}",
                        command=command,
                        device=device_name,
                        timestamp=datetime.now(),
                        execution_time=time.time() - start_time,
                        backup_used=True
                    )
        
        # Ensure connection
        if device_name not in self.active_connections:
            success, message = self.connect_device(device_name)
            if not success:
                return CommandResult(
                    success=False,
                    output="",
                    command=command,
                    device=device_name,
                    timestamp=datetime.now(),
                    error_message=message,
                    execution_time=time.time() - start_time
                )
        
        try:
            connection = self.active_connections[device_name]
            device_config = get_device_config(device_name)
            device_type = device_config.get('device_type', 'unknown')
            
            # Execute command with proper handling for configuration vs show commands
            if isinstance(command, list):
                outputs = []
                
                # Check if this is a configuration command sequence
                config_keywords = ["configure terminal", "config", "set", "edit", "interface"]
                is_config_sequence = any(any(keyword in cmd.lower() for keyword in config_keywords) for cmd in command)
                
                if is_config_sequence and device_type in ["cisco_ios", "cisco_asa", "cisco_nxos"]:
                    # Use send_config_set for Cisco configuration commands
                    try:
                        output = connection.send_config_set(command, delay_factor=3)
                        outputs.append(f"Configuration Commands: {command}\nOutput: {output}\n" + "="*50)
                    except Exception as e:
                        outputs.append(f"Configuration Error: {str(e)}\n" + "="*50)
                else:
                    # Execute commands individually
                    for cmd in command:
                        try:
                            if cmd.lower().startswith('configure terminal') or cmd.lower().startswith('config'):
                                # Enter config mode
                                output = connection.send_command(cmd, delay_factor=2)
                            elif cmd.lower() in ['exit', 'end', 'quit']:
                                # Exit commands
                                output = connection.send_command(cmd, delay_factor=1)
                            else:
                                # Regular commands
                                output = connection.send_command(cmd, delay_factor=2)
                            
                            outputs.append(f"Command: {cmd}\nOutput: {output}\n" + "="*50)
                        except Exception as e:
                            outputs.append(f"Command: {cmd}\nError: {str(e)}\n" + "="*50)
                
                output = "\n".join(outputs)
            else:
                # Single command execution
                config_keywords = ["configure terminal", "config", "set", "edit"]
                is_config_command = any(keyword in command.lower() for keyword in config_keywords)
                
                if is_config_command:
                    # Handle configuration command
                    if device_type in ["cisco_ios", "cisco_asa", "cisco_nxos"]:
                        output = connection.send_config_set([command], delay_factor=3)
                    else:
                        output = connection.send_command(command, delay_factor=2)
                else:
                    # Regular show command
                    output = connection.send_command(command, delay_factor=2)
            
            # Analyze device health from output
            device_health = self.analyze_device_health(output, device_name)
            
            result = CommandResult(
                success=True,
                output=output,
                command=str(command),
                device=device_name,
                timestamp=datetime.now(),
                execution_time=time.time() - start_time,
                device_health=device_health
            )
            
            self.command_history.append(result)
            return result
            
        except Exception as e:
            result = CommandResult(
                success=False,
                output="",
                command=str(command),
                device=device_name,
                timestamp=datetime.now(),
                error_message=str(e),
                execution_time=time.time() - start_time
            )
            
            self.command_history.append(result)
            return result
    
    def analyze_device_health(self, output: str, device_name: str) -> str:
        """Analyze device health from command output"""
        health_indicators = {
            "healthy": ["up", "ok", "normal", "active", "running"],
            "warning": ["warn", "caution", "degraded", "slow"],
            "critical": ["down", "error", "fail", "critical", "dead"]
        }
        
        output_lower = output.lower()
        
        for level, indicators in health_indicators.items():
            if any(indicator in output_lower for indicator in indicators):
                return level
        
        return "unknown"
    
    def get_backup_info(self, device_name: str) -> Optional[DeviceBackup]:
        """Get backup information for a device"""
        return self.device_backups.get(device_name)
    
    def disconnect_device(self, device_name: str):
        """Disconnect from device"""
        if device_name in self.active_connections:
            try:
                self.active_connections[device_name].disconnect()
                del self.active_connections[device_name]
            except:
                pass
    
    def disconnect_all(self):
        """Disconnect from all devices"""
        for device_name in list(self.active_connections.keys()):
            self.disconnect_device(device_name)

class UniversalAIAgent:
    """Universal AI agent with enhanced device understanding"""
    
    def __init__(self):
        self.provider = LLM_CONFIG["provider"]
        self.model = LLM_CONFIG["model"]
        self.base_url = LLM_CONFIG["base_url"]
        self.device_manager = UniversalDeviceManager()
    
    def call_ai_api(self, prompt: str) -> str:
        """Enhanced AI API call with device context"""
        try:
            if self.provider == "deepseek":
                url = f"{self.base_url}/chat/completions"
                headers = {
                    "Authorization": f"Bearer {LLM_CONFIG['api_key']}",
                    "Content-Type": "application/json"
                }
                payload = {
                    "model": self.model,
                    "messages": [{"role": "user", "content": prompt}],
                    "temperature": LLM_CONFIG["temperature"],
                    "max_tokens": LLM_CONFIG["max_tokens"],
                    "stream": False
                }
                
                timeout = LLM_CONFIG.get("timeout", 60)
                response = requests.post(url, json=payload, headers=headers, timeout=timeout)
                response.raise_for_status()
                result = response.json()
                return result.get("choices", [{}])[0].get("message", {}).get("content", "No response")
            else:
                # Local LLM call
                url = f"{self.base_url}/api/generate"
                payload = {
                    "model": self.model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {
                        "temperature": LLM_CONFIG["temperature"],
                        "num_predict": LLM_CONFIG["max_tokens"]
                    }
                }
                
                timeout = LLM_CONFIG.get("timeout", 60)
                response = requests.post(url, json=payload, timeout=timeout)
                response.raise_for_status()
                result = response.json()
                return result.get("response", "No response")
                
        except Exception as e:
            return f"AI API Error: {str(e)}"
    
    def interpret_command(self, user_input: str, device_context: Dict = None) -> Dict:
        """Enhanced command interpretation with device context"""
        # Add device backup context if available
        context_info = ""
        if device_context and device_context.get('device_name'):
            device_name = device_context['device_name']
            backup = self.device_manager.get_backup_info(device_name)
            if backup:
                context_info = f"\nDevice backup available from {backup.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        
        prompt = f"""
        You are an expert network engineer. Analyze this user request and determine:
        1. Which device they want to target
        2. What they want to do (intent)
        3. Brief explanation
        4. Whether it's a configuration change

        User request: {user_input}
        Available devices: {', '.join(DEVICE_INVENTORY.keys())}
        {context_info}

        Device types supported:
        - cisco_ios, cisco_asa, cisco_nxos (Cisco devices)
        - paloalto_panos (Palo Alto firewalls)
        - fortinet (FortiGate firewalls)
        - juniper (Juniper devices)
        - arista_eos (Arista switches)
        - hp_procurve (HP switches)
        - linux (Linux servers)
        - windows (Windows servers)

        Return JSON format:
        {{"device": "device_name or ask", "intent": "intent_type", "explanation": "brief explanation", "is_config": false}}
        """
        
        response = self.call_ai_api(prompt)
        
        # Parse JSON response
        try:
            json_match = re.search(r'\{.*\}', response, re.DOTALL)
            if json_match:
                result = json.loads(json_match.group())
                return {
                    "device": result.get("device", "ask"),
                    "intent": result.get("intent", "show_version"),
                    "explanation": result.get("explanation", "Execute command"),
                    "is_config": result.get("is_config", False)
                }
        except:
            pass
        
        # Fallback parsing
        return {
            "device": "ask",
            "intent": "show_version",
            "explanation": "Command interpretation",
            "is_config": False
        }
    
    def generate_commands(self, user_request: str, device: str, device_type: str) -> List[str]:
        """Universal command generation for all device types with AI assistance"""
        if device_type not in self.device_manager.DEVICE_TYPES:
            return ["show version"]  # Fallback
        
        device_config = self.device_manager.DEVICE_TYPES[device_type]
        request_lower = user_request.lower()
        
        # Check if this is a configuration request
        config_keywords = ["create", "configure", "add", "delete", "remove", "set", "enable", "disable", "shutdown", "no shutdown"]
        is_config_request = any(keyword in request_lower for keyword in config_keywords)
        
        if is_config_request:
            # Use AI to generate configuration commands
            return self.generate_config_commands(user_request, device, device_type)
        
        # For show/display commands, use predefined mappings
        if any(word in request_lower for word in ["version", "info", "status"]):
            if device_type == "cisco_ios":
                return ["show version"]
            elif device_type == "paloalto_panos":
                return ["show system info"]
            elif device_type == "fortinet":
                return ["get system status"]
            elif device_type == "linux":
                return ["uname -a", "cat /etc/os-release"]
            elif device_type == "windows":
                return ["systeminfo"]
            else:
                return ["show version"]
        
        elif any(word in request_lower for word in ["interface", "port", "ethernet"]):
            return device_config["interface_commands"]
        
        elif any(word in request_lower for word in ["route", "routing", "gateway"]):
            return device_config["routing_commands"]
        
        elif any(word in request_lower for word in ["health", "cpu", "memory", "performance"]):
            return device_config["health_commands"]
        
        elif any(word in request_lower for word in ["config", "configuration", "backup"]):
            return device_config["backup_commands"]
        
        else:
            # Default to version/info command
            return device_config["backup_commands"][:1]
    
    def generate_config_commands(self, user_request: str, device: str, device_type: str) -> List[str]:
        """Generate configuration commands using AI"""
        
        # Get device backup context if available
        backup_context = ""
        backup = self.device_manager.get_backup_info(device)
        if backup:
            backup_context = f"\nDevice backup context: {backup.config_data.get('show running-config', '')[:500]}..."
        
        prompt = f"""
        You are an expert network engineer. Generate the exact configuration commands for this request:
        
        User Request: {user_request}
        Device: {device}
        Device Type: {device_type}
        {backup_context}
        
        IMPORTANT RULES:
        1. Generate ONLY the exact commands needed for the configuration
        2. Use proper syntax for {device_type}
        3. Include all necessary configuration steps
        4. Use configuration mode commands where appropriate
        5. Include verification commands at the end
        
        Device-specific command syntax:
        
        Cisco IOS:
        - Enter config mode: configure terminal
        - Interface config: interface gigabitethernet0/0.100
        - IP address: ip address 10.10.10.1 255.255.255.0
        - Enable interface: no shutdown
        - Exit config: exit
        - Save config: write memory
        
        Palo Alto PAN-OS:
        - Configure interface: configure
        - Set IP: set network interface ethernet ethernet1/1 layer3 ip 10.10.10.1/24
        - Commit changes: commit
        
        Fortinet FortiGate:
        - Config interface: config system interface
        - Edit interface: edit port1
        - Set IP: set ip 10.10.10.1 255.255.255.0
        - End config: end
        
        Linux:
        - Configure IP: ip addr add 10.10.10.1/24 dev eth0
        - Enable interface: ip link set eth0 up
        
        Generate the complete command sequence:
        """
        
        response = self.call_ai_api(prompt)
        
        # Parse the response to extract commands
        commands = []
        lines = response.split('\n')
        
        for line in lines:
            line = line.strip()
            if line and not line.startswith('#') and not line.startswith('//'):
                # Skip explanatory text
                skip_phrases = ['command:', 'step:', 'note:', 'explanation:', 'device:', 'syntax:', 'example:']
                if not any(phrase in line.lower() for phrase in skip_phrases):
                    # Clean up the line
                    if line.startswith('- '):
                        line = line[2:]
                    if line.startswith('> '):
                        line = line[2:]
                    if len(line) > 0 and not line.endswith(':'):
                        commands.append(line)
        
        # If no commands extracted, provide fallback based on device type
        if not commands:
            if device_type == "cisco_ios":
                # Example subinterface configuration
                commands = [
                    "configure terminal",
                    "interface gigabitethernet0/0.100",
                    "encapsulation dot1q 100",
                    "ip address 10.10.10.1 255.255.255.0",
                    "no shutdown",
                    "exit",
                    "exit",
                    "write memory"
                ]
            else:
                commands = ["show version"]  # Safe fallback
        
        return commands
    
    def analyze_output(self, result: CommandResult) -> str:
        """Enhanced output analysis with backup context"""
        if not result.success:
            return "Command failed - no output to analyze"
        
        # Get backup context if available
        backup_context = ""
        backup = self.device_manager.get_backup_info(result.device)
        if backup:
            backup_context = f"\nBackup context available from {backup.timestamp.strftime('%Y-%m-%d %H:%M:%S')}"
        
        prompt = f"""
        Analyze this network device command output and provide insights:
        
        Device: {result.device}
        Command: {result.command}
        Execution Time: {result.execution_time:.2f}s
        Device Health: {result.device_health}
        Backup Used: {result.backup_used}
        {backup_context}
        
        Output: {result.output[:2000]}...
        
        Provide analysis including:
        1. Key findings and status
        2. Device health assessment
        3. Any issues or recommendations
        4. Summary in simple terms
        """
        
        return self.call_ai_api(prompt)

def main():
    """Universal AI Network Agent main application"""
    st.set_page_config(
        page_title="Universal AI Network Agent",
        page_icon="🌐",
        layout="wide"
    )
    
    # Initialize universal agent
    if 'universal_agent' not in st.session_state:
        st.session_state.universal_agent = UniversalAIAgent()
    
    # Header
    st.title("🌐 Universal AI Network Agent")
    st.caption("Comprehensive infrastructure management with automatic backup and intelligent troubleshooting")
    
    # Sidebar
    with st.sidebar:
        st.header("🔧 Infrastructure Devices")
        
        # Device statistics
        from config import DEVICE_INVENTORY as ORIGINAL_INVENTORY
        total_devices = len(DEVICE_INVENTORY)
        original_devices = len(ORIGINAL_INVENTORY)
        custom_devices = total_devices - original_devices
        
        col1, col2 = st.columns(2)
        with col1:
            st.metric("Total Devices", total_devices)
        with col2:
            st.metric("Custom Devices", custom_devices)
        
        # Device management
        for device_name, config in DEVICE_INVENTORY.items():
            device_type = config.get('device_type', 'unknown')
            is_connected = device_name in st.session_state.universal_agent.device_manager.active_connections
            backup_info = st.session_state.universal_agent.device_manager.get_backup_info(device_name)
            is_custom = device_name not in ORIGINAL_INVENTORY
            
            # Device icon based on type
            type_icons = {
                "cisco_ios": "🌐", "cisco_asa": "🔥", "cisco_nxos": "⚡",
                "paloalto_panos": "🛡️", "fortinet": "🔒", "juniper": "🌿",
                "arista_eos": "⚙️", "hp_procurve": "💻", "linux": "🐧", "windows": "🪟"
            }
            
            device_icon = type_icons.get(device_type, "❓")
            if is_custom:
                device_icon = f"⚙️{device_icon}"
            
            st.write(f"**{device_icon} {device_name}**")
            st.write(f"🌐 {config['host']} - {device_type}")
            
            # Status indicators
            status_col1, status_col2 = st.columns(2)
            with status_col1:
                if is_connected:
                    st.success("🟢 Connected")
                else:
                    st.error("🔴 Disconnected")
            
            with status_col2:
                if backup_info:
                    st.info(f"💾 Backup: {backup_info.timestamp.strftime('%m/%d %H:%M')}")
                else:
                    st.warning("⚠️ No backup")
            
            # Action buttons
            col1, col2, col3 = st.columns(3)
            with col1:
                if st.button("🔌", key=f"connect_{device_name}", help="Connect"):
                    with st.spinner(f"Connecting to {device_name}..."):
                        success, message = st.session_state.universal_agent.device_manager.connect_device(device_name)
                        if success:
                            st.success(message)
                        else:
                            st.error(message)
                        st.rerun()
            
            with col2:
                if st.button("💾", key=f"backup_{device_name}", help="Backup"):
                    if is_connected:
                        with st.spinner("Creating backup..."):
                            try:
                                connection = st.session_state.universal_agent.device_manager.active_connections[device_name]
                                backup = st.session_state.universal_agent.device_manager.create_device_backup(
                                    device_name, connection, device_type
                                )
                                st.success(f"Backup created: {backup.backup_id[:8]}")
                            except Exception as e:
                                st.error(f"Backup failed: {str(e)}")
                    else:
                        st.warning("Connect first")
            
            with col3:
                if is_custom and st.button("🗑️", key=f"delete_{device_name}", help="Delete"):
                    del DEVICE_INVENTORY[device_name]
                    st.session_state.universal_agent.device_manager.save_custom_devices()
                    st.success(f"Deleted {device_name}")
                    st.rerun()
            
            st.divider()
        
        # Add new device
        st.header("➕ Add Device")
        
        with st.expander("Quick Templates"):
            template_col1, template_col2 = st.columns(2)
            
            templates = {
                "🌐 Cisco Router": {"device_type": "cisco_ios", "port": 22},
                "🔥 Cisco ASA": {"device_type": "cisco_asa", "port": 22},
                "🛡️ Palo Alto": {"device_type": "paloalto_panos", "port": 22},
                "🔒 FortiGate": {"device_type": "fortinet", "port": 22},
                "🐧 Linux Server": {"device_type": "linux", "port": 22},
                "🪟 Windows Server": {"device_type": "windows", "port": 22},
                "🌿 Juniper": {"device_type": "juniper", "port": 22},
                "⚙️ Arista": {"device_type": "arista_eos", "port": 22}
            }
            
            for i, (template_name, template_config) in enumerate(templates.items()):
                col = template_col1 if i % 2 == 0 else template_col2
                with col:
                    if st.button(template_name, key=f"template_{i}"):
                        st.session_state.device_template = template_config
        
        # Device form
        device_name = st.text_input("Device Name", placeholder="e.g., FW-01, R1")
        
        all_device_types = list(st.session_state.universal_agent.device_manager.DEVICE_TYPES.keys()) + ["auto"]
        device_type = st.selectbox("Device Type", all_device_types, 
                                 index=all_device_types.index(st.session_state.get('device_template', {}).get('device_type', 'auto')))
        
        host = st.text_input("IP Address", placeholder="192.168.1.100")
        username = st.text_input("Username", placeholder="admin")
        password = st.text_input("Password", type="password")
        
        if st.button("💾 Save Device"):
            if device_name and host and username and password:
                new_device = {
                    "device_type": device_type,
                    "host": host,
                    "username": username,
                    "password": password,
                    "port": 22,
                    "timeout": 30,
                    "description": f"{device_type.replace('_', ' ').title()} Device"
                }
                
                DEVICE_INVENTORY[device_name] = new_device
                st.session_state.universal_agent.device_manager.save_custom_devices()
                st.success(f"✅ Device {device_name} added successfully!")
                st.rerun()
            else:
                st.error("Please fill in all required fields")
    
    # Main interface
    st.header("💬 Universal Command Interface")
    
    # Command input
    user_input = st.text_area(
        "Enter your command or request:",
        placeholder="Examples:\n- 'show version on R1'\n- 'backup configuration on FW-01'\n- 'check health on all devices'\n- 'troubleshoot interface issues on SW-01'",
        height=100
    )
    
    # Execution options
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        execute_button = st.button("🚀 Execute Command", type="primary")
    
    with col2:
        use_backup = st.checkbox("📚 Use Backup", help="Use device backup for troubleshooting")
    
    with col3:
        auto_analyze = st.checkbox("🧠 Auto Analyze", value=True, help="Automatically analyze output with AI")
    
    # Process command
    if execute_button and user_input:
        with st.container():
            # Step 1: AI Interpretation
            st.subheader("🧠 AI Command Interpretation")
            
            with st.spinner("AI is analyzing your request..."):
                interpretation = st.session_state.universal_agent.interpret_command(user_input)
            
            col1, col2, col3 = st.columns(3)
            with col1:
                st.metric("Target Device", interpretation["device"])
            with col2:
                st.metric("Intent", interpretation["intent"])
            with col3:
                st.metric("Configuration", "Yes" if interpretation["is_config"] else "No")
            
            st.info(f"**Explanation:** {interpretation['explanation']}")
            
            # Step 2: Device Selection
            device = interpretation["device"]
            if device == "ask":
                device = st.selectbox("Select target device:", list(DEVICE_INVENTORY.keys()))
            
            # Step 3: Command Generation
            st.subheader("⚙️ Command Generation")
            
            device_config = get_device_config(device)
            if device_config:
                device_type = device_config.get('device_type', 'unknown')
                
                commands = st.session_state.universal_agent.generate_commands(user_input, device, device_type)
                
                st.code("\\n".join(commands), language="bash")
                
                # Step 4: Execute Commands
                st.subheader("🚀 Command Execution")
                
                if st.button("▶️ Execute on Device", key="execute_on_device"):
                    results = []
                    
                    for cmd in commands:
                        with st.spinner(f"Executing: {cmd}"):
                            result = st.session_state.universal_agent.device_manager.execute_command(
                                device, cmd, use_backup=use_backup
                            )
                            results.append(result)
                    
                    # Display results
                    for i, result in enumerate(results):
                        st.divider()
                        
                        if result.success:
                            st.success(f"✅ Command executed successfully on {device}")
                            
                            # Show execution metrics
                            metric_col1, metric_col2, metric_col3 = st.columns(3)
                            with metric_col1:
                                st.metric("Execution Time", f"{result.execution_time:.2f}s")
                            with metric_col2:
                                st.metric("Device Health", result.device_health)
                            with metric_col3:
                                st.metric("Backup Used", "Yes" if result.backup_used else "No")
                            
                            # Show output
                            st.subheader("📊 Command Output")
                            st.text_area(
                                f"Output from: {result.command}",
                                value=result.output,
                                height=400,
                                key=f"output_{i}_{len(st.session_state.universal_agent.device_manager.command_history)}"
                            )
                            
                            # AI Analysis
                            if auto_analyze:
                                with st.spinner("AI is analyzing the output..."):
                                    analysis = st.session_state.universal_agent.analyze_output(result)
                                    st.markdown("### 🤖 AI Analysis")
                                    st.markdown(analysis)
                            
                            # Download button
                            st.download_button(
                                label="💾 Download Output",
                                data=result.output,
                                file_name=f"{device}_{result.command.replace(' ', '_')}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt",
                                mime="text/plain",
                                key=f"download_{i}_{len(st.session_state.universal_agent.device_manager.command_history)}"
                            )
                        else:
                            st.error(f"❌ Command failed on {device}")
                            st.error(f"Error: {result.error_message}")
                            
                            # Show troubleshooting suggestions
                            st.subheader("🔧 Troubleshooting")
                            backup_info = st.session_state.universal_agent.device_manager.get_backup_info(device)
                            if backup_info:
                                st.info(f"💡 Try using backup data from {backup_info.timestamp.strftime('%Y-%m-%d %H:%M:%S')}")
                                if st.button("🔄 Retry with Backup", key=f"retry_{i}"):
                                    retry_result = st.session_state.universal_agent.device_manager.execute_command(
                                        device, result.command, use_backup=True
                                    )
                                    if retry_result.success:
                                        st.success("✅ Command executed using backup data")
                                        st.text_area("Backup Output:", retry_result.output, height=200)
            else:
                st.error(f"Device {device} not found in inventory")
    
    # Quick Actions
    st.header("⚡ Quick Actions")
    
    col1, col2, col3, col4 = st.columns(4)
    
    quick_actions = {
        "🔍 Health Check All": "check health status on all devices",
        "💾 Backup All": "backup configuration on all devices",
        "🌐 Show Interfaces": "show interface status on all devices",
        "📊 System Info": "show system information on all devices"
    }
    
    for i, (action_name, action_command) in enumerate(quick_actions.items()):
        col = [col1, col2, col3, col4][i % 4]
        with col:
            if st.button(action_name, key=f"quick_action_{i}"):
                st.session_state.quick_command = action_command
                st.rerun()
    
    # Handle quick commands
    if hasattr(st.session_state, 'quick_command') and st.session_state.quick_command:
        st.info(f"Quick Action: {st.session_state.quick_command}")
        # Reset quick command
        st.session_state.quick_command = None

if __name__ == "__main__":
    main()