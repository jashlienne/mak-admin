@echo off
setlocal
cd /d "%~dp0"
title Staff Calendar - setup

where py >nul 2>nul
if errorlevel 1 (
  echo Python launcher not found. Install Python 3.12 and tick "Add python.exe to PATH".
  pause
  exit /b 1
)
py -3.12 --version >nul 2>nul
if errorlevel 1 (
  echo Python 3.12 is required. Install it from python.org.
  pause
  exit /b 1
)
where npm >nul 2>nul
if errorlevel 1 (
  echo Node.js not found. Install Node.js 24 LTS from nodejs.org.
  pause
  exit /b 1
)

echo === Backend setup ===
if not exist backend\.venv\Scripts\python.exe (
  py -3.12 -m venv backend\.venv
  if errorlevel 1 ( pause & exit /b 1 )
)
set "PY=%~dp0backend\.venv\Scripts\python.exe"
"%PY%" -m pip install -q -r backend\requirements.txt
if errorlevel 1 ( pause & exit /b 1 )
"%PY%" scripts\prepare_env.py
if errorlevel 1 ( pause & exit /b 1 )

pushd backend
"%PY%" manage.py makemigrations staff_calendar itops
"%PY%" manage.py migrate
if errorlevel 1 ( popd & pause & exit /b 1 )
"%PY%" manage.py backfill_allocations
if errorlevel 1 ( popd & pause & exit /b 1 )
if not exist .admin-created (
  echo.
  echo Create your admin login now:
  "%PY%" manage.py createsuperuser
  if not errorlevel 1 echo created> .admin-created
)
popd

echo.
echo === Frontend setup ===
if not exist frontend\node_modules\next (
  pushd frontend
  call npm install
  if errorlevel 1 ( popd & pause & exit /b 1 )
  popd
)

echo.
echo Starting both servers in new windows...
start "Backend (Django)" /d "%~dp0backend" cmd /k .venv\Scripts\python.exe manage.py runserver
start "Frontend (Next.js)" /d "%~dp0frontend" cmd /k npm run dev

timeout /t 10 /nobreak >nul
start "" http://localhost:8000/admin/
start "" http://localhost:3000/admin/calendar
echo.
echo Sign in on the first tab, then refresh the calendar tab.
echo Close the two server windows to stop.
pause
