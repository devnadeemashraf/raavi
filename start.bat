@echo off
rem Double-click this file. It installs what is missing and opens the app.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0start.ps1"
if errorlevel 1 pause
