@echo off
chcp 65001 >nul
cd /d "%~dp0"

echo ==========================================
echo   Cursor Magic Studio - Windows Launcher
echo ==========================================
echo.

where uv >nul 2>nul
if %errorlevel%==0 (
  echo [OK] uv detected. Launching Studio...
  uv run scripts\studio_server.py
  goto :end
)

set "PY_CMD="
where python >nul 2>nul && set "PY_CMD=python"
if not defined PY_CMD (
  where py >nul 2>nul && set "PY_CMD=py -3"
)

if not defined PY_CMD (
  echo [ERROR] Python 3 or uv not found.
  echo Please install Python 3 from https://www.python.org/downloads/
  echo (Remember to check "Add Python to PATH" during installation.)
  echo.
  pause
  exit /b 1
)

%PY_CMD% -c "import PIL" >nul 2>nul
if not %errorlevel%==0 (
  if not exist ".venv\Scripts\python.exe" (
    echo [Setup] Creating local virtual environment and installing Pillow...
    %PY_CMD% -m venv .venv
  )
  .venv\Scripts\python.exe -c "import PIL" >nul 2>nul
  if not %errorlevel%==0 (
    .venv\Scripts\pip.exe install --quiet pillow
  )
  set "PY_CMD=.venv\Scripts\python.exe"
)

echo [OK] Starting Studio... Your browser will open automatically.
%PY_CMD% scripts\studio_server.py

:end
if not %errorlevel%==0 (
  echo.
  echo [!] Studio exited with an error.
  pause
)
