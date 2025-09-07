@echo off
REM Ensure we're in the backend directory
cd /d "%~dp0"

echo ========================================
echo    FlowCode Backend Startup Script
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ❌ Error: Python is not installed or not in PATH
    echo Please install Python 3.8+ and try again
    pause
    exit /b 1
)

REM Check if virtual environment exists (check both current dir and parent dir)
if not exist "venv" (
    if exist "..\venv" (
        echo 🔧 Using existing virtual environment from parent directory...
        set VENV_PATH=..\venv
    ) else (
        echo 📦 Creating virtual environment...
        python -m venv venv
        if errorlevel 1 (
            echo ❌ Error: Failed to create virtual environment
            pause
            exit /b 1
        )
        set VENV_PATH=venv
    )
) else (
    set VENV_PATH=venv
)

REM Activate virtual environment
echo 🔧 Activating virtual environment...
call %VENV_PATH%\Scripts\activate.bat
if errorlevel 1 (
    echo ❌ Error: Failed to activate virtual environment
    pause
    exit /b 1
)

REM Install/upgrade pip
echo 📦 Upgrading pip...
python -m pip install --upgrade pip

REM Install requirements
echo 📚 Installing requirements...
if exist "requirements.txt" (
    pip install -r requirements.txt
) else (
    echo ❌ Error: requirements.txt not found in current directory
    echo Current directory: %CD%
    pause
    exit /b 1
)
if errorlevel 1 (
    echo ❌ Error: Failed to install requirements
    pause
    exit /b 1
)

REM Check if .env file exists
if not exist ".env" (
    echo ⚠️  Warning: .env file not found
    echo Please copy .env.example to .env and configure your settings
    echo.
)

echo.
echo 🚀 Starting FlowCode Backend Server...
echo 📡 Server will be available at: http://localhost:8000
echo 📚 API Documentation: http://localhost:8000/docs
echo 🔍 Health Check: http://localhost:8000/health
echo.
echo Press Ctrl+C to stop the server
echo ========================================
echo.

REM Start the server
python start.py

REM If we get here, the server has stopped
echo.
echo Server stopped.
pause
