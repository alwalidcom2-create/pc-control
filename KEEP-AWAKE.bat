@echo off
chcp 65001 >nul
title خلي الكمبيوتر يفضل متصل (طفي الشاشة بدل النوم)
echo.
echo   ده بيخلي ويندوز يطفي الشاشة بس، والكمبيوتر يفضل شغال ومتصل بالواي فاي،
echo   فتقدر تتحكم فيه من الفون في أي وقت.
echo.
echo   كليك يمين - Run as administrator (مش إجباري بس أضمن).
echo.
pause
powercfg /change standby-timeout-ac 0
powercfg /change standby-timeout-dc 0
powercfg /change monitor-timeout-ac 10
powercfg /change hibernate-timeout-ac 0
powercfg /h off >nul 2>&1
echo.
echo   تم. الكمبيوتر مش هينام تاني (على الكهربا)، والشاشة هتطفي لوحدها بعد 10 دقايق.
echo   عايز ترجّع الإعدادات زي ما كانت؟ شغّل:
echo      powercfg /change standby-timeout-ac 25
echo.
pause
