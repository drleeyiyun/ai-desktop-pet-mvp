@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist "pyproject.toml" (
    echo [install] Current directory: %CD%
    echo [install] pyproject.toml not found. Place install.bat in the project root.
    pause
    exit /b 1
)

call :resolve_uv
if errorlevel 1 (
    pause
    exit /b 1
)

echo [install] Syncing dependencies ^(including dev^)…
"%UV_EXE%" sync --dev
set "UVEXIT=%ERRORLEVEL%"
if not "%UVEXIT%"=="0" (
    echo [install] uv sync failed, exit code: %UVEXIT%
    pause
    exit /b %UVEXIT%
)

echo [install] Done. Run run.bat to start the app.
exit /b 0

:resolve_uv
set "UV_EXE="
where uv >nul 2>nul && set "UV_EXE=uv"
if not defined UV_EXE if exist "%LOCALAPPDATA%\Programs\uv\uv.exe" set "UV_EXE=%LOCALAPPDATA%\Programs\uv\uv.exe"
if not defined UV_EXE if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV_EXE if exist "%USERPROFILE%\.cargo\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.cargo\bin\uv.exe"
if not defined UV_EXE (
    echo [install] uv not found. Add uv to user PATH or install to the default location.
    echo [install] https://docs.astral.sh/uv/getting-started/installation/
    exit /b 1
)
exit /b 0
