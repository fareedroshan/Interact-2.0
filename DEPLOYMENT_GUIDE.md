# 🚀 AI Network Agent - Deployment Guide
## How to Keep the Application Always Running

This guide covers multiple methods to ensure your AI Network Agent runs continuously and automatically restarts on failure.

---

## 📋 Table of Contents

1. [Method 1: Systemd Service (Recommended for Linux)](#method-1-systemd-service)
2. [Method 2: Auto-Restart Script](#method-2-auto-restart-script)
3. [Method 3: Docker with Auto-Restart](#method-3-docker-with-auto-restart)
4. [Method 4: Screen/Tmux (Simple)](#method-4-screentmux)
5. [Method 5: PM2 Process Manager](#method-5-pm2-process-manager)
6. [Health Monitoring](#health-monitoring)
7. [Troubleshooting](#troubleshooting)

---

## Method 1: Systemd Service ⭐ (Recommended)

**Best for:** Production Linux servers with systemd

### Step 1: Fix Permissions
```bash
cd /home/fareed/Desktop/ai-network-agent
./fix_permissions.sh
```

### Step 2: Create Virtual Environment
```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### Step 3: Install Systemd Service
```bash
# Copy service file to systemd directory
sudo cp ai-network-agent.service /etc/systemd/system/

# Reload systemd daemon
sudo systemctl daemon-reload

# Enable service to start on boot
sudo systemctl enable ai-network-agent

# Start the service
sudo systemctl start ai-network-agent
```

### Step 4: Manage the Service
```bash
# Check status
sudo systemctl status ai-network-agent

# Stop service
sudo systemctl stop ai-network-agent

# Restart service
sudo systemctl restart ai-network-agent

# View logs
sudo journalctl -u ai-network-agent -f

# View application logs
tail -f logs/service.log
tail -f logs/error.log
```

### Features:
- ✅ Automatic start on system boot
- ✅ Auto-restart on crash (max 5 retries in 400 seconds)
- ✅ Resource limits (2GB RAM, 200% CPU)
- ✅ Proper logging
- ✅ Runs as specific user (fareed)

---

## Method 2: Auto-Restart Script

**Best for:** Simple setup without systemd

### Usage:

```bash
# Make script executable (already done)
chmod +x start_service.sh

# Start the application
./start_service.sh start

# Check status
./start_service.sh status

# Stop the application
./start_service.sh stop

# Restart the application
./start_service.sh restart

# Start with auto-restart monitoring (keeps running forever)
./start_service.sh monitor
```

### Run in Background with Auto-Restart:
```bash
# Start monitoring in background
nohup ./start_service.sh monitor > logs/monitor.log 2>&1 &

# Or use screen/tmux (see Method 4)
screen -dmS ai-agent ./start_service.sh monitor
```

### Features:
- ✅ Simple to use
- ✅ Auto-restart on crash
- ✅ PID file management
- ✅ Health checking every 30 seconds
- ✅ Detailed logging

---

## Method 3: Docker with Auto-Restart ⭐

**Best for:** Containerized deployments, consistent environments

### Step 1: Install Docker
```bash
# If Docker not installed
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

### Step 2: Build and Run

**Option A: Using Docker Compose (Recommended)**
```bash
# Build and start
docker-compose up -d

# View logs
docker-compose logs -f

# Stop
docker-compose down

# Restart
docker-compose restart

# Check status
docker-compose ps
```

**Option B: Using Docker CLI**
```bash
# Build image
docker build -t ai-network-agent:latest .

# Run container with auto-restart
docker run -d \
  --name ai-network-agent \
  --restart unless-stopped \
  -p 5001:5001 \
  -v $(pwd)/agent_memory:/app/agent_memory \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/dynamic_devices.json:/app/dynamic_devices.json \
  ai-network-agent:latest

# View logs
docker logs -f ai-network-agent

# Stop container
docker stop ai-network-agent

# Start container
docker start ai-network-agent
```

### Features:
- ✅ Isolated environment
- ✅ Easy deployment
- ✅ Auto-restart: `unless-stopped` policy
- ✅ Health checks built-in
- ✅ Resource limits
- ✅ Persistent data with volumes

---

## Method 4: Screen/Tmux (Simple)

**Best for:** Quick testing, development

### Using Screen:
```bash
# Install screen
sudo apt-get install screen

# Start in screen session
screen -S ai-agent

# Inside screen, run:
source venv/bin/activate
streamlit run enhanced_working_ui.py --server.port 5001 --server.address 0.0.0.0

# Detach from screen: Press Ctrl+A, then D

# Reattach to screen
screen -r ai-agent

# List all screen sessions
screen -ls

# Kill screen session
screen -X -S ai-agent quit
```

### Using Tmux:
```bash
# Install tmux
sudo apt-get install tmux

# Start tmux session
tmux new -s ai-agent

# Inside tmux, run:
source venv/bin/activate
streamlit run enhanced_working_ui.py --server.port 5001 --server.address 0.0.0.0

# Detach: Press Ctrl+B, then D

# Reattach
tmux attach -t ai-agent

# List sessions
tmux ls

# Kill session
tmux kill-session -t ai-agent
```

### Features:
- ✅ Very simple
- ✅ Survives SSH disconnection
- ⚠️ No auto-restart on crash
- ⚠️ Manual restart needed

---

## Method 5: PM2 Process Manager

**Best for:** Node.js users, advanced process management

### Step 1: Install PM2
```bash
# Install Node.js and npm if not installed
sudo apt-get install nodejs npm

# Install PM2 globally
sudo npm install -g pm2
```

### Step 2: Create PM2 Config
Create file `ecosystem.config.js`:
```javascript
module.exports = {
  apps: [{
    name: 'ai-network-agent',
    script: 'venv/bin/streamlit',
    args: 'run enhanced_working_ui.py --server.port 5001 --server.address 0.0.0.0 --server.headless true',
    cwd: '/home/fareed/Desktop/ai-network-agent',
    instances: 1,
    autorestart: true,
    watch: false,
    max_memory_restart: '2G',
    env: {
      NODE_ENV: 'production'
    }
  }]
};
```

### Step 3: Use PM2
```bash
# Start application
pm2 start ecosystem.config.js

# Or start directly
pm2 start venv/bin/streamlit --name ai-agent -- run enhanced_working_ui.py --server.port 5001

# Monitor
pm2 monit

# List processes
pm2 list

# Logs
pm2 logs ai-agent

# Restart
pm2 restart ai-agent

# Stop
pm2 stop ai-agent

# Enable startup on boot
pm2 startup
pm2 save
```

### Features:
- ✅ Advanced process management
- ✅ Auto-restart
- ✅ Built-in monitoring
- ✅ Log management
- ✅ Startup on boot

---

## Health Monitoring

### Run Health Monitor
```bash
# Make executable
chmod +x health_monitor.sh

# Run in background
nohup ./health_monitor.sh > logs/monitor.log 2>&1 &

# Or with screen
screen -dmS health-monitor ./health_monitor.sh

# View monitor logs
tail -f logs/health_monitor.log
```

### Features:
- ✅ Checks health every 60 seconds
- ✅ Auto-restart after 3 failures
- ✅ Resource usage monitoring
- ✅ Email alerts (configure ALERT_EMAIL)
- ✅ Detailed logging

### Configure Email Alerts
Edit `health_monitor.sh`:
```bash
ALERT_EMAIL="your-email@example.com"
```

---

## 🔥 Quick Start (Recommended Setup)

**For Production Linux Server:**
```bash
# 1. Fix permissions
./fix_permissions.sh

# 2. Install as systemd service
sudo cp ai-network-agent.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable ai-network-agent
sudo systemctl start ai-network-agent

# 3. Start health monitoring
nohup ./health_monitor.sh > logs/monitor.log 2>&1 &

# 4. Check status
sudo systemctl status ai-network-agent
```

**For Docker:**
```bash
# Just run this
docker-compose up -d
```

---

## 📊 Accessing the Application

After starting with any method:
- **Local:** http://localhost:5001
- **Network:** http://YOUR-SERVER-IP:5001

---

## 🔧 Troubleshooting

### Application Won't Start
```bash
# Check if port is already in use
sudo lsof -i :5001
sudo netstat -tulpn | grep 5001

# Kill process using port
sudo kill -9 <PID>

# Check logs
tail -f logs/service.log
tail -f logs/error.log
```

### Systemd Service Issues
```bash
# View detailed status
sudo systemctl status ai-network-agent -l

# View logs
sudo journalctl -u ai-network-agent -n 50

# Reload after editing service file
sudo systemctl daemon-reload
sudo systemctl restart ai-network-agent
```

### Docker Issues
```bash
# View container logs
docker logs ai-network-agent

# Check container status
docker ps -a

# Rebuild container
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

### Check Application Health
```bash
# Test health endpoint
curl http://localhost:5001/_stcore/health

# Check if process is running
ps aux | grep streamlit

# Check resource usage
top -p $(pgrep -f streamlit)
```

---

## 🎯 Recommendations

| Use Case | Recommended Method |
|----------|-------------------|
| Production Linux Server | Systemd Service + Health Monitor |
| Docker/Kubernetes | Docker Compose |
| Development/Testing | Screen or Auto-Restart Script |
| Multi-App Server | PM2 or Docker |
| Quick Demo | Screen/Tmux |

---

## 📝 Notes

- Always ensure the virtual environment is created before using systemd or scripts
- Configure firewall to allow port 5001
- For production, consider using reverse proxy (nginx) with SSL
- Regularly monitor logs and resource usage
- Set up log rotation to prevent disk space issues

---

## 🔐 Security Considerations

```bash
# Set proper file permissions
chmod 600 .env
chmod 644 *.py
chmod 755 *.sh

# Run as non-root user (already configured in systemd)

# Use firewall
sudo ufw allow 5001/tcp
```

---

## 📧 Support

If you encounter issues:
1. Check logs in `logs/` directory
2. Verify virtual environment is activated
3. Ensure all dependencies are installed
4. Check system resources (RAM, CPU, disk)

---

**Made with ❤️ for reliable deployments**
