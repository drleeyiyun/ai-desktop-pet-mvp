@echo off
setlocal EnableExtensions
cd /d "%~dp0"

if not exist "pyproject.toml" (
    echo [run] Current directory: %CD%
    echo [run] pyproject.toml not found. Place run.bat in the project root and try again.
    pause
    exit /b 1
)

call :resolve_uv
if errorlevel 1 (
    pause
    exit /b 1
)

REM No args: use arcueid.yaml if present, else app default ^(nanami^)
REM Override: run.bat --character configs\characters\other.yaml
if "%~1"=="" (
    if exist "configs\characters\arcueid.yaml" (
        "%UV_EXE%" run arcueid-pet --character configs/characters/arcueid.yaml
    ) else (
        "%UV_EXE%" run arcueid-pet
    )
) else (
    "%UV_EXE%" run arcueid-pet %*
)
set "UVEXIT=%ERRORLEVEL%"
if not "%UVEXIT%"=="0" (
    echo [run] Failed, exit code: %UVEXIT%
    pause
)
exit /b %UVEXIT%

:resolve_uv
set "UV_EXE="
where uv >nul 2>nul && set "UV_EXE=uv"
if not defined UV_EXE if exist "%LOCALAPPDATA%\Programs\uv\uv.exe" set "UV_EXE=%LOCALAPPDATA%\Programs\uv\uv.exe"
if not defined UV_EXE if exist "%USERPROFILE%\.local\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.local\bin\uv.exe"
if not defined UV_EXE if exist "%USERPROFILE%\.cargo\bin\uv.exe" set "UV_EXE=%USERPROFILE%\.cargo\bin\uv.exe"
if not defined UV_EXE (
    echo [run] uv not found. Terminal may have PATH set by your shell profile; Explorer does not.
    echo [run] Install uv: https://docs.astral.sh/uv/getting-started/installation/
    echo [run] Or add the folder that contains uv.exe to the user PATH, then sign out and back in.
    exit /b 1
)
exit /b 0
