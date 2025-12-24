"""
Device Data Extractor for RAG System
Parses device configurations and extracts searchable information
Specialized parsers for Palo Alto, Cisco, Fortinet firewall rules and configs
"""

import re
import logging
from typing import List, Dict, Any, Optional
from datetime import datetime
from dataclasses import dataclass
import ipaddress

logger = logging.getLogger(__name__)


@dataclass
class FirewallRule:
    """Structured firewall rule data"""
    rule_name: str
    source_ips: List[str]
    dest_ips: List[str]
    services: List[str]
    ports: List[str]
    protocols: List[str]
    action: str
    raw_config: str


class DeviceDataExtractor:
    """
    Main extractor that routes to vendor-specific parsers
    """

    def __init__(self):
        self.paloalto_parser = PaloAltoParser()
        self.cisco_parser = CiscoIOSParser()
        self.fortinet_parser = FortinetParser()
        self.generic_parser = GenericParser()

    def extract_device_data(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """
        Extract and structure data from device output

        Args:
            device_name: Device identifier
            device_type: Device type (paloalto_panos, cisco_ios, etc.)
            vendor: Vendor name
            device_output: Dict of command outputs (e.g., {"show running-config": "..."})
            device_ip: Device IP address

        Returns:
            List of document dicts ready for embedding
        """
        documents = []

        # Route to appropriate parser
        if "paloalto" in vendor.lower() or "paloalto" in device_type.lower():
            documents.extend(self.paloalto_parser.parse(
                device_name, device_type, vendor, device_output, device_ip
            ))
        elif "cisco" in vendor.lower() or "cisco" in device_type.lower():
            documents.extend(self.cisco_parser.parse(
                device_name, device_type, vendor, device_output, device_ip
            ))
        elif "fortinet" in vendor.lower() or "fortinet" in device_type.lower():
            documents.extend(self.fortinet_parser.parse(
                device_name, device_type, vendor, device_output, device_ip
            ))
        else:
            # Use generic parser for other vendors
            documents.extend(self.generic_parser.parse(
                device_name, device_type, vendor, device_output, device_ip
            ))

        logger.info(f"Extracted {len(documents)} documents from {device_name} ({vendor})")
        return documents


class PaloAltoParser:
    """Parser for Palo Alto PAN-OS configurations"""

    def parse(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Parse Palo Alto configuration"""
        documents = []

        # Parse running config if available
        for cmd, output in device_output.items():
            if "config" in cmd.lower() or "show" in cmd.lower():
                # Extract security policies
                documents.extend(self._parse_security_policies(
                    output, device_name, device_type, vendor, device_ip
                ))

                # Parse interfaces
                documents.extend(self._parse_interfaces(
                    output, device_name, device_type, vendor, device_ip
                ))

                # Parse NAT rules
                documents.extend(self._parse_nat_rules(
                    output, device_name, device_type, vendor, device_ip
                ))

        return documents

    def _parse_security_policies(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract Palo Alto security policies"""
        documents = []

        # Pattern for Palo Alto security rules (set format)
        # Example: set rulebase security rules "rule1" from trust to untrust source 10.0.0.0/8 destination any service any action allow
        rule_pattern = re.compile(
            r'set rulebase security rules "(?P<name>[^"]+)"'
            r'(?:.*?from\s+(?P<from_zone>\S+))?'
            r'(?:.*?to\s+(?P<to_zone>\S+))?'
            r'(?:.*?source\s+(?P<source>\S+))?'
            r'(?:.*?destination\s+(?P<dest>\S+))?'
            r'(?:.*?(?:service|application)\s+(?P<service>\S+))?'
            r'(?:.*?action\s+(?P<action>\S+))?',
            re.MULTILINE
        )

        for match in rule_pattern.finditer(config):
            rule_name = match.group('name')
            source = match.group('source') or 'any'
            dest = match.group('dest') or 'any'
            service = match.group('service') or 'any'
            action = match.group('action') or 'unknown'
            from_zone = match.group('from_zone') or 'any'
            to_zone = match.group('to_zone') or 'any'

            # Extract IPs and ports
            source_ips = self._extract_ips(source)
            dest_ips = self._extract_ips(dest)
            ports = self._extract_ports(service)

            # Create rich text representation
            rule_text = f"""Firewall Security Rule: {rule_name}
Device: {device_name}
From Zone: {from_zone} → To Zone: {to_zone}
Source: {source} ({', '.join(source_ips) if source_ips else 'any'})
Destination: {dest} ({', '.join(dest_ips) if dest_ips else 'any'})
Service/Port: {service} ({', '.join(ports) if ports else 'any'})
Action: {action}

This rule {action}s traffic from {from_zone} zone ({source}) to {to_zone} zone ({dest}) on service {service}.
"""

            documents.append({
                "content": rule_text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "firewall_rule",
                    "content_category": "security_policy",
                    "rule_name": rule_name,
                    "source_zone": from_zone,
                    "dest_zone": to_zone,
                    "contains_ip_addresses": source_ips + dest_ips,
                    "contains_ports": ports,
                    "action": action,
                    "extracted_at": datetime.now().isoformat()
                }
            })

        logger.info(f"Parsed {len(documents)} Palo Alto security rules from {device_name}")
        return documents

    def _parse_interfaces(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract interface configurations"""
        documents = []

        # Pattern for interface config
        interface_pattern = re.compile(
            r'set\s+network\s+interface\s+ethernet\s+(?P<interface>\S+)\s+.*?'
            r'(?:ip\s+(?P<ip>[\d\.\/]+))?',
            re.MULTILINE
        )

        for match in interface_pattern.finditer(config):
            interface = match.group('interface')
            ip = match.group('ip') or 'not set'

            text = f"""Interface Configuration: {interface}
Device: {device_name}
IP Address: {ip}
Interface: ethernet {interface}
"""

            documents.append({
                "content": text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "interface_config",
                    "interface_name": interface,
                    "contains_ip_addresses": [ip] if ip != 'not set' else [],
                    "extracted_at": datetime.now().isoformat()
                }
            })

        return documents

    def _parse_nat_rules(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract NAT rules"""
        documents = []

        # Simplified NAT rule pattern
        nat_pattern = re.compile(
            r'set rulebase nat rules "(?P<name>[^"]+)"[^\n]*?'
            r'(?:source\s+(?P<source>\S+))?\s*'
            r'(?:destination\s+(?P<dest>\S+))?\s*',
            re.MULTILINE
        )

        for match in nat_pattern.finditer(config):
            rule_name = match.group('name')
            source = match.group('source') or 'any'
            dest = match.group('dest') or 'any'

            text = f"""NAT Rule: {rule_name}
Device: {device_name}
Source: {source}
Destination: {dest}
"""

            documents.append({
                "content": text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "nat_rule",
                    "rule_name": rule_name,
                    "extracted_at": datetime.now().isoformat()
                }
            })

        return documents

    def _extract_ips(self, text: str) -> List[str]:
        """Extract IP addresses and CIDR ranges from text"""
        if not text or text == 'any':
            return []

        # Pattern for IPv4 addresses and CIDR
        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}(?:/\d{1,2})?\b'
        ips = re.findall(ip_pattern, text)

        # Validate IPs
        valid_ips = []
        for ip in ips:
            try:
                # Validate IP/CIDR
                ipaddress.ip_network(ip, strict=False)
                valid_ips.append(ip)
            except ValueError:
                pass

        return valid_ips

    def _extract_ports(self, service: str) -> List[str]:
        """Extract port numbers from service specification"""
        if not service or service == 'any':
            return []

        # Extract port numbers
        port_pattern = r'\b(?:port-)?(\d{1,5})\b'
        ports = re.findall(port_pattern, service)

        # Validate ports (1-65535)
        valid_ports = [p for p in ports if 1 <= int(p) <= 65535]

        return valid_ports


class CiscoIOSParser:
    """Parser for Cisco IOS/IOS-XE configurations"""

    def parse(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Parse Cisco IOS configuration"""
        documents = []

        for cmd, output in device_output.items():
            if "running-config" in cmd or "startup-config" in cmd:
                # Parse ACLs
                documents.extend(self._parse_acls(
                    output, device_name, device_type, vendor, device_ip
                ))

                # Parse interfaces
                documents.extend(self._parse_interfaces(
                    output, device_name, device_type, vendor, device_ip
                ))

                # Parse routing
                documents.extend(self._parse_routing(
                    output, device_name, device_type, vendor, device_ip
                ))

        return documents

    def _parse_acls(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract Cisco ACLs"""
        documents = []

        # Pattern for extended ACLs
        acl_pattern = re.compile(
            r'(?:access-list\s+\d+\s+|ip\s+access-list\s+extended\s+(?P<acl_name>\S+))|'
            r'(?P<acl_line>(?:permit|deny)\s+(?P<protocol>\S+)\s+(?P<source>\S+(?:\s+\S+)?)\s+(?P<dest>\S+(?:\s+\S+)?)'
            r'(?:\s+eq\s+(?P<port>\S+))?)',
            re.MULTILINE
        )

        current_acl = "unknown"
        for match in acl_pattern.finditer(config):
            if match.group('acl_name'):
                current_acl = match.group('acl_name')
                continue

            if match.group('acl_line'):
                acl_line = match.group('acl_line')
                action = "permit" if "permit" in acl_line else "deny"
                protocol = match.group('protocol') or 'ip'
                source = match.group('source') or 'any'
                dest = match.group('dest') or 'any'
                port = match.group('port') or ''

                # Extract IPs
                source_ips = self._extract_ips(source)
                dest_ips = self._extract_ips(dest)

                text = f"""Access Control List Entry
Device: {device_name}
ACL: {current_acl}
Action: {action}
Protocol: {protocol}
Source: {source}
Destination: {dest}
Port: {port if port else 'any'}

This ACL {action}s {protocol} traffic from {source} to {dest}.
"""

                documents.append({
                    "content": text.strip(),
                    "metadata": {
                        "device_name": device_name,
                        "device_type": device_type,
                        "vendor": vendor,
                        "device_ip": device_ip or "",
                        "data_type": "firewall_rule",
                        "content_category": "acl",
                        "acl_name": current_acl,
                        "action": action,
                        "protocol": protocol,
                        "contains_ip_addresses": source_ips + dest_ips,
                        "contains_ports": [port] if port else [],
                        "extracted_at": datetime.now().isoformat()
                    }
                })

        return documents

    def _parse_interfaces(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract interface configurations"""
        documents = []

        # Pattern for interface blocks
        interface_blocks = re.finditer(
            r'interface\s+(?P<interface>\S+)(.*?)(?=\ninterface\s|\Z)',
            config,
            re.DOTALL | re.MULTILINE
        )

        for match in interface_blocks:
            interface = match.group('interface')
            block = match.group(2)

            # Extract IP address
            ip_match = re.search(r'ip address\s+([\d\.]+)\s+([\d\.]+)', block)
            ip = ip_match.group(1) if ip_match else 'not set'

            # Extract description
            desc_match = re.search(r'description\s+(.+)', block)
            description = desc_match.group(1) if desc_match else ''

            text = f"""Interface Configuration: {interface}
Device: {device_name}
IP Address: {ip}
Description: {description}
"""

            documents.append({
                "content": text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "interface_config",
                    "interface_name": interface,
                    "contains_ip_addresses": [ip] if ip != 'not set' else [],
                    "extracted_at": datetime.now().isoformat()
                }
            })

        return documents

    def _parse_routing(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract routing configuration"""
        documents = []

        # Static routes
        static_routes = re.finditer(
            r'ip route\s+([\d\.]+)\s+([\d\.]+)\s+([\d\.]+)',
            config
        )

        for match in static_routes:
            network = f"{match.group(1)}/{match.group(2)}"
            next_hop = match.group(3)

            text = f"""Static Route Configuration
Device: {device_name}
Network: {network}
Next Hop: {next_hop}
"""

            documents.append({
                "content": text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "routing_config",
                    "contains_ip_addresses": [match.group(1), next_hop],
                    "extracted_at": datetime.now().isoformat()
                }
            })

        return documents

    def _extract_ips(self, text: str) -> List[str]:
        """Extract IP addresses from text"""
        if not text or text == 'any':
            return []

        ip_pattern = r'\b(?:\d{1,3}\.){3}\d{1,3}\b'
        return re.findall(ip_pattern, text)


class FortinetParser:
    """Parser for Fortinet FortiGate configurations"""

    def parse(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Parse Fortinet configuration"""
        documents = []

        for cmd, output in device_output.items():
            # Parse firewall policies
            documents.extend(self._parse_policies(
                output, device_name, device_type, vendor, device_ip
            ))

        return documents

    def _parse_policies(
        self, config: str, device_name: str, device_type: str, vendor: str, device_ip: Optional[str]
    ) -> List[Dict[str, Any]]:
        """Extract Fortinet firewall policies"""
        documents = []

        # Simplified Fortinet policy pattern
        policy_blocks = re.finditer(
            r'edit\s+(?P<policy_id>\d+)(.*?)(?=\nedit\s|\Z)',
            config,
            re.DOTALL
        )

        for match in policy_blocks:
            policy_id = match.group('policy_id')
            block = match.group(2)

            # Extract details
            name_match = re.search(r'set name "([^"]+)"', block)
            src_match = re.search(r'set srcaddr "([^"]+)"', block)
            dst_match = re.search(r'set dstaddr "([^"]+)"', block)
            action_match = re.search(r'set action (\w+)', block)

            name = name_match.group(1) if name_match else f"Policy{policy_id}"
            source = src_match.group(1) if src_match else 'any'
            dest = dst_match.group(1) if dst_match else 'any'
            action = action_match.group(1) if action_match else 'unknown'

            text = f"""Fortinet Firewall Policy: {name}
Device: {device_name}
Policy ID: {policy_id}
Source: {source}
Destination: {dest}
Action: {action}
"""

            documents.append({
                "content": text.strip(),
                "metadata": {
                    "device_name": device_name,
                    "device_type": device_type,
                    "vendor": vendor,
                    "device_ip": device_ip or "",
                    "data_type": "firewall_rule",
                    "rule_name": name,
                    "policy_id": policy_id,
                    "action": action,
                    "extracted_at": datetime.now().isoformat()
                }
            })

        return documents


class GenericParser:
    """Generic parser for unsupported vendors"""

    def parse(
        self,
        device_name: str,
        device_type: str,
        vendor: str,
        device_output: Dict[str, str],
        device_ip: Optional[str] = None
    ) -> List[Dict[str, Any]]:
        """Parse configuration using generic chunking"""
        documents = []

        for cmd, output in device_output.items():
            # Split output into manageable chunks (by lines)
            lines = output.split('\n')
            chunk_size = 50
            chunks = [lines[i:i+chunk_size] for i in range(0, len(lines), chunk_size)]

            for idx, chunk in enumerate(chunks):
                text = '\n'.join(chunk)

                if text.strip():  # Skip empty chunks
                    documents.append({
                        "content": f"Configuration from {device_name}\nCommand: {cmd}\n\n{text}",
                        "metadata": {
                            "device_name": device_name,
                            "device_type": device_type,
                            "vendor": vendor,
                            "device_ip": device_ip or "",
                            "data_type": "configuration",
                            "command_source": cmd,
                            "chunk_id": idx,
                            "extracted_at": datetime.now().isoformat()
                        }
                    })

        return documents
