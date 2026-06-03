@echo off
setlocal
cd /d "%~dp0"

if not exist "dist\Vedify\Vedify.exe" (
  echo Packaged app missing. Running exe build first...
  cmd /c build_exe.bat
)

set "ISCC_EXE=%LOCALAPPDATA%\Programs\Inno Setup 6\ISCC.exe"
if not exist "%ISCC_EXE%" (
  echo Inno Setup not found at %ISCC_EXE%
  echo Install Inno Setup 6, then run this script again.
  pause
  exit /b 1
)

"%ISCC_EXE%" "VedifyInstaller.iss"

echo.
echo Installer build complete:
echo %cd%\installer_dist\Vedify-Setup-v1.exe
pause
