@echo off
setlocal

set "PY_CMD="
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    set "PY_CMD=py -3"
) else (
    set "PY_CMD=python"
)

if not exist .venv (
    %PY_CMD% -m venv .venv
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
echo [OK] Dependencies installed.
endlocal
pause
