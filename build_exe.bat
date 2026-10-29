@echo off
title Build Standalone Windows Driver Updater EXE
cd /d "%~dp0"

echo ======================================================================
echo       BUILDING STANDALONE WINDOWS DRIVER UPDATER (.EXE)
echo ======================================================================
echo.

:: 1. Check Python
where python >nul 2>&1
if %errorlevel% neq 0 (
    if exist "%LOCALAPPDATA%\Programs\Python\Python312\python.exe" (
        set "PYTHON_EXE=%LOCALAPPDATA%\Programs\Python\Python312\python.exe"
    ) else (
        echo [!] Python is required to build the executable.
        pause
        exit /b 1
    )
) else (
    set "PYTHON_EXE=python"
)

:: 2. Ensure PyInstaller and Pillow are installed
echo [*] Checking dependencies (PyInstaller, Pillow)...
"%PYTHON_EXE%" -m pip install --upgrade pyinstaller pillow >nul 2>&1
if %errorlevel% neq 0 (
    echo [!] Failed to install dependencies.
    pause
    exit /b 1
)

:: 3. Clean previous builds
echo [*] Cleaning old build artifacts...
if exist "build" rd /s /q "build"
if exist "dist" rd /s /q "dist"
if exist "*.spec" del /f /q "*.spec"

:: 4. Build single-file executable
echo.
echo [*] Compiling standalone WindowsDriverUpdater.exe with PyInstaller...
echo [*] Adding custom logo icon and assets...
echo.

"%PYTHON_EXE%" -m PyInstaller ^
    --noconsole ^
    --onefile ^
    --icon="assets\logo.ico" ^
    --add-data "assets;assets" ^
    --name="WindowsDriverUpdater" ^
    --uac-admin ^
    main.py

if %errorlevel% neq 0 (
    echo.
    echo [!] Build failed! Please inspect the output above.
    pause
    exit /b 1
)

echo.
echo ======================================================================
echo [SUCCESS] Build completed successfully!
echo Executable location: %~dp0dist\WindowsDriverUpdater.exe
echo ======================================================================

:: Copy to root for easy access
copy /y "dist\WindowsDriverUpdater.exe" "%~dp0WindowsDriverUpdater.exe" >nul 2>&1

echo.
echo You can now distribute 'WindowsDriverUpdater.exe' to any Windows PC
echo without needing Python installed!
echo.
pause
