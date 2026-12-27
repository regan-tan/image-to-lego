@echo off
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0local-dev.ps1" %*
exit /b %ERRORLEVEL%
