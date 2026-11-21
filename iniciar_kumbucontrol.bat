@echo off
title KumbuControl - Inicializador Rapido
chcp 65001 >nul
cls

echo ================================================================
echo                    KUMBUCONTROL - ANGOLA
echo    Sistema de Controlo de Caixa, Anti-Roubo e Gestao de Stock
echo ================================================================
echo.

set "ROOT_DIR=%~dp0"
cd /d "%ROOT_DIR%"

echo [1/5] A verificar o ambiente do Backend...
if not exist "%ROOT_DIR%backend\venv\Scripts\python.exe" (
    echo [ERRO] O ambiente virtual de Python nao foi encontrado em backend\venv!
    pause
    exit /b 1
)

echo [2/5] A libertar portas 8005 e 5173 (caso existam sessoes anteriores)...
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":8005" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)
for /f "tokens=5" %%a in ('netstat -aon ^| findstr ":5173" ^| findstr "LISTENING"') do (
    taskkill /F /PID %%a >nul 2>&1
)

echo [3/5] A iniciar o Backend (Django Ninja na porta 8005)...
cd /d "%ROOT_DIR%backend"
start "KumbuControl - Backend" cmd /k "venv\Scripts\python.exe manage.py runserver 127.0.0.1:8005 --noreload"

echo [4/5] A iniciar o Frontend (Vue 3 + Vite na porta 5173)...
cd /d "%ROOT_DIR%frontend"
start "KumbuControl - Frontend" cmd /k "npm.cmd run dev"

cd /d "%ROOT_DIR%"
echo [5/5] A aguardar que os servidores fiquem prontos (8005 e 5173)...

set /a TENTATIVAS=0
:AGUARDAR_SERVIDORES
set /a TENTATIVAS+=1
set "BACK_OK=0"
set "FRONT_OK=0"

netstat -aon | findstr ":8005" | findstr "LISTENING" >nul 2>&1 && set "BACK_OK=1"
netstat -aon | findstr ":5173" | findstr "LISTENING" >nul 2>&1 && set "FRONT_OK=1"

if "%BACK_OK%"=="1" if "%FRONT_OK%"=="1" goto SERVIDORES_PRONTOS
if %TENTATIVAS% GEQ 20 goto SERVIDORES_PRONTOS

ping 127.0.0.1 -n 2 >nul
goto AGUARDAR_SERVIDORES

:SERVIDORES_PRONTOS
echo.
echo ================================================================
echo   Servidores iniciados com sucesso!
echo.
echo   - Aplicacao Web (POS/Balcao): http://localhost:5173
echo   - Documentacao da API (Docs):  http://127.0.0.1:8005/api/docs
echo   - Painel Django Admin:        http://127.0.0.1:8005/admin
echo.
echo   A abrir o KumbuControl no teu navegador padrao...
echo ================================================================

start http://localhost:5173

echo.
echo Podes minimizar esta janela. Para encerrar o sistema, fecha as janelas do Backend e Frontend.
ping 127.0.0.1 -n 6 >nul
