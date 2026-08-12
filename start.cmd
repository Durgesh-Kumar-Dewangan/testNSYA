@echo off
REM Double-click this file to set up and start NSYA (backend + frontend).
REM It just runs start.ps1 next to this file, bypassing PowerShell's
REM script-execution restriction so you don't need to change any settings.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
pause
