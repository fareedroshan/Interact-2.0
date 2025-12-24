# -*- mode: python ; coding: utf-8 -*-
# PyInstaller spec file for Interact 1.0 Portable

import sys
from PyInstaller.utils.hooks import collect_data_files, collect_submodules

block_cipher = None

# Collect Streamlit data files
streamlit_datas = collect_data_files('streamlit')
streamlit_hiddenimports = collect_submodules('streamlit')

# Additional hidden imports for network libraries and RAG system
hidden_imports = [
    'streamlit',
    'netmiko',
    'paramiko',
    'pandas',
    'numpy',
    'requests',
    'cryptography',
    'bcrypt',
    'pydantic',
    'anthropic',
    'openai',
    'matplotlib',
    'networkx',
    'plotly',
    'loguru',
    'typing_extensions',
    'altair',
    'click',
    'tornado',
    'watchdog',
    'gitpython',
    'pyarrow',
    'PIL',
    'pympler',
    'validators',
    'tenacity',
    'packaging',
    # RAG System dependencies
    'chromadb',
    'sentence_transformers',
    'transformers',
    'torch',
    'hnswlib',
    'tokenizers',
    'huggingface_hub',
    'safetensors',
    'tqdm',
    'filelock',
    'regex',
] + streamlit_hiddenimports

# Data files to include
import os

added_files = [
    ('config.py', '.'),
    ('dynamic_devices.json', '.'),
    ('knowledge_base', 'knowledge_base'),
    ('requirements.txt', '.'),
    ('rag_system', 'rag_system'),
]

# Include .env with credentials if it exists
if os.path.exists('.env'):
    added_files.append(('.env', '.'))
    print("✓ Including .env with API keys")
else:
    added_files.append(('.env.template', '.'))
    print("⚠ .env not found, including template only")

a = Analysis(
    ['enhanced_working_ui.py'],
    pathex=[],
    binaries=[],
    datas=streamlit_datas + added_files,
    hiddenimports=hidden_imports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='Interact1.0',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=None,
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='Interact1.0_Portable',
)
