@echo off
chcp 65001 >nul
title تشغيل البرنامج مع الويندوز
set "TARGET=%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\PC-Control-Autostart.bat"
if exist "%TARGET%" goto remove

echo   بضيف البرنامج عشان يشتغل لوحده مع الويندوز...
if exist "%TARGET%" del "%TARGET%"
> "%TARGET%" echo @echo off
>> "%TARGET%" echo start "" pythonw "%~dp0pc_control.py"
if exist "%TARGET%" (echo   تم. البرنامج هيشتغل مع الويندوز.) else (echo   مش قادر. اتأكد إنك شغال بنفس المستخدم.)
goto end

:remove
echo   بلغي تشغيل البرنامج مع الويندوز...
del "%TARGET%"
echo   تم. البرنامج مش هيشتغل لوحده.

:end
echo.
echo   نفس الحاجة موجودة كزرار في نافذة البرنامج: "يشتغل مع الويندوز".
pause
