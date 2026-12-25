@echo off
title Yahuro Setup
echo =====================================
echo   YAHURO - One-Click Setup
echo   Local-first voice AI assistant
echo =====================================
echo.
python --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install Python 3.11+ from https://python.org
  echo         Tick "Add Python to PATH" during install, then run this again.
  pause
  exit /b 1
)
echo [1/4] Python found.
echo [2/4] Installing dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
echo [3/4] Checking Ollama (local brain)...
ollama --version >nul 2>&1
if errorlevel 1 (
  echo [NOTE] Ollama not found. Install it from https://ollama.com
  echo        Then run: ollama pull qwen2.5:3b
) else (
  echo Ollama found. Pulling base model if needed...
  ollama pull qwen2.5:3b
)
echo [4/4] Creating .env from template (if missing)...
if not exist .env copy .env.example .env
echo.
echo Setup complete! Start Yahuro with:  python yahuro.py
echo Optional cloud keys go in the .env file. Core works offline.
pause
