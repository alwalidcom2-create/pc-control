@echo off
chcp 65001 >nul
title PC Control - firewall
cd /d "%~dp0"
echo   This adds a Windows Firewall rule so the phone can reach this PC.
echo   Run it once. A Windows permission window will appear: press Yes.
echo.
call "%~dp0START-HERE.bat" --fix-firewall
