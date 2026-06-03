@echo off
setlocal
cd /d "%~dp0"
set PYTHON_EXE=C:\Users\catal\AppData\Local\Python\pythoncore-3.14-64\python.exe

if not exist "%PYTHON_EXE%" (
  echo Python was not found at %PYTHON_EXE%
  echo Edit run_app.bat and update PYTHON_EXE to your Python path.
  pause
  exit /b 1
)

"%PYTHON_EXE%" -m pip install -r requirements.txt
"%PYTHON_EXE%" -m uvicorn app:app --host 127.0.0.1 --port 8000 --reload
pause
