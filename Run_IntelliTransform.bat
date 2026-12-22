@echo off
setlocal
cd /d "%~dp0"
echo ==========================================
echo       IntelliTransform AI - Launcher
echo ==========================================
if not exist ".venv\Scripts\python.exe" (
  echo Creating Python environment...
  py -3.11 -m venv .venv
  if errorlevel 1 (
    echo Could not create environment. Install Python 3.11 and try again.
    pause
    exit /b 1
  )
)
call ".venv\Scripts\activate.bat"
echo Installing or verifying project dependencies...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed. Check internet connection and Python version.
  pause
  exit /b 1
)
echo Checking local AI models...
ollama list
if errorlevel 1 (
  echo Ollama is not responding. Open the Ollama desktop app, then run this file again.
  pause
  exit /b 1
)
echo Starting IntelliTransform AI...
python -m streamlit run app.py
pause
