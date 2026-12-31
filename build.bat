@echo off
chcp 65001 >nul
setlocal EnableExtensions
title Folder Compare - Build

cd /d "%~dp0"

if exist VERSION (
    set /p VERSION=<VERSION
) else (
    set "VERSION=1.1.2"
)

echo.
echo ================================================
echo  Folder Compare v%VERSION% - Windows x64 Build
echo ================================================
echo.

rem ---------------------------------------------------------------------------
rem 1) Find a Python interpreter (py launcher preferred, then python on PATH)
rem ---------------------------------------------------------------------------
set "PY_CMD="
py -3 --version >nul 2>&1 && set "PY_CMD=py -3"
if not defined PY_CMD (
    where python >nul 2>&1 && set "PY_CMD=python"
)
if not defined PY_CMD (
    echo [ERROR] Python was not found.
    echo         Install 64-bit Python 3.11+ from https://www.python.org/downloads/
    echo         and tick "py launcher" / "Add python.exe to PATH" during setup.
    pause
    exit /b 1
)

rem ---------------------------------------------------------------------------
rem 2) Require 64-bit Python (the build must target Windows x64 / Intel)
rem ---------------------------------------------------------------------------
%PY_CMD% -c "import struct,sys; sys.exit(0 if struct.calcsize('P') == 8 else 1)" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] The Python found is 32-bit. Folder Compare must be built
    echo         with 64-bit Python so the app runs on 64-bit Windows.
    echo         Install the 64-bit ^(x64^) Python from python.org and retry.
    pause
    exit /b 1
)

for /f "delims=" %%V in ('%PY_CMD% --version 2^>^&1') do set "PY_VERSION=%%V"
echo [OK] %PY_VERSION%
%PY_CMD% -c "import platform,sys; print('[OK] ' + platform.machine() + '  ^|  ' + sys.executable)"

rem ---------------------------------------------------------------------------
rem 3) Resolve the build environment - shared, NOT inside this folder.
rem    Order:
rem      a) Reuse %LOCALAPPDATA%\FolderCompareBuild\venv if it already works.
rem      b) Otherwise create it with --system-site-packages, so a PySide6 /
rem         PyInstaller you already installed in your own Python is seen
rem         and reused with zero downloads.
rem      c) Only if neither works, install the requirements once into the
rem         shared venv (wheels stay cached in the shared pip-cache).
rem    Because the environment lives outside the project folder, EVERY
rem    extracted copy / new version reuses it instead of downloading again.
rem ---------------------------------------------------------------------------
if defined LOCALAPPDATA (
    set "BUILD_HOME=%LOCALAPPDATA%\FolderCompareBuild"
) else (
    set "BUILD_HOME=%TEMP%\FolderCompareBuild"
)
set "SHARED_VENV=%BUILD_HOME%\venv"
set "VENV_PY=%SHARED_VENV%\Scripts\python.exe"
set "PIP_CACHE=%BUILD_HOME%\pip-cache"
set "IMPORT_CHECK=import PySide6, PyInstaller; from PySide6 import QtCore, QtGui, QtWidgets, QtSvg"

echo.
echo Checking for an existing PySide6 / PyInstaller installation...

if exist "%VENV_PY%" (
    "%VENV_PY%" -c "%IMPORT_CHECK%" >nul 2>&1
    if not errorlevel 1 (
        echo [OK] Shared build environment found - no download needed.
        goto :deps_done
    )
    echo [..] Shared build environment exists but is unusable - recreating it.
    rmdir /s /q "%SHARED_VENV%"
)

echo Creating shared build environment:
echo   %SHARED_VENV%
%PY_CMD% -m venv --system-site-packages "%SHARED_VENV%"
if errorlevel 1 goto :failed

"%VENV_PY%" -c "%IMPORT_CHECK%" >nul 2>&1
if not errorlevel 1 (
    echo [OK] PySide6 + PyInstaller already present in your Python - no download needed.
    goto :deps_done
)

echo.
echo Installing dependencies once into the shared environment...
echo ^(every future build reuses it - nothing is downloaded again^)
"%VENV_PY%" -m pip install --cache-dir "%PIP_CACHE%" --upgrade pip
if errorlevel 1 goto :failed

"%VENV_PY%" -m pip install --cache-dir "%PIP_CACHE%" -r requirements.txt
if errorlevel 1 goto :failed

:deps_done
echo [OK] Build environment ready:
echo     %VENV_PY%

rem ---------------------------------------------------------------------------
rem 4) Clean previous build output and build with PyInstaller (onedir, x64)
rem ---------------------------------------------------------------------------
echo.
echo Building FolderCompare.exe ^(Windows x64^)...
if exist "build" rmdir /s /q "build"
if exist "dist\FolderCompare" rmdir /s /q "dist\FolderCompare"

"%VENV_PY%" -m PyInstaller --noconfirm --clean FolderCompare.spec
if errorlevel 1 goto :failed

if not exist "dist\FolderCompare\FolderCompare.exe" (
    echo [ERROR] Build finished but FolderCompare.exe was not produced.
    goto :failed
)

rem ---------------------------------------------------------------------------
rem 5) Portable versioned ZIP in dist\
rem ---------------------------------------------------------------------------
echo.
echo Creating portable ZIP...
powershell -NoProfile -ExecutionPolicy Bypass -Command "if (Test-Path 'dist\FolderCompare_v%VERSION%_x64_Windows.zip') { Remove-Item 'dist\FolderCompare_v%VERSION%_x64_Windows.zip' -Force }; Compress-Archive -Path 'dist\FolderCompare\*' -DestinationPath 'dist\FolderCompare_v%VERSION%_x64_Windows.zip' -Force"
if errorlevel 1 goto :failed

rem Free disk space: drop the PyInstaller work folder (the finished app
rem in dist\ does not need it; it is recreated on the next build).
if exist "build" rmdir /s /q "build"

echo.
echo ================================================
echo  BUILD SUCCEEDED
echo ================================================
echo  App : %CD%\dist\FolderCompare\FolderCompare.exe
echo  Zip : %CD%\dist\FolderCompare_v%VERSION%_x64_Windows.zip
echo.
pause
exit /b 0

:failed
echo.
echo [ERROR] Build failed. See the messages above.
pause
exit /b 1
