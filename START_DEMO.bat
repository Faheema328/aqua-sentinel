@echo off
title Aqua-Sentinel Demo Launcher

echo ========================================
echo        AQUA-SENTINEL DEMO
echo ========================================
echo.
echo Starting Backend...

start "Aqua-Sentinel Backend" cmd /k "cd /d %~dp0backend && python -m uvicorn main:app --port 8000"

timeout /t 4 /nobreak >nul

echo Starting Frontend...

start "Aqua-Sentinel Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"

timeout /t 7 /nobreak >nul

echo.
echo Opening Aqua-Sentinel...
echo.

start "" "http://localhost:5173"

exit