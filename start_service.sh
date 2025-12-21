#!/bin/bash
# AI Network Agent - Auto-Restart Startup Script
# This script keeps the application running and auto-restarts on failure

# Configuration
APP_DIR="/home/fareed/Desktop/ai-network-agent"
VENV_DIR="$APP_DIR/venv"
LOG_DIR="$APP_DIR/logs"
PID_FILE="$APP_DIR/ai-agent.pid"
PORT=5001

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Create logs directory if it doesn't exist
mkdir -p "$LOG_DIR"

# Function to log messages
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_DIR/startup.log"
}

# Function to check if app is running
is_running() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p $PID > /dev/null 2>&1; then
            return 0
        fi
    fi
    return 1
}

# Function to start the application
start_app() {
    log "Starting AI Network Agent..."

    # Check if venv exists
    if [ ! -d "$VENV_DIR" ]; then
        log "Virtual environment not found. Creating..."
        python3 -m venv "$VENV_DIR"
        source "$VENV_DIR/bin/activate"
        pip install -r "$APP_DIR/requirements.txt"
    else
        source "$VENV_DIR/bin/activate"
    fi

    # Start streamlit in background
    cd "$APP_DIR"
    nohup streamlit run enhanced_working_ui.py \
        --server.port $PORT \
        --server.address 0.0.0.0 \
        --server.headless true \
        > "$LOG_DIR/streamlit.log" 2>&1 &

    # Save PID
    echo $! > "$PID_FILE"
    log "Application started with PID $(cat $PID_FILE)"
    log "Access at: http://localhost:$PORT"
}

# Function to stop the application
stop_app() {
    if is_running; then
        PID=$(cat "$PID_FILE")
        log "Stopping AI Network Agent (PID: $PID)..."
        kill $PID 2>/dev/null
        sleep 2

        # Force kill if still running
        if ps -p $PID > /dev/null 2>&1; then
            kill -9 $PID 2>/dev/null
        fi

        rm -f "$PID_FILE"
        log "Application stopped"
    else
        log "Application is not running"
    fi
}

# Function to restart the application
restart_app() {
    log "Restarting application..."
    stop_app
    sleep 2
    start_app
}

# Main loop for auto-restart
auto_restart_loop() {
    log "Starting auto-restart monitoring..."

    while true; do
        if ! is_running; then
            log "Application not running. Starting..."
            start_app
        fi

        # Check every 30 seconds
        sleep 30
    done
}

# Handle command line arguments
case "$1" in
    start)
        if is_running; then
            echo -e "${YELLOW}Application is already running${NC}"
        else
            start_app
        fi
        ;;
    stop)
        stop_app
        ;;
    restart)
        restart_app
        ;;
    status)
        if is_running; then
            PID=$(cat "$PID_FILE")
            echo -e "${GREEN}Application is running (PID: $PID)${NC}"
            echo "Access at: http://localhost:$PORT"
        else
            echo -e "${RED}Application is not running${NC}"
        fi
        ;;
    monitor)
        auto_restart_loop
        ;;
    *)
        echo "Usage: $0 {start|stop|restart|status|monitor}"
        echo ""
        echo "  start   - Start the application"
        echo "  stop    - Stop the application"
        echo "  restart - Restart the application"
        echo "  status  - Check application status"
        echo "  monitor - Start with auto-restart monitoring"
        exit 1
        ;;
esac

exit 0
