@echo off
setlocal
where pwsh.exe >nul 2>&1
if %ERRORLEVEL%==0 (
  pwsh.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*
) else (
  powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local_workshop_sync.ps1" %*
)
set "EXIT_CODE=%ERRORLEVEL%"
exit /b %EXIT_CODE%
