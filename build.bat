@echo off
setlocal

set "PY_CMD="
where py >nul 2>nul
if %ERRORLEVEL%==0 (
    set "PY_CMD=py -3"
) else (
    set "PY_CMD=python"
)

if not exist .venv\Scripts\python.exe (
    echo [INFO] Virtual env not found. Creating .venv...
    %PY_CMD% -m venv .venv
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] Failed to create virtual env.
        pause
        exit /b 1
    )
    call .venv\Scripts\activate.bat
    python -m pip install --upgrade pip
    pip install -r requirements.txt
    if %ERRORLEVEL% neq 0 (
        echo [ERROR] Failed to install dependencies.
        pause
        exit /b 1
    )
)
call .venv\Scripts\activate.bat
pyinstaller --noconfirm --clean --windowed --name FileMind ^
    --add-data "resources;resources" ^
    main.py
echo [OK] EXE created in dist\FileMind
endlocal
pause
