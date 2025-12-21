#!/bin/bash
# AI Network Agent - Health Monitoring Script
# Monitors application health and sends alerts

# Configuration
APP_URL="http://localhost:5001"
HEALTH_ENDPOINT="$APP_URL/_stcore/health"
LOG_FILE="/home/fareed/Desktop/ai-network-agent/logs/health_monitor.log"
ALERT_EMAIL=""  # Add your email for alerts
CHECK_INTERVAL=60  # Check every 60 seconds
MAX_FAILURES=3
RESTART_SCRIPT="/home/fareed/Desktop/ai-network-agent/start_service.sh"

# Counters
FAILURE_COUNT=0
TOTAL_CHECKS=0
TOTAL_FAILURES=0

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# Create log directory
mkdir -p "$(dirname $LOG_FILE)"

# Function to log messages
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Function to send alert
send_alert() {
    local message=$1
    log "ALERT: $message"

    # Send email if configured
    if [ -n "$ALERT_EMAIL" ]; then
        echo "$message" | mail -s "AI Network Agent Alert" "$ALERT_EMAIL"
    fi

    # You can add other notification methods here:
    # - Slack webhook
    # - Discord webhook
    # - SMS via Twilio
    # - PagerDuty
}

# Function to check application health
check_health() {
    local http_code=$(curl -s -o /dev/null -w "%{http_code}" "$HEALTH_ENDPOINT" --connect-timeout 5 --max-time 10)

    if [ "$http_code" = "200" ]; then
        return 0
    else
        return 1
    fi
}

# Function to check if process is running
check_process() {
    if pgrep -f "streamlit run enhanced_working_ui.py" > /dev/null; then
        return 0
    else
        return 1
    fi
}

# Function to restart application
restart_application() {
    log "Attempting to restart application..."
    if [ -x "$RESTART_SCRIPT" ]; then
        $RESTART_SCRIPT restart
        sleep 10
        if check_health; then
            log "Application restarted successfully"
            send_alert "AI Network Agent was automatically restarted and is now healthy"
            FAILURE_COUNT=0
        else
            log "Failed to restart application"
            send_alert "CRITICAL: Failed to restart AI Network Agent"
        fi
    else
        log "ERROR: Restart script not found or not executable"
    fi
}

# Function to get memory usage
get_memory_usage() {
    ps aux | grep "streamlit run enhanced_working_ui.py" | grep -v grep | awk '{print $4}'
}

# Function to get CPU usage
get_cpu_usage() {
    ps aux | grep "streamlit run enhanced_working_ui.py" | grep -v grep | awk '{print $3}'
}

# Main monitoring loop
log "========================================="
log "Starting AI Network Agent Health Monitor"
log "Health Check URL: $HEALTH_ENDPOINT"
log "Check Interval: ${CHECK_INTERVAL}s"
log "Max Failures: $MAX_FAILURES"
log "========================================="

while true; do
    TOTAL_CHECKS=$((TOTAL_CHECKS + 1))

    # Check if process is running
    if ! check_process; then
        log "ERROR: Application process not found"
        FAILURE_COUNT=$((FAILURE_COUNT + 1))
        restart_application
    # Check health endpoint
    elif check_health; then
        # Get resource usage
        MEM_USAGE=$(get_memory_usage)
        CPU_USAGE=$(get_cpu_usage)

        if [ $FAILURE_COUNT -gt 0 ]; then
            log "Application recovered (Memory: ${MEM_USAGE}%, CPU: ${CPU_USAGE}%)"
            FAILURE_COUNT=0
        fi

        # Log status every 10 checks
        if [ $((TOTAL_CHECKS % 10)) -eq 0 ]; then
            log "Status: HEALTHY | Checks: $TOTAL_CHECKS | Failures: $TOTAL_FAILURES | Memory: ${MEM_USAGE}% | CPU: ${CPU_USAGE}%"
        fi
    else
        FAILURE_COUNT=$((FAILURE_COUNT + 1))
        TOTAL_FAILURES=$((TOTAL_FAILURES + 1))
        log "WARNING: Health check failed (${FAILURE_COUNT}/${MAX_FAILURES})"

        # Restart after MAX_FAILURES
        if [ $FAILURE_COUNT -ge $MAX_FAILURES ]; then
            send_alert "Application failed $MAX_FAILURES consecutive health checks"
            restart_application
        fi
    fi

    sleep $CHECK_INTERVAL
done
