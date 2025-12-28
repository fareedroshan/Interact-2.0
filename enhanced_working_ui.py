"""
Interact 1.0 - AI-Powered Network Management Interface
Comprehensive device management with intelligent command translation
"""

import streamlit as st
import time
import json
import os
from datetime import datetime
from typing import Dict, List, Optional

# Import our working modules
try:
    from config import (DEVICE_INVENTORY, get_device_config, LLM_CONFIG,
                       DEVICE_CATEGORIES, VENDOR_PATTERNS, DEVICE_TEMPLATES,
                       detect_vendor_and_type, SHOW_COMMAND_MAPPINGS,
                       RAG_CONFIG, CLAUDE_CONFIG)
    from netmiko import ConnectHandler
    import requests
    
    # VMware PyVmomi imports
    try:
        from pyVim.connect import SmartConnect, Disconnect
        from pyVmomi import vim
        import ssl
        PYVMOMI_AVAILABLE = True
    except ImportError:
        PYVMOMI_AVAILABLE = False
        st.warning("PyVmomi not installed. VMware vCenter connections will be limited. Install with: pip install pyvmomi")

    # RAG System imports
    try:
        from rag_system.rag_manager import get_rag_manager
        RAG_AVAILABLE = True
    except ImportError:
        RAG_AVAILABLE = False

except ImportError as e:
    st.error(f"Import error: {e}")
    st.stop()

# Comprehensive vendor and device type mapping (using only supported netmiko device types)
COMPREHENSIVE_VENDORS = {
    'cisco': {
        'name': '🔵 Cisco Systems',
        'types': ['cisco_ios', 'cisco_xe', 'cisco_nxos', 'cisco_asa', 'cisco_wlc', 'cisco_xr'],
        'description': 'Routing, Switching, Security, Wireless'
    },
    'linux': {
        'name': '🐧 Linux Systems',
        'types': ['linux'],
        'description': 'Server Administration, Containers'
    },
    'vmware': {
        'name': '☁️ VMware',
        'types': ['vcenter', 'esxi'],
        'description': 'vCenter/ESXi (PyVmomi API)'
    },
    'paloalto': {
        'name': '🛡️ Palo Alto Networks',
        'types': ['paloalto_panos'],
        'description': 'Next-Generation Firewall'
    },
    'fortinet': {
        'name': '🔒 Fortinet',
        'types': ['fortinet'],
        'description': 'Security Appliances'
    },
    'juniper': {
        'name': '🌐 Juniper Networks',
        'types': ['juniper_junos', 'juniper_screenos'],
        'description': 'Enterprise Networking'
    },
    'arista': {
        'name': '⚡ Arista Networks',
        'types': ['arista_eos'],
        'description': 'Data Center Switching'
    },
    'checkpoint': {
        'name': '🛡️ Check Point',
        'types': ['checkpoint_gaia'],
        'description': 'Security Management'
    },
    'f5': {
        'name': '📊 F5 Networks',
        'types': ['f5_ltm', 'f5_tmsh', 'f5_linux'],
        'description': 'Application Delivery Controller'
    },
    'netapp': {
        'name': '💾 NetApp',
        'types': ['netapp_cdot'],
        'description': 'Storage Systems'
    },
    'dell': {
        'name': '🖥️ Dell Technologies',
        'types': ['dell_os6', 'dell_os9', 'dell_os10', 'dell_powerconnect', 'dell_force10'],
        'description': 'Enterprise Switches'
    },
    'hp': {
        'name': '🏢 HPE/Aruba',
        'types': ['hp_procurve', 'hp_comware', 'aruba_os', 'aruba_aoscx', 'aruba_procurve'],
        'description': 'Networking Equipment'
    },
    'extreme': {
        'name': '🌊 Extreme Networks',
        'types': ['extreme_exos', 'extreme_nos', 'extreme_slx', 'extreme_vsp', 'extreme_ers'],
        'description': 'Campus Networking'
    },
    'brocade': {
        'name': '🔗 Brocade/Ruckus',
        'types': ['brocade_fastiron', 'brocade_nos', 'brocade_vdx', 'ruckus_fastiron'],
        'description': 'Data Center Fabric'
    },
    'huawei': {
        'name': '🌏 Huawei',
        'types': ['huawei', 'huawei_vrp'],
        'description': 'Enterprise Networking'
    },
    'mikrotik': {
        'name': '🔧 MikroTik',
        'types': ['mikrotik_routeros', 'mikrotik_switchos'],
        'description': 'SOHO/SMB Networking'
    },
    'generic': {
        'name': '🔧 Generic/Other',
        'types': ['generic', 'generic_termserver'],
        'description': 'Universal Connection'
    },
    'microsoft': {
        'name': '🪟 Microsoft Windows Server',
        'types': ['windows_server', 'windows_server_2019', 'windows_server_2022'],
        'description': 'DNS Server, Active Directory, PowerShell'
    }
}

class VMwareConnection:
    """VMware vCenter/ESXi connection using PyVmomi"""
    
    def __init__(self, host, username, password, port=443):
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.service_instance = None
        self.content = None
    
    def connect(self):
        """Connect to VMware vCenter/ESXi"""
        if not PYVMOMI_AVAILABLE:
            raise Exception("PyVmomi not available. Install with: pip install pyvmomi")
        
        try:
            # Disable SSL verification for self-signed certificates
            context = ssl.create_default_context()
            context.check_hostname = False
            context.verify_mode = ssl.CERT_NONE
            
            # Connect to vCenter/ESXi
            # Try HTTPS first, then HTTP if it fails
            try:
                self.service_instance = SmartConnect(
                    host=self.host,
                    user=self.username,
                    pwd=self.password,
                    port=self.port,
                    sslContext=context
                )
            except Exception as ssl_error:
                if "SSL" in str(ssl_error) or "WRONG_VERSION_NUMBER" in str(ssl_error):
                    # Try HTTP connection (port 80 or custom port)
                    http_port = 80 if self.port == 443 else self.port
                    self.service_instance = SmartConnect(
                        host=self.host,
                        user=self.username,
                        pwd=self.password,
                        port=http_port,
                        sslContext=None  # No SSL for HTTP
                    )
                else:
                    raise ssl_error
            self.content = self.service_instance.RetrieveContent()
            return True
        except Exception as e:
            raise Exception(f"VMware connection failed: {str(e)}")
    
    def disconnect(self):
        """Disconnect from VMware"""
        if self.service_instance:
            Disconnect(self.service_instance)
            self.service_instance = None
            self.content = None
    
    def execute_command(self, command_type, **kwargs):
        """Execute VMware-specific commands"""
        if not self.content:
            raise Exception("Not connected to VMware")
        
        try:
            if command_type == "get_vms":
                return self._get_virtual_machines()
            elif command_type == "get_hosts":
                return self._get_hosts()
            elif command_type == "get_clusters":
                return self._get_clusters()
            elif command_type == "get_datastores":
                return self._get_datastores()
            elif command_type == "get_version":
                return self._get_version_info()
            elif command_type == "custom":
                return kwargs.get("result", "Custom command executed")
            else:
                return f"Unknown command type: {command_type}"
        except Exception as e:
            return f"Error executing command: {str(e)}"
    
    def _get_virtual_machines(self):
        """Get list of virtual machines"""
        container = self.content.rootFolder
        view_type = [vim.VirtualMachine]
        container_view = self.content.viewManager.CreateContainerView(container, view_type, True)
        
        vms_info = []
        for vm in container_view.view:
            vm_info = {
                'name': vm.name,
                'power_state': vm.runtime.powerState,
                'guest_os': vm.config.guestFullName if vm.config else 'Unknown',
                'cpu_count': vm.config.hardware.numCPU if vm.config else 0,
                'memory_mb': vm.config.hardware.memoryMB if vm.config else 0
            }
            vms_info.append(vm_info)
        
        container_view.Destroy()
        return f"Found {len(vms_info)} VMs:\n" + "\n".join([f"- {vm['name']} ({vm['power_state']})" for vm in vms_info])
    
    def _get_hosts(self):
        """Get list of ESXi hosts"""
        container = self.content.rootFolder
        view_type = [vim.HostSystem]
        container_view = self.content.viewManager.CreateContainerView(container, view_type, True)
        
        hosts_info = []
        for host in container_view.view:
            host_info = {
                'name': host.name,
                'connection_state': host.runtime.connectionState,
                'power_state': host.runtime.powerState
            }
            hosts_info.append(host_info)
        
        container_view.Destroy()
        return f"Found {len(hosts_info)} hosts:\n" + "\n".join([f"- {h['name']} ({h['connection_state']})" for h in hosts_info])
    
    def _get_clusters(self):
        """Get list of clusters"""
        container = self.content.rootFolder
        view_type = [vim.ClusterComputeResource]
        container_view = self.content.viewManager.CreateContainerView(container, view_type, True)
        
        clusters_info = []
        for cluster in container_view.view:
            clusters_info.append(cluster.name)
        
        container_view.Destroy()
        return f"Found {len(clusters_info)} clusters:\n" + "\n".join([f"- {name}" for name in clusters_info])
    
    def _get_datastores(self):
        """Get list of datastores"""
        container = self.content.rootFolder
        view_type = [vim.Datastore]
        container_view = self.content.viewManager.CreateContainerView(container, view_type, True)
        
        datastores_info = []
        for ds in container_view.view:
            ds_info = {
                'name': ds.name,
                'capacity_gb': round(ds.summary.capacity / (1024**3), 2) if ds.summary else 0,
                'free_gb': round(ds.summary.freeSpace / (1024**3), 2) if ds.summary else 0
            }
            datastores_info.append(ds_info)
        
        container_view.Destroy()
        return f"Found {len(datastores_info)} datastores:\n" + "\n".join([f"- {ds['name']} ({ds['free_gb']}/{ds['capacity_gb']} GB free)" for ds in datastores_info])
    
    def _get_version_info(self):
        """Get vCenter/ESXi version information"""
        about = self.content.about
        return f"VMware {about.fullName}\nVersion: {about.version}\nBuild: {about.build}\nAPI Version: {about.apiVersion}"

# Simple Device Manager that actually works
class WorkingDeviceManager:
    def __init__(self):
        self.connections = {}
        self.command_history = []
        self.device_inventory_file = './dynamic_devices.json'
        self.device_backups = {}  # Store device backups for RAG indexing
        self.load_dynamic_devices()

        # Initialize RAG system
        self.rag_manager = None
        print(f"DEBUG: RAG_AVAILABLE = {RAG_AVAILABLE}")
        print(f"DEBUG: RAG_CONFIG enabled = {RAG_CONFIG.get('enabled', False)}")

        if RAG_AVAILABLE and RAG_CONFIG.get("enabled", False):
            try:
                print("DEBUG: Attempting to initialize RAG system...")
                rag_config = {
                    "embedding_model": RAG_CONFIG.get("embedding_model", "sentence-transformers/all-MiniLM-L6-v2"),
                    "chroma_persist_dir": RAG_CONFIG.get("chroma_persist_dir", "./chroma_db"),
                    "models_cache_dir": RAG_CONFIG.get("models_cache_dir", "./models"),
                    "top_k_results": RAG_CONFIG.get("top_k_results", 5),
                    "similarity_threshold": RAG_CONFIG.get("similarity_threshold", 0.7),
                    "use_deepseek": RAG_CONFIG.get("use_deepseek", False),
                    "use_claude": RAG_CONFIG.get("use_claude_for_queries", False),
                    "claude_api_key": CLAUDE_CONFIG.get("api_key"),
                    "claude_model": CLAUDE_CONFIG.get("model", "claude-opus-4-5-20251101"),
                    "deepseek_api_key": LLM_CONFIG.get("api_key"),
                    "deepseek_base_url": LLM_CONFIG.get("base_url", "https://api.deepseek.com/v1"),
                    "deepseek_model": LLM_CONFIG.get("model", "deepseek-chat"),
                    "fallback_to_ollama": RAG_CONFIG.get("fallback_to_ollama", True),
                    "ollama_url": RAG_CONFIG.get("ollama_url", "http://192.168.178.154:11434")
                }
                self.rag_manager = get_rag_manager(rag_config)
                print("✓ RAG System initialized successfully")
            except Exception as e:
                import traceback
                print(f"⚠ Failed to initialize RAG system: {e}")
                traceback.print_exc()
        else:
            print(f"DEBUG: RAG not initialized. RAG_AVAILABLE={RAG_AVAILABLE}, enabled={RAG_CONFIG.get('enabled', False)}")
    
    def load_dynamic_devices(self):
        """Load dynamically added devices"""
        try:
            # Load from session state first
            if hasattr(st.session_state, 'custom_devices'):
                DEVICE_INVENTORY.update(st.session_state.custom_devices)
            
            # Try to load from file if it exists
            if os.path.exists(self.device_inventory_file):
                with open(self.device_inventory_file, 'r') as f:
                    dynamic_devices = json.load(f)
                    DEVICE_INVENTORY.update(dynamic_devices)
        except Exception as e:
            print(f"Error loading dynamic devices: {e}")
    
    def save_dynamic_devices(self):
        """Save dynamically added devices"""
        try:
            # Get only the dynamically added devices (not the default ones)
            default_devices = {"R1", "R2", "linux-server"}
            dynamic_devices = {k: v for k, v in DEVICE_INVENTORY.items() if k not in default_devices}
            
            # Store in session state instead of file if file access fails
            if not hasattr(st.session_state, 'custom_devices'):
                st.session_state.custom_devices = {}
            st.session_state.custom_devices.update(dynamic_devices)
            
            # Try to save to file, but don't fail if we can't
            try:
                with open(self.device_inventory_file, 'w') as f:
                    json.dump(dynamic_devices, f, indent=2)
            except PermissionError:
                # Just use session state storage
                pass
        except Exception as e:
            print(f"Error saving dynamic devices: {e}")
    
    def add_device(self, device_name: str, host: str, username: str, password: str, 
                   device_type: str, vendor: str = None, description: str = None, port: int = 22):
        """Add a new device to inventory"""
        try:
            if not description:
                vendor_info = COMPREHENSIVE_VENDORS.get(vendor, {})
                vendor_name = vendor_info.get('name', vendor.title() if vendor else 'Unknown')
                description = f"{vendor_name} Device - {device_name}"
            
            # Create device configuration
            device_config = {
                "host": host,
                "device_type": device_type,
                "username": username,
                "password": password,
                "port": port,
                "vendor": vendor,
                "description": description,
                "capabilities": ["networking", "management"]
            }
            
            # Add template defaults if available
            if device_type in DEVICE_TEMPLATES:
                device_config.update(DEVICE_TEMPLATES[device_type])
            
            # Add to inventory
            DEVICE_INVENTORY[device_name] = device_config
            
            # Save to file
            self.save_dynamic_devices()
            
            return True, f"Device {device_name} added successfully as {vendor.upper()} {device_type}"
            
        except Exception as e:
            return False, f"Error adding device: {str(e)}"
    
    def delete_device(self, device_name: str):
        """Delete a device from inventory"""
        try:
            if device_name in DEVICE_INVENTORY:
                # Don't delete default devices
                default_devices = {"R1", "R2", "linux-server"}
                if device_name in default_devices:
                    return False, f"Cannot delete default device {device_name}"
                
                # Disconnect if connected
                if device_name in self.connections:
                    self.connections[device_name].disconnect()
                    del self.connections[device_name]
                
                # Remove from inventory
                del DEVICE_INVENTORY[device_name]
                
                # Save changes
                self.save_dynamic_devices()
                
                return True, f"Device {device_name} deleted successfully"
            else:
                return False, f"Device {device_name} not found"
        except Exception as e:
            return False, f"Error deleting device: {str(e)}"
    
    def execute_on_multiple_devices(self, device_names: List[str], command: str):
        """Execute command on multiple devices simultaneously"""
        results = {}
        
        for device_name in device_names:
            try:
                result = self.execute_command(device_name, command)
                results[device_name] = result
            except Exception as e:
                results[device_name] = {
                    'success': False,
                    'output': '',
                    'error': f"Execution failed: {str(e)}",
                    'execution_time': 0
                }
        
        return results
    
    def call_ai_api(self, prompt: str) -> str:
        """Call AI API for command generation"""
        try:
            url = f"{LLM_CONFIG['base_url']}/chat/completions"
            headers = {
                "Authorization": f"Bearer {LLM_CONFIG['api_key']}",
                "Content-Type": "application/json"
            }
            payload = {
                "model": LLM_CONFIG["model"],
                "messages": [{"role": "user", "content": prompt}],
                "temperature": 0.1,
                "max_tokens": 1200,
                "stream": False
            }
            
            response = requests.post(url, json=payload, headers=headers, timeout=30)
            response.raise_for_status()
            result = response.json()
            return result.get("choices", [{}])[0].get("message", {}).get("content", "No response")
        except Exception as e:
            return f"AI Error: {str(e)}"
    
    def translate_output_to_human(self, command_output: str, original_command: str, device_name: str) -> str:
        """Translate technical command output to human-readable format"""
        try:
            device_config = get_device_config(device_name)
            device_type = device_config.get('device_type', 'unknown')
            vendor = device_config.get('vendor', 'unknown')
            
            prompt = f"""You are an expert network engineer explaining technical output to a non-technical person. 
            
TASK: Translate this technical command output into simple, easy-to-understand language.

DEVICE: {device_name} ({vendor.upper()} {device_type})
COMMAND EXECUTED: {original_command}
TECHNICAL OUTPUT:
{command_output}

TRANSLATION RULES:
1. Use simple, everyday language
2. Explain what each important piece of information means
3. Avoid technical jargon
4. Focus on the most important information
5. Make it conversational and friendly
6. Keep it concise but informative

EXAMPLES:
Technical: "Cisco IOS Software, Version 15.2(4)M5.3"
Human: "This is a Cisco router running software version 15.2. Think of it like the operating system version on your computer."

Technical: "Interface Ethernet0/0, IP-Address 192.168.1.1, Status up"
Human: "Network port Ethernet0/0 is working properly and has IP address 192.168.1.1 (this is like the device's address on the network)."

Technical: "Load average: 0.15, 0.10, 0.08"
Human: "The server is not very busy right now - it's only using about 15% of its processing power."

Please translate the above technical output into human-friendly language:"""

            human_translation = self.call_ai_api(prompt)
            return human_translation
        except Exception as e:
            return f"Translation Error: {str(e)}"
    
    def generate_commands(self, user_input: str, device_name: str) -> List[str]:
        """Generate commands using AI or fallback"""
        try:
            # Check both default inventory and session state
            device_config = None
            if device_name in DEVICE_INVENTORY:
                device_config = DEVICE_INVENTORY[device_name]
            elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
                device_config = st.session_state.custom_devices[device_name]
            
            if not device_config:
                return self.get_fallback_commands(user_input, device_name)
                
            device_type = device_config.get('device_type', 'unknown')
            vendor = device_config.get('vendor', 'unknown')
            device_description = device_config.get('description', 'Unknown Device')

            # ========== ROUTE TO CLAUDE OPUS FOR WINDOWS DNS ==========
            if vendor == 'microsoft' and device_type in ['windows_server', 'windows_server_2019', 'windows_server_2022']:
                from windows_dns_ai import WindowsDNSCommandGenerator

                dns_generator = WindowsDNSCommandGenerator()

                # Get RAG context if available
                device_context = None
                if self.rag_manager:
                    try:
                        context_query = self.rag_manager.query(
                            question=f"What is the current DNS configuration on {device_name}?",
                            device_filter=[device_name]
                        )
                        if context_query.get('success'):
                            device_context = context_query.get('answer', '')
                    except Exception as e:
                        print(f"RAG context retrieval error: {e}")

                commands = dns_generator.generate_dns_commands(
                    user_request=user_input,
                    device_name=device_name,
                    device_context=device_context
                )

                return commands

            # Create vendor and device-specific prompt
            if device_type == 'paloalto_panos':
                # MANDATORY TEMPLATE FOR PALO ALTO
                prompt = f"""You are a Palo Alto PAN-OS expert. Generate commands using THIS EXACT TEMPLATE:

MANDATORY TEMPLATE FOR FIREWALL RULES:
configure
set service tcp-PORT protocol tcp port PORT
set rulebase security rules "allow_SOURCE_to_DEST_portPORT" from any to any source SOURCE_IP destination DEST_IP application any service tcp-PORT action allow
set rulebase security rules "allow_SOURCE_to_DEST_portPORT" log-end yes
commit
exit

REPLACEMENT RULES:
- Replace PORT with port number (e.g., 445, 8443, 10443)
- Replace SOURCE_IP with source IP (e.g., 20.10.10.10)
- Replace DEST_IP with destination IP (e.g., 40.40.40.40)
- Replace SOURCE with source IP using underscores (e.g., 20_10_10_10)
- Replace DEST with destination IP using underscores (e.g., 40_40_40_40)
- Service name format: tcp-PORT (e.g., tcp-445, tcp-8443)
- Rule name format: allow_SOURCE_to_DEST_portPORT (NO SPACES!)
- ALWAYS use "any" for zones (NEVER trust, untrust, dmz)
- Service creation MUST be BEFORE rule
- ALL rule parameters in ONE LINE

USER REQUEST: {user_input}

Generate commands following the EXACT template above."""
            else:
                prompt = f"""You are an expert {vendor.upper()} engineer. Convert this human instruction into EXACT {device_type} commands.

HUMAN INSTRUCTION: {user_input}
TARGET DEVICE: {device_name} ({device_description})
VENDOR: {vendor.upper()}
DEVICE OS: {device_type}

CRITICAL RULES:
1. ALWAYS translate natural language to correct {vendor.upper()} {device_type} commands
2. For show/display requests, use appropriate commands for {device_type}
3. For configuration requests, use proper {vendor.upper()} syntax
4. Return ONLY commands, no explanations
5. One command per line

Convert this instruction: {user_input}"""

            ai_response = self.call_ai_api(prompt)
            
            # Parse AI response
            commands = []
            for line in ai_response.split('\n'):
                line = line.strip()
                if line and not line.startswith('#') and not line.startswith('```'):
                    if not any(skip in line.lower() for skip in ['explanation', 'note:', 'example:']):
                        commands.append(line)
            
            # Fallback if AI fails
            if not commands:
                commands = self.get_fallback_commands(user_input, device_name)
            
            return commands
        except:
            return self.get_fallback_commands(user_input, device_name)
    
    def get_fallback_commands(self, user_input: str, device_name: str = None) -> List[str]:
        """Fallback commands if AI fails"""
        user_lower = user_input.lower()
        
        # Get device type if device_name provided
        device_type = 'cisco_ios'  # default
        if device_name:
            # Check both default inventory and session state
            device_config = None
            if device_name in DEVICE_INVENTORY:
                device_config = DEVICE_INVENTORY[device_name]
            elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
                device_config = st.session_state.custom_devices[device_name]
            
            if device_config:
                device_type = device_config.get('device_type', 'cisco_ios')
        
        # Enhanced natural language recognition with device-specific commands
        if any(word in user_lower for word in ["version", "give me version", "get version"]):
            if device_type == 'linux':
                return ["uname -a && cat /etc/os-release"]
            elif device_type.startswith('cisco'):
                return ["show version"]
            elif device_type == 'paloalto_panos':
                return ["show system info"]
            elif device_type == 'fortinet_fortigate':
                return ["get system status"]
            elif device_type == 'f5_bigip':
                return ["show sys version"]
            elif device_type == 'juniper_junos':
                return ["show version"]
            else:
                return ["show version"]
                
        elif any(word in user_lower for word in ["interface", "interfaces", "show me interfaces"]):
            if device_type == 'linux':
                return ["ip addr show"]
            elif device_type.startswith('cisco'):
                return ["show ip interface brief"]
            elif device_type == 'paloalto_panos':
                return ["show interface all"]
            elif device_type == 'fortinet_fortigate':
                return ["get system interface"]
            else:
                return ["show ip interface brief"]
        else:
            # Default based on device type
            if device_type == 'linux':
                return ["uname -a"]
            else:
                return ["show version"]
    
    def connect_device(self, device_name: str):
        """Connect to device"""
        if device_name in self.connections:
            return True, f"Already connected to {device_name}"
        
        # Check both default inventory and session state
        config = None
        if device_name in DEVICE_INVENTORY:
            config = DEVICE_INVENTORY[device_name].copy()
        elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
            config = st.session_state.custom_devices[device_name].copy()
        
        if not config:
            return False, f"Device {device_name} not found"
        
        try:
            vendor = config.get('vendor', 'unknown')
            device_type = config.get('device_type', 'unknown')
            
            # Handle VMware devices with PyVmomi
            if vendor == 'vmware' and device_type in ['vcenter', 'esxi']:
                if not PYVMOMI_AVAILABLE:
                    return False, "PyVmomi not available. Install with: pip install pyvmomi"
                
                vmware_conn = VMwareConnection(
                    host=config['host'],
                    username=config['username'],
                    password=config['password'],
                    port=config.get('port', 443)
                )
                
                vmware_conn.connect()
                test_output = vmware_conn.execute_command('get_version')

                self.connections[device_name] = vmware_conn

                # Auto-index device in RAG system
                if self.rag_manager and RAG_CONFIG.get("auto_index_on_connect", True):
                    try:
                        # Collect device configuration data
                        device_output = {
                            "version": test_output,
                            "type": "vmware_info"
                        }

                        # Create backup entry
                        from datetime import datetime
                        backup_id = f"{device_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        self.device_backups[device_name] = type('Backup', (), {
                            'backup_id': backup_id,
                            'config_data': device_output,
                            'timestamp': datetime.now()
                        })()

                        # Index in RAG
                        index_result = self.rag_manager.index_device(
                            device_name=device_name,
                            device_type=device_type,
                            vendor=vendor,
                            device_output=device_output,
                            device_ip=config.get('host')
                        )

                        if index_result["success"]:
                            return True, f"Connected to VMware {device_name}, indexed {index_result['documents_added']} documents in RAG\n{test_output}"
                    except Exception as e:
                        print(f"Warning: RAG indexing failed: {e}")

                return True, f"Connected to VMware {device_name}\n{test_output}"

            # Handle Windows Server devices with WinRM
            elif vendor == 'microsoft' and device_type in ['windows_server', 'windows_server_2019', 'windows_server_2022']:
                from winrm_handler import WindowsServerConnection

                winrm_conn = WindowsServerConnection(
                    host=config['host'],
                    username=config['username'],
                    password=config['password'],
                    port=config.get('port', 5985)
                )

                winrm_conn.connect()
                test_output = winrm_conn.execute_powershell('Get-Service -Name DNS')

                self.connections[device_name] = winrm_conn

                # Auto-index in RAG system
                if self.rag_manager and RAG_CONFIG.get("auto_index_on_connect", True):
                    try:
                        print(f"RAG: Collecting DNS configuration from {device_name}...")

                        # Collect comprehensive DNS configuration
                        dns_output = {}
                        dns_commands = {
                            'dns_service': 'Get-Service -Name DNS',
                            'zones': 'Get-DnsServerZone | ConvertTo-Json',
                            'settings': 'Get-DnsServer | ConvertTo-Json',
                            'forwarders': 'Get-DnsServerForwarder | ConvertTo-Json',
                            'statistics': 'Get-DnsServerStatistics | ConvertTo-Json'
                        }

                        for key, cmd in dns_commands.items():
                            try:
                                result = winrm_conn.execute_powershell(cmd)
                                if result['exit_code'] == 0:
                                    dns_output[key] = result['stdout']
                                    print(f"  ✓ Collected: {key}")
                                else:
                                    print(f"  ⚠ Failed {key}: {result['stderr']}")
                            except Exception as e:
                                print(f"  ⚠ Error {key}: {e}")

                        # Create backup entry
                        from datetime import datetime
                        backup_id = f"{device_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        self.device_backups[device_name] = type('Backup', (), {
                            'backup_id': backup_id,
                            'config_data': dns_output,
                            'timestamp': datetime.now()
                        })()

                        # Index in RAG
                        index_result = self.rag_manager.index_device(
                            device_name=device_name,
                            device_type=device_type,
                            vendor=vendor,
                            device_output=dns_output,
                            device_ip=config.get('host')
                        )

                        if index_result["success"]:
                            return True, f"Connected to Windows Server {device_name}, indexed {index_result['documents_added']} DNS documents in RAG\nDNS Service: Running"
                    except Exception as e:
                        print(f"Warning: RAG indexing failed: {e}")

                return True, f"Connected to Windows Server {device_name}, DNS service verified"

            # Handle regular netmiko devices
            else:
                netmiko_config = {k: v for k, v in config.items() if k not in ['description', 'capabilities', 'vendor']}
                connection = ConnectHandler(**netmiko_config)
                
                # Test connection with device-appropriate command
                if device_type == 'linux':
                    test_output = connection.send_command('whoami', delay_factor=1)
                elif device_type.startswith('cisco'):
                    test_output = connection.send_command('show clock', delay_factor=1)
                elif device_type == 'paloalto_panos':
                    # Use send_command_timing for PAN-OS to avoid prompt pattern issues
                    test_output = connection.send_command_timing('show system info | match hostname', delay_factor=2)
                else:
                    test_output = connection.send_command('show clock', delay_factor=1)

                self.connections[device_name] = connection

                # Auto-index device in RAG system
                if self.rag_manager and RAG_CONFIG.get("auto_index_on_connect", True):
                    try:
                        # Collect comprehensive device configuration data
                        device_output = {}

                        print(f"RAG: Collecting comprehensive data from {device_name} ({device_type})...")

                        # Get comprehensive configuration based on device type
                        if device_type == 'paloalto_panos':
                            # Palo Alto comprehensive commands
                            commands = {
                                'show system info': 2,
                                'show running security-policy': 3,
                                'show config running': 4,
                                'show interface all': 2,
                                'show routing route': 2,
                                'show zone': 2,
                                'show nat-policy': 3,
                                'show address': 2,
                                'show service': 2
                            }
                            for cmd, delay in commands.items():
                                try:
                                    device_output[cmd] = connection.send_command_timing(cmd, delay_factor=delay)
                                    print(f"  ✓ Collected: {cmd}")
                                except Exception as e:
                                    print(f"  ⚠ Failed {cmd}: {e}")

                        elif device_type.startswith('cisco'):
                            # Cisco IOS/IOS-XE comprehensive commands
                            commands = {
                                'show version': 2,
                                'show running-config': 4,
                                'show ip interface brief': 2,
                                'show ip route': 2,
                                'show interfaces': 3,
                                'show vlan brief': 2,
                                'show cdp neighbors detail': 2,
                                'show inventory': 2,
                                'show access-lists': 2,
                                'show ip protocols': 2,
                                'show spanning-tree': 2
                            }
                            for cmd, delay in commands.items():
                                try:
                                    device_output[cmd] = connection.send_command(cmd, delay_factor=delay)
                                    print(f"  ✓ Collected: {cmd}")
                                except Exception as e:
                                    print(f"  ⚠ Failed {cmd}: {e}")

                        elif device_type == 'linux':
                            # Linux comprehensive commands
                            commands = {
                                'uname -a': 1,
                                'hostname': 1,
                                'ip addr': 1,
                                'ip route': 1,
                                'netstat -tulpn': 2,
                                'ss -tulpn': 2,
                                'df -h': 1,
                                'free -h': 1,
                                'lsblk': 1,
                                'systemctl list-units --type=service --state=running': 2,
                                'cat /etc/os-release': 1,
                                'uptime': 1,
                                'ps aux': 2
                            }
                            # Try iptables with sudo if credentials allow
                            if config.get('secret'):
                                commands['sudo iptables -L -n -v'] = 2

                            for cmd, delay in commands.items():
                                try:
                                    device_output[cmd] = connection.send_command(cmd, delay_factor=delay)
                                    print(f"  ✓ Collected: {cmd}")
                                except Exception as e:
                                    print(f"  ⚠ Failed {cmd}: {e}")

                        else:
                            # Generic device - try common commands
                            try:
                                device_output['show version'] = connection.send_command('show version', delay_factor=2)
                                print(f"  ✓ Collected: show version")
                            except:
                                pass
                            try:
                                device_output['show running-config'] = connection.send_command('show running-config', delay_factor=3)
                                print(f"  ✓ Collected: show running-config")
                            except:
                                pass

                        print(f"RAG: Collected {len(device_output)} command outputs from {device_name}")

                        # Create backup entry
                        from datetime import datetime
                        backup_id = f"{device_name}_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        self.device_backups[device_name] = type('Backup', (), {
                            'backup_id': backup_id,
                            'config_data': device_output,
                            'timestamp': datetime.now()
                        })()

                        # Index in RAG
                        index_result = self.rag_manager.index_device(
                            device_name=device_name,
                            device_type=device_type,
                            vendor=vendor,
                            device_output=device_output,
                            device_ip=config.get('host')
                        )

                        if index_result["success"]:
                            docs_added = index_result.get('documents_added', 0)
                            status = index_result.get('status', 'indexed')
                            if docs_added > 0:
                                return True, f"✓ Connected to {device_name}\n✓ RAG indexed {docs_added} documents ({status})\n→ Go to 'RAG Search' tab to query!"
                            else:
                                return True, f"✓ Connected to {device_name}\n⚠ No documents indexed (status: {status})"
                        else:
                            error = index_result.get('error', 'Unknown error')
                            return True, f"✓ Connected to {device_name}\n⚠ RAG indexing failed: {error}"
                    except Exception as e:
                        error_msg = str(e)
                        print(f"Warning: RAG indexing failed: {error_msg}")
                        import traceback
                        traceback.print_exc()
                        return True, f"✓ Connected to {device_name}\n⚠ RAG indexing error: {error_msg}"

                return True, f"✓ Connected to {device_name}\n⚠ RAG auto-indexing is disabled"
                
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def analyze_error_and_fix(self, error_output: str, original_command: str, device_name: str, device_type: str, vendor: str, user_intent: str) -> Dict[str, any]:
        """Use AI to analyze error and generate corrected command"""
        try:
            prompt = f"""You are an expert network engineer debugging command execution errors.

DEVICE INFORMATION:
- Device: {device_name}
- Type: {device_type}
- Vendor: {vendor}

USER'S ORIGINAL REQUEST:
{user_intent}

COMMAND THAT FAILED:
{original_command}

ERROR OUTPUT:
{error_output}

YOUR TASK:
1. Analyze WHY the command failed (wrong syntax, wrong mode, missing prerequisites, etc.)
2. Determine what the correct command should be
3. Provide the fixed command that will work

REASONING PROCESS:
- What mode is the device likely in?
- What is the correct syntax for this vendor?
- Are there any prerequisites needed?
- What does the error message tell us?

RESPONSE FORMAT (JSON):
{{
    "reasoning": "Step-by-step explanation of why it failed and how to fix it",
    "root_cause": "Brief description of the problem",
    "corrected_command": "The fixed command or list of commands",
    "confidence": "high/medium/low"
}}

Provide your analysis:"""

            response = self.call_ai_api(prompt)

            # Try to parse JSON response
            try:
                import json
                # Extract JSON from response if it's wrapped in text
                if "```json" in response:
                    json_start = response.find("```json") + 7
                    json_end = response.find("```", json_start)
                    response = response[json_start:json_end].strip()
                elif "```" in response:
                    json_start = response.find("```") + 3
                    json_end = response.find("```", json_start)
                    response = response[json_start:json_end].strip()

                analysis = json.loads(response)
                return analysis
            except:
                # If JSON parsing fails, return basic structure
                return {
                    "reasoning": response,
                    "root_cause": "Could not parse analysis",
                    "corrected_command": original_command,
                    "confidence": "low"
                }
        except Exception as e:
            return {
                "reasoning": f"Analysis failed: {str(e)}",
                "root_cause": "AI analysis error",
                "corrected_command": original_command,
                "confidence": "low"
            }

    def execute_with_reasoning_loop(self, device_name: str, commands, user_intent: str, max_retries: int = 5):
        """Execute commands with automatic error correction loop"""
        retry_count = 0
        current_commands = commands
        reasoning_history = []

        # Get device info
        device_config = None
        if device_name in DEVICE_INVENTORY:
            device_config = DEVICE_INVENTORY[device_name]
        elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
            device_config = st.session_state.custom_devices[device_name]

        device_type = device_config.get('device_type', 'unknown') if device_config else 'unknown'
        vendor = device_config.get('vendor', 'unknown') if device_config else 'unknown'

        while retry_count < max_retries:
            print(f"\n{'='*60}")
            print(f"REASONING LOOP - Attempt {retry_count + 1}/{max_retries}")
            print(f"{'='*60}")

            # Execute the command
            result = self.execute_command(device_name, current_commands)

            # Check if successful
            if result['success'] and result['error'] is None:
                # Check if output contains error indicators
                output_lower = result['output'].lower()
                error_indicators = ['error:', 'invalid', 'unknown command', 'syntax error', 'failed', '% ', 'not found', 'permission denied']

                has_error = any(indicator in output_lower for indicator in error_indicators)

                if not has_error:
                    print(f"✓ SUCCESS on attempt {retry_count + 1}")
                    result['reasoning_history'] = reasoning_history
                    result['attempts'] = retry_count + 1
                    result['final_status'] = 'success'
                    return result
                else:
                    print(f"⚠ Command executed but output contains errors")
                    error_output = result['output']
            else:
                print(f"✗ Command failed with error")
                error_output = result.get('error', 'Unknown error') or result.get('output', '')

            # Analyze the error and get correction
            print(f"\n🤔 Analyzing error...")
            analysis = self.analyze_error_and_fix(
                error_output=error_output,
                original_command=str(current_commands),
                device_name=device_name,
                device_type=device_type,
                vendor=vendor,
                user_intent=user_intent
            )

            reasoning_history.append({
                'attempt': retry_count + 1,
                'command': current_commands,
                'error': error_output[:500],  # Truncate long errors
                'analysis': analysis
            })

            print(f"\n💡 AI Reasoning:")
            print(f"   Root Cause: {analysis.get('root_cause', 'Unknown')}")
            print(f"   Confidence: {analysis.get('confidence', 'unknown')}")
            print(f"   Fix: {analysis.get('corrected_command', 'No fix suggested')[:100]}...")

            # Get corrected command
            corrected = analysis.get('corrected_command', '')
            if not corrected or corrected == str(current_commands):
                print(f"\n❌ No valid correction found. Stopping.")
                result['reasoning_history'] = reasoning_history
                result['attempts'] = retry_count + 1
                result['final_status'] = 'failed_no_correction'
                return result

            # Update command for next attempt
            current_commands = corrected
            retry_count += 1

            print(f"\n🔄 Retrying with corrected command...")

        # Max retries reached
        print(f"\n❌ Max retries ({max_retries}) reached. Task not completed.")
        result['reasoning_history'] = reasoning_history
        result['attempts'] = max_retries
        result['final_status'] = 'failed_max_retries'
        return result

    def execute_command(self, device_name: str, commands):
        """Execute commands and return result"""
        start_time = time.time()
        
        # Auto-translate natural language to commands if needed
        if isinstance(commands, str):
            # Get device config from inventory or session state
            device_config = None
            if device_name in DEVICE_INVENTORY:
                device_config = DEVICE_INVENTORY[device_name]
            elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
                device_config = st.session_state.custom_devices[device_name]
            
            device_type = device_config.get('device_type', 'unknown') if device_config else 'unknown'
            
            # Check if this looks like natural language
            vendor = device_config.get('vendor', 'unknown') if device_config else 'unknown'
            if device_type == 'linux' or vendor == 'vmware':
                linux_commands = ('ls', 'ps', 'cat', 'grep', 'awk', 'sed', 'top', 'df', 'free', 'ip', 'netstat', 'ss', 'uname', 'whoami', 'date', 'systemctl', 'sudo')
                vmware_commands = ('esxcli', 'vim-cmd', 'vsphere-client', 'vdcadmin', 'appliancesh', 'shell.set', 'vpxd_servicecfg')
                
                if not commands.strip().startswith(linux_commands + vmware_commands):
                    translated_commands = self.generate_commands(commands, device_name)
                    commands = translated_commands
            else:
                if not commands.strip().startswith(('show', 'configure', 'enable', 'disable', 'copy', 'get')):
                    translated_commands = self.generate_commands(commands, device_name)
                    commands = translated_commands
        
        # Ensure connection
        if device_name not in self.connections:
            success, message = self.connect_device(device_name)
            if not success:
                return {
                    'success': False,
                    'output': '',
                    'error': message,
                    'execution_time': time.time() - start_time
                }
        
        try:
            connection = self.connections[device_name]
            # Get device config from inventory or session state
            device_config = None
            if device_name in DEVICE_INVENTORY:
                device_config = DEVICE_INVENTORY[device_name]
            elif hasattr(st.session_state, 'custom_devices') and device_name in st.session_state.custom_devices:
                device_config = st.session_state.custom_devices[device_name]
            
            device_type = device_config.get('device_type', 'unknown') if device_config else 'unknown'
            vendor = device_config.get('vendor', 'unknown') if device_config else 'unknown'
            
            # Handle VMware commands
            if vendor == 'vmware' and isinstance(connection, VMwareConnection):
                if isinstance(commands, str):
                    # Parse VMware commands
                    output = self._execute_vmware_command(connection, commands)
                else:
                    # Multiple VMware commands
                    outputs = []
                    for cmd in commands:
                        cmd_output = self._execute_vmware_command(connection, cmd)
                        outputs.append(f"Command: {cmd}\n{cmd_output}\n" + "="*40)
                    output = "\n".join(outputs)

            # Handle Windows Server PowerShell commands
            elif vendor == 'microsoft':
                from winrm_handler import WindowsServerConnection
                if isinstance(connection, WindowsServerConnection):
                    if isinstance(commands, list):
                        outputs = []
                        for cmd in commands:
                            try:
                                result = connection.execute_powershell(cmd)
                                if result['exit_code'] == 0:
                                    outputs.append(f"Command: {cmd}\n{result['stdout']}\n" + "="*40)
                                else:
                                    outputs.append(f"Command: {cmd}\nError: {result['stderr']}\n" + "="*40)
                            except Exception as e:
                                outputs.append(f"Command: {cmd}\nException: {str(e)}\n" + "="*40)
                        output = "\n".join(outputs)
                    else:
                        # Single command
                        result = connection.execute_powershell(commands)
                        output = result['stdout'] if result['exit_code'] == 0 else f"Error: {result['stderr']}"
                else:
                    output = "Error: Not connected to Windows Server via WinRM"

            # Handle regular netmiko commands
            elif isinstance(commands, list):
                # Multiple commands
                if device_type == 'linux' or vendor == 'vmware':
                    outputs = []
                    for cmd in commands:
                        try:
                            # Use longer timeout and delay for VMware
                            delay = 3 if vendor == 'vmware' else 2
                            timeout = 60 if vendor == 'vmware' else 30
                            cmd_output = connection.send_command(cmd, delay_factor=delay, read_timeout=timeout)
                            outputs.append(f"Command: {cmd}\n{cmd_output}\n" + "="*40)
                        except Exception as e:
                            outputs.append(f"Command: {cmd}\nError: {str(e)}\n" + "="*40)
                    output = "\n".join(outputs)
                elif device_type.startswith('cisco'):
                    if any("configure" in cmd.lower() for cmd in commands):
                        output = connection.send_config_set(commands, delay_factor=3)
                    else:
                        outputs = []
                        for cmd in commands:
                            cmd_output = connection.send_command(cmd, delay_factor=2)
                            outputs.append(f"Command: {cmd}\n{cmd_output}\n" + "="*40)
                        output = "\n".join(outputs)
                elif device_type == 'paloalto_panos':
                    # Special handling for Palo Alto PAN-OS
                    outputs = []
                    for cmd in commands:
                        try:
                            # Skip comments and empty lines
                            if cmd.strip().startswith('!') or not cmd.strip():
                                continue

                            # Use config mode for configure command
                            if cmd.strip().lower() == 'configure':
                                cmd_output = connection.send_command_timing(cmd, delay_factor=3)
                            # Use commit with special handling
                            elif cmd.strip().lower() == 'commit':
                                cmd_output = connection.send_command(cmd, delay_factor=5, read_timeout=120, expect_string=r'[>#]')
                            # Exit command
                            elif cmd.strip().lower() == 'exit':
                                cmd_output = connection.send_command_timing(cmd, delay_factor=2)
                            # Regular commands
                            else:
                                cmd_output = connection.send_command_timing(cmd, delay_factor=3)

                            outputs.append(f"Command: {cmd}\n{cmd_output}\n" + "="*40)
                        except Exception as e:
                            outputs.append(f"Command: {cmd}\nError: {str(e)}\n" + "="*40)
                    output = "\n".join(outputs)
                else:
                    outputs = []
                    for cmd in commands:
                        cmd_output = connection.send_command(cmd, delay_factor=2)
                        outputs.append(f"Command: {cmd}\n{cmd_output}\n" + "="*40)
                    output = "\n".join(outputs)
            else:
                # Single command
                if device_type.startswith('cisco') and "configure" in commands.lower():
                    output = connection.send_config_set([commands], delay_factor=3)
                elif device_type == 'linux':
                    output = connection.send_command(commands, delay_factor=2)
                else:
                    output = connection.send_command(commands, delay_factor=2)
            
            result = {
                'success': True,
                'output': output,
                'error': None,
                'execution_time': time.time() - start_time,
                'commands': commands
            }
            
            # Store in history
            self.command_history.append({
                'device': device_name,
                'commands': commands,
                'result': result,
                'timestamp': datetime.now()
            })
            
            return result
            
        except Exception as e:
            result = {
                'success': False,
                'output': '',
                'error': str(e),
                'execution_time': time.time() - start_time,
                'commands': commands
            }
            
            self.command_history.append({
                'device': device_name,
                'commands': commands,
                'result': result,
                'timestamp': datetime.now()
            })
            
            return result
    
    def _execute_vmware_command(self, connection: VMwareConnection, command: str):
        """Execute VMware-specific commands"""
        command_lower = command.strip().lower()

        # Translate PowerCLI commands to natural language
        if 'get-vm' in command_lower:
            command_lower = 'list vms'
        elif 'get-vmhost' in command_lower:
            command_lower = 'list hosts'
        elif 'get-cluster' in command_lower:
            command_lower = 'list clusters'
        elif 'get-datastore' in command_lower:
            command_lower = 'list datastores'

        # Map common requests to VMware API calls
        if "vm" in command_lower and ("list" in command_lower or "show" in command_lower or "get" in command_lower):
            return connection.execute_command("get_vms")
        elif "host" in command_lower and ("list" in command_lower or "show" in command_lower or "get" in command_lower):
            return connection.execute_command("get_hosts")
        elif "cluster" in command_lower and ("list" in command_lower or "show" in command_lower or "get" in command_lower):
            return connection.execute_command("get_clusters")
        elif "datastore" in command_lower and ("list" in command_lower or "show" in command_lower or "get" in command_lower):
            return connection.execute_command("get_datastores")
        elif "version" in command_lower:
            return connection.execute_command("get_version")
        elif "status" in command_lower or "health" in command_lower:
            # Get overall status
            vms = connection.execute_command("get_vms")
            hosts = connection.execute_command("get_hosts")
            return f"=== vCenter Status ===\n{hosts}\n\n{vms}"
        else:
            # For unknown commands, provide help
            return """Available VMware commands:
            - list vms / show vms / get vms / Get-VM
            - list hosts / show hosts / get hosts / Get-VMHost
            - list clusters / show clusters / get clusters / Get-Cluster
            - list datastores / show datastores / get datastores / Get-Datastore
            - version / show version
            - status / health

            Example: 'list vms' or 'Get-VM' or 'show version'"""

# Initialize session state
if 'device_manager' not in st.session_state:
    st.session_state.device_manager = WorkingDeviceManager()

# Page config
st.set_page_config(
    page_title="Interact 1.0",
    page_icon="⚡",
    layout="wide"
)

# Header
st.title("⚡ Interact 1.0")
st.markdown("*AI-Powered Network Management Interface*")

# Create tabs
tab1, tab2, tab3, tab4 = st.tabs(["💻 Command Interface", "🔧 Device Management", "📜 History", "🔍 RAG Search"])

with tab1:
    # RAG System Status Banner
    if hasattr(st.session_state.device_manager, 'rag_manager') and st.session_state.device_manager.rag_manager is not None:
        col_rag1, col_rag2, col_rag3 = st.columns([2, 1, 1])
        with col_rag1:
            st.success("✅ RAG System Active - Devices will be auto-indexed on connection")
        with col_rag2:
            try:
                status = st.session_state.device_manager.rag_manager.get_status()
                st.metric("Indexed Devices", status.get("indexed_devices", 0))
            except:
                st.metric("Indexed Devices", "...")
        with col_rag3:
            if st.button("🔍 Go to RAG Search"):
                st.switch_page = "RAG Search"
        st.divider()
    else:
        st.info("ℹ️ RAG system not initialized. Device configurations will still be backed up locally.")
        st.divider()

    # Main interface
    col1, col2 = st.columns([1, 3])

    with col1:
        st.subheader("📱 Device")

        # Device selection
        device_names = list(DEVICE_INVENTORY.keys())
        selected_device = st.selectbox("Select device:", device_names, key="device_select")

        if selected_device:
            device_info = DEVICE_INVENTORY[selected_device]
            vendor = device_info.get('vendor', 'unknown')
            device_type = device_info.get('device_type', 'unknown')

            # Show vendor info with icon
            vendor_info = COMPREHENSIVE_VENDORS.get(vendor, {'name': vendor.title(), 'description': 'Unknown'})
            st.info(f"**{vendor_info['name']}**")
            st.info(f"**{device_type}**")
            st.info(f"**{device_info.get('host', 'unknown')}**")

            # Connection status - Auto-connect if not connected
            is_connected = selected_device in st.session_state.device_manager.connections

            # Initialize connection tracking in session state
            if 'connection_attempts' not in st.session_state:
                st.session_state.connection_attempts = {}

            if is_connected:
                st.success("🟢 Connected")
            else:
                # Auto-connect on device selection
                if selected_device not in st.session_state.connection_attempts:
                    st.session_state.connection_attempts[selected_device] = True
                    with st.spinner(f"🔌 Connecting to {selected_device}..."):
                        success, message = st.session_state.device_manager.connect_device(selected_device)
                        if success:
                            st.success(message)
                            st.rerun()
                        else:
                            st.error(f"🔴 Connection failed: {message}")
                            # Allow retry by removing from attempts
                            del st.session_state.connection_attempts[selected_device]
                else:
                    st.error("🔴 Disconnected")

    with col2:
        st.subheader("💻 Command Interface")
        
        # Command input
        user_input = st.text_area(
            "🗣️ Tell me what you want (in plain English):",
            placeholder="Natural Language Examples:\n- give me version of device\n- show me interfaces\n- get routing table\n- what's the current time\n- configure ospf with all interfaces",
            height=100,
            key="command_input"
        )
        
        # Options
        col2a, col2b, col2c, col2d = st.columns(4)
        with col2a:
            use_ai = st.checkbox("🤖 Use AI", value=True, help="Generate commands with AI")
        with col2b:
            auto_execute = st.checkbox("⚡ Auto Execute", value=True, help="Execute immediately")
        with col2c:
            translate_output = st.checkbox("🗣️ Human Explanation", value=False, help="Translate technical output to plain English")
        with col2d:
            use_reasoning_loop = st.checkbox("🔄 Auto-Fix Errors", value=False, help="Automatically retry failed commands with AI corrections (up to 5 attempts)")
        
        # Execute button
        if st.button("🚀 EXECUTE", type="primary", key="execute_btn"):
            if not user_input.strip():
                st.error("❌ Please enter a command")
            elif not selected_device:
                st.error("❌ Please select a device")
            else:
                # Generate commands
                if use_ai:
                    with st.spinner("🤖 Translating instruction..."):
                        commands = st.session_state.device_manager.generate_commands(user_input, selected_device)
                    
                    st.subheader("🤖 AI Translation:")
                    st.info(f"**Human:** {user_input}")
                    st.success(f"**Commands:** {', '.join(commands)}")
                    for i, cmd in enumerate(commands, 1):
                        st.code(f"{i}. {cmd}")
                    
                    if auto_execute:
                        execute_commands = commands
                    else:
                        if st.button("✅ Execute These Commands", key="confirm_execute"):
                            execute_commands = commands
                        else:
                            execute_commands = None
                else:
                    # Use input as-is
                    if '\n' in user_input:
                        execute_commands = [cmd.strip() for cmd in user_input.split('\n') if cmd.strip()]
                    else:
                        execute_commands = user_input.strip()
                
                # Execute commands
                if 'execute_commands' in locals() and execute_commands:
                    # Use reasoning loop if enabled
                    if use_reasoning_loop:
                        with st.spinner(f"🔄 Executing with auto-fix enabled (max 5 retries)..."):
                            result = st.session_state.device_manager.execute_with_reasoning_loop(
                                device_name=selected_device,
                                commands=execute_commands,
                                user_intent=user_input
                            )
                    else:
                        with st.spinner(f"⚡ Executing on {selected_device}..."):
                            result = st.session_state.device_manager.execute_command(selected_device, execute_commands)
                    
                    # Show results
                    st.markdown("---")
                    if result['success']:
                        st.success(f"✅ SUCCESS - Executed in {result['execution_time']:.2f}s")
                        
                        # Show output
                        if result['output'] and result['output'].strip():
                            st.subheader("📊 COMMAND OUTPUT:")
                            
                            # Show human translation if requested
                            if translate_output:
                                with st.spinner("🗣️ Translating to human language..."):
                                    executed_commands = result.get('commands', execute_commands)
                                    if isinstance(executed_commands, list):
                                        command_context = ", ".join(executed_commands)
                                    else:
                                        command_context = str(executed_commands)
                                    
                                    human_explanation = st.session_state.device_manager.translate_output_to_human(
                                        result['output'], 
                                        command_context, 
                                        selected_device
                                    )
                                
                                # Display human explanation
                                st.subheader("🗣️ HUMAN EXPLANATION:")
                                st.info(human_explanation)
                                
                                # Show technical output in an expander
                                with st.expander("🔧 Technical Details (Click to expand)"):
                                    st.text_area(
                                        "Raw Technical Output:",
                                        value=result['output'],
                                        height=300,
                                        key=f"technical_output_{len(st.session_state.device_manager.command_history)}"
                                    )
                            else:
                                # Show technical output normally
                                st.text_area(
                                    "Output:",
                                    value=result['output'],
                                    height=400,
                                    key=f"output_{len(st.session_state.device_manager.command_history)}"
                                )
                            
                            # Download option
                            st.download_button(
                                "💾 Download Output",
                                data=result['output'],
                                file_name=f"{selected_device}_{datetime.now().strftime('%H%M%S')}.txt",
                                mime="text/plain"
                            )
                        else:
                            st.info("✅ Commands executed successfully (no output returned)")
                    else:
                        st.error(f"❌ EXECUTION FAILED")
                        st.error(f"**Error:** {result['error']}")
                        
                        # Show attempted commands
                        st.subheader("🔧 Attempted Commands:")
                        if isinstance(result['commands'], list):
                            for cmd in result['commands']:
                                st.code(cmd)
                        else:
                            st.code(result['commands'])

                    # Display reasoning history if reasoning loop was used
                    if use_reasoning_loop and result.get('reasoning_history'):
                        st.markdown("---")
                        st.subheader("🧠 AI Reasoning & Auto-Fix History")

                        reasoning_history = result['reasoning_history']
                        attempts = result.get('attempts', len(reasoning_history))
                        final_status = result.get('final_status', 'unknown')

                        # Summary metrics
                        col1, col2, col3 = st.columns(3)
                        with col1:
                            st.metric("Total Attempts", attempts)
                        with col2:
                            status_emoji = "✅" if result['success'] else "❌"
                            status_text = "Success" if result['success'] else "Failed"
                            st.metric("Final Status", f"{status_emoji} {status_text}")
                        with col3:
                            if final_status == 'success':
                                st.metric("Resolution", "Fixed ✅")
                            elif final_status == 'failed_max_retries':
                                st.metric("Resolution", "Max Retries")
                            elif final_status == 'failed_no_correction':
                                st.metric("Resolution", "No Fix Found")

                        # Show each attempt
                        for idx, attempt_data in enumerate(reasoning_history, 1):
                            with st.expander(f"🔄 Attempt {idx} - {attempt_data['analysis'].get('root_cause', 'Unknown error')}", expanded=(idx == 1)):
                                col1, col2 = st.columns([1, 1])

                                with col1:
                                    st.markdown("**❌ Command That Failed:**")
                                    failed_cmd = attempt_data.get('command', 'Unknown')
                                    if isinstance(failed_cmd, list):
                                        for cmd in failed_cmd:
                                            st.code(cmd)
                                    else:
                                        st.code(failed_cmd)

                                    st.markdown("**📋 Error Output:**")
                                    st.text_area(
                                        "Error:",
                                        value=attempt_data.get('error', 'No error output'),
                                        height=150,
                                        key=f"error_{idx}",
                                        disabled=True
                                    )

                                with col2:
                                    analysis = attempt_data['analysis']

                                    st.markdown("**🧠 AI Analysis:**")
                                    st.info(analysis.get('reasoning', 'No reasoning provided'))

                                    st.markdown(f"**🎯 Root Cause:** {analysis.get('root_cause', 'Unknown')}")

                                    confidence = analysis.get('confidence', 'unknown')
                                    confidence_color = {
                                        'high': '🟢',
                                        'medium': '🟡',
                                        'low': '🔴'
                                    }.get(confidence.lower(), '⚪')
                                    st.markdown(f"**{confidence_color} Confidence:** {confidence.upper()}")

                                    st.markdown("**✅ Corrected Command:**")
                                    corrected = analysis.get('corrected_command', 'None')
                                    if isinstance(corrected, list):
                                        for cmd in corrected:
                                            st.code(cmd)
                                    else:
                                        st.code(corrected)

                        # Show final resolution
                        if result['success']:
                            st.success(f"✅ **Successfully resolved after {attempts} attempt(s)!**")
                        elif final_status == 'failed_max_retries':
                            st.error(f"❌ **Failed to resolve after {attempts} attempts (max retries reached)**")
                        elif final_status == 'failed_no_correction':
                            st.error(f"❌ **AI could not suggest a valid correction**")

with tab2:
    st.header("🔧 Device Management")
    
    # Device management sections
    col1, col2 = st.columns([1, 1])
    
    with col1:
        st.subheader("➕ Add New Device")
        
        with st.form("add_device_form"):
            # Basic device information
            device_name = st.text_input("Device Name", placeholder="e.g., FW01, SW01, SRV01")
            device_host = st.text_input("Host/IP Address", placeholder="e.g., 192.168.1.1")
            
            # Vendor selection
            vendor_options = list(COMPREHENSIVE_VENDORS.keys())
            vendor_display = []
            vendor_mapping = {}
            
            for vendor in vendor_options:
                vendor_info = COMPREHENSIVE_VENDORS[vendor]
                display_name = f"{vendor_info['name']} - {vendor_info['description']}"
                vendor_display.append(display_name)
                vendor_mapping[display_name] = vendor
            
            selected_vendor_display = st.selectbox(
                "Vendor/Platform",
                vendor_display,
                help="Select the vendor/platform for this device"
            )
            
            vendor = vendor_mapping[selected_vendor_display]
            
            # Device type based on vendor
            vendor_info = COMPREHENSIVE_VENDORS[vendor]
            device_type = st.selectbox(
                "Device Type",
                vendor_info['types'],
                help=f"Specific device type for {vendor_info['name']}"
            )
            
            # Show vendor information
            st.info(f"**Selected:** {vendor_info['name']}\n**Types Available:** {len(vendor_info['types'])}\n**Description:** {vendor_info['description']}")
            
            # Connection settings
            st.write("**Connection Settings:**")
            username = st.text_input("Username", value="admin")
            password = st.text_input("Password", type="password")
            
            # Set default port based on vendor
            if vendor == 'vmware':
                default_port = 443
            elif vendor == 'microsoft':
                default_port = 5985  # WinRM HTTP
            else:
                default_port = 22

            port = st.number_input("Port", value=default_port, min_value=1, max_value=65535)

            # Show port hints
            if vendor == 'vmware':
                st.caption("💡 VMware vCenter typically uses port 443 (HTTPS) or 80 (HTTP)")
            elif vendor == 'microsoft':
                st.caption("💡 Windows Server WinRM uses port 5985 (HTTP) or 5986 (HTTPS)")
            
            # Optional settings
            with st.expander("Advanced Settings"):
                description = st.text_area("Description", placeholder="Optional description for this device")
            
            # Submit button
            submitted = st.form_submit_button("➕ Add Device", type="primary")
            
            if submitted:
                if device_name and device_host and username and password:
                    success, message = st.session_state.device_manager.add_device(
                        device_name, device_host, username, password, device_type, vendor, description, port
                    )
                    if success:
                        st.success(message)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.error("Please fill in all required fields")
    
    with col2:
        st.subheader("📋 Current Devices")
        
        # Show all devices
        for device_name, config in DEVICE_INVENTORY.items():
            vendor = config.get('vendor', 'unknown')
            device_type = config.get('device_type', 'unknown')
            host = config.get('host', 'unknown')
            
            # Get vendor info
            vendor_info = COMPREHENSIVE_VENDORS.get(vendor, {'name': vendor.title(), 'description': 'Unknown'})
            
            with st.container():
                col_a, col_b, col_c = st.columns([3, 1, 1])
                
                with col_a:
                    st.write(f"**{device_name}**")
                    st.write(f"{vendor_info['name']}")
                    st.write(f"🌐 {host} ({device_type})")
                
                with col_b:
                    # Connection status
                    is_connected = device_name in st.session_state.device_manager.connections
                    if is_connected:
                        st.success("🟢")
                    else:
                        st.error("🔴")
                
                with col_c:
                    # Delete button for non-default devices
                    default_devices = {"R1", "R2", "linux-server"}
                    if device_name not in default_devices:
                        if st.button("🗑️", key=f"delete_{device_name}", help="Delete device"):
                            success, message = st.session_state.device_manager.delete_device(device_name)
                            if success:
                                st.success(message)
                                st.rerun()
                            else:
                                st.error(message)
            
            st.divider()
    
    # Vendor information section
    st.subheader("🎯 Available Vendors")
    
    # Display vendor information in columns
    cols = st.columns(3)
    for i, (vendor_key, vendor_info) in enumerate(COMPREHENSIVE_VENDORS.items()):
        with cols[i % 3]:
            st.write(f"**{vendor_info['name']}**")
            st.write(f"📋 {len(vendor_info['types'])} device types")
            st.write(f"📝 {vendor_info['description']}")
            
            # Show device types
            with st.expander(f"Show {vendor_key.upper()} types"):
                for device_type in vendor_info['types']:
                    st.write(f"• {device_type}")
    
    # Export/Import configuration
    st.subheader("💾 Configuration Management")
    
    col1, col2 = st.columns(2)
    
    with col1:
        if st.button("📤 Export Device Configuration"):
            # Create export data
            export_data = {
                'devices': dict(DEVICE_INVENTORY),
                'export_timestamp': datetime.now().isoformat()
            }
            
            # Convert to JSON
            config_json = json.dumps(export_data, indent=2)
            
            st.download_button(
                label="💾 Download Configuration",
                data=config_json,
                file_name=f"device_config_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json",
                mime="application/json"
            )
    
    with col2:
        uploaded_file = st.file_uploader("📤 Import Device Configuration", type=['json'])
        if uploaded_file is not None:
            try:
                import_data = json.load(uploaded_file)
                
                if 'devices' in import_data:
                    imported_count = 0
                    for device_name, config in import_data['devices'].items():
                        if device_name not in DEVICE_INVENTORY:
                            DEVICE_INVENTORY[device_name] = config
                            imported_count += 1
                    
                    if imported_count > 0:
                        st.session_state.device_manager.save_dynamic_devices()
                        st.success(f"✅ Imported {imported_count} devices successfully!")
                        st.rerun()
                    else:
                        st.info("No new devices to import")
                else:
                    st.error("Invalid configuration file format")
                    
            except Exception as e:
                st.error(f"Failed to import configuration: {str(e)}")

with tab3:
    st.header("📜 Command History")
    
    # Command History
    if st.session_state.device_manager.command_history:
        # Show last 10 commands
        for entry in st.session_state.device_manager.command_history[-10:]:
            status = "✅" if entry['result']['success'] else "❌"
            with st.expander(f"{status} {entry['device']} - {entry['timestamp'].strftime('%H:%M:%S')}"):
                st.write(f"**Commands:** {entry['commands']}")
                st.write(f"**Success:** {entry['result']['success']}")
                st.write(f"**Time:** {entry['result']['execution_time']:.2f}s")
                
                if entry['result']['success'] and entry['result']['output']:
                    st.text_area(
                        "Output:",
                        value=entry['result']['output'],
                        height=150,
                        key=f"history_{entry['timestamp'].timestamp()}"
                    )
    else:
        st.info("No command history yet. Execute some commands to see history here.")

with tab4:
    st.header("🔍 RAG-Powered Configuration Search")
    st.markdown("*Intelligent semantic search across all indexed device configurations*")

    # Check if RAG is available
    if not hasattr(st.session_state.device_manager, 'rag_manager') or st.session_state.device_manager.rag_manager is None:
        st.warning("⚠ RAG system is not available. Please ensure RAG dependencies are installed.")
        st.code("pip install chromadb sentence-transformers torch transformers", language="bash")
        st.info("RAG system is configured to use DeepSeek for intelligent query responses")
    else:
        rag_manager = st.session_state.device_manager.rag_manager

        # System Status
        st.subheader("📊 System Status")

        try:
            status = rag_manager.get_status()

            col1, col2, col3, col4 = st.columns(4)

            with col1:
                # Show DeepSeek if it's the primary LLM, otherwise show Claude
                primary_llm = status.get("primary_llm", "None")
                if primary_llm == "DeepSeek":
                    deepseek_status = "🟢 Online" if status.get("deepseek_available") else "🔴 Offline"
                    st.metric("DeepSeek", deepseek_status)
                else:
                    claude_status = "🟢 Online" if status.get("claude_available") else "🔴 Offline"
                    st.metric("Claude Opus 4.5", claude_status)

            with col2:
                ollama_status = "🟢 Available" if status.get("ollama_available") else "🔴 Unavailable"
                st.metric("Ollama (Fallback)", ollama_status)

            with col3:
                st.metric("Indexed Devices", status.get("indexed_devices", 0))

            with col4:
                st.metric("Total Documents", status.get("total_documents", 0))

            # Show indexed devices
            if status.get("device_names"):
                with st.expander("📋 Indexed Devices"):
                    for device in status["device_names"]:
                        summary = rag_manager.get_device_summary(device)
                        st.write(f"**{device}**: {summary.get('total_documents', 0)} documents")
                        if summary.get('data_types'):
                            data_types_str = ", ".join([f"{dt} ({count})" for dt, count in summary['data_types'].items()])
                            st.caption(f"   └─ {data_types_str}")

        except Exception as e:
            st.error(f"Error getting RAG status: {str(e)}")

        st.divider()

        # Query Interface
        st.subheader("🔎 Search Configuration")

        # Device filter
        indexed_devices = rag_manager.list_devices()
        if indexed_devices:
            device_filter = st.multiselect(
                "Filter by Device (leave empty for all devices)",
                options=indexed_devices,
                default=[]
            )
        else:
            device_filter = []
            st.info("No devices indexed yet. Connect to devices to automatically index their configurations.")

        # Data type filter
        data_type_filter = st.selectbox(
            "Filter by Data Type (optional)",
            options=["All Types", "firewall_rule", "interface_config", "routing_config", "configuration", "nat_rule"],
            index=0
        )

        # Natural language query
        st.markdown("### Ask a Question")

        # Query examples
        with st.expander("💡 Example Queries"):
            st.markdown("""
            **Firewall Rules:**
            - Show me all rules from 10.10.10.0/24 to 20.20.20.0/24
            - Find all firewall rules allowing port 8443
            - What rules exist for IP address 10.10.10.10?
            - List all deny rules on PA01

            **Interface Configuration:**
            - Show all interfaces with IP 192.168.1.x
            - What interfaces are configured on R1?

            **Routing:**
            - Show me OSPF configuration
            - What static routes are configured?

            **General:**
            - Show me security policies for the trust zone
            - Find NAT rules translating 10.0.0.0/8
            """)

        user_query = st.text_area(
            "Enter your natural language query:",
            placeholder="Example: Show me all firewall rules from 10.10.10.0/24 to 20.20.20.0/24",
            height=100
        )

        # Search button
        col1, col2 = st.columns([1, 4])
        with col1:
            search_button = st.button("🔍 Search", type="primary", use_container_width=True)
        with col2:
            if st.button("🧪 Test RAG System", use_container_width=True):
                with st.spinner("Testing RAG system components..."):
                    test_results = rag_manager.test_system()

                st.subheader("Test Results")
                col1, col2, col3, col4 = st.columns(4)

                with col1:
                    status = "✅ PASS" if test_results.get("embeddings") else "❌ FAIL"
                    st.metric("Embeddings", status)

                with col2:
                    status = "✅ PASS" if test_results.get("chromadb") else "❌ FAIL"
                    st.metric("ChromaDB", status)

                with col3:
                    status = "✅ PASS" if test_results.get("claude") else "❌ FAIL"
                    st.metric("Claude", status)

                with col4:
                    status = "✅ PASS" if test_results.get("ollama") else "❌ FAIL"
                    st.metric("Ollama", status)

                if test_results.get("overall"):
                    st.success("✅ All systems operational!")
                else:
                    st.warning("⚠ Some components failed. Check individual test results above.")

        # Execute search
        if search_button and user_query:
            with st.spinner("🔍 Searching configurations with RAG..."):
                try:
                    # Prepare filters
                    device_filter_list = device_filter if device_filter else None
                    data_type = None if data_type_filter == "All Types" else data_type_filter

                    # Execute query
                    result = rag_manager.query(
                        question=user_query,
                        device_filter=device_filter_list,
                        data_type_filter=data_type
                    )

                    if result.get("success"):
                        # Show LLM used
                        llm_badge = f"**Generated by:** {result.get('llm_used', 'Unknown')}"
                        st.success(f"✅ Search completed! {llm_badge}")

                        # Show answer
                        st.markdown("### 📝 Answer")
                        st.markdown(result["answer"])

                        # Show extracted metadata
                        if result.get("extracted_metadata"):
                            with st.expander("🔍 Extracted Search Criteria"):
                                metadata = result["extracted_metadata"]
                                if metadata.get("ip_addresses") or metadata.get("ip_ranges"):
                                    st.write("**IP Addresses:**", metadata.get("ip_addresses", []) + metadata.get("ip_ranges", []))
                                if metadata.get("ports"):
                                    st.write("**Ports:**", metadata["ports"])
                                if metadata.get("protocols"):
                                    st.write("**Protocols:**", metadata["protocols"])
                                if metadata.get("actions"):
                                    st.write("**Actions:**", metadata["actions"])

                        # Show sources
                        if result.get("sources"):
                            st.markdown(f"### 📚 Sources ({result.get('num_sources', 0)} documents)")

                            for idx, source in enumerate(result["sources"], 1):
                                device_name = source.get("device_name", "Unknown")
                                data_type = source.get("data_type", "config")
                                extracted_at = source.get("extracted_at", "Unknown")

                                with st.expander(f"Source {idx}: {device_name} - {data_type}"):
                                    col1, col2 = st.columns(2)

                                    with col1:
                                        st.write(f"**Device:** {device_name}")
                                        st.write(f"**Type:** {source.get('device_type', 'Unknown')}")
                                        st.write(f"**Vendor:** {source.get('vendor', 'Unknown')}")

                                    with col2:
                                        st.write(f"**Data Type:** {data_type}")
                                        st.write(f"**Extracted:** {extracted_at[:19] if extracted_at != 'Unknown' else 'Unknown'}")

                                    # Show specific firewall rule details if available
                                    if data_type == "firewall_rule":
                                        st.markdown("**Firewall Rule Details:**")
                                        if source.get("rule_name"):
                                            st.write(f"• Rule: {source['rule_name']}")
                                        if source.get("source_ips"):
                                            st.write(f"• Source: {source['source_ips']}")
                                        if source.get("dest_ips"):
                                            st.write(f"• Destination: {source['dest_ips']}")
                                        if source.get("contains_ports"):
                                            st.write(f"• Ports: {source['contains_ports']}")
                                        if source.get("action"):
                                            st.write(f"• Action: {source['action']}")

                        else:
                            st.warning("No matching documents found in RAG system.")

                    else:
                        st.error(f"❌ Search failed: {result.get('error', 'Unknown error')}")

                except Exception as e:
                    st.error(f"Error during search: {str(e)}")
                    st.exception(e)

        elif search_button:
            st.warning("Please enter a search query.")

        # Manual indexing section
        st.divider()
        st.subheader("🔄 Manual Indexing")

        col1, col2 = st.columns(2)

        with col1:
            st.markdown("**Force Re-index Device**")
            st.caption("Re-index a device even if it hasn't changed")

            if indexed_devices:
                reindex_device = st.selectbox(
                    "Select device to re-index:",
                    options=indexed_devices,
                    key="reindex_device"
                )

                if st.button("🔄 Re-index Device"):
                    # Get device from backups
                    if reindex_device in st.session_state.device_manager.device_backups:
                        backup = st.session_state.device_manager.device_backups[reindex_device]

                        with st.spinner(f"Re-indexing {reindex_device}..."):
                            try:
                                # Get device config
                                from config import get_device_config
                                config = get_device_config(reindex_device)

                                result = rag_manager.index_device(
                                    device_name=reindex_device,
                                    device_type=backup.device_type,
                                    vendor=config.get("vendor", "unknown"),
                                    device_output=backup.config_data,
                                    device_ip=config.get("host", ""),
                                    force_reindex=True
                                )

                                if result["success"]:
                                    st.success(f"✅ Re-indexed {reindex_device}: {result['documents_added']} documents")
                                else:
                                    st.error(f"❌ Re-indexing failed: {result.get('error', 'Unknown')}")

                            except Exception as e:
                                st.error(f"Error: {str(e)}")
                    else:
                        st.warning(f"No backup available for {reindex_device}. Connect to device first.")

        with col2:
            st.markdown("**Delete Device Index**")
            st.caption("Remove all indexed data for a device")

            if indexed_devices:
                delete_device = st.selectbox(
                    "Select device to delete:",
                    options=indexed_devices,
                    key="delete_device"
                )

                if st.button("🗑️ Delete Index", type="secondary"):
                    if st.confirm("Are you sure? This will remove all indexed data for this device."):
                        with st.spinner(f"Deleting index for {delete_device}..."):
                            try:
                                success = rag_manager.delete_device(delete_device)

                                if success:
                                    st.success(f"✅ Deleted index for {delete_device}")
                                    st.rerun()
                                else:
                                    st.error("❌ Failed to delete index")

                            except Exception as e:
                                st.error(f"Error: {str(e)}")


