@echo off
title KumbuControl - Encerrar Servidores
chcp 65001 >nul
cls

echo ================================================================
echo             KUMBUCONTROL - Encerrar Servidores
echo ================================================================
echo.

echo A libertar as portas 8005 (Django) e 5173 (Vite)...

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :8005') do (
    taskkill /F /PID %%a 2>nul
)

for /f "tokens=5" %%a in ('netstat -aon ^| findstr :5173') do (
    taskkill /F /PID %%a 2>nul
)

echo.
echo Servidores do KumbuControl encerrados com sucesso!
echo.
pause
