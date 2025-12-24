# Interact 1.0 - Portable Edition

## What is the Portable Edition?

This is a **fully self-contained** version of Interact 1.0 that:
- ✅ Requires **NO Python installation**
- ✅ Runs from **any folder** or USB drive
- ✅ Works on **any Windows computer** (Windows 10/11, Server 2016+)
- ✅ Includes **all dependencies** bundled together
- ✅ **Zero installation** - just extract and run!

---

## Quick Start (2 Steps)

### 1. Extract the Folder
Copy the entire `Interact1.0_Portable` folder to:
- Your Desktop
- A USB drive
- Any folder on your computer
- A network share

### 2. Run the Application
**Double-click: `Start_Interact.bat`**

That's it! Your browser will automatically open to http://localhost:8501

---

## ⚠️ IMPORTANT: Credentials Included

**This portable version includes pre-configured credentials:**

✅ **API Keys** (in `.env` file):
  - DeepSeek API key
  - Anthropic API key (if configured)

✅ **Device Credentials** (in `config.py`):
  - Router/Switch usernames and passwords
  - Linux server credentials
  - VMware vCenter credentials
  - Firewall login details

✅ **Ready to Use**:
  - No setup required
  - Connect to devices immediately
  - All features enabled

🔒 **Security Notice**:
  - Keep this folder secure
  - Do not share publicly
  - Distribute only to authorized users
  - Change passwords if compromised

---

## Accessing from Other Computers

### Find Your Computer's IP Address:
1. Open Command Prompt
2. Type: `ipconfig`
3. Look for "IPv4 Address" (e.g., 192.168.1.100)

### Access from Another Computer:
Open a browser and go to: `http://YOUR_IP:8501`

Example: `http://192.168.1.100:8501`

---

## Features

### What Can Interact 1.0 Do?

- 🔧 **Multi-Vendor Support**: Cisco, Aruba, Juniper, HP, Dell, Palo Alto, FortiGate
- 🤖 **AI-Powered Commands**: Natural language to network commands
- 📊 **Real-Time Monitoring**: Device health, interfaces, routing
- 🔐 **Secure Management**: SSH/NETCONF/RESTCONF support
- 📝 **Configuration Backup**: Automated backups and version control
- 🛠️ **Troubleshooting**: AI-assisted problem diagnosis
- 📈 **Network Insights**: Topology mapping and analysis

---

## Folder Structure

```
Interact1.0_Portable/
├── Start_Interact.bat          ← Double-click to run!
├── Interact1.0.exe              ← Main executable
├── config.py                    ← Your device configuration
├── dynamic_devices.json         ← Device database
├── knowledge_base/              ← Network knowledge
├── _internal/                   ← Dependencies (don't modify)
└── README.md                    ← This file
```

---

## Configuration Guide

### Editing config.py

Open `config.py` and update the `DEVICE_CONFIGS` section:

```python
DEVICE_CONFIGS = {
    "cisco_router_1": {
        "device_type": "cisco_ios",
        "ip": "192.168.1.1",        # ← Your device IP
        "username": "admin",         # ← Your username
        "password": "your_password", # ← Your password
        "port": 22,
    },
    "aruba_switch_1": {
        "device_type": "aruba_os",
        "ip": "192.168.1.2",
        "username": "admin",
        "password": "your_password",
    },
    # Add more devices as needed
}
```

### Supported Device Types:
- `cisco_ios` - Cisco IOS/IOS-XE
- `cisco_nxos` - Cisco Nexus
- `aruba_os` - Aruba switches
- `juniper_junos` - Juniper devices
- `hp_procurve` - HP ProCurve switches
- `dell_os10` - Dell OS10
- `paloalto_panos` - Palo Alto firewalls
- `fortinet` - FortiGate firewalls

---

## Firewall Configuration (For Remote Access)

If you want to access from other computers, allow port 8501:

### Windows Firewall:
1. Open "Windows Defender Firewall with Advanced Security"
2. Click "Inbound Rules" → "New Rule"
3. Select "Port" → Next
4. Enter port `8501` → Next
5. Allow the connection → Next
6. Apply to all profiles → Next
7. Name: "Interact 1.0" → Finish

### Or use PowerShell (Run as Administrator):
```powershell
New-NetFirewallRule -DisplayName "Interact 1.0" -Direction Inbound -Protocol TCP -LocalPort 8501 -Action Allow
```

---

## Troubleshooting

### The application won't start
- **Check antivirus**: Some antivirus software may block the executable
- **Run as Administrator**: Right-click `Start_Interact.bat` → "Run as administrator"
- **Check port 8501**: Make sure nothing else is using port 8501

### Browser doesn't open automatically
- Manually navigate to: `http://localhost:8501`
- Try a different browser (Chrome, Firefox, Edge)

### Can't connect to devices
1. Verify device IP addresses in `config.py`
2. Test connectivity: `ping YOUR_DEVICE_IP`
3. Check firewall rules on devices
4. Verify credentials are correct

### "Port 8501 already in use" error
1. Close any other instances of Interact 1.0
2. Or edit `Start_Interact.bat` and change port:
   ```batch
   Interact1.0.exe --server.port 8502
   ```

### Application runs slowly
- This is normal on first launch (2-3 minutes)
- Subsequent launches will be faster
- Ensure you have at least 2GB free RAM

---

## Running from USB Drive

### Advantages:
- ✅ Carry your network management tool anywhere
- ✅ No installation on host computers
- ✅ Consistent configuration across locations

### Best Practices:
1. Use USB 3.0 or faster for better performance
2. Keep a backup copy of your `config.py`
3. Eject safely after use

### Recommended USB Size:
- Minimum: 500 MB
- Recommended: 1 GB or larger

---

## Security Considerations

### Protecting Credentials:
1. **Never share** the `config.py` file - it contains passwords
2. Use **strong passwords** for device access
3. Consider using **SSH keys** instead of passwords
4. Keep the portable folder in a **secure location**

### Network Security:
- Only expose port 8501 on trusted networks
- Use HTTPS proxy if accessing over internet
- Implement VPN for remote access
- Regularly update device firmware

---

## Updating the Portable Version

### To Update to a New Version:
1. Download the new portable release
2. Copy your `config.py` to the new folder
3. Copy your `dynamic_devices.json` to the new folder
4. Delete the old folder
5. Use the new version

### Backing Up Your Configuration:
```batch
REM Create a backup
copy config.py config.py.backup
copy dynamic_devices.json dynamic_devices.json.backup
```

---

## Performance Tips

### Optimal Performance:
- **RAM**: 4GB or more recommended
- **Storage**: SSD preferred over HDD
- **Network**: Gigabit LAN for best device response
- **Browsers**: Chrome or Edge recommended

### Reducing Resource Usage:
1. Close unused browser tabs
2. Limit simultaneous device connections
3. Clear browser cache periodically

---

## Advanced Usage

### Running on Different Port:
Edit `Start_Interact.bat`:
```batch
Interact1.0.exe --server.port 8502 --server.address 0.0.0.0
```

### Running on Specific Network Interface:
```batch
Interact1.0.exe --server.address 192.168.1.100
```

### Headless Mode (No Browser):
```batch
Interact1.0.exe --server.headless true
```

---

## System Requirements

### Minimum:
- Windows 10/11 or Server 2016+
- 2GB RAM
- 500MB free disk space
- Network connectivity

### Recommended:
- Windows 10/11 (64-bit)
- 4GB RAM or more
- 1GB free disk space
- SSD storage
- Gigabit network interface

---

## Support & Resources

### Documentation:
- Full documentation: See original README.md
- Device management guide: DEVICE_MANAGEMENT_GUIDE.md
- Deployment guide: DEPLOYMENT_GUIDE.md

### Need Help?
- GitHub Issues: https://github.com/fareedroshan/Working-Ai-Network-Agent-Dec-2025
- Check the Command Prompt window for error messages
- Review device logs for connectivity issues

### Building Your Own Portable Version:
If you have the source code and want to build a portable version:
```batch
REM From the source directory
build_portable.bat
```

---

## License & Credits

**Interact 1.0** - AI-Powered Network Management Interface

This portable version includes:
- Python runtime (embedded)
- Streamlit framework
- Network automation libraries (Netmiko, Paramiko, NAPALM)
- AI integration libraries
- All dependencies and requirements

---

## Changelog

### Portable Edition Features:
- ✅ Zero installation required
- ✅ Fully self-contained executable
- ✅ USB drive compatible
- ✅ No Python dependency
- ✅ Simplified launcher
- ✅ Optimized startup time
- ✅ Reduced file size with UPX compression

---

## Tips for Network Engineers

### Daily Workflow:
1. Launch Interact 1.0 from USB or local folder
2. Review device health dashboard
3. Execute maintenance commands via AI interface
4. Export reports and configurations
5. Close application when done

### Best Practices:
- Keep device credentials updated in config.py
- Regularly backup configurations
- Test changes in staging environment first
- Monitor application logs for issues
- Update to latest version periodically

### Integration Ideas:
- Use with jump hosts for secure access
- Combine with documentation tools
- Integrate with ticketing systems
- Schedule automated backups

---

**Ready to start? Double-click `Start_Interact.bat`!**
