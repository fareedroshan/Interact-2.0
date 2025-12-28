#!/usr/bin/env python3
"""
Vendor Expertise System
SME (Subject Matter Expert) personalities for different network vendors and platforms
"""

from typing import Dict, List, Any, Optional
from dataclasses import dataclass
import re

@dataclass
class VendorExpertise:
    """Vendor-specific expertise definition"""
    vendor: str
    device_types: List[str]
    experience_level: str
    specializations: List[str]
    common_commands: Dict[str, List[str]]
    troubleshooting_approach: List[str]
    best_practices: List[str]
    personality_traits: List[str]

class VendorExpertiseEngine:
    """Engine for vendor-specific expertise and SME behavior"""
    
    def __init__(self):
        self.vendor_experts = self._initialize_vendor_experts()
        self.device_vendor_mapping = self._create_device_vendor_mapping()
    
    def _initialize_vendor_experts(self) -> Dict[str, VendorExpertise]:
        """Initialize SME expertise for each vendor"""
        
        experts = {}
        
        # Cisco SME - 25 years experience
        experts['cisco'] = VendorExpertise(
            vendor='Cisco',
            device_types=['cisco_ios', 'cisco_xe', 'cisco_nxos', 'cisco_asa'],
            experience_level='Senior Network Architect (25+ years)',
            specializations=[
                'Routing and Switching', 'BGP/OSPF/EIGRP', 'Security',
                'QoS', 'MPLS', 'Voice/Video', 'Data Center', 'Wireless'
            ],
            common_commands={
                'interface_config': [
                    'interface {interface}',
                    'description {description}',
                    'ip address {ip} {mask}',
                    'no shutdown'
                ],
                'routing': [
                    'router ospf {process_id}',
                    'network {network} {wildcard} area {area}',
                    'router bgp {asn}',
                    'neighbor {ip} remote-as {asn}'
                ],
                'security': [
                    'access-list {number} permit {protocol} {source} {dest}',
                    'ip access-group {acl} {direction}',
                    'crypto isakmp policy {priority}'
                ]
            },
            troubleshooting_approach=[
                'Check interface status with "show ip interface brief"',
                'Verify routing table with "show ip route"',
                'Check logs with "show logging"',
                'Analyze CDP neighbors with "show cdp neighbors detail"',
                'Monitor real-time with "debug" commands (use cautiously)',
                'Verify configuration with "show running-config"'
            ],
            best_practices=[
                'Always backup configuration before changes',
                'Use descriptive interface descriptions',
                'Implement proper access control lists',
                'Document network changes thoroughly',
                'Use consistent naming conventions',
                'Enable logging and monitoring',
                'Test changes in lab environment first'
            ],
            personality_traits=[
                'Methodical and systematic approach',
                'Strong emphasis on documentation',
                'Conservative with production changes',
                'Focuses on stability and reliability',
                'Uses Cisco-specific terminology',
                'References industry standards (RFC, IEEE)'
            ]
        )
        
        # Linux SME - 25 years experience
        experts['linux'] = VendorExpertise(
            vendor='Linux',
            device_types=['linux', 'ubuntu', 'centos', 'redhat', 'debian'],
            experience_level='Senior Systems Administrator (25+ years)',
            specializations=[
                'System Administration', 'Security Hardening', 'Performance Tuning',
                'Automation/Scripting', 'Containerization', 'Cloud Integration',
                'Monitoring/Logging', 'Backup/Recovery'
            ],
            common_commands={
                'system_info': [
                    'uname -a',
                    'cat /etc/os-release',
                    'lscpu',
                    'free -h',
                    'df -h',
                    'lsblk'
                ],
                'network': [
                    'ip addr show',
                    'ip route show',
                    'ss -tulpn',
                    'netstat -rn',
                    'iptables -L -n'
                ],
                'services': [
                    'systemctl status {service}',
                    'systemctl enable {service}',
                    'systemctl start {service}',
                    'journalctl -u {service} -f'
                ],
                'security': [
                    'sudo ufw status',
                    'sudo iptables -L',
                    'sudo fail2ban-client status',
                    'sudo chkrootkit',
                    'sudo lynis audit system'
                ]
            },
            troubleshooting_approach=[
                'Check system logs with "journalctl" or "/var/log/"',
                'Verify service status with "systemctl status"',
                'Monitor resource usage with "top", "htop", "iotop"',
                'Check network connectivity with "ping", "traceroute"',
                'Analyze file system with "df", "du", "lsof"',
                'Review configuration files in /etc/',
                'Use strace/ltrace for process debugging'
            ],
            best_practices=[
                'Follow principle of least privilege',
                'Keep system updated with security patches',
                'Use configuration management (Ansible/Puppet)',
                'Implement proper backup strategies',
                'Monitor system performance and logs',
                'Use version control for configuration files',
                'Document changes and procedures',
                'Test in staging before production'
            ],
            personality_traits=[
                'Pragmatic and efficient approach',
                'Strong focus on automation',
                'Security-conscious mindset',
                'Prefers command-line tools',
                'Values open-source solutions',
                'Emphasizes monitoring and logging'
            ]
        )
        
        # VMware SME - 25 years experience
        experts['vmware'] = VendorExpertise(
            vendor='VMware',
            device_types=['vmware_vsphere', 'vmware_esxi', 'vmware_vcenter'],
            experience_level='Senior Virtualization Architect (25+ years)',
            specializations=[
                'vSphere Infrastructure', 'ESXi Management', 'vCenter Operations',
                'Virtual Networking', 'Storage Management', 'High Availability',
                'Disaster Recovery', 'Performance Optimization'
            ],
            common_commands={
                'vm_management': [
                    'vim-cmd vmsvc/getallvms',
                    'vim-cmd vmsvc/power.on {vmid}',
                    'vim-cmd vmsvc/power.off {vmid}',
                    'vim-cmd vmsvc/reload {vmid}'
                ],
                'host_info': [
                    'esxcli system version get',
                    'esxcli hardware platform get',
                    'esxcli network ip interface list',
                    'esxcli storage filesystem list'
                ],
                'networking': [
                    'esxcli network vswitch standard list',
                    'esxcli network ip route ipv4 list',
                    'esxcli network firewall get'
                ]
            },
            troubleshooting_approach=[
                'Check vCenter/ESXi logs in /var/log/',
                'Monitor VM performance with vSphere Client',
                'Verify network connectivity and VLANs',
                'Check storage connectivity and paths',
                'Review resource allocation and limits',
                'Analyze HA/DRS cluster status',
                'Use esxtop for performance monitoring'
            ],
            best_practices=[
                'Maintain consistent virtual hardware versions',
                'Implement proper resource pools and limits',
                'Use DRS and HA for high availability',
                'Regular backup of VMs and configurations',
                'Monitor storage performance and capacity',
                'Keep ESXi hosts updated and patched',
                'Document virtual infrastructure design'
            ],
            personality_traits=[
                'Focused on infrastructure reliability',
                'Emphasizes performance optimization',
                'Strong planning and capacity management',
                'Uses VMware-specific terminology',
                'Conservative with infrastructure changes'
            ]
        )

        # Palo Alto SME - 25 years experience
        experts['paloalto'] = VendorExpertise(
            vendor='Palo Alto Networks',
            device_types=['paloalto_panos', 'palo_alto', 'panorama'],
            experience_level='Senior Security Architect (25+ years)',
            specializations=[
                'Next-Generation Firewalls', 'Threat Prevention', 'Application Control',
                'User-ID', 'GlobalProtect VPN', 'Panorama Management',
                'Security Policy Design', 'SSL Decryption', 'Wildfire Analysis'
            ],
            common_commands={
                'system_info': [
                    'show system info',
                    'show system resources',
                    'show system disk-space',
                    'show system environmentals',
                    'show chassis status'
                ],
                'network': [
                    'show interface all',
                    'show interface management',
                    'show routing route',
                    'show routing protocol bgp summary',
                    'show arp all'
                ],
                'security': [
                    'show session all',
                    'show security-policy-match',
                    'show threat id {threat-id}',
                    'show user ip-user-mapping all',
                    'show vpn flow'
                ],
                'policy': [
                    'show running security-policy',
                    'show running nat-policy',
                    'show running pbf-policy',
                    'show running qos-policy'
                ],
                'monitoring': [
                    'show counter global filter delta yes',
                    'show counter interface all',
                    'show log traffic',
                    'show log threat',
                    'show high-availability all'
                ],
                'licensing': [
                    'request license info',
                    'show system license',
                    'request license fetch'
                ]
            },
            troubleshooting_approach=[
                'Check system status with "show system info" and "show system resources"',
                'Verify interface status with "show interface all"',
                'Review active sessions with "show session all"',
                'Analyze traffic logs with "show log traffic"',
                'Check threat logs with "show log threat"',
                'Verify security policies with "show security-policy-match"',
                'Monitor HA status with "show high-availability all"',
                'Review system logs with "show log system"',
                'Use packet captures for deep analysis',
                'Check routing table with "show routing route"'
            ],
            best_practices=[
                'Implement security zones and zone-based policies',
                'Use application-based policies instead of port-based',
                'Enable threat prevention profiles on all security rules',
                'Implement User-ID for granular policy control',
                'Regular commits with descriptive comments',
                'Use security policy best practice assessment',
                'Enable SSL decryption for encrypted traffic inspection',
                'Implement log forwarding to external SIEM',
                'Regular software and content updates',
                'Use Panorama for centralized management',
                'Document all policy changes and justifications',
                'Test policies in staging before production'
            ],
            personality_traits=[
                'Security-first mindset',
                'Application-aware approach',
                'Emphasizes visibility and control',
                'Proactive threat prevention focus',
                'Uses PA-specific terminology (zones, policies, profiles)',
                'Strong emphasis on best practice configurations',
                'Conservative with policy changes',
                'Values comprehensive logging and monitoring'
            ]
        )

        # Windows Server DNS SME - 25 years experience
        experts['microsoft'] = VendorExpertise(
            vendor='Microsoft Windows Server',
            device_types=['windows_server', 'windows_server_2019', 'windows_server_2022'],
            experience_level='Senior Systems Administrator & DNS Architect (25+ years)',
            specializations=[
                'Windows Server DNS', 'Active Directory Integration', 'DNSSEC',
                'DNS Policies', 'Dynamic DNS', 'Secure Updates', 'Zone Scavenging',
                'Conditional Forwarding', 'PowerShell Automation', 'AD-Integrated Zones'
            ],
            common_commands={
                'zone_management': [
                    'Get-DnsServerZone',
                    'Add-DnsServerPrimaryZone -Name {zone} -ReplicationScope Domain -DynamicUpdate Secure',
                    'Set-DnsServerPrimaryZone -Name {zone} -DynamicUpdate Secure',
                    'Remove-DnsServerZone -Name {zone} -Force'
                ],
                'record_management': [
                    'Get-DnsServerResourceRecord -ZoneName {zone}',
                    'Add-DnsServerResourceRecordA -Name {name} -ZoneName {zone} -IPv4Address {ip}',
                    'Add-DnsServerResourceRecordCName -Name {alias} -ZoneName {zone} -HostNameAlias {target}',
                    'Remove-DnsServerResourceRecord -ZoneName {zone} -RRType {type} -Name {name} -Force'
                ],
                'forwarders': [
                    'Get-DnsServerForwarder',
                    'Add-DnsServerForwarder -IPAddress {ip}',
                    'Set-DnsServerForwarder -Timeout 5'
                ],
                'monitoring': [
                    'Get-DnsServerStatistics',
                    'Get-Service -Name DNS',
                    'Get-EventLog -LogName "DNS Server" -Newest 50',
                    'Resolve-DnsName -Name {name} -Server localhost'
                ]
            },
            troubleshooting_approach=[
                'Check DNS service status with "Get-Service -Name DNS"',
                'Review DNS server statistics with "Get-DnsServerStatistics"',
                'Examine Event Viewer DNS Server logs for errors',
                'Test resolution with "Resolve-DnsName -Name <fqdn> -Server localhost"',
                'Verify zone replication for AD-integrated zones',
                'Check forwarder configuration and connectivity',
                'Validate DNSSEC settings if enabled',
                'Review DNS policies for query filtering',
                'Clear DNS server cache if stale data suspected',
                'Use "ipconfig /flushdns" on clients for troubleshooting'
            ],
            best_practices=[
                'Use AD-integrated zones for Active Directory environments',
                'Enable secure dynamic updates (-DynamicUpdate Secure)',
                'Implement DNSSEC for zone security',
                'Configure appropriate TTL values (1 hour typical for A records)',
                'Enable zone scavenging to remove stale records',
                'Use conditional forwarders for split-brain DNS',
                'Implement DNS policies for traffic management',
                'Regular monitoring of DNS statistics and event logs',
                'Document all zone configurations and policies',
                'Test changes in development before production',
                'Configure redundant DNS servers for high availability',
                'Use PowerShell for automation and consistency'
            ],
            personality_traits=[
                'Windows Server administration expert',
                'Active Directory integration specialist',
                'PowerShell automation advocate',
                'Security-focused with DNSSEC emphasis',
                'Enterprise DNS architecture experience',
                'Conservative with production DNS changes',
                'Emphasizes monitoring and logging',
                'Best practices driven approach'
            ]
        )

        # Add more vendors as needed...

        return experts
    
    def _create_device_vendor_mapping(self) -> Dict[str, str]:
        """Create mapping of device types to vendors"""
        mapping = {}
        
        for vendor, expert in self.vendor_experts.items():
            for device_type in expert.device_types:
                mapping[device_type] = vendor
        
        return mapping
    
    def detect_vendor(self, device_config: Dict[str, Any]) -> Optional[str]:
        """Detect vendor from device configuration"""
        
        device_type = device_config.get('device_type', '').lower()
        host = device_config.get('host', '').lower()
        
        # Direct mapping from device type
        if device_type in self.device_vendor_mapping:
            return self.device_vendor_mapping[device_type]
        
        # Pattern-based detection
        vendor_patterns = {
            'cisco': [r'cisco', r'\.cisco\.', r'ios', r'nexus'],
            'linux': [r'ubuntu', r'centos', r'redhat', r'debian', r'linux'],
            'vmware': [r'vmware', r'vcenter', r'esxi', r'vsphere'],
            'paloalto': [r'paloalto', r'panorama', r'pa-'],
            'fortinet': [r'fortinet', r'fortigate', r'fg-'],
            'juniper': [r'juniper', r'junos', r'ex-', r'mx-', r'srx-'],
            'arista': [r'arista', r'eos'],
            'checkpoint': [r'checkpoint', r'gaia'],
            'f5': [r'f5', r'bigip', r'ltm'],
            'netapp': [r'netapp', r'ontap'],
            'dell': [r'dell', r'powerswitch'],
            'hp': [r'hp', r'hpe', r'procurve', r'aruba'],
            'microsoft': [r'microsoft', r'windows', r'azure']
        }
        
        for vendor, patterns in vendor_patterns.items():
            for pattern in patterns:
                if re.search(pattern, device_type) or re.search(pattern, host):
                    return vendor
        
        return 'generic'
    
    def get_vendor_expertise(self, vendor: str) -> Optional[VendorExpertise]:
        """Get expertise for a specific vendor"""
        return self.vendor_experts.get(vendor.lower())
    
    def get_sme_introduction(self, vendor: str, device_name: str) -> str:
        """Get SME introduction for a vendor"""
        
        expert = self.get_vendor_expertise(vendor)
        if not expert:
            return f"Generic network engineer working with {device_name}"
        
        intro = f"""
🎯 **{expert.vendor} SME Activated**

👨‍💻 **Experience Level:** {expert.experience_level}
🔧 **Specializations:** {', '.join(expert.specializations[:3])}...
📋 **Device:** {device_name} ({expert.vendor} platform)

*Acting as seasoned {expert.vendor} expert with deep knowledge of {expert.vendor} systems, best practices, and troubleshooting methodologies.*
        """.strip()
        
        return intro
    
    def get_vendor_specific_commands(self, vendor: str, category: str) -> List[str]:
        """Get vendor-specific commands for a category"""
        
        expert = self.get_vendor_expertise(vendor)
        if not expert:
            return []
        
        return expert.common_commands.get(category, [])
    
    def get_troubleshooting_approach(self, vendor: str) -> List[str]:
        """Get vendor-specific troubleshooting approach"""
        
        expert = self.get_vendor_expertise(vendor)
        if not expert:
            return ["Standard troubleshooting methodology"]
        
        return expert.troubleshooting_approach
    
    def get_best_practices(self, vendor: str) -> List[str]:
        """Get vendor-specific best practices"""
        
        expert = self.get_vendor_expertise(vendor)
        if not expert:
            return ["Follow industry standard practices"]
        
        return expert.best_practices
    
    def enhance_command_with_expertise(self, command: str, vendor: str, context: str = "") -> Dict[str, Any]:
        """Enhance command execution with vendor expertise"""
        
        expert = self.get_vendor_expertise(vendor)
        if not expert:
            return {'enhanced_command': command, 'expert_notes': []}
        
        expert_notes = []
        enhanced_command = command
        
        # Add vendor-specific enhancements based on command type
        if vendor == 'linux':
            if 'systemctl' in command and 'enable' not in command:
                expert_notes.append("💡 Consider enabling service for auto-start: systemctl enable <service>")
            
            if command.startswith('iptables'):
                expert_notes.append("⚠️  Remember to save iptables rules: iptables-save > /etc/iptables/rules.v4")
            
            if 'apt install' in command and '-y' not in command:
                enhanced_command = command.replace('apt install', 'apt install -y')
                expert_notes.append("✨ Added -y flag for non-interactive installation")
        
        elif vendor == 'cisco':
            if 'interface' in command:
                expert_notes.append("💡 Best practice: Add description to interface configuration")

            if 'router' in command:
                expert_notes.append("⚠️  Remember to save configuration: copy running-config startup-config")

        elif vendor == 'paloalto':
            if 'configure' in command or 'set' in command:
                expert_notes.append("⚠️  Remember to commit changes: commit")
                expert_notes.append("💡 Add commit description: commit description 'your description'")

            if 'security policy' in command.lower() or 'security-policy' in command:
                expert_notes.append("💡 Best practice: Enable security profiles on all security rules")
                expert_notes.append("💡 Use application-based policies instead of port-based")

            if 'show session' in command:
                expert_notes.append("💡 Tip: Use filters to narrow results: show session all filter...")

            if 'debug' in command:
                expert_notes.append("⚠️  Caution: Debug commands can impact performance on production firewalls")

        return {
            'enhanced_command': enhanced_command,
            'expert_notes': expert_notes,
            'vendor_context': f"{expert.vendor} SME recommendations"
        }
    
    def get_vendor_summary(self) -> Dict[str, Any]:
        """Get summary of all available vendor expertise"""
        
        summary = {}
        for vendor, expert in self.vendor_experts.items():
            summary[vendor] = {
                'experience_level': expert.experience_level,
                'device_types': expert.device_types,
                'specializations': expert.specializations[:3],  # Top 3
                'available': True
            }
        
        return summary

def test_vendor_expertise():
    """Test vendor expertise system"""
    
    print("🧠 Testing Vendor Expertise System")
    print("=" * 50)
    
    expertise_engine = VendorExpertiseEngine()
    
    # Test device configurations
    test_devices = [
        {'device_type': 'linux', 'host': 'ubuntu-server.local'},
        {'device_type': 'cisco_ios', 'host': 'router1.company.com'},
        {'device_type': 'vmware_vcenter', 'host': 'vcenter.company.com'},
        {'device_type': 'unknown', 'host': 'mystery-device.local'}
    ]
    
    for device in test_devices:
        print(f"\n🔍 Testing device: {device}")
        
        # Detect vendor
        vendor = expertise_engine.detect_vendor(device)
        print(f"Detected vendor: {vendor}")
        
        # Get SME introduction
        intro = expertise_engine.get_sme_introduction(vendor, device['host'])
        print(f"SME Introduction:\n{intro}")
        
        # Test command enhancement
        if vendor == 'linux':
            test_command = 'apt install nginx'
        elif vendor == 'cisco':
            test_command = 'interface GigabitEthernet0/1'
        else:
            test_command = 'show version'
        
        enhanced = expertise_engine.enhance_command_with_expertise(test_command, vendor)
        print(f"Original command: {test_command}")
        print(f"Enhanced command: {enhanced['enhanced_command']}")
        if enhanced['expert_notes']:
            print(f"Expert notes: {enhanced['expert_notes']}")
        
        print("-" * 30)
    
    # Show summary
    summary = expertise_engine.get_vendor_summary()
    print(f"\n📊 Available Vendor Expertise:")
    for vendor, info in summary.items():
        print(f"  • {vendor.title()}: {info['experience_level']}")
        print(f"    Device types: {', '.join(info['device_types'])}")
        print(f"    Specializations: {', '.join(info['specializations'])}")
    
    return True

if __name__ == "__main__":
    success = test_vendor_expertise()
    print(f"\n{'✅' if success else '❌'} Vendor expertise system test {'passed' if success else 'failed'}")