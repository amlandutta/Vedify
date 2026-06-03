@echo off
setlocal
cd /d "%~dp0"

set PYTHON_EXE=C:\Users\catal\AppData\Local\Python\pythoncore-3.14-64\python.exe
if not exist "%PYTHON_EXE%" (
  echo Python not found at %PYTHON_EXE%
  pause
  exit /b 1
)

echo Installing build tools...
"%PYTHON_EXE%" -m pip install --upgrade pyinstaller

echo Cleaning old build artifacts...
if exist build rmdir /s /q build
if exist dist rmdir /s /q dist
if exist Vedify.spec del /q Vedify.spec
if exist skyfield_data rmdir /s /q skyfield_data
mkdir skyfield_data

echo Staging ephemeris data...
if exist "C:\Users\catal\AppData\Local\jyotishganit\de421.bsp" (
  copy /y "C:\Users\catal\AppData\Local\jyotishganit\de421.bsp" "skyfield_data\de421.bsp" >nul
) else (
  echo Missing de421.bsp at C:\Users\catal\AppData\Local\jyotishganit\de421.bsp
  pause
  exit /b 1
)

if exist "hip_main.dat" (
  copy /y "hip_main.dat" "skyfield_data\hip_main.dat" >nul
) else (
  echo Missing hip_main.dat in project root
  pause
  exit /b 1
)

echo Building Vedify.exe...
"%PYTHON_EXE%" -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --name Vedify ^
  --add-data "static;static" ^
  --add-data "skyfield_data;skyfield_data" ^
  --collect-all jyotishganit ^
  --collect-all skyfield ^
  --collect-all sgp4 ^
  vedify_launcher.py

echo.
echo Build complete. Executable:
echo %cd%\dist\Vedify\Vedify.exe
pause
