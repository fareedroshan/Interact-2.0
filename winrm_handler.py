"""
Windows Server WinRM Connection Handler
========================================
Provides WinRM/PowerShell Remoting connectivity for Windows Server 2022 DNS management.

Author: AI Network Agent
Date: December 2025
"""

import winrm
from typing import Dict, Any, List, Optional
import json
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WindowsServerConnection:
    """
    Windows Server connection handler using WinRM/PowerShell Remoting.

    Follows the VMwareConnection pattern for consistency with the existing
    AI Network Agent architecture.

    Attributes:
        host (str): Windows Server hostname or IP address
        username (str): Username for authentication
        password (str): Password for authentication
        port (int): WinRM port (5985 for HTTP, 5986 for HTTPS)
        use_https (bool): Whether to use HTTPS (determined by port)
        session: WinRM session object

    Example:
        >>> conn = WindowsServerConnection('192.168.1.100', 'Administrator', 'P@ssw0rd')
        >>> conn.connect()
        >>> result = conn.execute_powershell('Get-Service -Name DNS')
        >>> print(result['stdout'])
        >>> conn.disconnect()
    """

    def __init__(self, host: str, username: str, password: str, port: int = 5985):
        """
        Initialize Windows Server connection.

        Args:
            host: Windows Server hostname or IP address
            username: Username for authentication (can be DOMAIN\\username or username@domain.com)
            password: Password for authentication
            port: WinRM port (default: 5985 for HTTP, 5986 for HTTPS)
        """
        self.host = host
        self.username = username
        self.password = password
        self.port = port
        self.use_https = (port == 5986)
        self.session = None
        self.connected = False

        logger.info(f"WindowsServerConnection initialized for {host}:{port}")

    def connect(self) -> bool:
        """
        Establish WinRM connection to Windows Server.

        Returns:
            bool: True if connection successful

        Raises:
            Exception: If connection fails or DNS service not found
        """
        try:
            protocol = 'https' if self.use_https else 'http'
            endpoint = f'{protocol}://{self.host}:{self.port}/wsman'

            logger.info(f"Connecting to {endpoint} as {self.username}")

            # Create WinRM session with NTLM authentication
            self.session = winrm.Session(
                endpoint,
                auth=(self.username, self.password),
                transport='ntlm',
                server_cert_validation='ignore' if self.use_https else None
            )

            # Test connection by checking DNS service
            test_result = self.execute_powershell('Get-Service -Name DNS')

            if test_result['exit_code'] != 0:
                error_msg = test_result['stderr'] or "DNS service not found"
                raise Exception(f"WinRM connection test failed: {error_msg}")

            self.connected = True
            logger.info(f"Successfully connected to {self.host}")
            return True

        except Exception as e:
            logger.error(f"Failed to connect to {self.host}: {str(e)}")
            self.connected = False
            raise

    def execute_powershell(self, script: str, timeout: int = 60) -> Dict[str, Any]:
        """
        Execute PowerShell script or cmdlet on remote Windows Server.

        Args:
            script: PowerShell script or cmdlet to execute
            timeout: Execution timeout in seconds (default: 60)

        Returns:
            Dict containing:
                - stdout (str): Standard output
                - stderr (str): Standard error
                - exit_code (int): Exit code (0 = success)

        Raises:
            Exception: If not connected or execution fails
        """
        if not self.session:
            raise Exception("Not connected. Call connect() first.")

        try:
            logger.debug(f"Executing PowerShell: {script[:100]}...")

            # Execute PowerShell script
            result = self.session.run_ps(script)

            output = {
                'stdout': result.std_out.decode('utf-8', errors='replace') if result.std_out else '',
                'stderr': result.std_err.decode('utf-8', errors='replace') if result.std_err else '',
                'exit_code': result.status_code
            }

            if output['exit_code'] == 0:
                logger.debug(f"Command successful. Output length: {len(output['stdout'])} chars")
            else:
                logger.warning(f"Command failed with exit code {output['exit_code']}: {output['stderr'][:200]}")

            return output

        except Exception as e:
            logger.error(f"PowerShell execution error: {str(e)}")
            return {
                'stdout': '',
                'stderr': str(e),
                'exit_code': 1
            }

    def execute_dns_cmdlet(self, cmdlet: str, parameters: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        Execute DNS-specific PowerShell cmdlet with parameters.

        Args:
            cmdlet: DNS cmdlet name (e.g., 'Get-DnsServerZone')
            parameters: Dictionary of parameter name/value pairs

        Returns:
            Dict containing stdout, stderr, exit_code

        Example:
            >>> result = conn.execute_dns_cmdlet(
            ...     'Add-DnsServerResourceRecordA',
            ...     {'Name': 'server1', 'ZoneName': 'contoso.com', 'IPv4Address': '192.168.1.100'}
            ... )
        """
        # Build PowerShell command with parameters
        ps_command = cmdlet

        if parameters:
            for param, value in parameters.items():
                # Handle different value types
                if isinstance(value, str):
                    # Escape quotes in strings
                    escaped_value = value.replace('"', '`"')
                    ps_command += f' -{param} "{escaped_value}"'
                elif isinstance(value, bool):
                    # PowerShell boolean format
                    ps_command += f' -{param} ${str(value).lower()}'
                elif isinstance(value, (list, tuple)):
                    # Array format: @("value1", "value2")
                    array_str = ','.join([f'"{v}"' for v in value])
                    ps_command += f' -{param} @({array_str})'
                else:
                    # Numeric or other types
                    ps_command += f' -{param} {value}'

        logger.info(f"Executing DNS cmdlet: {ps_command}")
        return self.execute_powershell(ps_command)

    def execute_command_list(self, commands: List[str]) -> List[Dict[str, Any]]:
        """
        Execute multiple PowerShell commands sequentially.

        Args:
            commands: List of PowerShell commands to execute

        Returns:
            List of result dictionaries for each command
        """
        results = []
        for cmd in commands:
            result = self.execute_powershell(cmd)
            results.append({
                'command': cmd,
                'output': result
            })
        return results

    def get_dns_zones(self) -> Dict[str, Any]:
        """Get all DNS zones on the server."""
        return self.execute_dns_cmdlet('Get-DnsServerZone')

    def get_dns_records(self, zone_name: str) -> Dict[str, Any]:
        """Get all DNS records in a specific zone."""
        return self.execute_dns_cmdlet('Get-DnsServerResourceRecord', {'ZoneName': zone_name})

    def get_dns_service_status(self) -> Dict[str, Any]:
        """Get DNS service status."""
        return self.execute_powershell('Get-Service -Name DNS')

    def test_connection(self) -> bool:
        """
        Test if connection is still alive.

        Returns:
            bool: True if connection is alive
        """
        if not self.session:
            return False

        try:
            result = self.execute_powershell('echo test')
            return result['exit_code'] == 0
        except:
            return False

    def disconnect(self):
        """Close WinRM session."""
        if self.session:
            logger.info(f"Disconnecting from {self.host}")
            self.session = None
            self.connected = False

    def __enter__(self):
        """Context manager entry."""
        self.connect()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.disconnect()

    def __repr__(self):
        """String representation."""
        status = "connected" if self.connected else "disconnected"
        return f"<WindowsServerConnection({self.host}:{self.port}, {status})>"


# Convenience function for quick connections
def connect_windows_server(host: str, username: str, password: str, port: int = 5985) -> WindowsServerConnection:
    """
    Create and connect to Windows Server in one step.

    Args:
        host: Windows Server hostname or IP
        username: Authentication username
        password: Authentication password
        port: WinRM port (default: 5985)

    Returns:
        Connected WindowsServerConnection instance

    Example:
        >>> conn = connect_windows_server('192.168.1.100', 'Administrator', 'P@ssw0rd')
        >>> zones = conn.get_dns_zones()
    """
    conn = WindowsServerConnection(host, username, password, port)
    conn.connect()
    return conn


if __name__ == "__main__":
    # Test module
    print("WindowsServerConnection module loaded successfully")
    print("Example usage:")
    print("  conn = WindowsServerConnection('192.168.1.100', 'Administrator', 'Password123')")
    print("  conn.connect()")
    print("  result = conn.execute_powershell('Get-Service -Name DNS')")
    print("  print(result['stdout'])")
    print("  conn.disconnect()")
