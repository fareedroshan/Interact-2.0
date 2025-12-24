# AI Network Agent - Portable Version with Credentials

## Overview

The portable build system now includes **all API keys and device credentials** automatically, creating a truly "plug-and-play" package for end users.

---

## What's Included Automatically

### ✅ API Keys (.env file)
```
ANTHROPIC_API_KEY=your_key_here
# DeepSeek API key from config.py
```

### ✅ Device Credentials (config.py)
```python
DEVICE_INVENTORY = {
    "R1": {
        "host": "192.168.178.201",
        "username": "cisco",
        "password": "cisco",
        ...
    },
    "linux-server": {
        "host": "192.168.178.110",
        "username": "fareed",
        "password": "123123",
        ...
    },
    "vCenter": {
        "host": "vcenter.ms.com",
        "username": "administrator@ms.com",
        "password": "P@$$worD12#",
        ...
    }
}
```

### ✅ LLM Configuration
```python
LLM_CONFIG = {
    "api_key": "sk-271251060881451481d784900973fdd2",
    "base_url": "https://api.deepseek.com/v1",
    ...
}
```

---

## Building Portable Version with Credentials

### Step 1: Ensure Credentials Are Set

**Before building**, verify these files contain your credentials:

1. **config.py** - All device passwords and API keys
2. **.env** - Anthropic API key (if using Claude)

### Step 2: Build

```batch
# Windows
build_portable.bat

# Linux/Mac
pyinstaller interact_portable.spec --clean
```

### Step 3: Verify Credentials Were Included

After build completes, check:
```
dist/Interact1.0_Portable/
  ├── config.py         ← Contains device credentials ✓
  ├── .env              ← Contains API keys ✓
  └── Interact1.0.exe   ← Credentials embedded ✓
```

---

## What End Users Get

### Zero Configuration Required!

1. Extract ZIP
2. Double-click `Start_Interact.bat`
3. Everything works immediately:
   - ✅ Can connect to R1, R2, linux-server, vCenter
   - ✅ RAG system with DeepSeek works
   - ✅ Auto-indexing enabled
   - ✅ All features accessible

### No Need To:
- ❌ Edit any files
- ❌ Enter API keys
- ❌ Configure device credentials
- ❌ Set up anything

---

## Security Considerations

### 🔒 Important Security Notes

**This package contains sensitive credentials!**

### Distribution Best Practices:

1. **Encrypt the ZIP file** with password
   ```batch
   7z a -p -mhe=on AI-Agent-Secure.7z Interact1.0_Portable/
   ```

2. **Use secure channels**:
   - Internal network shares
   - VPN-only access
   - Encrypted email
   - Password-protected cloud links

3. **Access Control**:
   - Distribute only to authorized personnel
   - Track who has copies
   - Include expiry date in filename

4. **Audit Trail**:
   - Log who receives packages
   - Version control the builds
   - Revoke compromised credentials

### 🛡️ Additional Security Measures:

#### Option 1: Encrypt Credentials in Code
```python
# In config.py, use base64 or encryption
import base64
PASSWORD = base64.b64decode('encoded_password').decode()
```

#### Option 2: Separate Credentials File
```python
# Create credentials.json (not in Git)
# Load at runtime
with open('credentials.json') as f:
    creds = json.load(f)
```

#### Option 3: Environment Variables
```python
# Users set environment variables on their PC
PASSWORD = os.getenv('DEVICE_PASSWORD')
```

---

## Updating Credentials

### To Update Credentials in Existing Package:

1. **Edit files in package**:
   ```
   dist/Interact1.0_Portable/config.py
   dist/Interact1.0_Portable/.env
   ```

2. **Or rebuild entirely**:
   ```batch
   # Update source files
   # Run build again
   build_portable.bat
   ```

---

## Build Output Example

```
========================================
BUILD COMPLETED SUCCESSFULLY!
========================================

Portable version created in: dist\Interact1.0_Portable\

Credentials included:
  - config.py (with device credentials)
  - .env (with API keys)

WARNING: This package contains sensitive credentials!
Distribute securely and only to authorized users.

Files created:
  - Interact1.0.exe
  - Start_Interact.bat
  - config.py           ← Contains passwords
  - .env                ← Contains API keys
  - README.md
  - rag_system/
  - ... (~500MB total)
```

---

## Distribution Checklist

### Before Distributing:

- [ ] Verify credentials work
- [ ] Test on clean Windows machine
- [ ] Compress with password protection
- [ ] Create distribution documentation
- [ ] Set up secure transfer method
- [ ] Notify recipients securely
- [ ] Track distribution

### Include With Package:

- [ ] README.md (usage instructions)
- [ ] Security guidelines
- [ ] Support contact info
- [ ] Credential change procedures
- [ ] Expiry/update schedule

---

## Example Distribution Email

```
Subject: [SECURE] AI Network Agent - Portable Package

Hi Team,

Attached is the portable AI Network Agent package.

Package Details:
- Filename: AI-Agent-v1.0-2025-12-22.7z
- Password: [Sent separately via SMS/Slack]
- Size: ~400MB compressed
- Credentials: Pre-configured (ready to use)

Setup Instructions:
1. Extract with provided password
2. Run Start_Interact.bat
3. No configuration needed

Security:
- Contains network device credentials
- Do not share outside team
- Delete when no longer needed
- Report any issues immediately

Support: contact-it-team@company.com

Best regards,
IT Team
```

---

## Quick Reference

### Build Command:
```batch
build_portable.bat
```

### What Gets Included:
✅ All device usernames/passwords
✅ All API keys (DeepSeek, Anthropic)
✅ Complete configuration
✅ RAG system
✅ All dependencies

### Security:
🔒 Encrypt ZIP with password
🔒 Use secure distribution channels
🔒 Track recipients
🔒 Audit access

### End User Experience:
1. Extract
2. Run
3. Use immediately (zero setup!)

---

**The portable version is now truly "plug-and-play" with all credentials included!**
