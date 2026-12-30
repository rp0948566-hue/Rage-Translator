@echo off
setlocal
cd /d "%~dp0"
where py.exe >nul 2>nul
if not errorlevel 1 (
  py -3 release\windows_build.py --launch
) else (
  where python.exe >nul 2>nul
  if errorlevel 1 (
    echo Python 3.10 or later is required to run the verified build automation.
    pause
    exit /b 1
  )
  python release\windows_build.py --launch
)
if errorlevel 1 (
  echo Build blocked. The application was NOT launched.
  pause
  exit /b 1
)
echo Native development preview launched. Check the browser and local process window.
echo This is not a production-certified release.
pause
