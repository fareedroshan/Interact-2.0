# Interact 1.0 - Windows Server Installation Guide

## Prerequisites

### 1. Install Python (if not already installed)
1. Download Python 3.8 or higher from: https://www.python.org/downloads/
2. Run the installer
3. **IMPORTANT**: Check the box "Add Python to PATH" during installation
4. Click "Install Now"
5. Verify installation by opening Command Prompt and typing:
   ```cmd
   python --version
   ```

## Quick Start Installation

### Step 1: Copy Files to Windows Server
Copy the entire `Working-Ai-Network-Agent-Dec-2025` folder to your Windows Server

### Step 2: Install Dependencies
1. Navigate to the folder in Windows Explorer
2. **Double-click `install.bat`**
3. Wait for installation to complete (may take 2-5 minutes)

### Step 3: Configure Your Devices
1. Open `config.py` in Notepad or any text editor
2. Update the device credentials and IP addresses
3. Save the file

### Step 4: Run Interact 1.0
1. **Double-click `run.bat`**
2. Your browser will automatically open to http://localhost:8501
3. If it doesn't open automatically, manually navigate to: http://localhost:8501

## Manual Installation (Alternative)

If the batch files don't work, use these commands in Command Prompt:

```cmd
# Navigate to the folder
cd C:\path\to\Working-Ai-Network-Agent-Dec-2025

# Install dependencies
python -m pip install -r requirements.txt

# Run the application
streamlit run enhanced_working_ui.py
```

## Access from Other Computers

To access Interact 1.0 from other computers on your network:

1. Find your Windows Server IP address:
   ```cmd
   ipconfig
   ```
   Look for "IPv4 Address"

2. On other computers, navigate to:
   ```
   http://YOUR_SERVER_IP:8501
   ```
   Example: http://192.168.1.100:8501

## Configure Windows Firewall

If you can't access from other computers, allow port 8501:

1. Open Windows Firewall with Advanced Security
2. Click "Inbound Rules" → "New Rule"
3. Select "Port" → Next
4. Enter port "8501" → Next
5. Allow the connection → Next
6. Apply to all profiles → Next
7. Name it "Interact 1.0" → Finish

## Run as Windows Service (Optional)

To run Interact 1.0 as a Windows Service that starts automatically:

1. Install NSSM (Non-Sucking Service Manager):
   - Download from: https://nssm.cc/download
   - Extract nssm.exe to a folder

2. Run Command Prompt as Administrator

3. Install the service:
   ```cmd
   nssm install Interact1.0 "C:\Python39\python.exe" "-m" "streamlit" "run" "C:\path\to\enhanced_working_ui.py" "--server.port" "8501" "--server.address" "0.0.0.0"
   ```

4. Start the service:
   ```cmd
   nssm start Interact1.0
   ```

## Troubleshooting

### Python not found
- Reinstall Python and check "Add Python to PATH"
- Restart Command Prompt after installation

### Package installation fails
```cmd
python -m pip install --upgrade pip
python -m pip install --upgrade setuptools wheel
python -m pip install -r requirements.txt
```

### Port 8501 already in use
Edit `run.bat` and change the port:
```batch
streamlit run enhanced_working_ui.py --server.port 8502 --server.address 0.0.0.0
```

### Can't connect to devices
- Check firewall settings on Windows Server
- Verify device IP addresses in `config.py`
- Ensure network connectivity between server and devices

## Stopping the Application

- Press `Ctrl+C` in the Command Prompt window
- Or simply close the Command Prompt window

## Updates

To update to a new version:
1. Stop the application
2. Replace files with new version
3. Run `install.bat` again (to install any new dependencies)
4. Run `run.bat` to start

## Support

For issues or questions:
- GitHub: https://github.com/fareedroshan/Working-Ai-Network-Agent-Dec-2025
- Check logs in the Command Prompt window for error messages

---

**Interact 1.0** - AI-Powered Network Management Interface
