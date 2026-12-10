@echo off
chcp 65001 >nul
title تفعيل التنشيط من النوم (Wake on LAN)
echo.
echo   ده بيفعّل "Wake on LAN" على كارت الشبكة، وبيلغي "التشغيل السريع"
echo   (Fast Startup) اللي بيمنع التنشيط من النوم في ويندوز 10.
echo.
echo   لازم تشغله "كمسؤول": كليك يمين على الملف - Run as administrator
echo.
pause

echo [1/3] تفعيل التنشيط على الكارت...
powershell -NoProfile -ExecutionPolicy Bypass -Command "Get-NetAdapter | Where-Object { $_.Status -eq 'Up' } | ForEach-Object { try { Set-NetAdapterPowerManagement -Name $_.Name -WakeOnMagicPacket Enabled -ErrorAction Stop; Write-Host ('  تم على: ' + $_.Name) } catch { Write-Host ('  مش قادر على: ' + $_.Name) } }"

echo [2/3] إلغاء التشغيل السريع...
reg add "HKLM\SYSTEM\CurrentControlSet\Control\Session Manager\Power" /v HiberbootEnabled /t REG_DWORD /d 0 /f >nul
powercfg /h off >nul 2>&1

echo [3/3] إظهار عنوان MAC (محتاجه في الراوتر لو حبيت):
getmac /v /fo table

echo.
echo   خلص. باقي خطوتين في البيوس (UEFI):
echo     - فعّل Wake on LAN / Power On By PCI-E / ErP = Disabled
echo     - لو فيه خيار "Deep Sleep" خليه Disabled
echo.
echo   ملاحظة مهمة: التنشيط بسهولة بيشتغل مع كابل الشبكة (Ethernet).
echo   مع الواي فاي غالباً مش هيشتغل، لأن كارت الواي فاي بيقفل خالص في النوم.
echo.
pause
