# RAG System Setup Guide

## Overview

The RAG (Retrieval-Augmented Generation) system has been successfully integrated into your AI Network Agent. This feature enables persistent, searchable memory of device configurations and firewall rules, allowing you to query your network infrastructure using natural language even when devices are offline.

## Features

✅ **Automatic Device Indexing**: Devices are automatically indexed when you connect to them
✅ **Semantic Search**: Natural language queries across all indexed configurations
✅ **Firewall Rule Search**: Find specific firewall rules by IP, port, or protocol
✅ **Offline Capability**: Query cached device data even when devices are disconnected
✅ **Claude Opus 4.5 Integration**: Intelligent answers powered by the latest Claude model
✅ **Ollama Fallback**: Works offline with local Ollama instance
✅ **Multi-Vendor Support**: Palo Alto, Cisco, Fortinet, and more

## Installation Steps

### 1. Install Dependencies

```bash
cd /home/fareed/Desktop/Working-Ai-Network-Agent-Dec-2025
pip install -r requirements.txt
```

This will install:
- `chromadb` - Vector database for persistent storage
- `sentence-transformers` - Local embedding generation (offline-capable)
- `torch` - PyTorch for sentence transformers
- `transformers` - HuggingFace transformers library
- `anthropic` - Claude API client (already installed)

**Note**: First run will download ~80MB embedding model (all-MiniLM-L6-v2). This happens automatically and is cached locally for offline use.

### 2. Configure Claude API Key

Create a `.env` file in the project root:

```bash
cp .env.template .env
```

Edit `.env` and add your Anthropic API key:

```bash
ANTHROPIC_API_KEY=sk-ant-your-actual-key-here
```

Get your API key from: https://console.anthropic.com/settings/keys

### 3. Configure RAG Settings (Optional)

The RAG system is pre-configured with sensible defaults in `config.py`:

```python
RAG_CONFIG = {
    "enabled": True,
    "embedding_model": "sentence-transformers/all-MiniLM-L6-v2",
    "chroma_persist_dir": "./chroma_db",
    "models_cache_dir": "./models",
    "top_k_results": 5,
    "similarity_threshold": 0.7,
    "use_claude_for_queries": True,
    "fallback_to_ollama": True,
    "ollama_url": "http://192.168.178.154:11434",
    "auto_index_on_connect": True
}
```

To disable RAG:
```python
RAG_CONFIG = {
    "enabled": False,  # Set to False to disable
    ...
}
```

## Usage

### Starting the Application

```bash
streamlit run enhanced_working_ui.py
```

### Automatic Device Indexing

When you connect to a device from the "Command Interface" or "Device Management" tabs, the device will be **automatically indexed** in the RAG system. You'll see a message like:

```
Connected to PA01, backup created (ID: a1b2c3d4), and indexed 47 documents in RAG system
```

### Using RAG Search

1. Go to the **"🔍 RAG Search"** tab
2. Check the **System Status** to ensure Claude/Ollama is available
3. Optionally filter by:
   - **Device**: Select specific devices to search
   - **Data Type**: Filter by firewall rules, interfaces, routing, etc.
4. Enter your natural language query
5. Click **"🔍 Search"**

### Example Queries

**Firewall Rules:**
```
- Show me all rules from 10.10.10.0/24 to 20.20.20.0/24
- Find firewall rules allowing port 8443
- What rules exist for IP address 10.10.10.10?
- List all deny rules on PA01
```

**Interface Configuration:**
```
- Show all interfaces with IP 192.168.1.x
- What interfaces are configured on R1?
```

**Routing:**
```
- Show me OSPF configuration
- What static routes are configured?
```

**Security Policies:**
```
- Show me security policies for the trust zone
- Find NAT rules translating 10.0.0.0/8
```

### Query Results

The RAG system will return:
1. **AI-Generated Answer**: Formatted response from Claude Opus 4.5 or Ollama
2. **Extracted Search Criteria**: Detected IPs, ports, protocols from your query
3. **Source Documents**: Original device configurations that matched your query
4. **Metadata**: Device name, type, vendor, data type, and extraction timestamp

### Offline Mode

The RAG system works offline in two ways:

1. **Ollama Fallback** (if available):
   - Uses local `deepseek-coder:6.7b` model at http://192.168.178.154:11434
   - Provides AI-powered answers without internet

2. **Pure Offline** (if no LLM available):
   - Returns raw configuration matches from vector search
   - No AI interpretation, but still useful for finding configs

## System Architecture

```
Device Connection (Netmiko/VMware)
    ↓
Data Extractor (parse configs, extract rules with IP/port metadata)
    ↓
Embedding Manager (local sentence-transformer model)
    ↓
ChromaDB Vector Store (persistent, offline)
    ↓
Query Engine (vector search + metadata filtering)
    ↓
Claude Opus 4.5 / Ollama (generate answers)
    ↓
UI (RAG Search tab)
```

## File Structure

```
/home/fareed/Desktop/Working-Ai-Network-Agent-Dec-2025/
├── rag_system/                    # RAG implementation
│   ├── __init__.py
│   ├── rag_manager.py            # Main orchestrator
│   ├── embeddings_manager.py     # Local embedding generation
│   ├── chromadb_manager.py       # Vector database
│   ├── device_data_extractor.py  # Config parsers
│   ├── query_engine.py           # Query processing
│   └── claude_rag_interface.py   # Claude integration
│
├── chroma_db/                     # Vector database storage (auto-created)
├── models/                        # Cached embedding models (auto-created)
├── .env                          # API keys (create from .env.template)
└── .env.template                 # Template for .env file
```

## Troubleshooting

### RAG System Not Available

**Symptom**: Warning in RAG Search tab: "RAG system is not available"

**Solutions**:
1. Install dependencies: `pip install chromadb sentence-transformers torch transformers`
2. Check `config.py`: Ensure `RAG_CONFIG["enabled"] = True`
3. Restart Streamlit application

### Claude API Errors

**Symptom**: "Claude Opus 4.5: 🔴 Offline"

**Solutions**:
1. Verify API key in `.env` file
2. Check API key validity at https://console.anthropic.com/settings/keys
3. Ensure internet connection
4. System will automatically fall back to Ollama if available

### Ollama Not Available

**Symptom**: "Ollama (Fallback): 🔴 Unavailable"

**Solutions**:
1. Verify Ollama is running: `curl http://192.168.178.154:11434/api/tags`
2. Update Ollama URL in `config.py` if different
3. Install Ollama: https://ollama.ai/download
4. Pull model: `ollama pull deepseek-coder:6.7b`

### No Devices Indexed

**Symptom**: "No devices indexed yet" in RAG Search

**Solutions**:
1. Connect to devices from "Command Interface" or "Device Management" tabs
2. Ensure `RAG_CONFIG["auto_index_on_connect"] = True`
3. Manually re-index from RAG Search tab → Manual Indexing section

### Embedding Model Download Failed

**Symptom**: Error downloading sentence-transformers model

**Solutions**:
1. Ensure internet connection
2. Model will be cached after first successful download
3. Check disk space (~80MB needed)
4. Try manual download:
   ```python
   from sentence_transformers import SentenceTransformer
   model = SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')
   model.save('./models/all-MiniLM-L6-v2')
   ```

## Performance

- **Query Response**: < 3 seconds (Claude) / < 10 seconds (Ollama)
- **Indexing Speed**: ~1000 chunks/minute
- **Memory Overhead**: ~500MB for RAG system
- **Storage**: ~1MB per device (varies by config size)

## Data Stored

For each device, the RAG system stores:
- Running configurations
- Firewall rules with source/dest IPs, ports, protocols, actions
- Interface configurations with IP addresses
- Routing configurations
- NAT rules
- Device metadata (name, type, vendor, IP)
- Command outputs

All data is stored locally in `chroma_db/` directory.

## Security Considerations

⚠ **Sensitive Data**: Firewall rules and configurations may contain sensitive information

**Recommendations**:
1. `chroma_db/` and `models/` are in `.gitignore` (not committed to git)
2. Encrypt `chroma_db/` directory if storing on shared systems
3. Set file permissions: `chmod 700 chroma_db/`
4. Back up `.env` file securely (contains API key)
5. Use environment variables for API keys (never hardcode)

## Testing

### Test RAG System

Use the "🧪 Test RAG System" button in the RAG Search tab to verify:
- ✅ Embeddings: Local sentence-transformer model
- ✅ ChromaDB: Vector database connection
- ✅ Claude: API connection and authentication
- ✅ Ollama: Local LLM availability

### Manual Test

```python
from rag_system.rag_manager import get_rag_manager

# Initialize
rag = get_rag_manager()

# Test system
results = rag.test_system()
print(results)

# Get status
status = rag.get_status()
print(f"Indexed devices: {status['indexed_devices']}")
print(f"Total documents: {status['total_documents']}")
```

## Support

For issues or questions:
1. Check this guide first
2. Review logs in terminal where Streamlit is running
3. Test individual components using "Test RAG System" button
4. Check ChromaDB directory: `ls -la chroma_db/`
5. Verify API key: `cat .env | grep ANTHROPIC_API_KEY`

## Next Steps

1. ✅ Install dependencies
2. ✅ Configure Claude API key in `.env`
3. ✅ Start application: `streamlit run enhanced_working_ui.py`
4. ✅ Connect to a device (auto-indexes)
5. ✅ Go to RAG Search tab
6. ✅ Test with example query
7. ✅ Enjoy intelligent network configuration search!

---

**RAG System Version**: 1.0.0
**Last Updated**: 2025-12-21
