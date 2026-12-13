@echo off
title FoundStack - Stop Services
echo ===============================================================================
echo                FOUNDSTACK - STOPPING SERVICES
echo ===============================================================================
echo.

echo [INFO] Terminating processes listening on port 8000 (FastAPI Backend)...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":8000" ^| find "LISTENING"') do (
    taskkill /f /pid %%a >nul 2>&1
)

echo [INFO] Terminating processes listening on port 3000 (Next.js Frontend)...
for /f "tokens=5" %%a in ('netstat -aon ^| find ":3000" ^| find "LISTENING"') do (
    taskkill /f /pid %%a >nul 2>&1
)

echo.
echo [OK] All FoundStack services stopped successfully.
echo.
pause
