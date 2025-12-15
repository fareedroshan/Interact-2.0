@echo off
echo ========================================
echo Starting Interact 1.0...
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please run install.bat first
    pause
    exit /b 1
)

echo Starting Streamlit application...
echo.
echo The web interface will open automatically in your browser
echo If it doesn't open, navigate to: http://localhost:8501
echo.
echo Press Ctrl+C to stop the application
echo.

streamlit run enhanced_working_ui.py --server.port 8501 --server.address 0.0.0.0

pause
