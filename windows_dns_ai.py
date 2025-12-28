"""
Windows DNS Command Generator using DeepSeek AI
==================================================
AI-powered DNS command generation specifically for Windows Server 2022 DNS management.
Uses DeepSeek API for intelligent DNS command generation.

Author: AI Network Agent
Date: December 2025
"""

import requests
import json
from typing import List, Dict, Any, Optional
import logging
from config import LLM_CONFIG
from dns_cmdlets import DNS_CMDLETS, CATEGORY_DESCRIPTIONS

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WindowsDNSCommandGenerator:
    """
    AI-powered DNS command generator using DeepSeek AI for Windows DNS operations.

    This class provides intelligent PowerShell DNS cmdlet generation by:
    - Analyzing user requests for intent and complexity
    - Leveraging DeepSeek's natural language understanding
    - Integrating with RAG system for device-specific context
    - Applying Windows DNS best practices automatically
    - Generating accurate, production-ready PowerShell cmdlets

    Example:
        >>> generator = WindowsDNSCommandGenerator()
        >>> commands = generator.generate_dns_commands(
        ...     "create a new AD-integrated zone called test.local",
        ...     "WinDNS01"
        ... )
        >>> print(commands)
        ['Add-DnsServerPrimaryZone -Name "test.local" -ReplicationScope "Domain" -DynamicUpdate "Secure"',
         'Get-DnsServerZone -Name "test.local"']
    """

    def __init__(self):
        """Initialize the Windows DNS command generator with DeepSeek configuration."""
        self.llm_config = LLM_CONFIG
        self.dns_cmdlets = DNS_CMDLETS
        self.category_descriptions = CATEGORY_DESCRIPTIONS

        # Validate DeepSeek API key
        if not self.llm_config.get('api_key'):
            logger.warning("DeepSeek API key not configured in config.py")

        logger.info("WindowsDNSCommandGenerator initialized with DeepSeek AI")

    def call_deepseek_api(self, prompt: str, max_tokens: int = 1200) -> str:
        """
        Call DeepSeek API for Windows DNS command generation.

        Args:
            prompt: The prompt to send to DeepSeek
            max_tokens: Maximum tokens in response (default: 1200)

        Returns:
            str: DeepSeek response text

        Raises:
            Exception: If API call fails
        """
        try:
            url = f"{self.llm_config['base_url']}/chat/completions"
            headers = {
                "Authorization": f"Bearer {self.llm_config['api_key']}",
                "Content-Type": "application/json"
            }

            payload = {
                "model": self.llm_config['model'],
                "messages": [{"role": "user", "content": prompt}],
                "temperature": self.llm_config.get('temperature', 0.1),
                "max_tokens": max_tokens
            }

            logger.info(f"Calling DeepSeek API (model: {self.llm_config['model']})")
            response = requests.post(url, json=payload, headers=headers, timeout=60)
            response.raise_for_status()

            result = response.json()
            content = result.get("choices", [{}])[0].get("message", {}).get("content", "")

            logger.info(f"DeepSeek response received ({len(content)} chars)")
            return content

        except requests.exceptions.RequestException as e:
            logger.error(f"DeepSeek API error: {str(e)}")
            raise Exception(f"Failed to call DeepSeek API: {str(e)}")

    def build_expert_prompt(self, user_request: str, device_name: str,
                           device_context: Optional[str] = None) -> str:
        """
        Build comprehensive expert prompt for Claude Opus.

        Args:
            user_request: User's DNS management request
            device_name: Target Windows DNS server name
            device_context: Optional RAG-retrieved device context

        Returns:
            str: Complete prompt for Claude Opus
        """
        prompt = f"""You are a Windows Server 2022 DNS Subject Matter Expert with 25+ years of experience in enterprise DNS management, Active Directory integration, and DNSSEC implementation.

🎯 USER REQUEST: {user_request}
🖥️ TARGET DEVICE: {device_name}
📊 DEVICE CONTEXT FROM RAG: {device_context if device_context else 'No previous configuration available'}

📚 AVAILABLE DNS CMDLETS BY CATEGORY:
{json.dumps(self.dns_cmdlets, indent=2)}

🎯 CATEGORY DESCRIPTIONS:
{json.dumps(self.category_descriptions, indent=2)}

⚠️ CRITICAL RULES FOR COMMAND GENERATION:
1. Generate EXACT PowerShell DNS cmdlets ONLY - no explanations, no markdown, no code blocks
2. Use proper parameter syntax: -ParameterName "Value" (with quotes for strings)
3. Include prerequisites (e.g., zone must exist before adding records)
4. Add verification commands after critical changes (e.g., Get-DnsServerZone after creating zone)
5. For AD-integrated zones, ALWAYS use -ReplicationScope Domain
6. For dynamic updates, use -DynamicUpdate Secure (not NonsecureAndSecure unless explicitly requested)
7. Default TTL for A records: 01:00:00 (1 hour) unless specified otherwise
8. ALWAYS include -Force flag for Remove operations to avoid confirmation prompts
9. Use | ConvertTo-Json for complex output formatting when structured data needed
10. Follow Windows DNS best practices (Microsoft documentation standards)
11. Ensure FQDN format for target domains (ending with dot: server.contoso.com.)
12. For PTR records, use correct reverse zone format (e.g., 1.168.192.in-addr.arpa)

🌟 COMMON SCENARIOS AND PRODUCTION EXAMPLES:

Example 1 - Create AD-Integrated Zone:
Request: "create a new primary zone called contoso.com with AD integration"
Commands:
Add-DnsServerPrimaryZone -Name "contoso.com" -ReplicationScope "Domain" -DynamicUpdate "Secure"
Get-DnsServerZone -Name "contoso.com" | ConvertTo-Json
Set-DnsServerZoneAging -ZoneName "contoso.com" -Aging $true -ScavengeServers "localhost"

Example 2 - Add A Record with Verification:
Request: "add an A record for server1 pointing to 192.168.1.100 in contoso.com zone"
Commands:
Add-DnsServerResourceRecordA -Name "server1" -ZoneName "contoso.com" -IPv4Address "192.168.1.100" -TimeToLive 01:00:00
Get-DnsServerResourceRecord -ZoneName "contoso.com" -Name "server1" -RRType "A"

Example 3 - Configure Google DNS Forwarders:
Request: "setup DNS forwarders to use Google DNS 8.8.8.8 and 8.8.4.4"
Commands:
Add-DnsServerForwarder -IPAddress "8.8.8.8"
Add-DnsServerForwarder -IPAddress "8.8.4.4"
Set-DnsServerForwarder -Timeout 5
Get-DnsServerForwarder

Example 4 - Enable DNSSEC for Zone:
Request: "enable DNSSEC signing for contoso.com zone"
Commands:
Add-DnsServerSigningKey -ZoneName "contoso.com" -Type "KeySigningKey" -CryptoAlgorithm "RsaSha256"
Add-DnsServerSigningKey -ZoneName "contoso.com" -Type "ZoneSigningKey" -CryptoAlgorithm "RsaSha256"
Enable-DnsServerSigningKeyRollover -ZoneName "contoso.com"
Get-DnsServerDnsSecZoneSetting -ZoneName "contoso.com" | ConvertTo-Json

Example 5 - Create Reverse DNS PTR Record:
Request: "add reverse DNS for 192.168.1.100 to point to server1.contoso.com"
Commands:
Add-DnsServerResourceRecordPtr -Name "100" -ZoneName "1.168.192.in-addr.arpa" -PtrDomainName "server1.contoso.com."
Get-DnsServerResourceRecord -ZoneName "1.168.192.in-addr.arpa" -Name "100" -RRType "PTR"

Example 6 - Create CNAME Alias:
Request: "create a CNAME alias 'www' pointing to webserver.contoso.com in contoso.com zone"
Commands:
Add-DnsServerResourceRecordCName -Name "www" -ZoneName "contoso.com" -HostNameAlias "webserver.contoso.com."
Get-DnsServerResourceRecord -ZoneName "contoso.com" -Name "www" -RRType "CNAME"

Example 7 - Add MX Record for Email:
Request: "add MX record for mail.contoso.com with priority 10 in contoso.com zone"
Commands:
Add-DnsServerResourceRecordMX -Name "@" -ZoneName "contoso.com" -MailExchange "mail.contoso.com." -Preference 10
Get-DnsServerResourceRecord -ZoneName "contoso.com" -RRType "MX"

Example 8 - List All DNS Zones:
Request: "show me all DNS zones on the server"
Commands:
Get-DnsServerZone | Format-Table -AutoSize
Get-DnsServerZone | Where-Object {{$_.IsDsIntegrated -eq $true}} | Format-Table -AutoSize

Example 9 - Clear DNS Cache:
Request: "clear the DNS cache"
Commands:
Clear-DnsServerCache -Force
Get-DnsServerStatistics | Select-Object -ExpandProperty CacheStatistics

Example 10 - Create Conditional Forwarder:
Request: "create conditional forwarder for external.com to 10.0.0.1"
Commands:
Add-DnsServerConditionalForwarderZone -Name "external.com" -MasterServers "10.0.0.1" -ReplicationScope "Domain"
Get-DnsServerZone -Name "external.com"

💡 BEST PRACTICES TO APPLY AUTOMATICALLY:
- Always verify zone exists before adding records
- Use secure dynamic updates for AD-integrated zones
- Enable scavenging on new zones to prevent stale records
- Set appropriate TTL values (1 hour default for A records)
- Include verification commands to confirm changes
- Use -Force flag on destructive operations
- Format complex output with | ConvertTo-Json or | Format-Table
- Follow FQDN conventions (trailing dot for absolute names)

🎯 NOW GENERATE THE COMPLETE POWERSHELL COMMAND SEQUENCE FOR THIS REQUEST:
{user_request}

⚠️ RETURN FORMAT:
- Return ONLY PowerShell commands, one per line
- NO explanations, NO markdown code blocks, NO comments
- Each command should be a complete, executable PowerShell cmdlet
- Include verification commands where appropriate
- Commands should be production-ready and follow best practices

COMMANDS:
"""
        return prompt

    def generate_dns_commands(self, user_request: str, device_name: str,
                             device_context: Optional[str] = None) -> List[str]:
        """
        Generate Windows DNS PowerShell commands using Claude Opus.

        This is the main method that orchestrates DNS command generation by:
        1. Building an expert-level prompt with examples and best practices
        2. Calling Claude Opus API for intelligent command generation
        3. Parsing and validating the returned commands
        4. Providing safe fallback if generation fails

        Args:
            user_request: User's DNS management request in natural language
            device_name: Target Windows DNS server name
            device_context: Optional context from RAG system about device history

        Returns:
            List[str]: PowerShell DNS cmdlets ready for execution

        Example:
            >>> commands = generator.generate_dns_commands(
            ...     "add A record for web pointing to 192.168.1.50 in example.com",
            ...     "WinDNS01"
            ... )
            >>> # Returns: ['Add-DnsServerResourceRecordA -Name "web" ...', 'Get-DnsServerResourceRecord...']
        """
        try:
            # Build expert prompt
            prompt = self.build_expert_prompt(user_request, device_name, device_context)

            # Call DeepSeek API
            logger.info(f"Generating DNS commands for: {user_request[:100]}...")
            response = self.call_deepseek_api(prompt, max_tokens=1200)

            # Parse commands from response
            commands = self.parse_commands_from_response(response)

            if not commands:
                logger.warning("No valid commands generated, using safe fallback")
                return self.get_safe_fallback_commands(user_request)

            logger.info(f"Generated {len(commands)} DNS commands")
            return commands

        except Exception as e:
            logger.error(f"Command generation error: {str(e)}")
            # Fallback to safe commands
            return self.get_safe_fallback_commands(user_request)

    def parse_commands_from_response(self, response: str) -> List[str]:
        """
        Parse PowerShell commands from Claude Opus response.

        Filters to keep only valid PowerShell DNS cmdlets.

        Args:
            response: Raw response from Claude Opus

        Returns:
            List[str]: Validated PowerShell commands
        """
        commands = []
        lines = response.split('\n')

        # Valid DNS cmdlet prefixes
        valid_prefixes = [
            'Get-DnsServer', 'Add-DnsServer', 'Set-DnsServer', 'Remove-DnsServer',
            'Enable-DnsServer', 'Disable-DnsServer', 'ConvertTo-DnsServer',
            'Resolve-DnsName', 'Clear-DnsServer', 'Test-DnsServer', 'Start-DnsServer',
            'Stop-DnsServer', 'Restart-Service', 'Get-Service', 'Import-DnsServer',
            'Export-DnsServer', 'Show-DnsServer'
        ]

        for line in lines:
            line = line.strip()

            # Skip empty lines and comments
            if not line or line.startswith('#'):
                continue

            # Remove markdown code block markers
            if line.startswith('```') or line == 'powershell':
                continue

            # Check if line starts with valid DNS cmdlet
            is_valid = any(line.startswith(prefix) for prefix in valid_prefixes)

            if is_valid:
                commands.append(line)
                logger.debug(f"Valid command: {line[:80]}...")

        return commands

    def get_safe_fallback_commands(self, user_request: str) -> List[str]:
        """
        Provide safe fallback commands when generation fails.

        Args:
            user_request: Original user request

        Returns:
            List[str]: Safe, non-destructive commands
        """
        request_lower = user_request.lower()

        # Detect intent and provide appropriate fallback
        if 'zone' in request_lower and 'list' in request_lower or 'show' in request_lower:
            return ["Get-DnsServerZone | Format-Table -AutoSize"]

        elif 'record' in request_lower and ('list' in request_lower or 'show' in request_lower):
            return ["Get-DnsServerZone", "Write-Host 'Please specify zone name to list records'"]

        elif 'forwarder' in request_lower:
            return ["Get-DnsServerForwarder"]

        elif 'service' in request_lower or 'status' in request_lower:
            return ["Get-Service -Name DNS", "Get-DnsServerStatistics"]

        elif 'cache' in request_lower:
            return ["Get-DnsServerCache", "Show-DnsServerCache"]

        else:
            # Default safe commands - just list zones
            return ["Get-DnsServerZone | Format-Table -AutoSize"]

    def analyze_request_complexity(self, user_request: str) -> Dict[str, Any]:
        """
        Analyze the complexity and requirements of a DNS request.

        Args:
            user_request: User's DNS request

        Returns:
            Dict with complexity analysis
        """
        request_lower = user_request.lower()

        complexity = {
            'level': 'simple',  # simple, moderate, complex
            'categories': [],
            'requires_prerequisites': False,
            'is_destructive': False,
            'estimated_commands': 1
        }

        # Detect categories
        category_keywords = {
            'zone_management': ['zone', 'create zone', 'delete zone', 'add zone'],
            'record_management': ['record', 'a record', 'cname', 'mx', 'ptr', 'txt', 'srv'],
            'forwarders': ['forwarder', 'conditional forwarder'],
            'dnssec': ['dnssec', 'signing', 'signing key', 'ksk', 'zsk'],
            'active_directory': ['ad integrated', 'active directory', 'replication', 'scavenging'],
            'monitoring': ['status', 'statistics', 'test', 'resolve', 'check']
        }

        for category, keywords in category_keywords.items():
            if any(kw in request_lower for kw in keywords):
                complexity['categories'].append(category)

        # Determine complexity
        if any(term in request_lower for term in ['dnssec', 'signing', 'policy', 'replication']):
            complexity['level'] = 'complex'
            complexity['estimated_commands'] = 4
        elif any(term in request_lower for term in ['zone', 'forwarder', 'mx record', 'srv record']):
            complexity['level'] = 'moderate'
            complexity['estimated_commands'] = 2

        # Check if destructive
        if any(term in request_lower for term in ['delete', 'remove', 'clear', 'disable']):
            complexity['is_destructive'] = True

        # Check if requires prerequisites
        if 'record' in request_lower and 'add' in request_lower:
            complexity['requires_prerequisites'] = True  # Zone must exist

        return complexity


# Convenience function for quick command generation
def generate_windows_dns_commands(user_request: str, device_name: str,
                                 device_context: Optional[str] = None) -> List[str]:
    """
    Quick function to generate Windows DNS commands.

    Args:
        user_request: User's DNS request
        device_name: Target device name
        device_context: Optional RAG context

    Returns:
        List[str]: PowerShell commands

    Example:
        >>> commands = generate_windows_dns_commands("show all zones", "WinDNS01")
    """
    generator = WindowsDNSCommandGenerator()
    return generator.generate_dns_commands(user_request, device_name, device_context)


if __name__ == "__main__":
    print("Windows DNS Command Generator (DeepSeek AI)")
    print("=" * 60)
    print("Ready to generate intelligent DNS commands")
    print("\nExample usage:")
    print("  generator = WindowsDNSCommandGenerator()")
    print("  commands = generator.generate_dns_commands('create zone test.local', 'WinDNS01')")
    print("  for cmd in commands:")
    print("      print(cmd)")
