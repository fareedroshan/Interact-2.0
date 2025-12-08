#!/bin/bash
# AI Network Agent - Quick Installation Script
# This script sets up the application to run automatically

set -e  # Exit on error

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# Configuration
APP_DIR="/home/fareed/Desktop/ai-network-agent"
VENV_DIR="$APP_DIR/venv"

# Print banner
echo -e "${BLUE}"
echo "╔═══════════════════════════════════════════════════════╗"
echo "║   AI Network Agent - Installation Script             ║"
echo "║   Production Deployment Setup                         ║"
echo "╚═══════════════════════════════════════════════════════╝"
echo -e "${NC}"

# Check if running as root for systemd installation
if [ "$EUID" -eq 0 ]; then
   echo -e "${RED}Please run without sudo. Script will ask for sudo when needed.${NC}"
   exit 1
fi

# Function to print step
step() {
    echo -e "\n${BLUE}➜ $1${NC}"
}

# Function to print success
success() {
    echo -e "${GREEN}✓ $1${NC}"
}

# Function to print warning
warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

# Function to print error
error() {
    echo -e "${RED}✗ $1${NC}"
}

# Step 1: Check prerequisites
step "Checking prerequisites..."

if ! command -v python3 &> /dev/null; then
    error "Python 3 is not installed"
    exit 1
fi
success "Python 3 found: $(python3 --version)"

if ! command -v pip3 &> /dev/null; then
    error "pip3 is not installed"
    exit 1
fi
success "pip3 found"

# Step 2: Fix permissions
step "Fixing file permissions..."
if [ -f "$APP_DIR/fix_permissions.sh" ]; then
    cd "$APP_DIR"
    ./fix_permissions.sh
    success "Permissions fixed"
else
    warning "fix_permissions.sh not found, skipping"
fi

# Step 3: Create virtual environment
step "Setting up virtual environment..."
if [ ! -d "$VENV_DIR" ]; then
    python3 -m venv "$VENV_DIR"
    success "Virtual environment created"
else
    success "Virtual environment already exists"
fi

# Step 4: Install dependencies
step "Installing Python dependencies..."
source "$VENV_DIR/bin/activate"
pip install --upgrade pip
pip install -r "$APP_DIR/requirements.txt"
success "Dependencies installed"

# Step 5: Create necessary directories
step "Creating directories..."
mkdir -p "$APP_DIR/logs"
mkdir -p "$APP_DIR/agent_memory"
mkdir -p "$APP_DIR/research_cache"
mkdir -p "$APP_DIR/scenarios"
mkdir -p "$APP_DIR/vendor_templates"
mkdir -p "$APP_DIR/knowledge_base"
success "Directories created"

# Step 6: Choose installation method
echo -e "\n${YELLOW}Choose installation method:${NC}"
echo "1) Systemd Service (Recommended for Linux servers)"
echo "2) Auto-Restart Script (Simple, no systemd required)"
echo "3) Docker (Containerized deployment)"
echo "4) Manual (I'll run it myself)"
echo ""
read -p "Enter choice [1-4]: " choice

case $choice in
    1)
        step "Installing Systemd Service..."

        # Copy service file
        sudo cp "$APP_DIR/ai-network-agent.service" /etc/systemd/system/
        sudo systemctl daemon-reload
        success "Service file installed"

        # Ask to enable and start
        read -p "Enable service to start on boot? [y/N]: " enable_boot
        if [[ $enable_boot =~ ^[Yy]$ ]]; then
            sudo systemctl enable ai-network-agent
            success "Service enabled to start on boot"
        fi

        read -p "Start service now? [y/N]: " start_now
        if [[ $start_now =~ ^[Yy]$ ]]; then
            sudo systemctl start ai-network-agent
            sleep 3
            sudo systemctl status ai-network-agent --no-pager
            success "Service started"
        fi

        echo -e "\n${GREEN}Systemd installation complete!${NC}"
        echo "Manage the service with:"
        echo "  sudo systemctl start|stop|restart|status ai-network-agent"
        echo "  sudo journalctl -u ai-network-agent -f"
        ;;

    2)
        step "Setting up Auto-Restart Script..."

        chmod +x "$APP_DIR/start_service.sh"
        success "Script is ready"

        read -p "Start the application now? [y/N]: " start_now
        if [[ $start_now =~ ^[Yy]$ ]]; then
            "$APP_DIR/start_service.sh" start
            sleep 2
            "$APP_DIR/start_service.sh" status
        fi

        echo -e "\n${GREEN}Auto-restart script setup complete!${NC}"
        echo "Manage the application with:"
        echo "  ./start_service.sh start|stop|restart|status|monitor"
        echo ""
        echo "To run with monitoring in background:"
        echo "  nohup ./start_service.sh monitor > logs/monitor.log 2>&1 &"
        ;;

    3)
        step "Setting up Docker..."

        if ! command -v docker &> /dev/null; then
            error "Docker is not installed"
            echo "Install Docker with:"
            echo "  curl -fsSL https://get.docker.com -o get-docker.sh"
            echo "  sudo sh get-docker.sh"
            exit 1
        fi

        if ! command -v docker-compose &> /dev/null; then
            error "Docker Compose is not installed"
            echo "Install Docker Compose:"
            echo "  sudo apt-get install docker-compose"
            exit 1
        fi

        success "Docker found"

        read -p "Build and start container now? [y/N]: " start_now
        if [[ $start_now =~ ^[Yy]$ ]]; then
            cd "$APP_DIR"
            docker-compose up -d --build
            sleep 5
            docker-compose ps
            success "Container started"
        fi

        echo -e "\n${GREEN}Docker setup complete!${NC}"
        echo "Manage with:"
        echo "  docker-compose up -d    # Start"
        echo "  docker-compose down     # Stop"
        echo "  docker-compose logs -f  # View logs"
        ;;

    4)
        echo -e "\n${GREEN}Manual setup selected${NC}"
        echo "To run manually:"
        echo "  cd $APP_DIR"
        echo "  source venv/bin/activate"
        echo "  streamlit run enhanced_working_ui.py --server.port 5001 --server.address 0.0.0.0"
        ;;

    *)
        error "Invalid choice"
        exit 1
        ;;
esac

# Ask about health monitoring
echo ""
read -p "Install health monitoring? [y/N]: " install_monitor
if [[ $install_monitor =~ ^[Yy]$ ]]; then
    step "Setting up health monitoring..."
    chmod +x "$APP_DIR/health_monitor.sh"

    read -p "Start health monitor now? [y/N]: " start_monitor
    if [[ $start_monitor =~ ^[Yy]$ ]]; then
        nohup "$APP_DIR/health_monitor.sh" > "$APP_DIR/logs/monitor.log" 2>&1 &
        success "Health monitor started in background"
    fi

    echo "Monitor logs: tail -f $APP_DIR/logs/health_monitor.log"
fi

# Final instructions
echo -e "\n${GREEN}╔═══════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║   Installation Complete! 🎉                           ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}Access your application at:${NC}"
echo "  Local:   http://localhost:5001"
echo "  Network: http://$(hostname -I | awk '{print $1}'):5001"
echo ""
echo -e "${BLUE}Documentation:${NC}"
echo "  Read DEPLOYMENT_GUIDE.md for detailed instructions"
echo ""
echo -e "${BLUE}Logs location:${NC}"
echo "  $APP_DIR/logs/"
echo ""
echo "Happy automating! 🚀"
