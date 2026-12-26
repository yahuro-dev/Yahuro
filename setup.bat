@echo off
setlocal
cd /d "%~dp0"
title Yahuro Setup
echo =====================================
echo   YAHURO - One-Click Setup
echo   Local-first voice AI assistant
echo =====================================
echo.

python --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Python not found. Install 64-bit Python 3.11 or 3.12 from https://python.org
  echo         Tick "Add Python to PATH" during install, then run this again.
  pause
  exit /b 1
)

rem YH-004: enforce the supported Python versions instead of accepting any.
python -c "import sys; raise SystemExit(0 if (3, 11) <= sys.version_info[:2] < (3, 13) else 1)"
if errorlevel 1 (
  echo [ERROR] Unsupported Python version:
  python --version
  echo         Yahuro setup requires 64-bit Python 3.11 or 3.12.
  echo         Install it from https://python.org and run this again.
  pause
  exit /b 1
)
echo [1/4] Supported Python found:
python --version

if not exist requirements.txt (
  echo [ERROR] requirements.txt not found beside setup.bat.
  pause
  exit /b 1
)

echo [2/4] Installing dependencies...
python -m pip install --upgrade pip
if errorlevel 1 goto :pip_failed
python -m pip install -r requirements.txt
if errorlevel 1 goto :pip_failed

echo [3/4] Checking Ollama (local brain)...
ollama --version >nul 2>&1
if errorlevel 1 (
  echo [ERROR] Ollama not found. Install it from https://ollama.com
  echo         Then run this setup again. Setup is NOT complete.
  pause
  exit /b 1
)
echo Ollama found. Pulling base model if needed...
ollama pull qwen2.5:3b
if errorlevel 1 goto :ollama_failed
rem The code defaults to the yahuro-v2 model name. Until the custom GGUF is
rem installed, alias the base model to that name -- but never overwrite an
rem existing yahuro-v2 (it may be the real custom model).
ollama show yahuro-v2 >nul 2>&1
if errorlevel 1 (
  echo No yahuro-v2 model yet. Aliasing base qwen2.5:3b as yahuro-v2 for now...
  ollama cp qwen2.5:3b yahuro-v2
  if errorlevel 1 goto :ollama_failed
)

echo [4/4] Creating .env from template (if missing)...
if not exist .env.example (
  echo [ERROR] .env.example not found beside setup.bat.
  pause
  exit /b 1
)
if not exist .env (
  copy .env.example .env >nul
  if errorlevel 1 goto :env_failed
)
if not exist .env goto :env_failed

echo.
echo Setup complete! Start Yahuro with:  python yahuro.py
echo Optional cloud keys go in the .env file.
echo Note: the local brain runs on this PC, but some keyless features
echo (Google speech recognition, Edge TTS, live weather/news tools)
echo still use the internet when they run. See "Privacy, plainly" in README.md.
pause
exit /b 0

:pip_failed
set "ERR=%ERRORLEVEL%"
echo.
echo [ERROR] Dependency installation failed (exit code %ERR%). Setup is NOT complete.
echo         Check your internet connection and the pip output above, then run setup again.
pause
exit /b %ERR%

:ollama_failed
set "ERR=%ERRORLEVEL%"
echo.
echo [ERROR] Ollama model setup failed (exit code %ERR%). Setup is NOT complete.
echo         Make sure Ollama is running, then run setup again.
pause
exit /b %ERR%

:env_failed
echo.
echo [ERROR] Could not create .env from .env.example. Setup is NOT complete.
pause
exit /b 1
