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
    "api_key": "sk-271251060881451481d784900973fdd2",
    "base_url": "https://api.deepseek.com/v1",
    "model": "deepseek-chat",
    "max_tokens": 1200,  # Increased for complex command generation
    "temperature": 0.1,
    "timeout": 60  # Increased timeout to 60 seconds
}

# Claude Opus 4.5 Configuration for RAG System
CLAUDE_CONFIG = {
    "api_key": os.getenv("ANTHROPIC_API_KEY"),  # Set via .env file
    "model": "claude-opus-4-5-20251101",
    "max_tokens": 4096,
    "temperature": 0.0  # Deterministic for factual queries
}

# RAG System Configuration
RAG_CONFIG = {
    "enabled": True,  # Toggle RAG feature on/off
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "chroma_persist_dir": "./chroma_db",
    "models_cache_dir": "./models",
    "top_k_results": 5,
    "similarity_threshold": 0.4,  # Lower threshold for better recall
    "use_deepseek": True,  # Use DeepSeek instead of Claude
    "use_claude_for_queries": False,  # Disabled in favor of DeepSeek
    "fallback_to_ollama": True,
    "ollama_url": "http://192.168.178.154:11434",
    "auto_index_on_connect": True,  # Automatically index devices on connection
    "index_commands": [  # Commands to run for indexing
        "show running-config",
        "show config running",  # Palo Alto
        "get system status",  # Fortinet
    ]
}

# Device inventory
DEVICE_INVENTORY = {
    "R1": {
        "host": "192.168.178.201",
        "device_type": "cisco_ios",
        "vendor": "cisco",
        "username": "cisco",
        "password": "cisco",
        "secret": "cisco",
        "description": "Cisco Router R1",
        "capabilities": ["routing", "switching", "security", "qos", "vpn"]
    },
    "R2": {
        "host": "192.168.178.202",
        "device_type": "cisco_ios",
        "vendor": "cisco",
        "username": "cisco",
        "password": "cisco",
        "secret": "cisco",
        "description": "Cisco Router R2",
        "capabilities": ["routing", "switching", "security", "qos", "vpn"]
    },
    "linux-server": {
        "host": "192.168.178.110",  # This machine (localhost)
        "device_type": "linux",
        "vendor": "linux",
        "username": os.getenv("LINUX_USERNAME", "fareed"),
        "password": os.getenv("LINUX_PASSWORD", "123123"),
        "secret": os.getenv("LINUX_SUDO_PASSWORD", "123123"),  # For sudo commands
        "description": "Linux Management Server",
        "capabilities": ["web_servers", "databases", "monitoring", "containers", "security", "networking"]
    },
    "vCenter": {
        "host": "vcenter.ms.com",  # 192.168.178.179
        "device_type": "vcenter",
        "vendor": "vmware",
        "username": "administrator@ms.com",
        "password": "P@$$worD12#",
        "port": 443,
        "description": "VMware vCenter Server",
        "capabilities": ["virtualization", "vm_management", "host_management", "storage"]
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
    "paloalto_panos": {
        "device_type": "paloalto_panos",
        "port": 22,
        "timeout": 60,  # Increased timeout for PAN-OS
        "session_timeout": 120,  # Longer session timeout
        "global_delay_factor": 2,  # Slow down commands for stability
        "read_timeout_override": 90,  # Longer read timeout
        "conn_timeout": 30  # Connection timeout
    },
    "fortinet": {"device_type": "fortinet", "port": 22, "timeout": 30, "session_timeout": 60},
    "f5_tmsh": {"device_type": "f5_tmsh", "port": 22, "timeout": 30, "session_timeout": 60},
    "juniper_junos": {"device_type": "juniper_junos", "port": 22, "timeout": 30, "session_timeout": 60},
    "aruba_os": {"device_type": "aruba_os", "port": 22, "timeout": 30, "session_timeout": 60},
    "checkpoint_gaia": {"device_type": "checkpoint_gaia", "port": 22, "timeout": 30, "session_timeout": 60},
    "linux": {"device_type": "linux", "port": 22, "timeout": 30, "session_timeout": 60},
    "windows_server": {"device_type": "windows_server", "port": 5985, "timeout": 60, "session_timeout": 120}  # WinRM HTTP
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
4. ALWAYS respect device command modes (privileged EXEC, global config, interface config, etc.)
5. Make services production-ready with security best practices
6. Include verification and testing commands
7. Handle errors gracefully with fallback commands
8. Use latest stable versions and security configurations
9. FOR CISCO: Always enter 'configure terminal' before config commands and 'exit' to return to previous mode
10. FOR PALO ALTO: Use EXACT template below - DO NOT DEVIATE

DEVICE CONTEXT:
- Device: {device_name}
- Type: {device_type}
- Capabilities: {device_capabilities}

⚠️⚠️⚠️ PALO ALTO PAN-OS MANDATORY TEMPLATE ⚠️⚠️⚠️
IF device_type == "paloalto_panos" YOU MUST USE THIS EXACT FORMAT:

FOR FIREWALL RULES WITH CUSTOM PORTS:
configure
set service tcp-PORT protocol tcp port PORT
set rulebase security rules "allow_SOURCE_to_DEST_portPORT" from any to any source SOURCE_IP destination DEST_IP application any service tcp-PORT action allow
set rulebase security rules "allow_SOURCE_to_DEST_portPORT" log-end yes
commit
exit

REPLACEMENT RULES FOR PALO ALTO:
- Replace PORT with actual port number (e.g., 8443, 10443, 5056)
- Replace SOURCE_IP with source IP (e.g., 10.10.10.10)
- Replace DEST_IP with destination IP (e.g., 40.40.40.40)
- Use "any" for zones (NEVER use trust, untrust, dmz)
- Use "tcp-PORT" format for service name (e.g., tcp-8443, tcp-10443)
- Use underscores in rule names, NO SPACES
- Service creation MUST be BEFORE rule creation
- ALL rule parameters in ONE LINE: from any to any source X destination Y application any service Z action allow

DO NOT DEVIATE FROM THIS TEMPLATE FOR PALO ALTO!

DEVICE-SPECIFIC SYNTAX:
Linux (Ubuntu/Debian):
- Package management: apt update, apt install
- Service management: systemctl start/enable/status
- Configuration: /etc/ directory
- Security: ufw, fail2ban, secure configurations
- Verification: curl, netstat, systemctl status

Cisco IOS:
- ALWAYS start configuration with: configure terminal
- Configuration mode hierarchy: User EXEC > Privileged EXEC > Global Config > Specific Config
- Mode transitions:
  * User EXEC: Router>
  * Privileged EXEC: Router#
  * Global Config: Router(config)#
  * Router Config: Router(config-router)#
  * Interface Config: Router(config-if)#
- Save config: write memory (or copy running-config startup-config)
- Interface config: interface <type><number>
- Routing protocols: router ospf <process-id>, router bgp <as-number>
- Exit modes: exit (one level up), end (to privileged EXEC)
- Security: access-list, crypto
- Verification: show commands (in privileged EXEC mode)

Palo Alto PAN-OS - CRITICAL SYNTAX RULES:

⚠️ ABSOLUTE REQUIREMENT: Security policy rules MUST have ALL core parameters in ONE SINGLE LINE
DO NOT SPLIT PARAMETERS - THE FOLLOWING IS WRONG:

❌ WRONG EXAMPLE (DO NOT DO THIS):
set rulebase security rules "rule1" from any
set rulebase security rules "rule1" to any
set rulebase security rules "rule1" source 10.10.10.10
set rulebase security rules "rule1" destination 20.20.20.20
set rulebase security rules "rule1" application any
set rulebase security rules "rule1" service tcp-5056
set rulebase security rules "rule1" action allow
^ THIS WILL FAIL! DO NOT SPLIT THE RULE CREATION!

✅ CORRECT EXAMPLE (DO THIS):
configure
set service tcp-5056 protocol tcp port 5056
set rulebase security rules "rule1" from any to any source 10.10.10.10 destination 20.20.20.20 application any service tcp-5056 action allow
set rulebase security rules "rule1" log-end yes
commit
exit

MANDATORY RULES:
1. Enter configuration mode: configure
2. Create service objects FIRST if using custom ports: set service <name> protocol tcp port <port>
   - CRITICAL: Use "set service" NOT "set services service"
   - Format: set service tcp-XXXX protocol tcp port XXXX
3. Create the rule with ALL parameters in ONE SINGLE LINE:
   - REQUIRED: from, to, source, destination, application, service, action (ALL IN ONE COMMAND!)
   - Use 'any' for zones if specific zones are not configured
   - Service MUST exist before being referenced
4. Add optional attributes (logging, description) as separate commands AFTER the main rule
5. Commit changes: commit (REQUIRED!)
6. Exit config mode: exit

ZONES:
- Use 'any' for both from and to zones if you're unsure about zone names
- Common zone names: trust, untrust, dmz (but may not exist on all firewalls)
- SAFE DEFAULT: Use 'any' for zones unless you know they exist

PREDEFINED SERVICES (no need to create): ssh, http, https, dns, ftp, telnet, ping, any
CUSTOM PORTS: Must create service object BEFORE using in rule
SERVICE NAMES: Use format "tcp-<port>" or "udp-<port>" for custom services
RULE NAMES: Use underscores instead of spaces (e.g., "allow_10_to_40_port8443" not "10.10.10.10 to 40.40.40.40 port 8443")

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
! Enter global configuration mode
configure terminal
! Enter OSPF router configuration mode
router ospf 1
! Configure network statements
network 0.0.0.0 255.255.255.255 area 0
! Configure passive interfaces
passive-interface default
no passive-interface fastethernet0/0
no passive-interface fastethernet0/1
! Exit router configuration mode
exit
! Exit global configuration mode  
exit
! Save configuration
write memory
! Verify OSPF configuration (in privileged EXEC mode)
show ip ospf neighbor
show ip ospf database
show ip route ospf

Request: "create firewall rule to allow SSH from any to any"
Device: paloalto_panos
Commands:
! Enter configuration mode
configure
! Create security policy rule - ALL PARAMETERS IN ONE COMMAND
set rulebase security rules "Allow-SSH" from any to any source any destination any application any service ssh action allow
! Enable logging (separate commands for additional attributes)
set rulebase security rules "Allow-SSH" log-start yes
set rulebase security rules "Allow-SSH" log-end yes
! Add description
set rulebase security rules "Allow-SSH" description "Allow SSH access"
! Commit changes (CRITICAL - without this, changes won't take effect!)
commit
! Exit configuration mode
exit
! Verify the rule was created
show running security-policy

Request: "allow traffic from 10.10.10.10 to 20.20.20.20 on port 5056"
Device: paloalto_panos
Commands:
configure
set service tcp-5056 protocol tcp port 5056
set rulebase security rules "allow_10_to_20_port5056" from any to any source 10.10.10.10 destination 20.20.20.20 application any service tcp-5056 action allow
set rulebase security rules "allow_10_to_20_port5056" log-end yes
set rulebase security rules "allow_10_to_20_port5056" description "Allow 10.10.10.10 to 20.20.20.20 port 5056"
commit
exit

Request: "allow 10.10.10.10 to 40.40.40.40 on port 8443"
Device: paloalto_panos
Commands:
configure
set service tcp-8443 protocol tcp port 8443
set rulebase security rules "allow_10_to_40_port8443" from any to any source 10.10.10.10 destination 40.40.40.40 application any service tcp-8443 action allow
set rulebase security rules "allow_10_to_40_port8443" log-start yes
set rulebase security rules "allow_10_to_40_port8443" log-end yes
set rulebase security rules "allow_10_to_40_port8443" description "Allow 10.10.10.10 to 40.40.40.40 on TCP 8443"
commit
exit

Request: "create firewall rule to allow port 8080 from 192.168.1.10 to 192.168.2.20"
Device: paloalto_panos
Commands:
configure
set service tcp-8080 protocol tcp port 8080
set rulebase security rules "allow_192168110_to_192168220_port8080" from any to any source 192.168.1.10 destination 192.168.2.20 application any service tcp-8080 action allow
set rulebase security rules "allow_192168110_to_192168220_port8080" log-end yes
commit
exit

Request: "allow HTTP and HTTPS from any to 10.0.0.100"
Device: paloalto_panos
Commands:
configure
set rulebase security rules "allow_web_to_10_0_0_100" from any to any source any destination 10.0.0.100 application any service [ http https ] action allow
set rulebase security rules "allow_web_to_10_0_0_100" log-end yes
commit
exit

COMMAND MODE AWARENESS (CRITICAL):
For Cisco devices, ALWAYS follow this pattern:
1. Start with 'configure terminal' for any configuration changes
2. Enter specific configuration modes (router ospf, interface, etc.)
3. Execute configuration commands within the correct mode
4. Use 'exit' to return to previous mode level
5. Use 'write memory' to save configuration
6. Use 'show' commands only in privileged EXEC mode (#)

NEVER execute configuration commands directly in privileged EXEC mode!

For Palo Alto PAN-OS devices - CRITICAL COMMAND STRUCTURE:

⚠️⚠️⚠️ ABSOLUTE REQUIREMENT - READ CAREFULLY ⚠️⚠️⚠️

PAN-OS security rules MUST be created with ALL parameters in ONE SINGLE COMMAND!

❌ NEVER DO THIS (WRONG - WILL CAUSE ERRORS):
set rulebase security rules "rule1" from any
set rulebase security rules "rule1" to any
set rulebase security rules "rule1" source 10.10.10.10
...more split commands... ← THIS IS WRONG!

✅ ALWAYS DO THIS (CORRECT):
set rulebase security rules "rule1" from any to any source 10.10.10.10 destination 20.20.20.20 application any service tcp-5056 action allow ← ALL IN ONE LINE!

MANDATORY COMMAND SEQUENCE:
1. configure
2. set service tcp-XXXX protocol tcp port XXXX (FIRST - create service BEFORE using it!)
3. set rulebase security rules "rule_name_with_underscores" from any to any source IP destination IP application any service tcp-XXXX action allow
4. set rulebase security rules "rule_name_with_underscores" log-end yes (optional)
5. set rulebase security rules "rule_name_with_underscores" description "text" (optional)
6. commit (MANDATORY!)
7. exit

CRITICAL FIXES FOR COMMON ERRORS:
1. Service creation syntax: "set service tcp-XXXX protocol tcp port XXXX" (NOT "set services service")
2. Service MUST be created BEFORE the rule that uses it
3. Use zones 'any' by default (NOT 'trust' or 'untrust' unless you know they exist)
4. Rule names: Use underscores, no spaces (e.g., "allow_10_to_40_port8443")
5. Main rule: ALL parameters in ONE SINGLE COMMAND LINE
6. Required parameters: from, to, source, destination, application, service, action
7. 'application any' is MANDATORY
8. 'commit' is MANDATORY - without it, NOTHING takes effect!

USER REQUEST: "{user_request}"

Generate the COMPLETE command sequence with proper mode transitions:""",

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
            netmiko_params = ['host', 'device_type', 'username', 'password', 'secret', 'port', 'timeout',
                            'session_timeout', 'global_delay_factor', 'read_timeout_override', 'conn_timeout']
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