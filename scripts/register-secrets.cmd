@echo off
chcp 65001 >nul
set "PS1=%~dpn0.ps1"
if not exist "%PS1%" goto noscript
where pwsh >nul 2>&1
if errorlevel 1 goto winps
pwsh -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
goto end
:winps
powershell -NoProfile -ExecutionPolicy Bypass -File "%PS1%" %*
goto end
:noscript
echo 同じフォルダに %~n0.ps1 が見つかりません。2 つのファイルを同じフォルダに置いてください。
:end
echo.
pause
