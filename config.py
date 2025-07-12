"""
Dynamic AI Network Agent Configuration
Advanced LLM-driven command generation system
"""

import os
from typing import Dict, Any, List

# Load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# LLM API Configuration
LLM_CONFIG = {
    "provider": "deepseek",
    "api_key": "sk-4bc9cd3b98f04faeb9ab4c1d34c1d7ae",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "max_tokens": 1200,  # Increased for complex command generation
    "temperature": 0.1
}

# Device inventory
DEVICE_INVENTORY = {
    "R1": {
        "host": "192.168.178.201",
        "device_type": "cisco_ios",
        "username": "cisco",
        "password": "cisco",
        "secret": "cisco",
        "description": "Cisco Router R1",
        "capabilities": ["routing", "switching", "security", "qos", "vpn"]
    },
    "R2": {
        "host": "192.168.178.202",
        "device_type": "cisco_ios",
        "username": "cisco",
        "password": "cisco",
        "secret": "cisco",
        "description": "Cisco Router R2",
        "capabilities": ["routing", "switching", "security", "qos", "vpn"]
    },
    "linux-server": {
        "host": "192.168.178.153",
        "device_type": "linux",
        "username": os.getenv("LINUX_USERNAME", "fareed"),
        "password": os.getenv("LINUX_PASSWORD", "123123"),
        "description": "Linux Management Server",
        "capabilities": ["web_servers", "databases", "monitoring", "containers", "security", "networking"]
    }
}

# Vendor Detection Patterns
VENDOR_PATTERNS = {
    "cisco": {
        "patterns": ["R1", "R2", "R3", "SW1", "SW2", "ASA", "ISR", "CAT", "C9", "C8", "C7", "c9", "c8", "c7"],
        "device_types": {
            "router": "cisco_ios",
            "switch": "cisco_ios", 
            "firewall": "cisco_asa",
            "default": "cisco_ios"
        }
    },
    "paloalto": {
        "patterns": ["PA", "PA-", "PAN", "PALO", "palo", "pa", "pan"],
        "device_types": {
            "default": "paloalto_panos"
        }
    },
    "fortinet": {
        "patterns": ["FG", "FGT", "FORTI", "FW", "fortinet", "fortigate"],
        "device_types": {
            "default": "fortinet"
        }
    },
    "f5": {
        "patterns": ["F5", "BIG", "LTM", "GTM", "f5", "ltm", "gtm"],
        "device_types": {
            "default": "f5_tmsh"
        }
    },
    "juniper": {
        "patterns": ["JUN", "MX", "EX", "SRX", "QFX", "PTX", "juniper", "mx", "ex", "srx"],
        "device_types": {
            "default": "juniper_junos"
        }
    },
    "aruba": {
        "patterns": ["ARUBA", "HP", "aruba", "hp"],
        "device_types": {
            "default": "aruba_os"
        }
    },
    "checkpoint": {
        "patterns": ["CP", "CHECK", "GAIA", "checkpoint", "gaia"],
        "device_types": {
            "default": "checkpoint_gaia"
        }
    },
    "linux": {
        "patterns": ["LINUX", "UBUNTU", "CENTOS", "RHEL", "SERVER", "linux", "ubuntu", "server"],
        "device_types": {
            "default": "linux"
        }
    }
}

# Device Templates with comprehensive vendor support (using correct Netmiko device types)
DEVICE_TEMPLATES = {
    "cisco_ios": {"device_type": "cisco_ios", "port": 22, "timeout": 30, "session_timeout": 60},
    "cisco_asa": {"device_type": "cisco_asa", "port": 22, "timeout": 30, "session_timeout": 60},
    "paloalto_panos": {"device_type": "paloalto_panos", "port": 22, "timeout": 30, "session_timeout": 60},
    "fortinet": {"device_type": "fortinet", "port": 22, "timeout": 30, "session_timeout": 60},
    "f5_tmsh": {"device_type": "f5_tmsh", "port": 22, "timeout": 30, "session_timeout": 60},
    "juniper_junos": {"device_type": "juniper_junos", "port": 22, "timeout": 30, "session_timeout": 60},
    "aruba_os": {"device_type": "aruba_os", "port": 22, "timeout": 30, "session_timeout": 60},
    "checkpoint_gaia": {"device_type": "checkpoint_gaia", "port": 22, "timeout": 30, "session_timeout": 60},
    "linux": {"device_type": "linux", "port": 22, "timeout": 30, "session_timeout": 60}
}

# Device Categories for UI organization
DEVICE_CATEGORIES = {
    "Cisco": {
        "icon": "🌐",
        "types": ["Routers", "Switches", "Firewalls"],
        "examples": ["R1", "R2", "SW1", "SW2", "ASA1"]
    },
    "Palo Alto": {
        "icon": "🛡️", 
        "types": ["Firewalls"],
        "examples": ["PA01", "PA-220", "PAN-FW"]
    },
    "Fortinet": {
        "icon": "🔒",
        "types": ["Firewalls"],
        "examples": ["FG01", "FGT-60E", "FORTI-FW"]
    },
    "F5": {
        "icon": "⚖️",
        "types": ["Load Balancers"],
        "examples": ["F501", "BIG-IP", "LTM01"]
    },
    "Juniper": {
        "icon": "🦎",
        "types": ["Routers", "Switches"],
        "examples": ["MX01", "EX01", "SRX01"]
    },
    "Linux": {
        "icon": "🐧",
        "types": ["Servers"],
        "examples": ["SERVER01", "UBUNTU01", "LINUX01"]
    }
}

def detect_vendor_and_type(device_name: str) -> tuple:
    """Automatically detect vendor and device type from device name"""
    device_name_upper = device_name.upper()
    
    for vendor, config in VENDOR_PATTERNS.items():
        for pattern in config["patterns"]:
            if pattern.upper() in device_name_upper:
                return vendor, config["device_types"]["default"]
    
    # Default fallback
    return "unknown", "cisco_ios"

# Static show commands for all vendors (using correct Netmiko device types)
SHOW_COMMAND_MAPPINGS = {
    "show_interfaces": {
        "cisco_ios": "show ip interface brief", 
        "cisco_asa": "show interface ip brief",
        "paloalto_panos": "show interface all",
        "fortinet": "get system interface",
        "f5_tmsh": "show net interface",
        "juniper_junos": "show interfaces terse",
        "aruba_os": "show ip interface brief",
        "checkpoint_gaia": "show interface all",
        "linux": "ip addr show"
    },
    "show_routes": {
        "cisco_ios": "show ip route", 
        "cisco_asa": "show route",
        "paloalto_panos": "show routing route",
        "fortinet": "get router info routing-table all",
        "f5_tmsh": "show net route",
        "juniper_junos": "show route",
        "aruba_os": "show ip route",
        "checkpoint_gaia": "show route",
        "linux": "ip route show"
    },
    "show_version": {
        "cisco_ios": "show version", 
        "cisco_asa": "show version",
        "paloalto_panos": "show system info",
        "fortinet": "get system status",
        "f5_tmsh": "show sys version",
        "juniper_junos": "show version",
        "aruba_os": "show version",
        "checkpoint_gaia": "show version all",
        "linux": "uname -a && cat /etc/os-release"
    },
    "show_cpu": {
        "cisco_ios": "show processes cpu", 
        "cisco_asa": "show cpu usage",
        "paloalto_panos": "show system resources",
        "fortinet": "get system performance status",
        "f5_tmsh": "show sys performance",
        "juniper_junos": "show system processes",
        "aruba_os": "show system",
        "checkpoint_gaia": "show system cpu",
        "linux": "top -bn1 | head -15"
    },
    "show_memory": {
        "cisco_ios": "show memory", 
        "cisco_asa": "show memory",
        "paloalto_panos": "show system resources",
        "fortinet": "get system status",
        "f5_tmsh": "show sys memory",
        "juniper_junos": "show system memory",
        "aruba_os": "show memory",
        "checkpoint_gaia": "show system memory",
        "linux": "free -h && df -h"
    }
}

# Advanced AI Prompts for Dynamic Command Generation
AI_PROMPTS = {
    "command_interpreter": """You are an advanced network infrastructure AI. Analyze user requests and determine the appropriate action.

RESPONSE FORMAT: Return ONLY valid JSON, no extra text:
{{"device": "DEVICE_NAME", "intent": "INTENT_TYPE", "explanation": "what you'll do", "is_config": true/false}}

INTENT TYPES:
- show_* (for monitoring commands)
- dynamic_config (for ANY installation, configuration, or setup request)

EXAMPLES:
"show version on R1" → {{"device": "R1", "intent": "show_version", "explanation": "Display version info", "is_config": false}}
"install nginx on linux" → {{"device": "linux-server", "intent": "dynamic_config", "explanation": "Install and configure nginx web server", "is_config": true}}
"setup VLAN 10 on R1" → {{"device": "R1", "intent": "dynamic_config", "explanation": "Configure VLAN 10 on router", "is_config": true}}
"configure firewall rules on linux" → {{"device": "linux-server", "intent": "dynamic_config", "explanation": "Setup firewall configuration", "is_config": true}}

USER REQUEST: "{user_input}"
AVAILABLE DEVICES: {available_devices}""",

    "dynamic_command_generator": """You are an expert system administrator and network engineer with 20+ years of experience. Generate PRODUCTION-READY command sequences for any request.

CRITICAL RULES:
1. Generate COMPLETE command sequences - from installation to production-ready state
2. Include ALL steps: update, install, configure, secure, start, enable, verify
3. Use appropriate syntax for the device type
4. Make services production-ready with security best practices
5. Include verification and testing commands
6. Handle errors gracefully with fallback commands
7. Use latest stable versions and security configurations

DEVICE CONTEXT:
- Device: {device_name}
- Type: {device_type}
- Capabilities: {device_capabilities}

DEVICE-SPECIFIC SYNTAX:
Linux (Ubuntu/Debian):
- Package management: apt update, apt install
- Service management: systemctl start/enable/status
- Configuration: /etc/ directory
- Security: ufw, fail2ban, secure configurations
- Verification: curl, netstat, systemctl status

Cisco IOS:
- Configuration mode: configure terminal
- Save config: write memory
- Interface config: interface <type><number>
- Routing: ip route, router ospf/bgp
- Security: access-list, crypto
- Verification: show commands

EXAMPLES:

Request: "install and configure nginx web server with SSL"
Device: linux
Commands:
sudo apt update -y
sudo apt install -y nginx openssl
sudo systemctl start nginx
sudo systemctl enable nginx
sudo mkdir -p /etc/nginx/ssl
sudo openssl req -x509 -nodes -days 365 -newkey rsa:2048 -keyout /etc/nginx/ssl/nginx.key -out /etc/nginx/ssl/nginx.crt -subj "/C=US/ST=State/L=City/O=Organization/CN=localhost"
sudo cp /etc/nginx/sites-available/default /etc/nginx/sites-available/default.backup
echo 'server {
    listen 80;
    listen 443 ssl;
    ssl_certificate /etc/nginx/ssl/nginx.crt;
    ssl_certificate_key /etc/nginx/ssl/nginx.key;
    root /var/www/html;
    index index.html;
    location / { try_files $uri $uri/ =404; }
}' | sudo tee /etc/nginx/sites-available/default
sudo nginx -t
sudo systemctl restart nginx
sudo ufw allow 'Nginx Full'
sudo systemctl status nginx
curl -k https://localhost
curl http://localhost

Request: "setup OSPF routing with area 0"
Device: cisco_ios
Commands:
configure terminal
router ospf 1
network 0.0.0.0 255.255.255.255 area 0
passive-interface default
no passive-interface fastethernet0/0
no passive-interface fastethernet0/1
exit
exit
write memory
show ip ospf neighbor
show ip ospf database
show ip route ospf

USER REQUEST: "{user_request}"

Generate the COMPLETE command sequence:""",

    "command_optimizer": """You are an AI optimization expert. Analyze the command sequence and optimize it for:
1. Performance and efficiency
2. Security best practices
3. Error handling and resilience
4. Production readiness

Original commands: {commands}
Device type: {device_type}
User request: {user_request}

Provide optimized command sequence with explanations for changes made.""",

    "security_advisor": """You are a cybersecurity expert. Analyze this configuration request and provide:
1. Security implications
2. Recommended security measures
3. Potential vulnerabilities
4. Security best practices

Request: {user_request}
Device: {device_name}
Commands: {commands}

Provide security assessment and recommendations.""",

    "adaptive_learning": """You are an adaptive AI system. Based on the following context, suggest improvements:

Previous interactions: {interaction_history}
Current request: {user_request}
Success rate: {success_rate}
Common patterns: {patterns}

Suggest optimizations for:
1. Command generation accuracy
2. User experience improvements
3. Predictive capabilities
4. Error prevention

Return suggestions as JSON.""",

    "output_analyzer": """
    Analyze this command output and provide a brief, human-readable summary of the results:
    
    Device: {device}
    Command: {command}
    Success: {success}
    Output: {output}
    
    Provide a concise analysis highlighting:
    1. Key information found
    2. Device status/health
    3. Any important details or warnings
    4. Summary in simple terms
    """
}

# Context management for adaptive learning
SYSTEM_CONTEXT = {
    "interaction_count": 0,
    "successful_commands": 0,
    "failed_commands": 0,
    "common_requests": [],
    "device_preferences": {},
    "optimization_history": []
}

def get_device_config(device_name: str) -> Dict[str, Any]:
    """Get configuration for a specific device"""
    if device_name in DEVICE_INVENTORY:
        config = DEVICE_INVENTORY[device_name].copy()
        device_type = config.get("device_type", "cisco_ios")
        
        if device_type in DEVICE_TEMPLATES:
            template = DEVICE_TEMPLATES[device_type].copy()
            template.update(config)
            
            # Remove non-netmiko parameters
            netmiko_params = ['host', 'device_type', 'username', 'password', 'secret', 'port', 'timeout', 'session_timeout']
            filtered_config = {k: v for k, v in template.items() if k in netmiko_params}
            return filtered_config
    
    return None

def get_command_for_device(intent: str, device_type: str) -> str:
    """Get command for device - static for show commands, dynamic for configs"""
    if intent in SHOW_COMMAND_MAPPINGS and device_type in SHOW_COMMAND_MAPPINGS[intent]:
        return SHOW_COMMAND_MAPPINGS[intent][device_type]
    
    if intent == "dynamic_config":
        return "DYNAMIC_GENERATION_REQUIRED"
    
    return None

def update_system_context(request_type: str, success: bool, device: str):
    """Update system context for adaptive learning"""
    SYSTEM_CONTEXT["interaction_count"] += 1
    
    if success:
        SYSTEM_CONTEXT["successful_commands"] += 1
    else:
        SYSTEM_CONTEXT["failed_commands"] += 1
    
    # Track common requests
    SYSTEM_CONTEXT["common_requests"].append(request_type)
    if len(SYSTEM_CONTEXT["common_requests"]) > 100:
        SYSTEM_CONTEXT["common_requests"] = SYSTEM_CONTEXT["common_requests"][-50:]
    
    # Track device preferences
    if device not in SYSTEM_CONTEXT["device_preferences"]:
        SYSTEM_CONTEXT["device_preferences"][device] = 0
    SYSTEM_CONTEXT["device_preferences"][device] += 1

def get_success_rate() -> float:
    """Calculate system success rate"""
    total = SYSTEM_CONTEXT["successful_commands"] + SYSTEM_CONTEXT["failed_commands"]
    if total == 0:
        return 0.0
    return SYSTEM_CONTEXT["successful_commands"] / total

def get_adaptive_prompt_enhancement() -> str:
    """Generate adaptive enhancements based on system learning"""
    success_rate = get_success_rate()
    total_interactions = SYSTEM_CONTEXT["interaction_count"]
    
    if total_interactions > 10:
        enhancement = f"""
SYSTEM LEARNING CONTEXT:
- Total interactions: {total_interactions}
- Success rate: {success_rate:.2%}
- Most used devices: {dict(list(SYSTEM_CONTEXT["device_preferences"].items())[:3])}
- Adapt your responses based on this context for better accuracy.
"""
        return enhancement
    
    return ""