@echo off
echo ========================================
echo Interact 1.0 - Portable Build Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher from https://www.python.org/downloads/
    pause
    exit /b 1
)

echo Python found:
python --version
echo.

echo Step 1: Installing PyInstaller and dependencies...
echo.
python -m pip install --upgrade pip
python -m pip install pyinstaller
python -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Step 2: Cleaning previous builds...
echo.
if exist "build\" rmdir /s /q "build"
if exist "dist\" rmdir /s /q "dist"
if exist "__pycache__\" rmdir /s /q "__pycache__"

echo.
echo Step 3: Building portable executable...
echo This may take 5-10 minutes...
echo.

pyinstaller interact_portable.spec --clean

if errorlevel 1 (
    echo.
    echo ERROR: Build failed
    pause
    exit /b 1
)

echo.
echo Step 4: Creating portable package folder...
echo.

REM Create dedicated portable package folder
set PORTABLE_DIR=AI-Network-Agent-Portable
if exist "%PORTABLE_DIR%\" rmdir /s /q "%PORTABLE_DIR%"
mkdir "%PORTABLE_DIR%"

echo Copying files to %PORTABLE_DIR%...
echo.

REM Copy all files from dist to portable folder
xcopy /E /I /Y "dist\Interact1.0_Portable\*" "%PORTABLE_DIR%\"

REM Copy configuration and data files with credentials
copy /Y "config.py" "%PORTABLE_DIR%\"
copy /Y "dynamic_devices.json" "%PORTABLE_DIR%\"
copy /Y ".env" "%PORTABLE_DIR%\" 2>nul
copy /Y "README_PORTABLE.md" "%PORTABLE_DIR%\README.md" 2>nul

REM Copy all Python files (for reference/modification)
copy /Y "*.py" "dist\Interact1.0_Portable\" >nul 2>&1

echo.
echo Credentials included:
echo   - config.py (with device credentials)
echo   - .env (with API keys)
echo.
echo WARNING: This package contains sensitive credentials!
echo Distribute securely and only to authorized users.
echo.

REM Copy knowledge base if exists
if exist "knowledge_base\" (
    if not exist "dist\Interact1.0_Portable\knowledge_base\" mkdir "dist\Interact1.0_Portable\knowledge_base"
    xcopy /E /I /Y "knowledge_base\*" "dist\Interact1.0_Portable\knowledge_base\"
)

echo.
echo Step 5: Creating launcher script...
echo.

(
echo @echo off
echo echo ========================================
echo echo Starting Interact 1.0 Portable...
echo echo ========================================
echo echo.
echo echo The web interface will open automatically in your browser
echo echo If it doesn't open, navigate to: http://localhost:8501
echo echo.
echo echo Press Ctrl+C to stop the application
echo echo.
echo start http://localhost:8501
echo Interact1.0.exe
echo pause
) > "dist\Interact1.0_Portable\Start_Interact.bat"

echo.
echo ========================================
echo BUILD COMPLETED SUCCESSFULLY!
echo ========================================
echo.
echo Portable version created in: %PORTABLE_DIR%\
echo.
echo Ready to distribute:
echo 1. Compress "%PORTABLE_DIR%" to ZIP
echo 2. Share with users
echo 3. Users extract and run Start_Interact.bat
echo 4. No Python installation required!
echo.
echo Package location:
cd
echo.
echo Folder size:
dir "%PORTABLE_DIR%" | find "File(s)"
echo.
echo Next step: Compress to ZIP for distribution
echo   Example: Right-click "%PORTABLE_DIR%" -^> Send to -^> Compressed folder
echo.
pause
