@echo off
rem Run from the folder this file lives in, whatever it is called.
cd /d "%~dp0"
if errorlevel 1 pushd "%~dp0"
chcp 65001 >nul
title PC Control

set "PY="
where py >nul 2>nul
if %errorlevel%==0 set "PY=py -3"
if not defined PY (
  where python >nul 2>nul
  if %errorlevel%==0 set "PY=python"
)
if not defined PY (
  echo.
  echo   Python is not installed on this computer.
  echo.
  echo   Install it from:  https://www.python.org/downloads/
  echo   On the first install screen, tick:  Add python.exe to PATH
  echo.
  pause
  exit /b 1
)

%PY% pc_control.py %*
echo.
echo   The program stopped. Press any key to close this window.
pause >nul
