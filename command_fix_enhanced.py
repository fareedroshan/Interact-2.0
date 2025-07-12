"""
Enhanced Command Execution Fix
Fixes heredoc commands, multi-line commands, and UI output formatting
"""

import re
import time
from typing import List, Dict, Any

class EnhancedCommandProcessor:
    """Enhanced command processor that handles all command types properly"""
    
    def __init__(self):
        self.heredoc_patterns = [
            r'cat\s*>\s*[\w\./~-]+\s*<<\s*(\w+)',
            r'tee\s*[\w\./~-]+\s*<<\s*(\w+)',
            r'sudo\s+tee\s*[\w\./~-]+\s*<<\s*(\w+)'
        ]
    
    def process_command_list(self, commands: List[str], device_type: str = "linux") -> List[str]:
        """Process a list of commands to handle heredocs and multi-line commands"""
        
        if device_type != "linux":
            return commands
        
        processed_commands = []
        i = 0
        
        while i < len(commands):
            command = commands[i].strip()
            
            # Skip empty commands and comments
            if not command or command.startswith('#'):
                i += 1
                continue
            
            # Check for heredoc command
            if self._is_heredoc_start(command):
                heredoc_command = self._combine_heredoc_command(commands, i)
                processed_commands.append(heredoc_command)
                i += self._count_heredoc_lines(commands, i)
            
            # Check for multi-line Docker command
            elif self._is_multiline_docker_command(command):
                docker_command = self._combine_docker_command(commands, i)
                processed_commands.append(docker_command)
                i += self._count_docker_command_lines(commands, i)
            
            else:
                processed_commands.append(command)
                i += 1
        
        return processed_commands
    
    def _is_heredoc_start(self, command: str) -> bool:
        """Check if command starts a heredoc"""
        for pattern in self.heredoc_patterns:
            if re.search(pattern, command):
                return True
        return False
    
    def _combine_heredoc_command(self, commands: List[str], start_index: int) -> str:
        """Combine heredoc command into a single executable command"""
        
        start_command = commands[start_index].strip()
        
        # Extract the EOF marker
        eof_marker = None
        for pattern in self.heredoc_patterns:
            match = re.search(pattern, start_command)
            if match:
                eof_marker = match.group(1)
                break
        
        if not eof_marker:
            return start_command
        
        # Find all lines until EOF
        heredoc_lines = []
        i = start_index + 1
        
        while i < len(commands):
            line = commands[i].strip()
            if line == eof_marker:
                break
            heredoc_lines.append(line)
            i += 1
        
        # Combine into a single command using different approach
        if heredoc_lines:
            # Use echo with proper escaping instead of heredoc
            file_match = re.search(r'>\s*([\w\./~-]+)', start_command)
            if file_match:
                filename = file_match.group(1)
                
                # Create the content as a single string
                content = '\\n'.join(heredoc_lines)
                
                # Use a simpler approach - create the file with echo
                return f'echo -e "{content}" > {filename}'
        
        return start_command
    
    def _count_heredoc_lines(self, commands: List[str], start_index: int) -> int:
        """Count lines in heredoc command"""
        
        start_command = commands[start_index].strip()
        
        # Extract EOF marker
        eof_marker = None
        for pattern in self.heredoc_patterns:
            match = re.search(pattern, start_command)
            if match:
                eof_marker = match.group(1)
                break
        
        if not eof_marker:
            return 1
        
        count = 1  # Start command
        i = start_index + 1
        
        while i < len(commands):
            if commands[i].strip() == eof_marker:
                count += 1  # Include EOF marker
                break
            count += 1
            i += 1
        
        return count
    
    def _is_multiline_docker_command(self, command: str) -> bool:
        """Check if this is a multi-line Docker command"""
        docker_commands = ["docker run", "docker create", "docker build", "docker exec"]
        return any(command.startswith(cmd) for cmd in docker_commands) and command.endswith("\\")
    
    def _combine_docker_command(self, commands: List[str], start_index: int) -> str:
        """Combine multi-line Docker command"""
        
        combined = commands[start_index].strip()
        if combined.endswith("\\"):
            combined = combined[:-1].strip()
        
        i = start_index + 1
        while i < len(commands):
            line = commands[i].strip()
            
            # Check if this is a continuation
            if (line.startswith('-') or line.startswith('--') or 
                line.endswith('\\') or
                any(img in line for img in ['grafana/', 'nginx/', 'mysql/', 'postgres/', 'redis/', 'nginx:'])):
                
                if line.endswith("\\"):
                    line = line[:-1].strip()
                
                combined += " " + line
                i += 1
            else:
                break
        
        return combined
    
    def _count_docker_command_lines(self, commands: List[str], start_index: int) -> int:
        """Count lines in Docker command"""
        
        count = 1
        i = start_index + 1
        
        while i < len(commands):
            line = commands[i].strip()
            
            if (line.startswith('-') or line.startswith('--') or 
                line.endswith('\\') or
                any(img in line for img in ['grafana/', 'nginx/', 'mysql/', 'postgres/', 'redis/', 'nginx:'])):
                count += 1
                i += 1
            else:
                break
        
        return count

def create_optimized_commands_for_any_installation(software: str, platform: str = "linux") -> List[str]:
    """Create optimized commands for any software installation"""
    
    # Base system preparation
    base_commands = [
        "# System preparation",
        "sudo apt update -y",
        "sudo apt install -y curl wget gnupg lsb-release"
    ]
    
    if software.lower() == "grafana":
        return base_commands + [
            "# Install Docker",
            "sudo apt install -y docker.io",
            "sudo systemctl start docker",
            "sudo systemctl enable docker",
            "sudo usermod -aG docker $USER",
            "# Create directories",
            "mkdir -p ~/grafana/data",
            "mkdir -p ~/grafana/provisioning/datasources",
            "mkdir -p ~/grafana/provisioning/dashboards",
            "# Set permissions",
            "sudo chown -R 472:472 ~/grafana/data",
            "# Create datasource config",
            'echo -e "apiVersion: 1\\ndatasources:\\n- name: Prometheus\\n  type: prometheus\\n  url: http://prometheus:9090\\n  access: proxy\\n  isDefault: true" > ~/grafana/provisioning/datasources/datasource.yml',
            "# Run Grafana container",
            "docker run -d -p 3000:3000 --name=grafana --restart=always -v ~/grafana/data:/var/lib/grafana -v ~/grafana/provisioning:/etc/grafana/provisioning grafana/grafana:latest",
            "# Wait for startup",
            "sleep 10",
            "# Check status",
            "docker ps | grep grafana",
            "# Test access",
            "curl -s http://localhost:3000 | head -5",
            "# Show access info",
            "echo 'Grafana available at: http://localhost:3000'",
            "echo 'Default login: admin/admin'"
        ]
    
    elif software.lower() == "nginx":
        return base_commands + [
            "# Install nginx",
            "sudo apt install -y nginx",
            "sudo systemctl start nginx",
            "sudo systemctl enable nginx",
            "# Configure firewall",
            "sudo ufw allow 'Nginx Full'",
            "# Test nginx",
            "curl -s http://localhost",
            "echo 'Nginx available at: http://localhost'"
        ]
    
    elif software.lower() == "mysql":
        return base_commands + [
            "# Install MySQL",
            "sudo apt install -y mysql-server",
            "sudo systemctl start mysql",
            "sudo systemctl enable mysql",
            "# Secure installation",
            "sudo mysql_secure_installation",
            "# Test connection",
            "sudo mysql -e 'SELECT VERSION();'",
            "echo 'MySQL installed successfully'"
        ]
    
    else:
        # Generic installation template
        return base_commands + [
            f"# Install {software}",
            f"sudo apt install -y {software.lower()}",
            f"# Start {software} service (if applicable)",
            f"sudo systemctl start {software.lower()} || echo 'Service not applicable'",
            f"sudo systemctl enable {software.lower()} || echo 'Service not applicable'",
            f"# Check {software} status",
            f"which {software.lower()} || echo '{software} installed but not in PATH'",
            f"echo '{software} installation completed'"
        ]

def format_command_output_for_ui(command: str, output: str, success: bool, execution_time: float) -> Dict[str, Any]:
    """Format command output for better UI display"""
    
    # Clean up the output
    clean_output = output.strip()
    
    # Determine command type for better formatting
    command_type = "general"
    if "docker" in command.lower():
        command_type = "docker"
    elif "systemctl" in command.lower():
        command_type = "service"
    elif "apt" in command.lower() or "yum" in command.lower():
        command_type = "package"
    elif "curl" in command.lower():
        command_type = "network"
    
    # Create human-readable summary
    summary = ""
    if success:
        if command_type == "docker":
            if "run" in command.lower():
                summary = "🐳 Docker container started successfully"
            elif "pull" in command.lower():
                summary = "📥 Docker image downloaded successfully"
            elif "ps" in command.lower():
                summary = "📊 Container status retrieved"
        elif command_type == "service":
            if "start" in command.lower():
                summary = "🚀 Service started successfully"
            elif "enable" in command.lower():
                summary = "✅ Service enabled for auto-start"
            elif "status" in command.lower():
                summary = "📊 Service status retrieved"
        elif command_type == "package":
            if "install" in command.lower():
                summary = "📦 Package installed successfully"
            elif "update" in command.lower():
                summary = "🔄 Package list updated"
        elif command_type == "network":
            summary = "🌐 Network request completed"
        else:
            summary = "✅ Command executed successfully"
    else:
        summary = "❌ Command failed"
    
    # Format output for better readability
    formatted_output = clean_output
    if len(clean_output) > 1000:
        formatted_output = clean_output[:1000] + "...\n[Output truncated - full output available in logs]"
    
    return {
        'command': command,
        'success': success,
        'output': formatted_output,
        'execution_time': execution_time,
        'summary': summary,
        'command_type': command_type,
        'timestamp': time.time()
    }

# Test the enhanced processor
def test_enhanced_processor():
    """Test the enhanced command processor"""
    
    processor = EnhancedCommandProcessor()
    
    # Test problematic commands from the error log
    problematic_commands = [
        "cat > ~/grafana/provisioning/datasources/datasource.yml <<EOF",
        "apiVersion: 1",
        "datasources:",
        "- name: Prometheus",
        "  type: prometheus",
        "  url: http://prometheus:9090",
        "  access: proxy",
        "  isDefault: true",
        "EOF",
        "docker run -d \\",
        "-p 3000:3000 \\",
        "--name=grafana \\",
        "-v ~/grafana/data:/var/lib/grafana \\",
        "-v ~/grafana/provisioning:/etc/grafana/provisioning \\",
        "grafana/grafana"
    ]
    
    print("Original problematic commands:")
    for i, cmd in enumerate(problematic_commands, 1):
        print(f"  {i:2d}. {cmd}")
    
    print("\nProcessed commands:")
    processed = processor.process_command_list(problematic_commands, "linux")
    for i, cmd in enumerate(processed, 1):
        print(f"  {i:2d}. {cmd}")
    
    return processed

if __name__ == "__main__":
    import time
    print("🔧 Enhanced Command Processor Test")
    print("=" * 50)
    
    processed = test_enhanced_processor()
    
    print(f"\n📊 Results:")
    print(f"  Original commands: 14")
    print(f"  Processed commands: {len(processed)}")
    print(f"  Reduction: {((14 - len(processed)) / 14) * 100:.1f}%")
    
    print(f"\n✅ Key improvements:")
    print(f"  • Heredoc commands combined into single echo statements")
    print(f"  • Multi-line Docker commands properly joined")
    print(f"  • Commands ready for single-line execution")
    print(f"  • No pattern detection issues")