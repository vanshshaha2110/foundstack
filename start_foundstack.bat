@echo off
setlocal enabledelayedexpansion
title FoundStack - Multi-Agent AI SaaS Platform

echo ===============================================================================
echo                FOUNDSTACK - MULTI-AGENT AI EXECUTIVE PLATFORM
echo                "Build a Company Before You Build a Team."
echo ===============================================================================
echo.

cd /d "%~dp0"

:: 1. Check for Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH!
    echo Please install Python 3.11+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('python --version') do echo [OK] Found %%v

:: 2. Check for Node.js
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js is not installed or not in PATH!
    echo Please install Node.js 18+ from https://nodejs.org/
    echo.
    pause
    exit /b 1
)
for /f "tokens=*" %%v in ('node --version') do echo [OK] Found Node.js %%v
for /f "tokens=*" %%v in ('npm --version') do echo [OK] Found NPM v%%v

echo.
echo ===============================================================================
echo [STEP 1/4] Configuring Environment...
echo ===============================================================================

:: Ensure backend/.env exists
if not exist "backend\.env" (
    echo [INFO] Creating backend\.env from .env.example...
    copy /Y ".env.example" "backend\.env" >nul
    echo [OK] backend\.env created. Add OPENAI_API_KEY, GEMINI_API_KEY, or ANTHROPIC_API_KEY in Settings or backend\.env for external LLM inference.
) else (
    echo [OK] backend\.env detected.
)

:: Ensure frontend/.env.local exists (without exposing server API secrets)
if not exist "frontend\.env.local" (
    echo [INFO] Creating frontend\.env.local...
    (
        echo NEXT_PUBLIC_API_URL="http://localhost:8000"
    ) > "frontend\.env.local"
    echo [OK] frontend\.env.local created.
) else (
    echo [OK] frontend\.env.local detected.
)

echo.
echo ===============================================================================
echo [STEP 2/4] Installing / Verifying Backend Dependencies & Migrations...
echo ===============================================================================
cd /d "%~dp0backend"
pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [WARNING] Pip install had warnings/errors. Retrying verbosely...
    pip install -r requirements.txt
)
python -m alembic upgrade head
echo [OK] Backend dependencies and database schema verified.

echo.
echo ===============================================================================
echo [STEP 3/4] Installing / Verifying Frontend Dependencies...
echo ===============================================================================
cd /d "%~dp0frontend"
if not exist "node_modules\" (
    echo [INFO] First time setup: installing frontend packages via npm install...
    call npm install
) else (
    echo [OK] Frontend packages already installed.
)

echo.
echo ===============================================================================
echo [STEP 4/4] Launching Servers & Opening Browser...
echo ===============================================================================

:: Start FastAPI Backend on Port 8000
echo [1/2] Starting FastAPI Backend on http://127.0.0.1:8000...
cd /d "%~dp0backend"
start "FoundStack Backend (Port 8000)" cmd /k "title FoundStack Backend ^& python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"

:: Wait 3 seconds for backend to initialize
timeout /t 3 /nobreak >nul

:: Start Next.js Frontend on Port 3000
echo [2/2] Starting Next.js Frontend on http://localhost:3000...
cd /d "%~dp0frontend"
start "FoundStack Frontend (Port 3000)" cmd /k "title FoundStack Frontend ^& npm run dev"

:: Wait 5 seconds for Next.js dev server compilation
timeout /t 5 /nobreak >nul

:: Automatically open default web browser to localhost:3000
echo.
echo [LAUNCH] Opening http://localhost:3000 in your browser...
start http://localhost:3000

echo.
echo ===============================================================================
echo                        FOUNDSTACK IS NOW RUNNING!
echo ===============================================================================
echo  - Frontend UI:  http://localhost:3000
echo  - Backend API:  http://127.0.0.1:8000
echo  - API Docs:     http://127.0.0.1:8000/docs
echo  - Health Check: http://127.0.0.1:8000/health
echo ===============================================================================
echo.
echo Keep the backend and frontend terminal windows open while using FoundStack.
echo To stop everything, close both windows or run 'stop_foundstack.bat'.
echo.
pause
